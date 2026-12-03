"""Emplacements des données de l'application (réglages, historique, modèles)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from . import APP_NAME


def app_dir() -> Path:
    """Dossier de données : %APPDATA%\\Scinde sous Windows, ~/.local/share/scinde ailleurs."""
    override = os.environ.get("SCINDE_HOME")
    if override:
        base = Path(override)
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming")) / APP_NAME
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / APP_NAME
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / APP_NAME.lower()
    base.mkdir(parents=True, exist_ok=True)
    return base


def models_dir() -> Path:
    """Les poids Demucs y sont téléchargés au premier usage (pas dans le .exe)."""
    d = app_dir() / "models"
    d.mkdir(parents=True, exist_ok=True)
    return d


def library_dir() -> Path:
    """Pistes séparées (FLAC sans perte) utilisées par le lecteur et l'historique."""
    d = app_dir() / "library"
    d.mkdir(parents=True, exist_ok=True)
    return d


def downloads_dir() -> Path:
    """Audio téléchargé depuis YouTube & co."""
    d = app_dir() / "downloads"
    d.mkdir(parents=True, exist_ok=True)
    return d


def default_output_dir() -> Path:
    music = Path.home() / "Music"
    return (music if music.is_dir() else Path.home()) / APP_NAME
