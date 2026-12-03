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
import sys
import threading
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
# CUDA 12.8 minimum pour les RTX 50xx (Blackwell) ; 12.8 d'abord car il demande le pilote le moins récent.
GPU_INDEXES = ("cu128", "cu129", "cu130", "cu132")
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


def has_nvidia_gpu() -> bool:
    if shutil.which("nvidia-smi"):
        return True
    windir = os.environ.get("WINDIR", r"C:\Windows")
    return Path(windir, "System32", "nvidia-smi.exe").exists()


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
    for d in sorted(runtime_root().glob("torch-*"), reverse=True):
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
_LINK = re.compile(r'<a\s[^>]*?href="([^"]+)"[^>]*>([^<]+)</a>')


def _find(package: str, version: str, index: str) -> Wheel | None:
    page = get_text(f"{INDEX}/{index}/{package}/")
    local = f"+{index}"
    wanted = f"{package}-{version}{local}-{PY_TAG}-{PY_TAG}-{PLATFORM_TAG}.whl"
    for href, name in _LINK.findall(page):
        if html.unescape(name).strip() == wanted:
            href = html.unescape(href)
            url, _, frag = href.partition("#")
            sha = frag.split("=", 1)[1] if frag.startswith("sha256=") else None
            if url.startswith("/"):
                url = "https://download.pytorch.org" + url
            elif not url.startswith("http"):
                url = f"{INDEX}/{index}/{package}/{url}"
            return Wheel(package, url, sha, index)
    return None


def resolve(variant: str) -> list[Wheel]:
    """Wheels torch + torchaudio à télécharger pour la variante 'gpu' ou 'cpu'."""
    if TORCH_VERSION is None or TORCHAUDIO_VERSION is None:
        raise RuntimeError_("Version de PyTorch inconnue (build de développement).")
    indexes = GPU_INDEXES if variant == "gpu" else ("cpu",)
    for index in indexes:
        torch_wheel = _find("torch", TORCH_VERSION, index)
        if torch_wheel is None:
            continue
        audio_wheel = _find("torchaudio", TORCHAUDIO_VERSION, index)
        if audio_wheel is None:
            continue
        return [torch_wheel, audio_wheel]
    raise RuntimeError_(f"PyTorch {TORCH_VERSION} introuvable pour {VARIANTS.get(variant, variant).lower()}.")


# -- installation ----------------------------------------------------------------------
Progress = Callable[[float, str, int, int, float], None]  # (0..1, message, reçu, total, octets/s)


def install(variant: str, progress: Progress | None = None, cancel: threading.Event | None = None) -> Path:
    report = progress or (lambda *a: None)
    report(0.0, "Recherche de PyTorch…", 0, 0, 0)
    wheels = resolve(variant)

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
    staging.replace(target)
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
