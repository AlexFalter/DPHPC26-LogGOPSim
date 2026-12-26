#!/usr/bin/env bash
# Builds latency_sweep (with the GPU if there is an nvcc) and, with --recorder, a LogGOPSim that
# records its event order.
#
# usage: bash bench/gpu/latency_sweep/build.sh OUT_DIR [--recorder SOURCE_ROOT]
#   OUT_DIR      gets latency_sweep (and LogGOPSim-record)
#   SOURCE_ROOT  a checkout or copy of the simulator's sources; it is copied, never changed
# Environment: CUDA_ARCH (default: native; for another machine e.g. sm_61), CUDA_HOME, CXX.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ $# -ge 1 ] || { sed -n '2,8p' "$0"; exit 2; }
OUT="$1"; shift
RECORDER=""
[ "${1:-}" = --recorder ] && RECORDER="${2:?--recorder needs a source directory}"
mkdir -p "$OUT/latency-sweep-objects"
O="$OUT/latency-sweep-objects"
CXX="${CXX:-g++}"
NVCC="$(command -v nvcc || true)"
for d in "${CUDA_HOME:-}" /usr/local/cuda; do
  [ -z "$NVCC" ] && [ -n "$d" ] && [ -x "$d/bin/nvcc" ] && NVCC="$d/bin/nvcc"
done
"$CXX" -std=c++20 -O2 -c "$HERE/Program.cpp" -o "$O/Program.o"
"$CXX" -std=c++20 -O3 -march=native -fopenmp -c "$HERE/ReplayCpu.cpp" -o "$O/ReplayCpu.o"
"$CXX" -std=c++20 -O2 -fopenmp -c "$HERE/latency_sweep.cpp" -o "$O/latency_sweep.o"
if [ -n "$NVCC" ]; then
  "$NVCC" -std=c++17 -O3 -arch="${CUDA_ARCH:-native}" -ccbin "$CXX" -c "$HERE/ReplayGpu.cu" -o "$O/Replay.o"
  LIBS=(-L"$(dirname "$(dirname "$(readlink -f "$NVCC")")")/lib64" -lcudart_static -ldl -lrt -lpthread)
else
  echo "no nvcc: building without the GPU" >&2
  "$CXX" -std=c++20 -O2 -c "$HERE/NoGpu.cpp" -o "$O/Replay.o"
  LIBS=()
fi
"$CXX" -fopenmp "$O"/Program.o "$O"/ReplayCpu.o "$O"/latency_sweep.o "$O"/Replay.o ${LIBS[@]+"${LIBS[@]}"} -o "$OUT/latency_sweep"
echo "built $OUT/latency_sweep"

if [ -n "$RECORDER" ]; then
  S="$OUT/recorder-src"
  if [ -e "$S" ] || [ -e "$OUT/recorder-build" ]; then
    echo "ERROR: $S or $OUT/recorder-build exists: use another output directory (nothing is deleted)" >&2; exit 1
  fi
  mkdir -p "$S"
  (cd "$RECORDER" && tar --exclude=./build --exclude=./report --exclude=./.git --exclude=./bench/results -cf - .) | (cd "$S" && tar -xf -)
  python3 "$HERE/apply_recorder.py" "$S"
  cmake -S "$S/src" -B "$OUT/recorder-build" -G Ninja -DCMAKE_DISABLE_FIND_PACKAGE_Clang=ON -DBUILD_TESTING=OFF \
    -DLOGGOPSIM_BUILD_BENCHMARKS=OFF -DBUILD_ATLAHS=OFF -DLOGGOPSIM_WITH_LLVM=OFF > "$OUT/recorder.log" 2>&1 &&
  cmake --build "$OUT/recorder-build" --target LogGOPSim >> "$OUT/recorder.log" 2>&1 ||
    { tail -30 "$OUT/recorder.log" >&2; exit 1; }
  cp "$OUT/recorder-build/LogGOPSim" "$OUT/LogGOPSim-record"
  echo "built $OUT/LogGOPSim-record"
fi
