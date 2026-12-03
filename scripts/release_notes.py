"""Extrait la section d'une version de CHANGELOG.md (corps de la release GitHub)."""

import re
import sys
from pathlib import Path

version = sys.argv[1].lstrip("vV")
text = Path(__file__).resolve().parent.parent.joinpath("CHANGELOG.md").read_text(encoding="utf-8")
match = re.search(rf"^## {re.escape(version)}\b.*?\n(.*?)(?=^## |\Z)", text, re.S | re.M)
body = match.group(1).strip() if match else f"Scinde {version}."
body += (
    "\n\n---\n**Installer** : `Scinde-Setup-" + version + ".exe` (mises à jour automatiques).  \n"
    "**Portable** : `Scinde-" + version + "-portable.zip` (à dézipper, mises à jour manuelles).  \n"
    "Au premier lancement, Scinde télécharge son moteur IA (PyTorch) : ~3 Go pour une carte NVIDIA, ~250 Mo sinon."
)
Path(sys.argv[2]).write_text(body + "\n", encoding="utf-8")
print(body)
