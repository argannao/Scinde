# Scinde

Séparation de pistes audio par IA (voix, batterie, basse, guitare, piano…) avec [Demucs](https://github.com/facebookresearch/demucs), lecteur/mixeur intégré et historique.

> L'interface graphique arrive ; pour l'instant le moteur s'utilise en ligne de commande.

## Fonctionnalités

- **Choix du modèle** : `htdemucs` (standard), `htdemucs_ft` (haute qualité), `htdemucs_6s` (6 pistes : + guitare, piano), `mdx_extra`.
- **Mode 2 pistes** : par ex. voix + instrumental (`--two-stems vocals`).
- **Export** : WAV (16/24/32 bits), FLAC ou MP3 (jusqu'à 320 kb/s).
- **File d'attente** : plusieurs fichiers déposés d'un coup sont traités à la suite, annulables.
- **Lecteur / mixeur** : volume, mute et solo par piste, position, niveaux pour VU-mètres, export du mix.
- **Historique** : chaque séparation est retrouvable et réécoutable.
- **GPU** : CUDA automatique (RTX 50xx incluses avec PyTorch cu128), repli sur le processeur si la mémoire GPU manque.

Formats lus : WAV, FLAC, MP3, OGG, AIFF ; M4A, AAC, OPUS, WMA et vidéos si `ffmpeg` est dans le PATH.

## Utilisation (ligne de commande)

```powershell
python -m scinde separate "morceau.mp3" --model htdemucs_ft --format flac
python -m scinde separate *.wav --two-stems vocals
python -m scinde models
python -m scinde history
python -m scinde device
```

Les pistes sont rangées dans `Musique\Scinde\<titre> - <modèle>\`. Les modèles sont téléchargés au premier usage dans `%APPDATA%\Scinde\models`.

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
| `audio_io.py` / `export.py` | Lecture et écriture des fichiers audio |
| `models.py` | Catalogue des modèles et noms des pistes |
