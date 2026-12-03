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


def test_regenerate_reuses_source_or_link(tmp_path, monkeypatch):
    monkeypatch.setenv("SCINDE_HOME", str(tmp_path))
    monkeypatch.setenv("QT_QPA_PLATFORM", os.environ.get("QT_QPA_PLATFORM", "offscreen"))
    from pathlib import Path

    from PySide6.QtGui import QGuiApplication

    from scinde.separator import SeparationResult
    from scinde.ui.backend import Backend

    QGuiApplication.instance() or QGuiApplication([])
    backend = Backend()
    sent = []
    monkeypatch.setattr(backend, "_submit", sent.append)
    monkeypatch.setattr(backend, "_runtime_state", "ready")
    backend.model = "htdemucs_6s"

    song = tmp_path / "morceau.wav"
    song.write_bytes(b"x")
    e = backend._history.add(SeparationResult(song, "Morceau", "htdemucs", tmp_path, {}, url="https://youtu.be/a"))
    backend.regenerate(e.id)
    assert sent[-1].source == song and sent[-1].model == "htdemucs_6s" and sent[-1].title == "Morceau"

    song.unlink()  # fichier supprimé : on repasse par le lien
    backend.regenerate(e.id)
    assert sent[-1].source is None and sent[-1].url == "https://youtu.be/a"
    backend.shutdown()
