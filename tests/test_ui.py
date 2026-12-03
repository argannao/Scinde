"""Le QML se charge sans erreur (rendu hors écran, sans GPU)."""

import os

import pytest

pytest.importorskip("PySide6")


def test_main_qml_loads(tmp_path, monkeypatch):
    monkeypatch.setenv("SCINDE_HOME", str(tmp_path))
    monkeypatch.setenv("QT_QPA_PLATFORM", os.environ.get("QT_QPA_PLATFORM", "offscreen"))
    monkeypatch.setenv("QT_QUICK_CONTROLS_STYLE", "Basic")
    from PySide6.QtCore import QtMsgType, qInstallMessageHandler
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlApplicationEngine

    from scinde.ui import visualizer  # noqa: F401
    from scinde.ui.app import QML_DIR
    from scinde.ui.backend import Backend

    errors = []

    def handler(kind, _ctx, msg):
        if kind in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg) and "qml" in msg.lower():
            errors.append(msg)

    app = QGuiApplication.instance() or QGuiApplication([])
    qInstallMessageHandler(handler)
    try:
        backend = Backend()
        engine = QQmlApplicationEngine()
        engine.rootContext().setContextProperty("backend", backend)
        engine.load(QML_DIR / "Main.qml")
        assert engine.rootObjects(), errors
        app.processEvents()
        assert not errors, errors
        backend.shutdown()
        del engine
    finally:
        qInstallMessageHandler(None)
