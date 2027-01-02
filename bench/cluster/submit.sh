#!/usr/bin/env bash
# Submits a CPU benchmark campaign to the ETH D-INFK student cluster (bench/README.md, "Cluster").
# Run from the repository root on a login node (the job itself builds and measures on the node).
#
# usage: bash bench/cluster/submit.sh ACCOUNT NODE [CONFIG] [extra sbatch arguments]
#   ACCOUNT  your course tag (shown at login and by `courses`)
#   NODE     the kind of machine, by its GPU: 2080ti (4 CPUs, 36 GiB), 5060ti (3, 24), 1080ti (2, 24),
#            gb10 (20 ARM CPUs, 112 GiB), or any (whatever is free: 2 CPUs, 24 GiB)
#   CONFIG   cluster-limits  what WSL could not measure: cold page cache, enforced memory limits;
#                            ~2-3 h (default)
#            cluster-final   the paper's second machine: the frozen build on its 17 traces, memory limits,
#                            MoE 8x8B; ~3 h
#            cluster-memory  only the memory limits, with a trace that fits on a nearly full disk; ~1 h
#            cluster-x86     the whole study again on an x86 node, up to 21 h
#            cluster-gb10    the whole study on the GB10, up to 21 h, traces up to 1e9 operations
#            quick           smoke test, minutes; or a path to a config
# BUDGET_HOURS, TOOLCHAIN (tools|conda) and BENCH_ENV from the environment reach the job.
#
# The cluster gives every GPU type its own CPUs and memory, so they are not requested here. One job
# per user runs at a time and two may wait.
set -euo pipefail
[ $# -ge 2 ] || { sed -n '2,20p' "$0"; exit 2; }
ACCOUNT="$1"; NODE="$2"; shift 2
CONFIG=cluster-limits
if [ $# -gt 0 ] && [ "${1#-}" = "$1" ]; then CONFIG="$1"; shift; fi
case "$NODE" in
  1080ti|2080ti|5060ti|gb10) ARGS=(--gpus "$NODE:1") ;;
  any|default) NODE=any; ARGS=() ;;
  *) echo "NODE must be 2080ti, 5060ti, 1080ti, gb10 or any" >&2; exit 2 ;;
esac
if [ "$CONFIG" = cluster-final ] && [ -z "${LLVM_DIR:-}" ] && [ ! -f "${BENCH_ENV:-$HOME/.lgs-bench-env}/llvm-18-x86_64/.complete" ]; then
  echo "LLVM is missing: bash bench/env/get_llvm.sh" >&2; exit 1
fi
case "$CONFIG" in
  quick) TIME=2:00:00; BUDGET=1 ;;
  cluster-memory) TIME=3:00:00; BUDGET=2 ;;
  cluster-limits) TIME=6:00:00; BUDGET=4 ;;
  cluster-final) TIME=5:30:00; BUDGET=4 ;;
  *) TIME=23:59:00; BUDGET=21 ;;
esac
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO"
case "$CONFIG" in */*|*.json) [ -f "$CONFIG" ] ;; *) [ -f "bench/configs/$CONFIG.json" ] ;; esac || { echo "no config $CONFIG" >&2; exit 2; }
python3 - <<'PY' || { echo "fetch first: git fetch origin" >&2; exit 1; }
import json, subprocess, sys
missing = [n for n, b in json.load(open("bench/configs/builds.json"))["builds"].items()
           if subprocess.run(["git", "cat-file", "-e", b["ref"] + "^{commit}"], stderr=subprocess.DEVNULL).returncode]
if missing:
    sys.exit(f"the commits of these builds are not in this clone: {', '.join(missing)}")
PY
mkdir -p bench/results/slurm
sbatch -A "$ACCOUNT" ${ARGS[@]+"${ARGS[@]}"} -t "$TIME" --chdir "$REPO" --output "bench/results/slurm/lgs-bench-$NODE-%j.out" \
       --export=ALL,CONFIG="$CONFIG",BUDGET_HOURS="${BUDGET_HOURS:-$BUDGET}",REPO="$REPO" "$@" bench/cluster/job.sbatch
echo "watch:   squeue -u \$USER; tail -f bench/results/slurm/lgs-bench-$NODE-<jobid>.out"
echo "results: bench/results/raw/<date>-<host>-$CONFIG/ and bench/results/tables/"
