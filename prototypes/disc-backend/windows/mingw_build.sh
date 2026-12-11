#!/bin/sh
# Builds GNU libiconv, then libisofs and libburn, with MinGW-w64, and reports
# which library sources fail to compile and why.
set -u
HOST=x86_64-w64-mingw32
P=/out/prefix
RELEASES=https://files.libburnia-project.org/releases
mkdir -p $P /work && cd /work

fetch() {  # $1 = URL, $2 = SHA-256
  curl -sSfLO "$1" && echo "$2  $(basename "$1")" | sha256sum -c --quiet && tar xzf "$(basename "$1")"
}

report() {  # $1 = make log, $2 = source glob
  objects=$(grep -o '\*\*\* \[[^]]*\.lo\]' "$1" | sort -u)
  echo "  $(echo "$objects" | grep -c lo) of $(ls $2 | wc -l) sources fail, $(grep -c 'error:' "$1") errors:"
  echo "$objects" | sed -n 's/.*[-/]\([a-z0-9_]*\)\.lo\]/    \1.c/p'
  echo "  distinct causes:"
  grep 'error:' "$1" | sed -E 's/^.*\/([^/:]+):[0-9]+:[0-9]+: (fatal )?error: /    \1: /' | sort -u
}

echo "== GNU libiconv 1.17"
fetch https://ftp.gnu.org/pub/gnu/libiconv/libiconv-1.17.tar.gz \
      8f74213b56238c85a50a5329f77e06198771e70dd9a739779f4c02f65d971313
(cd libiconv-1.17 && ./configure --host=$HOST --prefix=$P --disable-shared && make -j8 && make install) \
  > iconv.log 2>&1
echo "  exit $?"

echo "== libisofs 1.5.8.pl02"
fetch $RELEASES/libisofs-1.5.8.pl02.tar.gz \
      10bd584d8f00d8091e814902b9f0a3e209f16e938f510fc23ba05f3fa469db5a
cd libisofs-1.5.8
# configure's iconv test includes <langinfo.h>, which MinGW lacks.
CPPFLAGS=-I$P/include LDFLAGS=-L$P/lib LIBS=-liconv LIBISOFS_ASSUME_ICONV=yes \
  ./configure --host=$HOST --prefix=$P --disable-shared > configure.log 2>&1
echo "  configure exit $?"
make -k -j8 > make.log 2>&1
report make.log "libisofs/*.c"
cd /work

echo "== libburn 1.5.8 (no libcdio for MinGW, so os-dummy.h)"
fetch $RELEASES/libburn-1.5.8.tar.gz \
      8e24dd99f5b7cafbecf0116d61b619ee89098e20263e6f47c793aaf4a98d6473
cd libburn-1.5.8
./configure --host=$HOST --prefix=$P --disable-shared > configure.log 2>&1
echo "  configure exit $?"
make -k -j8 libburn/libburn.la > make.log 2>&1
report make.log "libburn/*.c"

echo "== spti_probe.exe"
$HOST-g++-posix -std=c++20 -Wall -Wextra -O2 -static -o /out/spti_probe.exe /src/spti_probe.cpp
echo "  exit $?"
