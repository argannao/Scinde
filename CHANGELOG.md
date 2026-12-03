# Journal des versions

## 0.1.1

Première version publiée de **Scinde** (la 0.1.0 n'a pas pu être construite), avec un moteur IA qui s'adapte à ta carte graphique.

### Nouveau
- **Moteur IA adapté à ta carte** : au premier lancement, Scinde détecte ta carte NVIDIA et ton pilote, puis installe la version de PyTorch qui leur correspond
- La fenêtre d'installation affiche la **carte, le pilote et la version CUDA** détectés
- **Pilote trop ancien** : Scinde le dit clairement et indique quoi mettre à jour ; la version processeur reste disponible

### Cartes graphiques
- **RTX 20xx, 30xx, 40xx et 50xx** : accélération GPU, avec un **pilote NVIDIA récent** (CUDA 13.2 ou plus)
- **GTX 10xx et plus anciennes** : plus gérées par cette version de PyTorch, Scinde utilise le processeur
- Sans carte NVIDIA : version processeur, qui marche partout mais prend plusieurs minutes par morceau

### Ce que fait Scinde
- **Sépare** un morceau en pistes (voix, batterie, basse, guitare, piano…) avec l'IA Demucs, depuis un fichier ou un **lien YouTube**
- **Visualiseur 3D** : chaque source est un anneau de fils lumineux qui réagit à son spectre
- **Mixeur** : volume, mute et solo par piste
- **Export à la carte** : les pistes choisies, séparées ou mixées en un seul fichier, en WAV, FLAC ou MP3
- **Historique** et **mises à jour automatiques**

## 0.1.0

Première version de **Scinde**, la refonte complète de Stem Separator : une appli Windows qui sépare un morceau en pistes (voix, batterie, basse, guitare, piano…) grâce à l'IA Demucs, avec un mixeur et un visualiseur 3D.

### Séparer
- Glisse tes fichiers dans la fenêtre, parcours ton disque, ou **colle un lien YouTube**
- 4 modèles : **Standard**, **Haute qualité**, **6 pistes** (ajoute guitare et piano) et **MDX Extra**
- Mode **voix + instrumental** pour le karaoké
- File d'attente : plusieurs morceaux à la suite, avec progression et annulation
- Accélération **GPU NVIDIA** (RTX 50xx comprises), repli automatique sur le processeur

### Écouter et mixer
- **Visualiseur 3D** : chaque source est un anneau de fils lumineux de sa couleur, qui réagit à son spectre en temps réel
- Volume, **mute** et **solo** par piste, VU-mètres, lecture, boucle (Espace = lecture/pause)

### Exporter
- **Choisis les pistes** à exporter : en fichiers séparés ou **mixées en un seul**
- **WAV** (16, 24 ou 32 bits), **FLAC** ou **MP3** (jusqu'à 320 kb/s)
- **Historique** : chaque séparation se réécoute et se réexporte quand tu veux

### Mises à jour
- Vérification automatique ; la nouvelle version se télécharge en arrière-plan et s'installe au redémarrage
