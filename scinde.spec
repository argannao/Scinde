# -*- mode: python ; coding: utf-8 -*-
# Build : pyinstaller --noconfirm --clean scinde.spec
#
# PyTorch et torchaudio sont exclus : ils sont téléchargés au premier lancement
# (voir scinde/runtime.py). Comme PyInstaller ne les analyse pas, on embarque
# nous-mêmes ce dont ils ont besoin : leurs dépendances Python et la bibliothèque
# standard complète.
import sys

from PyInstaller.utils.hooks import collect_all, collect_submodules

RUNTIME = ["torch", "torchaudio", "torchvision", "triton"]
UNWANTED = ["tkinter", "_tkinter", "idlelib", "turtledemo", "turtle", "test", "lib2to3", "pydoc_data",
            "antigravity", "this",
            # Gros paquets importés « au cas où » par des dépendances, inutiles à Scinde.
            "matplotlib", "pandas", "scipy", "lxml", "cryptography", "PIL", "IPython", "jupyter", "notebook",
            "tensorboard", "gi", "pytest", "_pytest", "setuptools", "pkg_resources", "pip",
            "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick",
            "PySide6.QtWebChannel", "PySide6.QtWebView", "PySide6.QtPdf", "PySide6.QtDesigner",
            "PySide6.Qt3DCore", "PySide6.QtCharts", "PySide6.QtDataVisualization", "PySide6.QtGraphs"]
# Bibliothèques Qt et modules QML jamais utilisés (embarqués par la collecte des plugins QML).
QT_UNUSED = ("WebEngine", "WebChannel", "WebView", "Qt6Pdf", "QtPdf", "Designer", "Qt63D", "Qt3D",
             "Charts", "DataVisualization", "Graphs", "Scxml", "StateMachine", "Location", "Positioning",
             "VirtualKeyboard", "RemoteObjects", "Sensors", "SerialPort", "Bluetooth", "Nfc", "TextToSpeech",
             "SpatialAudio", "Multimedia", "QtTest", "Qt6Test", "Quick3DPhysics", "Quick3DXr")

hidden = []
# Bibliothèque standard entière (PyTorch en importe des morceaux que l'analyse ne voit pas).
for name in sorted(sys.stdlib_module_names):
    if name in UNWANTED or name.startswith("_tkinter"):
        continue
    hidden.append(name)
for pkg in ("asyncio", "concurrent", "ctypes", "email", "html", "http", "importlib", "json", "logging",
            "multiprocessing", "unittest", "urllib", "xml", "xmlrpc", "sqlite3", "zoneinfo", "collections",
            "dataclasses", "encodings", "wsgiref", "compileall", "tomllib", "zipfile"):
    try:
        hidden += collect_submodules(pkg)
    except Exception:
        pass

hidden += collect_submodules("scinde") + collect_submodules("yt_dlp")
# Les poids Demucs ont été enregistrés avec numpy 1 : les ouvrir importe « numpy.core.* »,
# que numpy 2 garde comme alias mais qu'aucun code n'importe (PyInstaller ne le voit pas).
hidden += collect_submodules("numpy.core")
hidden += ["PySide6.QtQuick3D", "PySide6.QtSvg", "typing_extensions"]

datas = [("scinde/ui/qml", "scinde/ui/qml"), ("assets/scinde.ico", "assets")]
binaries = []
for pkg in (
    # Scinde
    "lameenc", "soundfile", "_soundfile_data", "sounddevice", "_sounddevice_data", "imageio_ffmpeg", "certifi",
    "yt_dlp_ejs",
    # Demucs et ses dépendances
    "demucs", "openunmix", "dora", "omegaconf", "antlr4", "julius", "einops", "yaml", "tqdm",
    "retrying", "submitit", "treetable", "cloudpickle",
    # Dépendances de PyTorch (PyTorch lui-même est téléchargé au premier lancement)
    "sympy", "mpmath", "networkx", "jinja2", "markupsafe", "fsspec", "filelock",
):
    try:
        d, b, h = collect_all(pkg)
    except Exception as exc:  # paquet optionnel absent
        print(f"[spec] {pkg} ignoré : {exc}")
        continue
    datas += d
    binaries += b
    hidden += h

# Deno : moteur JavaScript exigé par yt-dlp pour YouTube.
import deno

binaries.append((deno.find_deno_bin(), "deno"))

a = Analysis(
    ["scripts/launcher.py"],
    pathex=["."],
    binaries=binaries,
    datas=datas,
    hiddenimports=hidden,
    excludes=RUNTIME + UNWANTED,
    noarchive=False,
)
def _keep(entry) -> bool:
    name = entry[0].replace("\\", "/")
    if "PySide6" in name and any(k in name for k in QT_UNUSED):
        return False
    return True


a.binaries = [b for b in a.binaries if _keep(b)]
a.datas = [d for d in a.datas if _keep(d)]

pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="Scinde",
    icon="assets/scinde.ico",
    console=False,
    upx=False,
)
coll = COLLECT(exe, a.binaries, a.datas, name="Scinde", upx=False)
