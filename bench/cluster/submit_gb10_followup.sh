#!/usr/bin/env bash
# Submits the GPU follow-ups (bench/cluster/gb10_followup.sbatch) to a GB10 node of the ETH D-INFK
# student cluster.
#
# usage: bash bench/cluster/submit_gb10_followup.sh ACCOUNT [PHASES] [extra sbatch arguments]
#   ACCOUNT  your course tag (log in and run `courses` to see it)
#   PHASES   all (default) or a comma-separated subset of
#            env,build,fetch,traces,profile,large,gpu,campaign
#   HUGE=0 in the environment skips the 31 GB of huge ATLAHS traces.
# Examples:
#   bash bench/cluster/submit_gb10_followup.sh <tag>                                   # everything, ~24 h
#   bash bench/cluster/submit_gb10_followup.sh <tag> env,build,traces,profile,gpu --time 3:00:00   # GPU parts only
# Run from the repository root on a login node. The checkout must contain this branch's working
# tree (bench/gpu/, src/LogGOPSim/binary_reading/decoding/gpu/) and origin/master and
# origin/feature/disk-scan-conversion fetched (bench/build.sh builds them from git worktrees).
set -euo pipefail
[ $# -ge 1 ] || { sed -n '2,16p' "$0"; exit 2; }
ACCOUNT="$1"; shift
PHASES="all"
if [ $# -gt 0 ] && [ "${1#-}" = "$1" ]; then PHASES="$1"; shift; fi
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO"
git rev-parse --verify -q origin/master >/dev/null && git rev-parse --verify -q origin/feature/disk-scan-conversion >/dev/null || {
  echo "fetch first: git fetch origin master feature/disk-scan-conversion" >&2; exit 1; }
mkdir -p bench/results/slurm
sbatch -A "$ACCOUNT" --gpus gb10:1 --cpus-per-task 20 --mem 110G --time 23:55:00 --chdir "$REPO" \
       --output "bench/results/slurm/lgs-gb10-gpu-%j.out" \
       --export=ALL,PHASES="$PHASES",HUGE="${HUGE:-1}",REPO="$REPO" "$@" bench/cluster/gb10_followup.sbatch
echo "monitor with: squeue -u \$USER; tail -f bench/results/slurm/lgs-gb10-gpu-<jobid>.out"
echo "results: bench/results/gb10/<jobid>/ and bench/results/raw/<campaign>/"
