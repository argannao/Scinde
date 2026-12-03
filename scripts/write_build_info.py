"""Écrit scinde/_build.py : la version de PyTorch que le .exe téléchargera au premier lancement.

Lancé par la CI (et build.ps1) après les tests, avec le PyTorch qui a servi aux tests.
"""

import sys
from pathlib import Path

import torch
import torchaudio

torch_v = torch.__version__.split("+")[0]
audio_v = torchaudio.__version__.split("+")[0]
py_tag = f"cp{sys.version_info.major}{sys.version_info.minor}"
out = Path(__file__).resolve().parent.parent / "scinde" / "_build.py"
out.write_text(
    '"""Généré au build — ne pas modifier."""\n\n'
    f'TORCH_VERSION = "{torch_v}"\nTORCHAUDIO_VERSION = "{audio_v}"\nPY_TAG = "{py_tag}"\n',
    encoding="utf-8",
)
print(f"PyTorch {torch_v}, torchaudio {audio_v}, {py_tag} → {out}")
