"""Téléchargement de l'audio d'une vidéo (YouTube et tous les sites gérés par yt-dlp)."""

from __future__ import annotations

import re
import shutil
import sys
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .ffmpeg import ffmpeg_path
from .paths import downloads_dir
from .separator import Cancelled

_URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)


class DownloadError(RuntimeError):
    pass


class _SilentLogger:
    """yt-dlp écrit ses erreurs sur la console même en mode quiet ; on les remonte nous-mêmes."""

    def debug(self, msg: str) -> None: ...
    def info(self, msg: str) -> None: ...
    def warning(self, msg: str) -> None: ...
    def error(self, msg: str) -> None: ...


def _deno_path() -> str | None:
    """Deno embarqué dans le .exe, sinon celui du paquet pip `deno`, sinon celui du PATH."""
    bundled = Path(getattr(sys, "_MEIPASS", "")) / "deno" / ("deno.exe" if sys.platform == "win32" else "deno")
    if getattr(sys, "frozen", False) and bundled.is_file():
        return str(bundled)
    try:
        import deno

        return deno.find_deno_bin()
    except Exception:
        return shutil.which("deno")


def is_url(text: str) -> bool:
    return bool(_URL_RE.match(text.strip()))


@dataclass
class Download:
    path: Path
    title: str
    url: str
    duration: float | None = None


def download_audio(
    url: str,
    progress: Callable[[float, str], None] | None = None,
    cancel: threading.Event | None = None,
    dest_dir: Path | None = None,
) -> Download:
    """Télécharge la meilleure piste audio, sans conversion (Scinde la décode avec ffmpeg)."""
    import yt_dlp

    report = progress or (lambda p, m: None)
    dest = dest_dir or downloads_dir()

    def hook(d: dict) -> None:
        if cancel is not None and cancel.is_set():
            raise yt_dlp.utils.DownloadCancelled()
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            if total:
                report(min(d.get("downloaded_bytes", 0) / total, 1.0), "Téléchargement…")

    opts = {
        "format": "bestaudio/best",
        "outtmpl": str(dest / "%(title).120B [%(id)s].%(ext)s"),
        "noplaylist": True,  # un lien de playlist → seulement la vidéo pointée
        "windowsfilenames": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "progress_hooks": [hook],
        "logger": _SilentLogger(),
    }
    if ffmpeg_path():
        opts["ffmpeg_location"] = ffmpeg_path()
    # YouTube exige un moteur JavaScript (+ yt-dlp-ejs) depuis yt-dlp 2025.11.
    deno_bin = _deno_path()
    if deno_bin:
        opts["js_runtimes"] = {"deno": {"path": deno_bin}}

    report(0.0, "Recherche de la vidéo…")
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(url.strip(), download=True)
            if info.get("_type") == "playlist":
                entries = [e for e in info.get("entries") or [] if e]
                if not entries:
                    raise DownloadError("Playlist vide.")
                info = entries[0]
            path = Path(info.get("requested_downloads", [{}])[0].get("filepath") or ydl.prepare_filename(info))
    except Exception as exc:
        if cancel is not None and cancel.is_set():
            raise Cancelled() from exc
        if isinstance(exc, DownloadError):
            raise
        msg = str(exc).replace("ERROR: ", "").strip()
        raise DownloadError(f"Téléchargement impossible : {msg}") from exc

    if not path.is_file():
        raise DownloadError("Le fichier téléchargé est introuvable.")
    report(1.0, "Téléchargé")
    return Download(path=path, title=info.get("title") or path.stem, url=url, duration=info.get("duration"))
