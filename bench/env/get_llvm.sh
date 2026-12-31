#!/usr/bin/env bash
# Unpacks LLVM 18 from Ubuntu 24.04's packages into a directory of its own, WITHOUT root, for machines
# with a suitable g++ but no LLVM (the ETH student cluster). The simulator's orc runner needs it, and
# without that the decoder "auto" compiles later or never, so its times cannot be compared with those
# of a machine that has it.
#
# usage: bash bench/env/get_llvm.sh [DIR]     (default: ${BENCH_ENV:-~/.lgs-bench-env}/llvm-18-x86_64)
#
# About 100 MB to download, 660 MB unpacked. bench/cluster/toolchain.sh finds the default directory;
# elsewhere set LLVM_DIR=DIR/usr/lib/llvm-18/lib/cmake/llvm for bench/build.sh.
set -euo pipefail
DIR="${1:-${BENCH_ENV:-$HOME/.lgs-bench-env}/llvm-18-x86_64}"
[ -f "$DIR/.complete" ] && { echo "LLVM is already in $DIR"; exit 0; }
[ "$(uname -m)" = x86_64 ] && grep -q '^VERSION_ID="24.04"' /etc/os-release \
  || { echo "ERROR: these are packages for Ubuntu 24.04 on x86_64" >&2; exit 1; }
[ ! -e "$DIR" ] || { echo "ERROR: $DIR exists but is not complete: remove it yourself (nothing is removed)" >&2; exit 1; }
mkdir -p "$DIR/packages"
VERSION=18.1.3-1ubuntu1
while read -r component package sha; do
  deb="$DIR/packages/${package}_${VERSION}_amd64.deb"
  curl -fsSL --retry 3 -o "$deb" \
    "http://archive.ubuntu.com/ubuntu/pool/$component/l/llvm-toolchain-18/${package}_${VERSION}_amd64.deb"
  echo "$sha  $deb" | sha256sum --check --quiet
  dpkg-deb -x "$deb" "$DIR"
  echo "unpacked $package"
done <<'PACKAGES'
universe llvm-18 139cb82e16e75fcdd4a56562804ff9bfb482b65d0929580d621d28088075a27e
universe llvm-18-dev 1e68b8c3f788832c5c83d56a1b3dbbba1ee148407f61c873ed659bb373ae6388
universe llvm-18-tools e7fd06b3b8ba4b9327bebfc1b0f2293ceaf6896da9d054bf3fdc510f21445df5
universe llvm-18-linker-tools 50f0bcfa784e42f8bf0eac31aeb6a20798fb6174cc31efe021f12ae71af91b23
universe llvm-18-runtime 1ad04ff658929491f8bf30fcf6454e07b1815a2b04164f1894156e92c91ef895
main libllvm18 af6197096ce3b89aab86de59f01c1b5feb008b2ae1514a03906c0664edb8b0b1
PACKAGES
missing="$(ldd "$DIR/usr/lib/llvm-18/lib/libLLVM.so.1" | grep 'not found' || true)"
[ -z "$missing" ] || { echo "ERROR: this machine lacks libraries that LLVM needs:" >&2; echo "$missing" >&2; exit 1; }
touch "$DIR/.complete"
echo "LLVM $VERSION is in $DIR"
