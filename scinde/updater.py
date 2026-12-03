"""Mises à jour depuis les releases GitHub, sur le modèle d'Orbit.

- Version installée (installeur Inno Setup) : la nouvelle version se télécharge en
  arrière-plan, puis s'installe sur « Redémarrer maintenant » ou à la fermeture.
- Version portable (zip) : on signale seulement la nouvelle version, avec le lien.
- En développement : pas de vérification automatique.

États émis (dict) : checking, none, available, progress, ready, manual, error.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Callable

from . import __version__
from .net import download, get_json, newer

REPO = "argannao/Scinde"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
SETUP_RE = re.compile(r"^Scinde-Setup-[\d.]+\.exe$", re.IGNORECASE)

Listener = Callable[[dict], None]


def frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def install_dir() -> Path:
    return Path(sys.executable).resolve().parent


def can_auto_update() -> bool:
    """Seule la version installée se met à jour seule (l'installeur laisse unins000.exe)."""
    return frozen() and sys.platform == "win32" and any(install_dir().glob("unins*.exe"))


def plain_notes(body: str | None, limit: int = 280) -> str:
    text = re.sub(r"<[^>]+>|[#*_`>]", " ", body or "")
    text = re.sub(r"\s+", " ", text).strip()
    return text[: limit - 1] + "…" if len(text) > limit else text


class Updater:
    def __init__(self, listener: Listener, current: str = __version__):
        self.current = current
        self._listener = listener
        self._state: dict = {"state": "none"}
        self._lock = threading.Lock()
        self._busy = False
        self._installer: Path | None = None
        self._timer: threading.Timer | None = None

    @property
    def state(self) -> dict:
        return dict(self._state)

    def _emit(self, **data) -> None:
        self._state = data
        self._listener(dict(data))

    # -- vérification --------------------------------------------------------------
    def start(self, delay: float = 6.0, every: float = 3600.0) -> None:
        """Vérifie peu après le démarrage puis régulièrement (version figée seulement)."""
        if not frozen():
            return

        def loop(first=True):
            if not first:
                self.check()
            self._timer = threading.Timer(every if not first else delay, loop, kwargs={"first": False})
            self._timer.daemon = True
            self._timer.start()

        loop()

    def stop(self) -> None:
        if self._timer:
            self._timer.cancel()

    def check(self, manual: bool = False) -> None:
        """Lance une vérification en arrière-plan."""
        with self._lock:
            if self._busy or self._state.get("state") == "ready":
                if self._state.get("state") == "ready":
                    self._emit(**self._state)
                return
            self._busy = True
        threading.Thread(target=self._check, args=(manual,), daemon=True).start()

    def _check(self, manual: bool) -> None:
        try:
            if manual:
                self._emit(state="checking")
            rel = get_json(API)
            version = str(rel.get("tag_name") or "").lstrip("vV")
            if not version or not newer(version, self.current):
                self._emit(state="none")
                return
            notes = plain_notes(rel.get("body"))
            url = rel.get("html_url") or f"https://github.com/{REPO}/releases/latest"
            setup = next((a for a in rel.get("assets", []) if SETUP_RE.match(a.get("name", ""))), None)
            if not can_auto_update() or setup is None:
                self._emit(state="manual", version=version, notes=notes, url=url)
                return
            self._download(version, notes, setup)
        except Exception as exc:
            print(f"[maj] {exc}", file=sys.stderr)
            self._emit(state="error" if manual else "none")
        finally:
            self._busy = False

    def _download(self, version: str, notes: str, asset: dict) -> None:
        self._emit(state="available", version=version, notes=notes)
        dest = Path(tempfile.gettempdir()) / "Scinde-update" / asset["name"]
        size = int(asset.get("size") or 0)
        if not (dest.is_file() and dest.stat().st_size == size):

            def on_progress(done, total, bps):
                total = total or size
                self._emit(state="progress", version=version, notes=notes,
                           percent=100 * done / total if total else 0, transferred=done, total=total, bps=bps)

            download(asset["browser_download_url"], dest, on_progress)
        self._installer = dest
        self._emit(state="ready", version=version, notes=notes)

    # -- installation --------------------------------------------------------------
    def install(self, relaunch: bool = True) -> bool:
        """Lance l'installeur en silencieux ; l'appli doit quitter juste après. Vrai si lancé."""
        if self._state.get("state") != "ready" or not self._installer or not self._installer.is_file():
            return False
        args = [str(self._installer), "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CLOSEAPPLICATIONS"]
        if not relaunch:
            args.append("/NOLAUNCH")
        flags = 0
        if sys.platform == "win32":
            flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
        subprocess.Popen(args, creationflags=flags, close_fds=True, cwd=os.path.dirname(self._installer))
        return True
