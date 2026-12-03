# Scinde

Séparation de pistes audio par IA (voix, batterie, basse, guitare, piano…) avec [Demucs](https://github.com/facebookresearch/demucs), lecteur/mixeur intégré et historique.

Interface sombre en verre (PySide6 + QML) avec un visualiseur 3D : une fosse en terrasses où chaque source est un anneau de fils lumineux de sa couleur, qui réagit au spectre en temps réel.

## Fonctionnalités

- **Fichiers ou liens** : glisser des fichiers audio, ou coller un lien YouTube (et tous les sites gérés par yt-dlp).
- **Choix du modèle** : `htdemucs` (standard), `htdemucs_ft` (haute qualité), `htdemucs_6s` (6 pistes : + guitare, piano), `mdx_extra`.
- **Mode 2 pistes** : par ex. voix + instrumental (`--two-stems vocals`).
- **Export à la carte** : on coche les pistes voulues, en fichiers séparés ou mixées en un seul ; WAV (16/24/32 bits), FLAC ou MP3 (jusqu'à 320 kb/s). Les pistes séparées sont gardées en FLAC dans la bibliothèque de l'appli.
- **File d'attente** : plusieurs fichiers déposés d'un coup sont traités à la suite, annulables.
- **Lecteur / mixeur** : volume, mute et solo par piste, position, niveaux pour VU-mètres, export du mix.
- **Historique** : chaque séparation est retrouvable et réécoutable.
- **GPU** : CUDA automatique (RTX 50xx incluses avec PyTorch cu128), repli sur le processeur si la mémoire GPU manque.

Formats lus : WAV, FLAC, MP3, OGG, AIFF, M4A, AAC, OPUS, WMA et vidéos (ffmpeg est embarqué).

## Utilisation

Double-clic sur `Scinde.exe` (ou `python -m scinde`) : glisse des morceaux ou colle un lien YouTube, choisis le modèle, puis écoute, mixe et exporte les pistes voulues. Espace = lecture/pause.

### Ligne de commande

```powershell
python -m scinde separate "morceau.mp3" "https://youtu.be/xxxx" --model htdemucs_ft
python -m scinde separate morceau.mp3 --export --stems vocals,bass --merge --format mp3
python -m scinde export <id> --stems drums --format wav   # id affiché par « history »
python -m scinde models
python -m scinde history
python -m scinde device
```

Les séparations sont gardées dans `%APPDATA%\Scinde\library`, les exports vont par défaut dans `Musique\Scinde`. Les modèles sont téléchargés au premier usage dans `%APPDATA%\Scinde\models`.

## Développement

```powershell
py -3.12 -m venv .venv
.venv\Scripts\pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\pip install -e ".[dev]"
.venv\Scripts\pytest
```

## Construire le .exe

```powershell
powershell -ExecutionPolicy Bypass -File scripts\build.ps1         # avec GPU (lourd)
powershell -ExecutionPolicy Bypass -File scripts\build.ps1 -Cpu    # sans GPU (léger)
```

Résultat : `dist\Scinde\Scinde.exe` (distribuer tout le dossier `dist\Scinde`).

## Structure

| Module | Rôle |
|---|---|
| `separator.py` | Chargement des modèles, séparation, progression, annulation |
| `jobs.py` | File d'attente dans un thread (l'interface ne gèle pas) |
| `mixer.py` | Lecture et mixage des pistes en temps réel |
| `history.py` | Historique persistant (`history.json`) |
| `settings.py` | Réglages persistants (`settings.json`) |
| `downloader.py` | Téléchargement de l'audio depuis un lien (yt-dlp) |
| `audio_io.py` / `export.py` | Lecture des fichiers, export des pistes choisies |
| `models.py` | Catalogue des modèles et noms des pistes |
| `ui/backend.py` | Pont moteur ↔ QML (file, historique, export, réglages) |
| `ui/player.py` | Lecteur, niveaux et spectre pour l'interface |
| `ui/visualizer.py` | Visualiseur 3D (fils instanciés, calcul numpy) |
| `ui/qml/` | Interface : `Main.qml`, panneaux, composants verre (`components/`) |
