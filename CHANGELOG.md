# Journal des versions

## 0.1.4

Changer de modèle après coup, et une barre de lecture mieux placée.

- **Regénérer** : refais la séparation d'un morceau avec un autre modèle, sans le retélécharger. Choisis le modèle à gauche, puis clique sur *Regénérer* dans le mixeur ou sur une carte de l'historique. La nouvelle séparation s'ajoute à l'historique, à côté de l'ancienne
- **Barre de lecture** : elle ne s'étire plus sur toute la largeur des grands écrans, elle reste centrée entre les panneaux

## 0.1.3

**Scinde** sépare un morceau en pistes (voix, batterie, basse, guitare, piano…) grâce à l'IA Demucs, avec un mixeur et un visualiseur 3D. Cette version corrige plusieurs points avant la diffusion.

### Corrections
- **Liens YouTube** : YouTube exige maintenant un moteur JavaScript pour télécharger. Scinde embarque **Deno** et le module **yt-dlp-ejs** : les liens marchent sans rien installer
- **Changer de moteur IA** (GPU ↔ processeur) pendant que Scinde tourne : plus de risque de recharger l'ancien moteur à moitié supprimé ; Scinde demande de redémarrer pour utiliser le nouveau
- **Lecture audio** : les bibliothèques son et fichiers audio sont incluses explicitement dans l'appli
- **Choix d'un dossier** (export, réglages) : le sélecteur s'ouvre bien sur le dossier actuel
- **En cas d'erreur**, l'appli l'écrit dans son journal (`%APPDATA%\Scinde\scinde.log`) au lieu d'ouvrir une fenêtre bloquante
- **Chargement des modèles Demucs** : corrige l'erreur « No module named numpy.core.multiarray » à la première séparation

### Ce que fait Scinde
- **Sépare** depuis un fichier ou un **lien YouTube**, avec 4 modèles (Standard, Haute qualité, 6 pistes, MDX Extra) et un mode **voix + instrumental**
- **Visualiseur 3D** : chaque source est un anneau de fils lumineux qui réagit à son spectre
- **Mixeur** : volume, mute et solo par piste
- **Export à la carte** : les pistes choisies, séparées ou mixées en un seul fichier, en WAV, FLAC ou MP3
- **Historique** et **mises à jour automatiques**

### Cartes graphiques
- **RTX 20xx à 50xx** : accélération GPU avec un **pilote NVIDIA récent** (CUDA 13.2 ou plus) ; Scinde choisit la version de PyTorch adaptée à ta carte
- **GTX 10xx et plus anciennes**, ou sans carte NVIDIA : version processeur, plus lente

## 0.1.2

Première version publiée de **Scinde**, la refonte complète de Stem Separator : une appli Windows qui sépare un morceau en pistes grâce à l'IA Demucs, avec un mixeur et un visualiseur 3D. Les versions 0.1.0 et 0.1.1 n'ont pas pu être construites.

### Séparer
- Glisse tes fichiers dans la fenêtre, parcours ton disque, ou **colle un lien YouTube**
- 4 modèles : **Standard**, **Haute qualité**, **6 pistes** (ajoute guitare et piano) et **MDX Extra**
- Mode **voix + instrumental** pour le karaoké
- File d'attente : plusieurs morceaux à la suite, avec progression et annulation

### Écouter et mixer
- **Visualiseur 3D** : chaque source est un anneau de fils lumineux de sa couleur, qui réagit à son spectre en temps réel
- Volume, **mute** et **solo** par piste, VU-mètres, lecture, boucle (Espace = lecture/pause)

### Exporter
- **Choisis les pistes** à exporter : en fichiers séparés ou **mixées en un seul**
- **WAV** (16, 24 ou 32 bits), **FLAC** ou **MP3** (jusqu'à 320 kb/s)
- **Historique** : chaque séparation se réécoute et se réexporte quand tu veux

### Moteur IA adapté à ta carte
- Au premier lancement, Scinde détecte ta **carte NVIDIA et ton pilote**, puis installe la version de PyTorch qui leur correspond
- **RTX 20xx, 30xx, 40xx et 50xx** : accélération GPU, avec un **pilote NVIDIA récent** (CUDA 13.2 ou plus)
- **GTX 10xx et plus anciennes**, ou pas de carte NVIDIA : version processeur, plus lente
- Pilote trop ancien : Scinde le dit et indique quoi mettre à jour

### Mises à jour
- Vérification automatique ; la nouvelle version se télécharge en arrière-plan et s'installe au redémarrage

## 0.1.1

Non publiée (échec du build).

## 0.1.0

Non publiée (échec du build). Première version de **Scinde**, la refonte complète de Stem Separator : une appli Windows qui sépare un morceau en pistes (voix, batterie, basse, guitare, piano…) grâce à l'IA Demucs, avec un mixeur et un visualiseur 3D.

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
