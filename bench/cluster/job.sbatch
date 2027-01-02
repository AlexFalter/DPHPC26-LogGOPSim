#!/bin/bash
# Benchmark campaign as one Slurm job on the ETH D-INFK student cluster (bench/README.md, "Cluster").
# Submit with bench/cluster/submit.sh (sets account, node type, time and config); directly:
#   sbatch -A <course-tag> --gpus 2080ti:1 -t 6:00:00 --export=ALL,CONFIG=cluster-limits bench/cluster/job.sbatch
# Also runs outside Slurm: CONFIG=quick bash bench/cluster/job.sbatch
#
# Everything heavy happens on the node's local SSD ($TMPDIR, deleted when the job ends): the builds
# (natively for the node's architecture), the traces and the scratch files. The compilers (in
# ~/.lgs-bench-env) and the fetched recordings (in /scratch) are kept for later jobs. Only the
# campaign results (bench/results/raw/<campaign>, a few MB) and logs are written to the checkout.
# If Slurm requeues the job, it rebuilds, regenerates the (deterministic) traces and resumes the
# same campaign.
#SBATCH --job-name=lgs-bench
#SBATCH --output=lgs-bench-%j.out
#SBATCH --requeue
set -euo pipefail
. /etc/profile.d/modules.sh 2>/dev/null || true

REPO="${REPO:-${SLURM_SUBMIT_DIR:-$(pwd)}}"
cd "$REPO"
CONFIG="${CONFIG:-cluster-limits}"
BUDGET_HOURS="${BUDGET_HOURS:-}"
LOCAL="${TMPDIR:-/tmp}/lgs-bench-${SLURM_JOB_ID:-$$}"
mkdir -p "$LOCAL"
export BENCH_WORK="$LOCAL/work" BENCH_SCRATCH="$LOCAL/scratch"
export BENCH_MIN_FREE_GB="${BENCH_MIN_FREE_GB:-1}"  # the node's own disk, emptied after the job
export BENCH_RESULTS="${BENCH_RESULTS:-$REPO/bench/results}"
JOBS="$(nproc)"; export JOBS  # the CPUs this job may use, not the node's
trap 'rm -rf "${LOCAL:?}"' EXIT
# The builds' worktrees are registered in a copy of the repository's refs, not in the checkout.
git clone --quiet --mirror --shared "$REPO" "$LOCAL/repo.git"
export BENCH_GIT="$LOCAL/repo.git"
source bench/cluster/toolchain.sh
toolchain
# The paper compares this campaign with one whose build has LLVM: without it "auto" is another decoder.
if [ "$CONFIG" = cluster-final ] && [ ! -d "${LLVM_DIR:-}" ] && ! command -v llvm-config-18 >/dev/null; then
  echo "ERROR: no LLVM 18: run bash bench/env/get_llvm.sh on a login node first" >&2; exit 1
fi
if [ -f "${LLVM_DIR:-}/../../libLLVM.so.1" ] && ldd "$LLVM_DIR/../../libLLVM.so.1" | grep "not found"; then
  echo "ERROR: this node lacks the libraries above, which LLVM needs" >&2; exit 1
fi

echo "== $(date -Is) job ${SLURM_JOB_ID:-local} on $(hostname) ($(uname -m)), config $CONFIG, $JOBS cpus, restart ${SLURM_RESTART_COUNT:-0}"
echo "   local disk: $(df -h "$LOCAL" | tail -1)"
python3 bench/lib/memlimit.py || true  # can this node limit the memory of a single run?
# Recordings of the ATLAHS collection that the config uses, kept in /scratch for the next job.
NAMES="$(python3 - "$CONFIG" <<'PY'
import re, sys
from pathlib import Path
path = Path(sys.argv[1]) if sys.argv[1].endswith(".json") else Path("bench/configs") / f"{sys.argv[1]}.json"
print(",".join(sorted({re.sub(r"_rt$", "", n) for n in re.findall(r'"atlahs:(\w+)"', path.read_text())})))
PY
)"
if [ -n "$NAMES" ]; then
  if [ -z "${BENCH_ATLAHS:-}" ]; then
    BENCH_ATLAHS="/scratch/users/$(id -un)/lgs-cpu/atlahs"
    mkdir -p "$BENCH_ATLAHS" 2>/dev/null && [ -w "$BENCH_ATLAHS" ] || BENCH_ATLAHS="$BENCH_WORK/atlahs"
  fi
  export BENCH_ATLAHS
  bash bench/atlahs/fetch.sh --only "$NAMES"
fi
free -g | head -2; lscpu | grep -E 'Model name|^CPU\(s\)|NUMA node\(s\)' || true

# Same campaign after a requeue: remembered per job id in the results directory.
STATE="$BENCH_RESULTS/.campaign-${SLURM_JOB_ID:-local}"
RESUME=()
if [ -f "$STATE" ] && [ -d "$(cat "$STATE")" ]; then RESUME=(--resume "$(cat "$STATE")"); echo "resuming $(cat "$STATE")"; fi

BUDGET_ARGS=()
[ -n "$BUDGET_HOURS" ] && BUDGET_ARGS=(--budget-hours "$BUDGET_HOURS")
bash bench/run_all.sh "$CONFIG" ${BUDGET_ARGS[@]+"${BUDGET_ARGS[@]}"} ${RESUME[@]+"${RESUME[@]}"} 2>&1 | tee "$LOCAL/run_all.log" &
PID=$!
# Record the campaign directory as soon as run.py has created it (for --resume after a requeue).
for _ in $(seq 1 7200); do
  CAMP="$(sed -n 's/^campaign //p' "$LOCAL/run_all.log" 2>/dev/null | head -1)"
  if [ -n "$CAMP" ]; then echo "$CAMP" > "$STATE"; break; fi
  kill -0 "$PID" 2>/dev/null || break
  sleep 5
done
STATUS=0
wait "$PID" || STATUS=$?
CAMP="$(sed -n 's/^campaign //p' "$LOCAL/run_all.log" | head -1)"
if [ -n "$CAMP" ] && [ -d "$CAMP" ]; then
  cp "$LOCAL/run_all.log" "$CAMP/run_all.log"
  cp "$BENCH_WORK/traces/manifest.json" "$CAMP/trace-manifest.json" 2>/dev/null || true
  cp "$BENCH_WORK"/build-*.log "$CAMP/" 2>/dev/null || true
  cp "$BENCH_WORK/build/flags-check.json" "$CAMP/" 2>/dev/null || true
fi
rm -f "$STATE"
echo "== $(date -Is) finished with status $STATUS; results in ${CAMP:-?}"
exit $STATUS
