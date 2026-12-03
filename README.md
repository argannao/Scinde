<p align="center"><img src="docs/images/banniere.png" alt="Scinde, séparation de pistes audio par IA" width="100%"></p>

<p align="center">
  <a href="https://github.com/argannao/Scinde/releases/latest"><b>Télécharger Scinde</b></a> ·
  <a href="#1-installer">Installer</a> ·
  <a href="#2-utilisation">Utilisation</a> ·
  <a href="#4-publier-une-version">Publier une version</a>
</p>

# Scinde

Scinde est la refonte complète de Stem Separator. Le but n'a pas changé : prendre un morceau et le défaire en pistes, la voix d'un côté, la batterie, la basse et le reste de l'autre, pour faire un karaoké, travailler une ligne de basse ou récupérer un sample.

Ce qui a changé, c'est tout le reste. Une vraie appli Windows qui s'installe et se met à jour toute seule, un mixeur pour écouter chaque source, un visualiseur 3D qui montre ce que chacune joue, et un export où l'on choisit exactement les pistes qu'on veut garder.

<p align="center"><img src="docs/images/bord.png" alt="Scinde : import à gauche, visualiseur 3D au centre, mixeur à droite" width="100%"></p>

## Ce que fait Scinde

### Un morceau entre, ses pistes sortent

On glisse ses fichiers dans la fenêtre, on parcourt son disque, ou on colle un lien YouTube. Les morceaux passent dans une file d'attente, chacun avec sa progression, et peuvent être annulés à tout moment.

Quatre modèles Demucs au choix : **Standard** pour aller vite, **Haute qualité** quand le résultat compte plus que le temps, **6 pistes** pour sortir aussi la guitare et le piano, et **MDX Extra**, parfois meilleur sur les voix. Le mode **voix + instrumental** donne directement de quoi faire un karaoké.

<p align="center"><img src="docs/images/file-attente.png" alt="File d'attente : un lien YouTube en cours de séparation, un fichier en attente, une erreur" width="100%"></p>

### Chaque source a sa couleur

Au centre, une fosse en terrasses : un anneau par source, fait de fils lumineux qui montent avec son spectre. Les basses d'un côté de l'anneau, les aigus de l'autre. On voit tout de suite qui joue, quand, et dans quel registre. Une piste coupée passe en gris.

À droite, le mixeur : volume, **mute** et **solo** pour chaque piste, un VU-mètre, un volume général. La barre du bas lit, avance, boucle. Espace met en pause.

### On n'exporte que ce qu'il faut

On coche les pistes voulues, puis on choisit : un fichier par piste, ou les pistes choisies **mixées en un seul fichier** (la batterie et la basse ensemble, par exemple). En **WAV** 16, 24 ou 32 bits, en **FLAC**, ou en **MP3** jusqu'à 320 kb/s. Scinde n'écrase jamais un fichier existant.

<p align="center"><img src="docs/images/export.png" alt="Fenêtre d'export : pistes à cocher, mode, format et dossier" width="100%"></p>

### Rien ne se perd

Chaque séparation est gardée en FLAC sans perte dans la bibliothèque de l'appli. L'historique permet de la réécouter, de la réexporter dans un autre format, ou de la supprimer avec ses fichiers.

<p align="center"><img src="docs/images/historique.png" alt="Historique des séparations, celle en cours de lecture surlignée" width="100%"></p>

### Le moteur IA s'installe une fois

Demucs tourne sur PyTorch, qui pèse plus de 3 Go avec la prise en charge des cartes NVIDIA : trop pour une release GitHub, et inutile à retélécharger à chaque mise à jour. Au premier lancement, Scinde propose donc d'installer son moteur : la version **carte NVIDIA** (RTX 50xx comprises), recommandée quand une carte est détectée, ou la version **processeur**, plus légère mais plus lente. Le téléchargement vient des serveurs officiels de PyTorch et l'empreinte de chaque fichier est vérifiée.

<p align="center"><img src="docs/images/moteur-ia.png" alt="Installation du moteur IA : carte NVIDIA ou processeur, avec la progression" width="60%"></p>

### Les mises à jour arrivent toutes seules

L'appli surveille les releases de ce repo. Une nouvelle version se télécharge en arrière-plan, puis Scinde propose de redémarrer, ou l'installe à la fermeture. La version installée est affichée en haut à droite : un clic dessus lance une vérification.

<p align="center"><img src="docs/images/mise-a-jour.png" alt="Carte de mise à jour avec la progression du téléchargement" width="45%"></p>

## Comment ça marche

<p align="center"><img src="docs/images/fonctionnement.png" alt="Schéma : entrée, décodage, séparation, bibliothèque, mixeur et export ; YouTube, PyTorch et GitHub en ligne" width="100%"></p>

Tout le travail se fait sur ton PC. Scinde ne va sur Internet que pour trois choses : récupérer l'audio d'un lien, télécharger le moteur IA la première fois, et vérifier s'il existe une nouvelle version. Aucun compte, aucun envoi de tes morceaux.

## En bref

| | |
|---|---|
| **Appli** | Windows, installeur sans droits administrateur ou version portable, mise à jour automatique |
| **Séparation** | [Demucs](https://github.com/facebookresearch/demucs) (htdemucs, htdemucs_ft, htdemucs_6s, mdx_extra) sur PyTorch |
| **Calcul** | GPU NVIDIA (CUDA 12.8+), repli sur le processeur si la mémoire GPU manque |
| **Entrées** | WAV, FLAC, MP3, OGG, AIFF, M4A, AAC, OPUS, WMA, vidéos, liens YouTube (yt-dlp, ffmpeg embarqué) |
| **Sorties** | WAV 16/24/32 bits, FLAC 24 bits, MP3 jusqu'à 320 kb/s |
| **Interface** | PySide6 + QML, visualiseur Qt Quick 3D |

```
Scinde/
├── scinde/                 moteur : séparation, export, file d'attente, mixeur, historique
│   ├── runtime.py          moteur IA (PyTorch) téléchargé au premier lancement
│   ├── updater.py          mises à jour depuis les releases GitHub
│   └── ui/                 interface : pont Python ↔ QML, lecteur, visualiseur 3D
│       └── qml/            fenêtres, panneaux et composants en verre
├── tests/                  tests du moteur, du runtime, des mises à jour et du QML
├── scinde.spec             recette PyInstaller (sans PyTorch)
├── installer/scinde.iss    installeur Inno Setup
├── docs/images/            captures de cette page
└── .github/workflows/release.yml   construit le .exe et l'attache aux releases
```

---

## 1. Installer

Sur la page [Releases](https://github.com/argannao/Scinde/releases/latest) :

- **`Scinde-Setup-x.y.z.exe`** : recommandé. S'installe sans droits administrateur et se met à jour tout seul.
- **`Scinde-x.y.z-portable.zip`** : à dézipper où tu veux. Signale les nouvelles versions avec un lien, mais se remplace à la main.

Au premier lancement, choisis le moteur IA : **carte NVIDIA** (~3 Go) ou **processeur** (~250 Mo). Il est rangé dans `%LOCALAPPDATA%\Scinde\runtime` et conservé lors des mises à jour. On peut en changer plus tard dans les Réglages.

L'appli n'est pas encore signée : Windows peut afficher « Windows a protégé votre ordinateur » → *Informations complémentaires* → *Exécuter quand même*. Ce message vient de SmartScreen, pas d'un virus : il apparaît pour tout programme sans signature numérique.

## 2. Utilisation

1. **Importer** : glisse des morceaux n'importe où dans la fenêtre, clique sur la zone pour parcourir, ou colle un lien YouTube et valide.
2. **Choisir le modèle** avant de lancer, et activer **Voix + instrumental seulement** si tu ne veux que deux pistes.
3. **Écouter** : la séparation terminée s'ouvre dans le mixeur. M coupe une piste, S l'isole, Espace lance ou met en pause.
4. **Exporter les pistes** : coche celles à garder, choisis le mode, le format et le dossier.
5. **Historique** : l'onglet à côté d'*Importer* rouvre, réexporte ou supprime une séparation.

Les **Réglages** (roue dentée) changent le moteur IA, le calcul (auto, GPU, processeur), la qualité (une, deux ou cinq passes), la précision du WAV, le débit du MP3 et le dossier d'export par défaut.

| Emplacement | Contenu |
|---|---|
| `Musique\Scinde` | exports (par défaut) |
| `%APPDATA%\Scinde\library` | pistes séparées, en FLAC |
| `%APPDATA%\Scinde\models` | poids des modèles Demucs, téléchargés au premier usage |
| `%APPDATA%\Scinde\scinde.log` | journal, utile en cas de souci |
| `%LOCALAPPDATA%\Scinde\runtime` | moteur IA (PyTorch) |

## 3. Ligne de commande

`Scinde.exe` (ou `python -m scinde`) sans argument ouvre l'interface. Avec une commande, il travaille sans fenêtre :

```powershell
python -m scinde separate morceau.mp3 "https://youtu.be/xxxx" --model htdemucs_ft
python -m scinde separate morceau.mp3 --export --stems vocals,bass --merge --format mp3
python -m scinde export <id> --stems drums --format wav   # id affiché par « history »
python -m scinde history
python -m scinde models
python -m scinde runtime status          # ou : runtime install gpu|cpu
python -m scinde selftest                # séparation de test pour vérifier l'installation
```

## 4. Publier une version

1. Ajoute une section `## x.y.z` en haut de [`CHANGELOG.md`](CHANGELOG.md) : elle devient le texte de la release.
2. Pousse le tag : `git tag vx.y.z && git push origin vx.y.z` (ou crée la release `vx.y.z` sur GitHub).

Le workflow *Release* fait le reste sous Windows : tests, build du `.exe`, installation du moteur IA processeur et vraie séparation avec le `.exe` construit, puis installeur, version portable et notes de version attachés à la release. Les applis installées la récupèrent toutes seules.

Si besoin, il se relance à la main : *Actions → Release → Run workflow*, avec le tag.

## 5. Développer

```powershell
py -3.12 -m venv .venv
.venv\Scripts\pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu128
.venv\Scripts\pip install -e ".[dev]"
.venv\Scripts\python -m scinde          # interface
.venv\Scripts\pytest                    # tests
```

Build local, même recette que la CI : `powershell -ExecutionPolicy Bypass -File scripts\build.ps1 [-Installer]`.

| Module | Rôle |
|---|---|
| `separator.py` | chargement des modèles, séparation, progression, annulation |
| `jobs.py` | file d'attente dans un thread, téléchargement puis séparation |
| `downloader.py` | audio d'un lien (yt-dlp) |
| `audio_io.py` / `export.py` | lecture des fichiers, export des pistes choisies |
| `mixer.py` | lecture et mixage en temps réel |
| `history.py` / `settings.py` | historique et réglages persistants |
| `runtime.py` / `updater.py` | moteur IA et mises à jour |
| `ui/backend.py` | pont moteur ↔ QML |
| `ui/player.py` / `ui/visualizer.py` | lecteur, spectre, fils 3D instanciés |
