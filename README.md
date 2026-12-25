# Suite Pigment 1.4.0

Cinq applis pour Mac : Pigment (retouche photo), Pellicule (montage vidéo), Pressoir (compression vidéo),
Plateau (plans de lumière et de scène en 2D et 3D) et Atelier (lance la suite et la met à jour).

## Installer la suite

- Mac avec puce Apple (M1, M2, M3…) : [Suite-Pigment-1.4.0-Apple-Silicon.pkg](https://github.com/chloelucilesalignon906-sketch/lanterne-spectacle/raw/pigment-mises-a-jour/Suite-Pigment-1.4.0-Apple-Silicon.pkg)
- Mac avec processeur Intel : [Suite-Pigment-1.4.0-Intel.pkg](https://github.com/chloelucilesalignon906-sketch/lanterne-spectacle/raw/pigment-mises-a-jour/Suite-Pigment-1.4.0-Intel.pkg)

Il faut macOS 14 ou plus récent. Si macOS bloque l'installateur : Réglages Système, Confidentialité et sécurité,
puis « Ouvrir quand même ».

Si la suite 1.3.0 ou une plus récente est déjà installée, il suffit d'ouvrir l'Atelier : il propose la nouvelle version.

## Nouveautés

**Suite Pigment 1.4.0 : Pressoir compresse dans beaucoup plus de formats.**

- Pressoir : 10 formats de fichier (MP4, MOV, M4V, MKV, WebM, AVI, MPEG-TS, MXF, MPEG et GIF animé).
- Pressoir : 21 codecs vidéo, dont H.264, HEVC, AV1, VP9, VP8, ProRes, DNxHR, CineForm et FFV1 sans perte.
- Pressoir : 12 codecs audio, dont AAC, HE-AAC, Opus, Vorbis, MP3, AC-3, FLAC et ALAC.
- Pressoir : 14 préréglages et des réglages avancés (2 passes, débit constant, vitesse d'encodage, 10 bits, débruitage, désentrelacement, volume normalisé…).

## Fichiers

- `derniere.json` : l'annonce que lit l'Atelier.
- `Suite-Pigment-Mise-a-jour-1.4.0.pigmentmaj` : la mise à jour, signée. L'Atelier refuse un fichier modifié ou mal signé.
- `moteur-ffmpeg/` : les codes sources exacts de FFmpeg et des briques libres que Pressoir utilise (licences LGPL et BSD),
  le script qui les assemble et leurs licences.
