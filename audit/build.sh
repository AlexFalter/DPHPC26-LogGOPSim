#!/usr/bin/env bash
# Builds the four versions the audit compares, each from a clean `git archive` of its ref:
#   upstream   UPSTREAM_REF   the original LogGOPSim (were the bugs inherited?)
#   master     MASTER_REF     the reference for the differential test
#   candidate  CANDIDATE_REF  the converter branch under test
#   stable     MASTER_REF     with std::stable_sort for the ready batches (sort-order experiment)
# plus the no-op sync() shim. Usage: audit/build.sh [upstream|master|candidate|stable ...]
set -euo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
mkdir -p "$AUDIT_ROOT"
cd "$AUDIT_ROOT"

builds=("$@"); [ ${#builds[@]} -gt 0 ] || builds=(upstream master candidate stable)
per_build_jobs=$(( JOBS / ${#builds[@]} )); [ $per_build_jobs -ge 1 ] || per_build_jobs=1

# The shim: sync() that does nothing.
mkdir -p shim
cp "$AUDIT_DIR/shim/nosync.c" shim/
"$CC" -shared -fPIC -O2 -o shim/nosync.so shim/nosync.c

unpack() { # name ref
  local name=$1 ref=$2 commit
  commit=$(repo_git rev-parse --short "$ref^{commit}")
  rm -rf "$name"; mkdir "$name"
  repo_git archive "$commit" | tar -x -C "$name"
  echo "$name $ref $commit" >> versions.txt
}

build() { # name extra-cmake-args targets...
  local name=$1 extra=$2; shift 2
  ( cd "$name" \
    && "$CMAKE" -S src -B build -DCMAKE_BUILD_TYPE=Release -DCMAKE_Fortran_COMPILER="$FC" \
         -DLOGGOPSIM_BUILD_BENCHMARKS=OFF $extra > config.log 2>&1 \
    && make -C build -j "$per_build_jobs" "$@" > build.log 2>&1 ) \
    && echo "built    $name" || { echo "FAILED   $name: see $AUDIT_ROOT/$name/config.log and build.log"; return 1; }
}

: > versions.txt
pids=()
for b in "${builds[@]}"; do
  case $b in
    upstream)  unpack upstream "$UPSTREAM_REF";   build upstream "" LogGOPSim txt2bin schedgen & ;;
    master)    unpack master "$MASTER_REF";       build master "" LogGOPSim txt2bin schedgen & ;;
    candidate) unpack candidate "$CANDIDATE_REF"; build candidate "$CANDIDATE_CMAKE_ARGS" LogGOPSim txt2bin schedgen & ;;
    stable)
      unpack stable "$MASTER_REF"
      f=stable/src/LogGOPSim/simulators/loggopsim/LogGOPSim.cpp
      sed -i 's/std::sort(free_ops.begin(), free_ops.end(), gnp_op_comp_func());/std::stable_sort(free_ops.begin(), free_ops.end(), gnp_op_comp_func());/' "$f"
      n=$(grep -c 'std::stable_sort(free_ops' "$f" || true)
      [ "$n" = 2 ] || { echo "stable: expected 2 sorts to replace in $f, found $n"; exit 1; }
      build stable "" LogGOPSim & ;;
    *) echo "unknown build $b"; exit 2 ;;
  esac
  pids+=($!)
done
status=0
for p in "${pids[@]}"; do wait "$p" || status=1; done
echo; cat versions.txt
exit $status
