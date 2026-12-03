"""Lecture des fichiers audio en entrée."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np

# Formats lus directement par libsndfile (soundfile >= 0.12 gère aussi le MP3).
NATIVE_EXTS = {".wav", ".flac", ".ogg", ".oga", ".mp3", ".aiff", ".aif"}
# Formats qui demandent ffmpeg dans le PATH.
FFMPEG_EXTS = {".m4a", ".aac", ".wma", ".opus", ".mp4", ".mkv", ".webm", ".mov"}
SUPPORTED_EXTS = NATIVE_EXTS | FFMPEG_EXTS


class AudioLoadError(RuntimeError):
    pass


def is_supported(path: str | Path) -> bool:
    return Path(path).suffix.lower() in SUPPORTED_EXTS


def _to_channels(audio: np.ndarray, channels: int) -> np.ndarray:
    """audio : (n, c) → (n, channels)."""
    c = audio.shape[1]
    if c == channels:
        return audio
    if c == 1:
        return np.repeat(audio, channels, axis=1)
    if channels == 1:
        return audio.mean(axis=1, keepdims=True)
    return audio[:, :channels]


def _read_soundfile(path: Path) -> tuple[np.ndarray, int]:
    import soundfile as sf

    data, sr = sf.read(str(path), dtype="float32", always_2d=True)
    return data, sr


def _read_ffmpeg(path: Path, samplerate: int, channels: int) -> np.ndarray:
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise AudioLoadError(
            f"Le format {path.suffix} nécessite ffmpeg, introuvable dans le PATH. "
            "Convertis le fichier en WAV/MP3/FLAC ou installe ffmpeg."
        )
    cmd = [ffmpeg, "-v", "error", "-i", str(path), "-f", "f32le", "-ac", str(channels), "-ar", str(samplerate), "-"]
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # pas de console qui clignote sous Windows
    proc = subprocess.run(cmd, capture_output=True, creationflags=flags)
    if proc.returncode != 0:
        raise AudioLoadError(f"ffmpeg n'a pas pu lire {path.name} : {proc.stderr.decode(errors='replace').strip()}")
    return np.frombuffer(proc.stdout, dtype=np.float32).reshape(-1, channels).copy()


def _resample(audio: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    if sr_in == sr_out:
        return audio
    import julius
    import torch

    t = torch.from_numpy(np.ascontiguousarray(audio.T))
    return julius.resample_frac(t, sr_in, sr_out).T.contiguous().numpy()


def load_audio(path: str | Path, samplerate: int, channels: int = 2) -> np.ndarray:
    """Charge un fichier en float32 (n, channels) au taux d'échantillonnage demandé."""
    path = Path(path)
    if not path.is_file():
        raise AudioLoadError(f"Fichier introuvable : {path}")
    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTS:
        raise AudioLoadError(f"Format non pris en charge : {ext}")

    if ext in NATIVE_EXTS:
        try:
            data, sr = _read_soundfile(path)
        except Exception as exc:  # libsndfile trop ancienne, fichier exotique…
            if not shutil.which("ffmpeg"):
                raise AudioLoadError(f"Impossible de lire {path.name} : {exc}") from exc
        else:
            if data.shape[0] == 0:
                raise AudioLoadError(f"{path.name} est vide.")
            return _resample(_to_channels(data, channels), sr, samplerate)

    data = _read_ffmpeg(path, samplerate, channels)
    if data.shape[0] == 0:
        raise AudioLoadError(f"{path.name} est vide.")
    return data


def audio_duration(path: str | Path) -> float | None:
    """Durée en secondes sans tout décoder (None si inconnue)."""
    try:
        import soundfile as sf

        info = sf.info(str(path))
        return info.frames / info.samplerate
    except Exception:
        return None
