#!/bin/bash
# Construit le moteur FFmpeg embarqué dans Pressoir : un seul programme « universel »
# qui tourne sur les Mac Apple Silicon et Intel (macOS 14 ou plus récent).
#
# Uniquement des briques sous licence LGPL ou BSD : FFmpeg est configuré SANS --enable-gpl
# ni --enable-nonfree, donc ni x264 ni x265 (le H.264 et le H.265 passent par VideoToolbox,
# l'encodeur matériel du Mac). Pressoir lance ffmpeg comme un programme à part.
#
# Les archives sources téléchargées restent dans sources/ : elles doivent accompagner
# toute diffusion de Pressoir (obligation de la LGPL). Les licences sont copiées dans licences/.
#
# Résultat : Outils/FFmpeg/ffmpeg, copié dans Pressoir.app par Construire.command
# et par « Construire les installateurs.command ». Durée : 20 à 30 minutes la première fois.
#
# Pour les essais : ARCHS=arm64 (une seule puce), REFAIRE=1 (tout reconstruire),
# SEULEMENT_FFMPEG=1 (ne refaire que FFmpeg, avec les briques déjà construites).
set -euo pipefail
cd "$(dirname "$0")"
ICI="$(pwd)"
SRC="$ICI/sources"
LIC="$ICI/licences"
# Les outils de construction (autotools) ne supportent pas les espaces du chemin « Suite Pigment » :
# on construit dans un dossier de travail sans espace.
WORK="$HOME/Library/Caches/Pressoir-construction-ffmpeg"
OUTILS="$WORK/outils"          # pkgconf et nasm : servent à construire, ne sont pas embarqués
JOURNAUX="$WORK/journaux"
ARCHS="${ARCHS:-arm64 x86_64}"
ICI_ARCH="$(uname -m)"
mkdir -p "$SRC" "$LIC" "$OUTILS/bin" "$JOURNAUX"

export MACOSX_DEPLOYMENT_TARGET=14.0
export PATH="$OUTILS/bin:$PATH"
unset PKG_CONFIG_PATH CFLAGS CXXFLAGS LDFLAGS CC CXX
JOBS="$(sysctl -n hw.ncpu)"
# Le programme part en ligne avec Pressoir : aucun nom de dossier de ce Mac ne doit y rester écrit.
CARTE="-ffile-prefix-map=$WORK=."

FFMPEG_V=9.1
PKGCONF_V=3.0.11
NASM_V=2.16.03
VPX_V=1.17.0
SVT_V=4.3.0
OPUS_V=1.6.1
OGG_V=1.3.6
VORBIS_V=1.3.7
LAME_V=3.100
CMAKE_V=4.5.2
DAV1D_V=1.5.5

fetch() { # fetch <fichier> <url>
    [ -s "$SRC/$1" ] || { echo "▸ Téléchargement de $1"; curl -fL --retry 3 -o "$SRC/$1.part" "$2" && mv "$SRC/$1.part" "$SRC/$1"; }
}
unpack() { # unpack <archive> <dossier>
    rm -rf "$2"; mkdir -p "$2"
    tar xf "$SRC/$1" -C "$2" --strip-components 1
}
# Lance une étape dans un sous-shell (set -e y reste actif) ; en cas d'échec, montre la fin de son journal.
etape() { # etape <journal> <fonction>
    local journal="$JOURNAUX/$1.log" r
    echo "  · $1"
    set +e
    ( set -e; "$2" ) >"$journal" 2>&1
    r=$?
    set -e
    if [ "$r" -ne 0 ]; then
        echo "✗ Échec de l'étape $1 (journal complet : $journal)"
        tail -25 "$journal"
        exit 1
    fi
}

fetch "pkgconf-$PKGCONF_V.tar.xz"   "https://distfiles.ariadne.space/pkgconf/pkgconf-$PKGCONF_V.tar.xz"
fetch "nasm-$NASM_V.tar.xz"         "https://www.nasm.us/pub/nasm/releasebuilds/$NASM_V/nasm-$NASM_V.tar.xz"
fetch "libvpx-$VPX_V.tar.gz"        "https://github.com/webmproject/libvpx/archive/refs/tags/v$VPX_V.tar.gz"
fetch "SVT-AV1-v$SVT_V.tar.gz"      "https://gitlab.com/AOMediaCodec/SVT-AV1/-/archive/v$SVT_V/SVT-AV1-v$SVT_V.tar.gz"
fetch "opus-$OPUS_V.tar.gz"         "https://downloads.xiph.org/releases/opus/opus-$OPUS_V.tar.gz"
fetch "libogg-$OGG_V.tar.xz"        "https://downloads.xiph.org/releases/ogg/libogg-$OGG_V.tar.xz"
fetch "libvorbis-$VORBIS_V.tar.xz"  "https://downloads.xiph.org/releases/vorbis/libvorbis-$VORBIS_V.tar.xz"
fetch "lame-$LAME_V.tar.gz"         "https://downloads.sourceforge.net/project/lame/lame/$LAME_V/lame-$LAME_V.tar.gz"
fetch "dav1d-$DAV1D_V.tar.xz"       "https://downloads.videolan.org/pub/videolan/dav1d/$DAV1D_V/dav1d-$DAV1D_V.tar.xz"
fetch "ffmpeg-$FFMPEG_V.tar.xz"     "https://ffmpeg.org/releases/ffmpeg-$FFMPEG_V.tar.xz"
( cd "$SRC" && shasum -a 256 *.tar.* > SHA256SUMS.txt )

# --- Outils de construction (pour ce Mac seulement, pas embarqués) ---

construire_pkgconf() {
    unpack "pkgconf-$PKGCONF_V.tar.xz" "$WORK/outils-src/pkgconf"; cd "$WORK/outils-src/pkgconf"
    ./configure --prefix="$OUTILS" --disable-shared --enable-static
    make -j"$JOBS"; make install
    ln -sf pkgconf "$OUTILS/bin/pkg-config"
    cd "$WORK"; rm -rf "$WORK/outils-src/pkgconf"
}
construire_nasm() {   # assembleur des parties x86 (Mac Intel) de FFmpeg, SVT-AV1, libvpx et dav1d
    unpack "nasm-$NASM_V.tar.xz" "$WORK/outils-src/nasm"; cd "$WORK/outils-src/nasm"
    ./configure --prefix="$OUTILS"
    make -j"$JOBS"; make install
    cd "$WORK"; rm -rf "$WORK/outils-src/nasm"
}
construire_cmake() {  # CMake ne sert qu'à construire SVT-AV1
    curl -fL --retry 3 -o "$WORK/cmake.tar.gz" "https://github.com/Kitware/CMake/releases/download/v$CMAKE_V/cmake-$CMAKE_V-macos-universal.tar.gz"
    rm -rf "$WORK/cmake"; mkdir -p "$WORK/cmake"
    tar xf "$WORK/cmake.tar.gz" -C "$WORK/cmake" --strip-components 1
    rm -f "$WORK/cmake.tar.gz"
}
construire_meson() {  # Meson et Ninja ne servent qu'à construire dav1d
    rm -rf "$WORK/py"
    python3 -m venv "$WORK/py"
    "$WORK/py/bin/pip" install -q meson ninja
}

echo "▸ Outils de construction"
[ -x "$OUTILS/bin/pkg-config" ] || etape outil-pkgconf construire_pkgconf
[ -x "$OUTILS/bin/nasm" ] || etape outil-nasm construire_nasm
[ -x "$WORK/cmake/CMake.app/Contents/bin/cmake" ] || etape outil-cmake construire_cmake
[ -x "$WORK/py/bin/meson" ] || etape outil-meson construire_meson
CMAKE="$WORK/cmake/CMake.app/Contents/bin/cmake"

# --- Briques, pour la puce $ARCH, installées dans $P ---

env_c() {   # compilateur et options pour la puce $ARCH
    export CC="clang -arch $ARCH" CXX="clang++ -arch $ARCH"
    export CFLAGS="-arch $ARCH -mmacosx-version-min=14.0 -O3 $CARTE -I$P/include"
    export CXXFLAGS="$CFLAGS"
    export LDFLAGS="-arch $ARCH -mmacosx-version-min=14.0 -L$P/lib"
    export PKG_CONFIG_LIBDIR="$P/lib/pkgconfig"
}
hote() { [ "$ARCH" = "$ICI_ARCH" ] || echo "--host=$TRIPLET"; }   # construction croisée pour l'autre puce
# Garde la licence d'une brique à côté de sa bibliothèque, puis efface son dossier de construction (des centaines de Mo).
licence() { # licence <dossier> <fichier source> <nom dans licences/> [<fichier source> <nom>]...
    local d="$1"; shift
    mkdir -p "$P/licences"
    while [ $# -ge 2 ]; do cp "$A/$d/$1" "$P/licences/$2"; shift 2; done
    cd "$A"; rm -rf "$A/$d"
}
a_jour() { [ -f "$P/lib/$1" ] && [ -f "$P/licences/$2" ]; }   # brique déjà construite, avec sa licence

construire_ogg() {
    env_c
    unpack "libogg-$OGG_V.tar.xz" "$A/libogg"; cd "$A/libogg"
    ./configure --prefix="$P" $(hote) --disable-shared --enable-static
    make -j"$JOBS"; make install
    licence libogg COPYING libogg-BSD.txt
}
construire_vorbis() {
    env_c
    unpack "libvorbis-$VORBIS_V.tar.xz" "$A/libvorbis"; cd "$A/libvorbis"
    sed -i '' 's/ -force_cpusubtype_ALL//g' configure   # option refusée par le linker récent d'Apple
    ./configure --prefix="$P" $(hote) --disable-shared --enable-static --with-ogg="$P" --disable-docs --disable-examples
    make -j"$JOBS"; make install
    licence libvorbis COPYING libvorbis-BSD.txt
}
construire_opus() {
    env_c
    unpack "opus-$OPUS_V.tar.gz" "$A/opus"; cd "$A/opus"
    ./configure --prefix="$P" $(hote) --disable-shared --enable-static --disable-doc --disable-extra-programs
    make -j"$JOBS"; make install
    licence opus COPYING Opus-BSD.txt
}
construire_lame() {
    env_c
    unpack "lame-$LAME_V.tar.gz" "$A/lame"; cd "$A/lame"
    sed -i '' '/lame_init_old/d' include/libmp3lame.sym   # symbole exporté qui n'existe plus
    ./configure --prefix="$P" $(hote) --disable-shared --enable-static --disable-frontend --disable-decoder --disable-gtktest
    make -j"$JOBS"; make install
    licence lame COPYING LAME-LGPL.txt
}
construire_vpx() {
    env_c; unset CC CXX   # libvpx choisit la puce d'après --target
    unpack "libvpx-$VPX_V.tar.gz" "$A/libvpx"; cd "$A/libvpx"
    ./configure --prefix="$P" --target="$VPX_TARGET" \
        --disable-shared --enable-static --enable-pic --enable-vp9-highbitdepth \
        --disable-examples --disable-tools --disable-docs --disable-unit-tests
    # libvpx recopie sa ligne de configuration dans le programme : on y efface le dossier de travail
    sed -i '' "s#$WORK#.#g" vpx_config.c
    make -j"$JOBS"; make install
    licence libvpx LICENSE libvpx-BSD.txt PATENTS libvpx-PATENTS.txt
}
construire_svtav1() {
    env_c; unset CC CXX   # CMake reçoit la puce par CMAKE_OSX_ARCHITECTURES (CFLAGS sert de base)
    unpack "SVT-AV1-v$SVT_V.tar.gz" "$A/svtav1"; mkdir -p "$A/svtav1/b"; cd "$A/svtav1/b"
    "$CMAKE" .. -G "Unix Makefiles" \
        -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF -DBUILD_APPS=OFF -DBUILD_TESTING=OFF \
        -DCMAKE_OSX_ARCHITECTURES="$ARCH" -DCMAKE_OSX_DEPLOYMENT_TARGET=14.0 \
        -DCMAKE_ASM_NASM_COMPILER="$OUTILS/bin/nasm" \
        -DCMAKE_INSTALL_PREFIX="$P"
    make -j"$JOBS"; make install
    licence svtav1 LICENSE.md SVT-AV1-BSD.md PATENTS.md SVT-AV1-PATENTS.md
}
construire_dav1d() {   # décodeur AV1 (le décodeur intégré à FFmpeg exige une puce récente)
    export PATH="$WORK/py/bin:$PATH"
    local famille=x86_64 natif=true
    [ "$ARCH" = arm64 ] && famille=aarch64
    [ "$ARCH" = "$ICI_ARCH" ] && natif=false
    unpack "dav1d-$DAV1D_V.tar.xz" "$A/dav1d"; cd "$A/dav1d"
    cat > "$A/meson-$ARCH.ini" <<EOF
[binaries]
c = ['clang', '-arch', '$ARCH']
cpp = ['clang++', '-arch', '$ARCH']
ar = 'ar'
strip = 'strip'
nasm = '$OUTILS/bin/nasm'
pkg-config = '$OUTILS/bin/pkg-config'

[built-in options]
c_args = ['-mmacosx-version-min=14.0', '$CARTE']
c_link_args = ['-mmacosx-version-min=14.0']

[properties]
needs_exe_wrapper = $natif

[host_machine]
system = 'darwin'
subsystem = 'macos'
kernel = 'xnu'
cpu_family = '$famille'
cpu = '$famille'
endian = 'little'
EOF
    meson setup b --cross-file "$A/meson-$ARCH.ini" --prefix="$P" --libdir=lib \
        --buildtype=release --default-library=static -Denable_tools=false -Denable_tests=false
    ninja -C b install
    rm -f "$A/meson-$ARCH.ini"
    licence dav1d COPYING dav1d-BSD.txt
}
construire_ffmpeg() {
    export PKG_CONFIG_LIBDIR="$P/lib/pkgconfig"
    local croise=""
    [ "$ARCH" = "$ICI_ARCH" ] || croise="--enable-cross-compile"
    unpack "ffmpeg-$FFMPEG_V.tar.xz" "$A/ffmpeg"; cd "$A/ffmpeg"
    # FFmpeg recopie ses options dans le programme : aucun chemin absolu ici
    # (les briques sont trouvées par pkg-config et par ../prefix, relatif au dossier de FFmpeg).
    ./configure --arch="$ARCH" --target-os=darwin --cc="clang -arch $ARCH" $croise \
        --extra-cflags="-mmacosx-version-min=14.0 -I../prefix/include" \
        --extra-ldflags="-mmacosx-version-min=14.0 -L../prefix/lib" \
        --pkg-config-flags=--static \
        --enable-static --disable-shared \
        --disable-gpl --disable-nonfree --disable-network --disable-doc --disable-debug \
        --disable-ffplay --disable-ffprobe --disable-autodetect \
        --enable-videotoolbox --enable-audiotoolbox --enable-zlib --enable-bzlib \
        --enable-libdav1d --enable-libvpx --enable-libsvtav1 --enable-libopus --enable-libvorbis --enable-libmp3lame \
        --enable-pthreads
    make -j"$JOBS"
    cp ffmpeg "$WORK/ffmpeg-$ARCH"
    strip -x "$WORK/ffmpeg-$ARCH"
    [ "$(lipo -archs "$WORK/ffmpeg-$ARCH")" = "$ARCH" ]
    licence ffmpeg COPYING.LGPLv2.1 FFmpeg-LGPL-2.1.txt LICENSE.md FFmpeg-LICENSE.md
}

for ARCH in $ARCHS; do
    case "$ARCH" in
        arm64)  TRIPLET=aarch64-apple-darwin; VPX_TARGET=arm64-darwin23-gcc ;;
        x86_64) TRIPLET=x86_64-apple-darwin;  VPX_TARGET=x86_64-darwin23-gcc ;;
        *) echo "✗ Puce inconnue : $ARCH"; exit 1 ;;
    esac
    A="$WORK/$ARCH"; P="$A/prefix"
    [ -n "${REFAIRE:-}" ] && rm -rf "$A"
    mkdir -p "$P"
    echo "▸ FFmpeg pour $ARCH"
    if [ -z "${SEULEMENT_FFMPEG:-}" ]; then
        a_jour libogg.a       libogg-BSD.txt     || etape "$ARCH-libogg"    construire_ogg
        a_jour libvorbis.a    libvorbis-BSD.txt  || etape "$ARCH-libvorbis" construire_vorbis
        a_jour libopus.a      Opus-BSD.txt       || etape "$ARCH-opus"      construire_opus
        a_jour libmp3lame.a   LAME-LGPL.txt      || etape "$ARCH-lame"      construire_lame
        a_jour libvpx.a       libvpx-BSD.txt     || etape "$ARCH-libvpx"    construire_vpx
        a_jour libSvtAv1Enc.a SVT-AV1-BSD.md     || etape "$ARCH-svt-av1"   construire_svtav1
        a_jour libdav1d.a     dav1d-BSD.txt      || etape "$ARCH-dav1d"     construire_dav1d
    fi
    etape "$ARCH-ffmpeg" construire_ffmpeg
done

echo "▸ Programme universel"
programmes=()
for ARCH in $ARCHS; do programmes+=("$WORK/ffmpeg-$ARCH"); done
if [ "${#programmes[@]}" -gt 1 ]; then
    lipo -create "${programmes[@]}" -output "$ICI/ffmpeg.nouveau"
else
    cp "${programmes[0]}" "$ICI/ffmpeg.nouveau"
fi
chmod 755 "$ICI/ffmpeg.nouveau"
if LC_ALL=C grep -a -q "$HOME" "$ICI/ffmpeg.nouveau"; then
    echo "✗ Le programme contient encore des noms de dossiers de ce Mac :"
    LC_ALL=C strings -a "$ICI/ffmpeg.nouveau" | grep "$HOME" | head -5
    exit 1
fi
mv "$ICI/ffmpeg.nouveau" "$ICI/ffmpeg"

# Licences de chaque brique, à joindre à l'appli
cp "$WORK/$(echo $ARCHS | cut -d' ' -f1)/prefix/licences/"* "$LIC/"
{
    for ARCH in $ARCHS; do
        echo "== $ARCH =="
        if [ "$ARCH" = "$ICI_ARCH" ]; then "$WORK/ffmpeg-$ARCH" -hide_banner -buildconf 2>&1
        else arch "-$ARCH" "$WORK/ffmpeg-$ARCH" -hide_banner -buildconf 2>&1 || echo "  (lisible seulement sur un Mac $ARCH)"
        fi
        echo
    done
} > "$LIC/FFmpeg-configuration.txt"
if LC_ALL=C grep -a -q "$HOME" "$LIC"/*; then echo "✗ Une licence contient un nom de dossier de ce Mac."; exit 1; fi

echo "✓ ffmpeg prêt : $ICI/ffmpeg ($(lipo -archs "$ICI/ffmpeg"), $(du -h "$ICI/ffmpeg" | cut -f1))"
