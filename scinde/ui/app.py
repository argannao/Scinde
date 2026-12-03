"""Lancement de l'interface graphique."""

from __future__ import annotations

import os
import sys
from pathlib import Path

QML_DIR = Path(__file__).resolve().parent / "qml"


def main() -> int:
    os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
    if sys.platform == "win32":
        # Icône propre dans la barre des tâches (sinon celle de python.exe).
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("argannao.scinde")

    from .. import runtime

    runtime.activate()  # PyTorch téléchargé au premier lancement, s'il est déjà là

    from PySide6.QtGui import QFont, QGuiApplication, QIcon
    from PySide6.QtQml import QQmlApplicationEngine

    from . import visualizer  # noqa: F401  (enregistre StemField pour le QML)
    from .backend import Backend

    app = QGuiApplication(sys.argv)
    app.setApplicationName("Scinde")
    app.setOrganizationName("Scinde")
    app.setWindowIcon(QIcon(str(QML_DIR / "icons" / "logo.svg")))
    font = QFont("Segoe UI Variable Text" if sys.platform == "win32" else app.font().family())
    font.setPixelSize(13)
    app.setFont(font)

    backend = Backend()
    engine = QQmlApplicationEngine()
    engine.rootContext().setContextProperty("backend", backend)
    engine.load(QML_DIR / "Main.qml")
    if not engine.rootObjects():
        return 1
    code = app.exec()
    backend.shutdown()
    del engine  # le QML d'abord, sinon il lit un backend déjà détruit
    return code
