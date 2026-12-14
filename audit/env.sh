# Shared settings for the audit scripts; sourced, not run. Override any variable in the environment.

AUDIT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_DIR="$(cd "$AUDIT_DIR/.." && pwd)"

# Where the builds, generated traces and results go (outside the repository).
: "${AUDIT_ROOT:=$HOME/loggopsim-audit}"

# The four builds compared.
: "${UPSTREAM_REF:=76451de}"                                  # last upstream LogGOPSim commit
: "${MASTER_REF:=origin/master}"
: "${CANDIDATE_REF:=origin/feature/disk-scan-conversion}"     # the converter branch under test
: "${CANDIDATE_CMAKE_ARGS:=-DLOGGOPSIM_GPU_SCAN=OFF}"

# Toolchain: prefer gcc-13 where it is installed (what the audit used).
if command -v gcc-13 > /dev/null 2>&1; then : "${CC:=gcc-13}" "${CXX:=g++-13}" "${FC:=gfortran-13}"; fi
: "${CC:=gcc}" "${CXX:=g++}" "${FC:=gfortran}"
if [ -x "$HOME/cmake-venv/bin/cmake" ]; then : "${CMAKE:=$HOME/cmake-venv/bin/cmake}"; fi
: "${CMAKE:=cmake}"
: "${JOBS:=$(nproc)}"
export CC CXX FC

UPSTREAM="$AUDIT_ROOT/upstream/build"
MASTER="$AUDIT_ROOT/master/build"
CANDIDATE="$AUDIT_ROOT/candidate/build"
STABLE="$AUDIT_ROOT/stable/build"
RESULTS="$AUDIT_ROOT/results"
export AUDIT_DIR AUDIT_ROOT UPSTREAM MASTER CANDIDATE STABLE RESULTS

# The legacy writer calls the system-wide sync(), which can block forever on a stuck mount (seen
# with a FUSE mount in WSL). The shim makes sync() a no-op for every program the scripts start.
SHIM="$AUDIT_ROOT/shim/nosync.so"
if [ -f "$SHIM" ] && [ "${AUDIT_NO_SHIM:-0}" != 1 ]; then export LD_PRELOAD="$SHIM"; fi

# git for this checkout. A worktree created by Windows git stores a Windows path that git inside
# WSL cannot follow; fall back to git.exe there.
repo_git() {
  if git -C "$REPO_DIR" rev-parse --git-dir > /dev/null 2>&1; then
    git -C "$REPO_DIR" "$@"
  elif command -v git.exe > /dev/null 2>&1; then
    git.exe -C "$(wslpath -w "$REPO_DIR")" "$@"
  else
    echo "git cannot read $REPO_DIR" >&2; return 1
  fi
}

# check_expected NAME FILE: compare a script's output with expected/NAME.txt.
# With AUDIT_UPDATE=1 the expected file is rewritten instead.
check_expected() {
  local name=$1 got=$2 want="$AUDIT_DIR/expected/$1.txt"
  if [ "${AUDIT_UPDATE:-0}" = 1 ]; then
    cp "$got" "$want"; echo "UPDATED  $name (expected/$name.txt)"; return 0
  fi
  if diff -u "$want" "$got" > "$RESULTS/$name.diff"; then
    echo "PASS     $name"; rm -f "$RESULTS/$name.diff"
  else
    echo "DIFFERS  $name: see $RESULTS/$name.diff"; return 1
  fi
}

need_builds() {
  local b
  for b in "$@"; do
    [ -x "$b" ] || { echo "missing $b: run audit/build.sh first" >&2; exit 2; }
  done
}

mkdir -p "$RESULTS"
