#!/usr/bin/env bash
# Submits the GPU comparison (bench/cluster/gpu_compare.sbatch) to one GPU type of the ETH D-INFK
# student cluster. Run from the repository root on a login node.
#
# usage: bash bench/cluster/submit_gpu_compare.sh ACCOUNT GPU [extra sbatch arguments]
#   ACCOUNT  your course tag (shown at login and by `courses`)
#   GPU      1080ti | 2080ti | 5060ti | gb10
# PHASES, REPS, THREADS, CUDA_MODULE and TOOLCHAIN from the environment reach the job.
#
# The CPUs and the memory are the cluster's own for each GPU type (1080 Ti: 2 CPUs, 5060 Ti: 3,
# 2080 Ti: 4, GB10: 20), so they are not requested here. One job per user runs at a time and two
# may wait, so submit the fourth after the first has finished.
set -euo pipefail
[ $# -ge 2 ] || { sed -n '2,14p' "$0"; exit 2; }
ACCOUNT="$1"; GPU="$2"; shift 2
case "$GPU" in 1080ti|2080ti|5060ti|gb10) ;; *) echo "GPU must be 1080ti, 2080ti, 5060ti or gb10" >&2; exit 2 ;; esac
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO"
git rev-parse --verify -q origin/master >/dev/null && git rev-parse --verify -q origin/feature/disk-scan-conversion >/dev/null || {
  echo "fetch first: git fetch origin master feature/disk-scan-conversion" >&2; exit 1; }
mkdir -p bench/results/slurm
sbatch -A "$ACCOUNT" --gpus "$GPU:1" -t 2:00:00 --chdir "$REPO" --output "bench/results/slurm/lgs-gpu-$GPU-%j.out" \
       --export=ALL,REPO="$REPO" "$@" bench/cluster/gpu_compare.sbatch
echo "watch:   squeue -u \$USER; tail -f bench/results/slurm/lgs-gpu-$GPU-<jobid>.out"
echo "results: bench/results/gpu-compare/; table: python3 bench/gpu/compare_gpus.py"
