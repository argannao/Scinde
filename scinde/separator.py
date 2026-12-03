"""Séparation d'un fichier audio en pistes avec Demucs."""

from __future__ import annotations

import contextlib
import threading
import time
import types
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np

from .audio_io import load_audio
from .export import write_audio
from .models import get_model_info
from .paths import models_dir

ProgressFn = Callable[[float, str], None]  # (0..1, message)


class Cancelled(Exception):
    """La séparation a été annulée par l'utilisateur."""


@dataclass
class SeparationRequest:
    source: Path
    output_dir: Path
    model: str = "htdemucs"
    fmt: str = "wav"
    two_stems: str | None = None
    shifts: int = 1
    overlap: float = 0.25
    wav_bits: int = 24
    mp3_bitrate: int = 320

    def __post_init__(self) -> None:
        self.source = Path(self.source)
        self.output_dir = Path(self.output_dir)
        info = get_model_info(self.model)
        if self.two_stems is not None and self.two_stems not in info.stems:
            raise ValueError(f"La piste {self.two_stems!r} n'existe pas dans le modèle {self.model}.")


@dataclass
class SeparationResult:
    source: Path
    model: str
    fmt: str
    folder: Path
    stems: dict[str, Path] = field(default_factory=dict)
    duration: float = 0.0  # durée du morceau (s)
    elapsed: float = 0.0  # temps de traitement (s)
    device: str = "cpu"


def resolve_device(device: str = "auto") -> str:
    import torch

    if device == "cpu":
        return "cpu"
    if torch.cuda.is_available():
        return "cuda"
    if device == "cuda":
        raise RuntimeError("Aucun GPU CUDA disponible (pilote NVIDIA ou PyTorch CUDA manquant).")
    return "cpu"


def gpu_name() -> str | None:
    try:
        import torch

        return torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    except Exception:
        return None


def unique_folder(base: Path) -> Path:
    """« Titre - modèle », puis « Titre - modèle (2) »… pour ne jamais écraser."""
    if not base.exists():
        return base
    i = 2
    while (candidate := base.with_name(f"{base.name} ({i})")).exists():
        i += 1
    return candidate


class _ProgressHook:
    """Remplace tqdm dans demucs.apply pour remonter la progression et gérer l'annulation.

    apply_model appelle tqdm une fois par (sous-modèle × shift) ; on découpe donc
    la barre en `phases` tranches égales.
    """

    def __init__(self, phases: int, report: Callable[[float], None], cancel: threading.Event | None):
        self.phases = max(phases, 1)
        self.report = report
        self.cancel = cancel
        self.phase = 0

    def tqdm(self, iterable, *args, **kwargs):
        items = list(iterable)
        total = max(len(items), 1)
        phase = self.phase
        self.phase += 1
        for i, item in enumerate(items):
            if self.cancel is not None and self.cancel.is_set():
                raise Cancelled()
            yield item
            self.report(min((phase + (i + 1) / total) / self.phases, 1.0))


class Separator:
    """Garde les modèles chargés en mémoire entre deux séparations."""

    def __init__(self, device: str = "auto"):
        self.device_pref = device
        self._models: dict[str, object] = {}
        self._lock = threading.Lock()

    # -- modèles -----------------------------------------------------------
    def load_model(self, name: str):
        get_model_info(name)
        with self._lock:
            if name not in self._models:
                import torch
                from demucs.pretrained import get_model

                torch.hub.set_dir(str(models_dir()))
                model = get_model(name)
                model.eval()
                self._models[name] = model
            return self._models[name]

    def unload(self) -> None:
        with self._lock:
            self._models.clear()
        with contextlib.suppress(Exception):
            import torch

            torch.cuda.empty_cache()

    # -- séparation --------------------------------------------------------
    def _apply(self, model, mix, device: str, shifts: int, overlap: float, hook: _ProgressHook):
        """Lance Demucs ; isolé pour pouvoir être remplacé dans les tests."""
        import demucs.apply as dapply
        import torch

        original = dapply.tqdm
        dapply.tqdm = types.SimpleNamespace(tqdm=hook.tqdm)
        try:
            with torch.no_grad():
                return dapply.apply_model(
                    model, mix[None], device=device, shifts=shifts, split=True, overlap=overlap, progress=True
                )[0]
        finally:
            dapply.tqdm = original

    def separate(
        self,
        req: SeparationRequest,
        progress: ProgressFn | None = None,
        cancel: threading.Event | None = None,
    ) -> SeparationResult:
        import torch

        report = progress or (lambda p, m: None)

        def check():
            if cancel is not None and cancel.is_set():
                raise Cancelled()

        start = time.perf_counter()
        report(0.0, "Chargement du modèle…")
        model = self.load_model(req.model)
        device = resolve_device(self.device_pref)
        check()

        report(0.0, "Lecture du fichier…")
        audio = load_audio(req.source, model.samplerate, model.audio_channels)
        duration = audio.shape[0] / model.samplerate
        check()

        # Normalisation identique au CLI de Demucs.
        wav = torch.from_numpy(np.ascontiguousarray(audio.T))
        ref = wav.mean(0)
        mean, std = ref.mean(), ref.std() + 1e-8
        wav = (wav - mean) / std

        # Séparation = 90 % de la barre, écriture = 10 %.
        n_models = len(getattr(model, "models", [model]))
        hook = _ProgressHook(n_models * max(req.shifts, 1), lambda p: report(p * 0.9, "Séparation…"), cancel)
        try:
            sources = self._apply(model, wav, device, req.shifts, req.overlap, hook)
        except torch.cuda.OutOfMemoryError:
            if device != "cuda":
                raise
            torch.cuda.empty_cache()
            report(0.0, "Mémoire GPU insuffisante, passage sur le processeur…")
            hook = _ProgressHook(hook.phases, hook.report, cancel)
            sources = self._apply(model, wav, "cpu", req.shifts, req.overlap, hook)
            device = "cpu"
        sources = (sources * std + mean).cpu().numpy()  # (S, C, N)
        check()

        stems = {name: sources[i].T for i, name in enumerate(model.sources)}
        if req.two_stems:
            keep = stems[req.two_stems]
            rest = sum(a for n, a in stems.items() if n != req.two_stems)
            stems = {req.two_stems: keep, f"no_{req.two_stems}": rest}

        folder = unique_folder(req.output_dir / f"{req.source.stem} - {req.model}")
        result = SeparationResult(req.source, req.model, req.fmt, folder, duration=duration, device=device)
        for i, (name, data) in enumerate(stems.items()):
            check()
            report(0.9 + 0.1 * i / len(stems), f"Écriture : {name}…")
            result.stems[name] = write_audio(
                folder / name, data, model.samplerate, req.fmt, wav_bits=req.wav_bits, mp3_bitrate=req.mp3_bitrate
            )
        result.elapsed = time.perf_counter() - start
        report(1.0, "Terminé")
        return result
