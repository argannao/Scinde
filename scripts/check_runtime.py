"""Vérifie (en CI) que les wheels PyTorch existent pour les cartes types et le processeur.

Échoue si une carte récente avec un pilote à jour ne trouvait pas de version : sinon ces
utilisateurs n'auraient pas de moteur IA GPU. Les vieux pilotes et les vieilles cartes sont
seulement signalés (Scinde leur dit de mettre à jour le pilote, ou propose le processeur).
"""

import sys

from scinde import runtime as r

CARDS = [
    # (nom, architecture, CUDA max du pilote, obligatoire)
    ("RTX 5070 (Blackwell), pilote récent", 12.0, 999, True),
    ("RTX 4070 (Ada), pilote récent", 8.9, 999, True),
    ("RTX 3060 (Ampere), pilote récent", 8.6, 999, True),
    ("RTX 2060 (Turing), pilote récent", 7.5, 999, True),
    ("RTX 5070 (Blackwell), pilote 572 (CUDA 12.8)", 12.0, 128, False),
    ("RTX 3060 (Ampere), pilote 560 (CUDA 12.6)", 8.6, 126, False),
    ("GTX 1060 (Pascal)", 6.1, 999, False),
]

failed = False
cpu = r.resolve("cpu")
print(f"Processeur : {cpu[0].url}")
for name, cc, cuda_max, required in CARDS:
    gpu = r.GpuInfo(name, cc, "test", cuda_max)
    try:
        torch_w, audio_w = r.resolve("gpu", gpu)
        print(f"{name} : {torch_w.index}  ({torch_w.url.rsplit('/', 1)[-1]}, torchaudio {audio_w.index})")
    except r.RuntimeError_ as exc:
        print(f"{name} : {'ÉCHEC' if required else 'info'} — {exc}")
        failed |= required
sys.exit(1 if failed else 0)
