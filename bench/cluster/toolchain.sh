# source bench/cluster/toolchain.sh, then call: toolchain
# Finds or creates the compilers and build tools on a cluster node. Uses the system's g++ if it is
# version 13 or newer and adds only the tools that are missing (cmake, ninja, gengetopt, re2c,
# graphviz) from conda-forge; otherwise it uses conda-forge's gcc 13. Both are installed once per
# architecture, below ${BENCH_ENV:-~/.lgs-bench-env} (bench/env/setup_env.sh).
# TOOLCHAIN=tools|conda forces the second or third case. Run it from the repository root.
# LLVM for the orc runner: LLVM_DIR if set, else the copy that bench/env/get_llvm.sh unpacked there.
toolchain() {
  local env="${BENCH_ENV:-$HOME/.lgs-bench-env}" gxx need="" t tools
  gxx="$(g++ -dumpversion 2>/dev/null | cut -d. -f1)"
  for t in gengetopt re2c cmake ninja; do command -v $t >/dev/null || need="$need $t"; done
  echo '#include <graphviz/cgraph.h>' | g++ -E -x c - >/dev/null 2>&1 || need="$need graphviz"
  [ "${TOOLCHAIN:-}" = tools ] && need="$need (requested)"
  if [ "${TOOLCHAIN:-}" = conda ] || [ "${gxx:-0}" -lt 13 ] || ! command -v gfortran >/dev/null; then
    echo "== toolchain: conda-forge gcc 13 (system g++ is ${gxx:-missing})"
    [ -x "$env/$(uname -m)/bin/g++" ] || BENCH_ENV="$env" bash bench/env/setup_env.sh
    BENCH_ENV="$env" source bench/env/activate.sh
  elif [ -n "$need" ]; then
    echo "== toolchain: system g++ $gxx, conda-forge for:$need"
    tools="$env/tools-$(uname -m)"
    [ -f "$tools/.complete" ] || BENCH_ENV="$env" bash bench/env/setup_env.sh --tools-only
    export PATH="$PATH:$tools/bin" CMAKE_PREFIX_PATH="$tools${CMAKE_PREFIX_PATH:+:$CMAKE_PREFIX_PATH}" GRAPHVIZ_ROOT="$tools"
  else
    echo "== toolchain: system g++ $gxx"
  fi
  local llvm="$env/llvm-18-$(uname -m)"
  if [ -z "${LLVM_DIR:-}" ] && [ "${TOOLCHAIN:-}" != conda ] && [ -f "$llvm/.complete" ]; then
    export LLVM_DIR="$llvm/usr/lib/llvm-18/lib/cmake/llvm"
  fi
  echo "== LLVM: ${LLVM_DIR:-the one of llvm-config, if any}"
}
