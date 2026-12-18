#!/usr/bin/env bash
# Run in a clean directory containing the cpython checkout, using the workflow toolchain.
set -euo pipefail
hostpy="$(command -v python3)"
: "${WASI_SDK_PATH:?WASI SDK required}"
root="$PWD"
prefix="$root/depends"
mkdir -p "$prefix/lib" "$prefix/include" out
export CC="$WASI_SDK_PATH/bin/clang --sysroot=$WASI_SDK_PATH/share/wasi-sysroot"
export AR="$WASI_SDK_PATH/bin/llvm-ar" RANLIB="$WASI_SDK_PATH/bin/llvm-ranlib"
export CFLAGS="-O3 -DNDEBUG"
export PKG_CONFIG_LIBDIR="$prefix/lib/pkgconfig"
fetch() {
  curl --fail --silent --show-error --location --retry 3 "$1" -o "$2.tar.gz"
  echo "$3  $2.tar.gz" | sha256sum -c -
  mkdir "$2"
  tar -xzf "$2.tar.gz" --strip-components=1 -C "$2"
}

echo '::group::zlib'
fetch https://github.com/madler/zlib/releases/download/v1.4/zlib-1.4.tar.gz zlib 02dd159783677a749c04adbdd02b55b8a2bcc7e054f51b76b549199a916ad584
(
  cd zlib
  $CC $CFLAGS -DHAVE_UNISTD_H -c ./*.c
  "$AR" rcs "$prefix/lib/libz.a" ./*.o
  cp zlib.h zconf.h "$prefix/include"
  cp LICENSE "$root/out/LICENSE-zlib.txt"
)
echo '::endgroup::'
echo '::group::bzip2'
fetch https://sourceware.org/pub/bzip2/bzip2-1.0.8.tar.gz bzip2 ab5a03176ee106d3f0fa90e381da478ddae405918153cca248e682cd0c4a2269
(
  cd bzip2
  $CC $CFLAGS -c blocksort.c huffman.c crctable.c randtable.c compress.c decompress.c bzlib.c
  "$AR" rcs "$prefix/lib/libbz2.a" ./*.o
  cp bzlib.h "$prefix/include"
  cp LICENSE "$root/out/LICENSE-bzip2.txt"
)
echo '::endgroup::'
echo '::group::liblzma'
fetch https://github.com/tukaani-project/xz/releases/download/v5.8.5/xz-5.8.5.tar.gz xz 7393bd41ebac79c9817547f27b599a55db5574978f5902453f5a9e6665fec789
(
  cd xz
  ./configure --build=x86_64-pc-linux-gnu --host=wasm32-wasi --prefix="$prefix" \
    --enable-static --disable-shared --disable-threads --disable-nls \
    --disable-xz --disable-xzdec --disable-lzmadec --disable-lzmainfo \
    --disable-lzma-links --disable-doc --disable-scripts --disable-assembler \
    --disable-sandbox --disable-dependency-tracking
  make -C src/liblzma -j4 liblzma.la
  cp src/liblzma/.libs/liblzma.a "$prefix/lib/"
  cp -R src/liblzma/api/lzma src/liblzma/api/lzma.h "$prefix/include/"
  cp COPYING "$root/out/LICENSE-xz.txt"
  cp COPYING.0BSD "$root/out/LICENSE-0BSD.txt"
)
echo '::endgroup::'
echo '::group::Configure CPython'
cd cpython
touch Modules/Setup.local
mkdir -p cross-build/wasm32-wasip1
cd cross-build/wasm32-wasip1
export CONFIG_SITE="$root/cpython/Tools/wasm/config.site-wasm32-wasi"
export ZLIB_CFLAGS="-I$prefix/include" ZLIB_LIBS="$prefix/lib/libz.a"
export LIBLZMA_CFLAGS="-I$prefix/include" LIBLZMA_LIBS="$prefix/lib/liblzma.a"
export BZIP2_CFLAGS="-I$prefix/include" BZIP2_LIBS="$prefix/lib/libbz2.a"
unset CFLAGS
../../Tools/wasm/wasi-env ../../configure \
  --host=wasm32-wasip1 --build=x86_64-pc-linux-gnu --with-build-python="$hostpy" \
  --disable-test-modules --without-ensurepip --with-pymalloc
for mod in zlib _bz2 _lzma; do
  grep "^$mod " Modules/Setup.stdlib
done
echo '::endgroup::'
make -s -j4 python.wasm
cp python.wasm "$root/out/python.wasm"
sha256sum python.wasm
