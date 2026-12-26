# Suite Pigment 1.5.0

Sept applis pour Mac : Pigment (retouche photo), Pellicule (montage vidéo), Pressoir (compression vidéo),
Plateau (plans de lumière et de scène en 2D et 3D), Platine (montage son), Pochoir (affiches et titres animés)
et Atelier (lance la suite et la met à jour).

## Installer la suite

- Mac avec puce Apple (M1, M2, M3…) : [Suite-Pigment-1.5.0-Apple-Silicon.pkg](https://github.com/chloelucilesalignon906-sketch/lanterne-spectacle/raw/pigment-mises-a-jour/Suite-Pigment-1.5.0-Apple-Silicon.pkg)
- Mac avec processeur Intel : [Suite-Pigment-1.5.0-Intel.pkg](https://github.com/chloelucilesalignon906-sketch/lanterne-spectacle/raw/pigment-mises-a-jour/Suite-Pigment-1.5.0-Intel.pkg)

Il faut macOS 14 ou plus récent. Si macOS bloque l'installateur : Réglages Système, Confidentialité et sécurité,
puis « Ouvrir quand même ».

Si la suite 1.3.0 ou une plus récente est déjà installée, il suffit d'ouvrir l'Atelier : il propose la nouvelle version.

## Nouveautés

**Suite Pigment 1.5.0 : Platine pour le son, Pochoir pour les affiches et les titres.**

- Nouvelle appli, Platine : couper un son, nettoyer le bruit, égaliser le volume et mixer plusieurs pistes.
- Platine : « Tout sauf la voix » enlève le clavier, la rue ou la musique de fond, et un bouton envoie le résultat dans Pellicule.
- Nouvelle appli, Pochoir : affiches, visuels pour les réseaux et titres animés, avec 20 modèles et 16 formats.
- Pochoir : export en PNG, JPEG, PDF pour l'imprimeur, MP4 et MOV transparent.
- Atelier : une carte pour chaque nouvelle appli.

## Fichiers

- `derniere.json` : l'annonce que lit l'Atelier.
- `Suite-Pigment-Mise-a-jour-1.5.0.pigmentmaj` : la mise à jour, signée. L'Atelier refuse un fichier modifié ou mal signé.
- `moteur-ffmpeg/` : les codes sources exacts de FFmpeg et des briques libres que Pressoir utilise (licences LGPL et BSD),
  le script qui les assemble et leurs licences.

Platine utilise LAME (licence LGPL) pour les MP3 : c'est une bibliothèque à part, et l'appli contient sa licence et son code
source exact, dans `Platine.app/Contents/Resources/Licences`.
