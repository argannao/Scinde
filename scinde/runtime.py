"""Moteur IA (PyTorch + torchaudio) téléchargé au premier lancement du .exe.

PyTorch avec CUDA pèse plus de 3 Go : trop pour une release GitHub (2 Go par fichier)
et inutile à retélécharger à chaque mise à jour de Scinde. Le .exe est donc livré sans
PyTorch ; Scinde récupère les wheels officiels sur download.pytorch.org (empreinte
SHA-256 vérifiée), les décompresse dans %LOCALAPPDATA%\\Scinde\\runtime et les ajoute
au chemin d'import.

En développement (python -m scinde), le PyTorch installé dans l'environnement est utilisé.
"""

from __future__ import annotations

import html
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .net import Cancelled, download, get_text

try:  # écrit par la CI au moment du build
    from ._build import PY_TAG, TORCH_VERSION, TORCHAUDIO_VERSION
except ImportError:  # développement
    PY_TAG = f"cp{sys.version_info.major}{sys.version_info.minor}"
    TORCH_VERSION = TORCHAUDIO_VERSION = None

INDEX = "https://download.pytorch.org/whl"
PLATFORM_TAG = "win_amd64" if sys.platform == "win32" else "manylinux_2_28_x86_64"
VARIANTS = {"gpu": "Carte graphique NVIDIA", "cpu": "Processeur seulement"}


class RuntimeError_(RuntimeError):
    pass


_dll_handles: list = []  # à garder en vie : fermer le handle retire le dossier des DLL


@dataclass
class Wheel:
    package: str
    url: str
    sha256: str | None
    index: str


def runtime_root() -> Path:
    base = os.environ.get("SCINDE_RUNTIME")
    if base:
        root = Path(base)
    elif sys.platform == "win32":
        root = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "Scinde" / "runtime"
    else:
        root = Path.home() / ".cache" / "scinde" / "runtime"
    root.mkdir(parents=True, exist_ok=True)
    return root


@dataclass
class GpuInfo:
    name: str
    compute_cap: float  # ex. 12.0 pour une RTX 50xx, 8.9 pour une RTX 40xx
    driver: str
    cuda_max: int  # CUDA maximal accepté par le pilote, au format des wheels : 13.0 → 130

    @property
    def cuda_min(self) -> int:
        """CUDA minimal pour cette architecture (les RTX 50xx / Blackwell demandent 12.8)."""
        return 128 if self.compute_cap >= 10.0 else 0

    @property
    def cuda_limit(self) -> int:
        """CUDA 13 ne gère plus les cartes plus anciennes que les RTX 20xx (Turing, 7.5)."""
        return 129 if self.compute_cap < 7.5 else 999

    @property
    def label(self) -> str:
        return self.name.replace("NVIDIA ", "")


def _nvidia_smi() -> str | None:
    found = shutil.which("nvidia-smi")
    if found:
        return found
    windir = os.environ.get("WINDIR", r"C:\Windows")
    path = Path(windir, "System32", "nvidia-smi.exe")
    return str(path) if path.exists() else None


def _cuda_code(text: str) -> int:
    major, _, minor = text.partition(".")
    return int(major) * 10 + int((minor or "0")[:1])


def detect_gpu() -> GpuInfo | None:
    """La carte NVIDIA la plus récente du PC, via nvidia-smi (fourni avec le pilote)."""
    smi = _nvidia_smi()
    if not smi:
        return None
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        query = subprocess.run(
            [smi, "--query-gpu=name,compute_cap,driver_version", "--format=csv,noheader"],
            capture_output=True, text=True, timeout=10, creationflags=flags,
        ).stdout
        header = subprocess.run([smi], capture_output=True, text=True, timeout=10, creationflags=flags).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    m = re.search(r"CUDA Version:\s*([\d.]+)", header)
    cuda_max = _cuda_code(m.group(1)) if m else 0
    cards = []
    for line in query.strip().splitlines():
        parts = [x.strip() for x in line.split(",")]
        if len(parts) < 3:
            continue
        try:
            cards.append(GpuInfo(parts[0], float(parts[1]), parts[2], cuda_max))
        except ValueError:
            continue
    return max(cards, key=lambda c: c.compute_cap) if cards else None


def has_nvidia_gpu() -> bool:
    return _nvidia_smi() is not None


def torch_importable() -> bool:
    return importlib.util.find_spec("torch") is not None


def _marker(path: Path) -> dict | None:
    try:
        return json.loads((path / "runtime.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def installed() -> dict | None:
    """Le runtime installé qui correspond à cette version de Scinde, s'il y en a un."""
    if TORCH_VERSION is None:
        return None
    root = runtime_root()
    try:  # le runtime choisi en dernier, même si un ancien n'a pas pu être supprimé
        current = [root / (root / "current.txt").read_text(encoding="utf-8").strip()]
    except OSError:
        current = []
    for d in current + sorted(root.glob("torch-*"), reverse=True):
        m = _marker(d)
        if m and m.get("torch") == TORCH_VERSION and m.get("py") == PY_TAG:
            m["path"] = str(d)
            return m
    return None


def activate() -> bool:
    """Rend torch importable. Vrai si torch est disponible après l'appel."""
    if torch_importable():
        return True
    m = installed()
    if not m:
        return False
    site = m["path"]
    if site not in sys.path:
        sys.path.insert(0, site)
    if sys.platform == "win32":
        lib = Path(site, "torch", "lib")
        if lib.is_dir():
            _dll_handles.append(os.add_dll_directory(str(lib)))
    importlib.invalidate_caches()
    return torch_importable()


def status() -> str:
    """'ready' (torch dispo), 'missing' (à installer) ou 'dev' (rien à faire, pas de version figée)."""
    if torch_importable() or activate():
        return "ready"
    return "missing" if TORCH_VERSION else "dev"


# -- résolution des wheels ------------------------------------------------------------
# On lit le catalogue complet d'un paquet (download.pytorch.org/whl/torch/), qui liste
# toutes les variantes (cpu, cu126, cu128, cu130…) : pas besoin de deviner sous quelle
# version de CUDA une version de PyTorch est publiée.
_LINK = re.compile(r'<a\s[^>]*?href="([^"]+)"[^>]*>([^<]+)</a>')
_WHEEL = re.compile(r"^(?P<pkg>[A-Za-z0-9_]+)-(?P<ver>[^-+]+)(?:\+(?P<local>[^-]+))?-(?P<py>[^-]+)-(?P<abi>[^-]+)-(?P<plat>[^-]+)\.whl$")


def _cuda(local: str | None) -> int | None:
    m = re.fullmatch(r"cu(\d+)", local or "")
    return int(m.group(1)) if m else None


def _catalog(package: str, version: str) -> list[Wheel]:
    """Wheels de `package` en `version` installables ici (bon Python, bonne plateforme)."""
    page = get_text(f"{INDEX}/{package}/")
    out = []
    for href, name in _LINK.findall(page):
        m = _WHEEL.match(html.unescape(name).strip())
        if not m or m["ver"] != version:
            continue
        if m["py"] not in (PY_TAG, "py3") or m["plat"] not in (PLATFORM_TAG, "any"):
            continue
        href = html.unescape(href)
        url, _, frag = href.partition("#")
        sha = frag.split("=", 1)[1] if frag.startswith("sha256=") else None
        if url.startswith("/"):
            url = "https://download.pytorch.org" + url
        elif not url.startswith("http"):
            url = f"{INDEX}/{package}/{url}"
        out.append(Wheel(package, url, sha, m["local"] or "cpu"))
    return out


class NoCompatibleBuild(RuntimeError_):
    pass


def _pick(wheels: list[Wheel], variant: str, gpu: GpuInfo | None = None) -> Wheel | None:
    if variant != "gpu":
        return next((w for w in wheels if w.index == "cpu"), None)
    builds = sorted(((c, w) for w in wheels if (c := _cuda(w.index)) is not None), key=lambda x: x[0])
    if gpu is None:  # carte inconnue : la plus ancienne CUDA compatible RTX 50xx
        ok = [w for c, w in builds if c >= 128]
        return ok[0] if ok else None
    # Entre ce que l'architecture exige et ce que le pilote accepte : la CUDA la plus récente.
    ok = [w for c, w in builds if gpu.cuda_min <= c <= gpu.cuda_limit and (not gpu.cuda_max or c <= gpu.cuda_max)]
    if ok:
        return ok[-1]
    arch_ok = [c for c, _ in builds if gpu.cuda_min <= c <= gpu.cuda_limit]
    if arch_ok and gpu.cuda_max and min(arch_ok) > gpu.cuda_max:
        need = min(arch_ok)
        raise NoCompatibleBuild(
            f"Le pilote NVIDIA de ta {gpu.label} est trop ancien (il gère CUDA {gpu.cuda_max / 10:.1f}, "
            f"il faut au moins CUDA {need / 10:.1f}). Mets-le à jour depuis nvidia.com ou GeForce Experience, "
            "ou installe la version processeur."
        )
    raise NoCompatibleBuild(
        f"Cette version de PyTorch ne gère plus ta {gpu.label} (architecture {gpu.compute_cap:g}). "
        "Installe la version processeur."
    )


def resolve(variant: str, gpu: GpuInfo | None = None) -> list[Wheel]:
    """Wheels torch + torchaudio à télécharger pour la variante 'gpu' (adaptée à `gpu`) ou 'cpu'."""
    if TORCH_VERSION is None or TORCHAUDIO_VERSION is None:
        raise RuntimeError_("Version de PyTorch inconnue (build de développement).")
    torches = _catalog("torch", TORCH_VERSION)
    torch_wheel = _pick(torches, variant, gpu)
    if torch_wheel is None:
        found = ", ".join(sorted({w.index for w in torches})) or "aucune"
        raise RuntimeError_(
            f"PyTorch {TORCH_VERSION} introuvable pour {VARIANTS.get(variant, variant).lower()} "
            f"({PY_TAG}, {PLATFORM_TAG} ; variantes publiées : {found})."
        )
    audios = _catalog("torchaudio", TORCHAUDIO_VERSION)
    # torchaudio de la même variante que torch, sinon une version sans CUDA (Scinde ne s'en sert pas pour calculer).
    audio_wheel = next((w for w in audios if w.index == torch_wheel.index), None) or _pick(audios, "cpu")
    if audio_wheel is None:
        found = ", ".join(sorted({w.index for w in audios})) or "aucune"
        raise RuntimeError_(f"torchaudio {TORCHAUDIO_VERSION} introuvable (variantes publiées : {found}).")
    return [torch_wheel, audio_wheel]


# -- installation ----------------------------------------------------------------------
Progress = Callable[[float, str, int, int, float], None]  # (0..1, message, reçu, total, octets/s)


def install(
    variant: str,
    progress: Progress | None = None,
    cancel: threading.Event | None = None,
    gpu: GpuInfo | None = None,
) -> Path:
    report = progress or (lambda *a: None)
    report(0.0, "Recherche de la version adaptée à ta carte…" if variant == "gpu" else "Recherche de PyTorch…", 0, 0, 0)
    if variant == "gpu" and gpu is None:
        gpu = detect_gpu()
    wheels = resolve(variant, gpu)

    root = runtime_root()
    cache = root / "downloads"
    target = root / f"torch-{TORCH_VERSION}-{wheels[0].index}"
    staging = root / (target.name + ".staging")
    shutil.rmtree(staging, ignore_errors=True)

    # Les tailles ne sont connues qu'au téléchargement : torch représente ~98 % du total.
    weights = [0.97, 0.03]
    files = []
    start = 0.0
    for wheel, weight in zip(wheels, weights):
        name = wheel.url.rsplit("/", 1)[-1].replace("%2B", "+")
        dest = cache / name

        def on_dl(done, total, bps, start=start, weight=weight, label=wheel.package):
            frac = done / total if total else 0.0
            report((start + frac * weight) * 0.9, f"Téléchargement de {label}…", done, total, bps)

        if not dest.is_file():
            free = shutil.disk_usage(root).free
            if free < 8 * 1024**3 and variant == "gpu":
                raise RuntimeError_(f"Pas assez d'espace disque ({free / 1024**3:.1f} Go libres, ~8 Go nécessaires).")
            download(wheel.url, dest, on_dl, cancel, wheel.sha256)
        files.append(dest)
        start += weight

    for i, f in enumerate(files):
        if cancel is not None and cancel.is_set():
            shutil.rmtree(staging, ignore_errors=True)
            raise Cancelled()
        report(0.9 + 0.09 * i / len(files), "Installation…", 0, 0, 0)
        with zipfile.ZipFile(f) as z:
            z.extractall(staging)

    (staging / "runtime.json").write_text(
        json.dumps({"torch": TORCH_VERSION, "torchaudio": TORCHAUDIO_VERSION, "py": PY_TAG,
                    "variant": variant, "index": wheels[0].index}, indent=2),
        encoding="utf-8",
    )
    shutil.rmtree(target, ignore_errors=True)
    if target.exists():  # encore chargé par Scinde (DLL verrouillées sous Windows) : on installe à côté
        target = target.with_name(f"{target.name}-{int(time.time())}")
    staging.replace(target)
    (root / "current.txt").write_text(target.name, encoding="utf-8")
    # Nettoyage : anciens runtimes et wheels téléchargés.
    for d in root.glob("torch-*"):
        if d != target and d.is_dir():
            shutil.rmtree(d, ignore_errors=True)
    shutil.rmtree(cache, ignore_errors=True)
    report(1.0, "Moteur IA installé", 0, 0, 0)
    return target


def uninstall() -> None:
    for d in runtime_root().glob("torch-*"):
        shutil.rmtree(d, ignore_errors=True)
