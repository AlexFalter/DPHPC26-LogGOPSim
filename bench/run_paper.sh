#!/usr/bin/env bash
# Every number of the paper's evaluation with one command (Linux or WSL).
#
# usage: bench/run_paper.sh [--steps a,b,...] [--state DIR] [--config FILE] [--dry-run] [--rehearsal]
#
# steps (all, in this order, by default):
#   build traces gate sizes campaign compressed formats events atlahs analyse
# Timed steps: campaign, compressed, formats. The rest is deterministic.
#
# DIR (default $BENCH_WORK/paper-run) holds the state of one run of this driver: hashes of the harness and
# the config it was started with and the measured commit (a later start with others is refused), one
# done/<step> file per finished step with the directory it wrote, and results/. A second start continues
# there: finished steps are skipped, an interrupted campaign is resumed. Nothing is deleted or overwritten.
#
# Environment: BENCH_WORK (~/lgs-bench), BENCH_TRACES ($BENCH_WORK/traces), BENCH_ATLAHS,
#   PYTHON (python3; needs numpy), PAPER_TEX (report/final-report/course_report.tex, for check_claims.py),
#   PAPER_WAIT (900 s: how long a timed step waits for the machine to become idle),
#   SIZES_ARGS, COMPRESSED_ARGS, SWEEP_ARGS, SEEKABLE_ARGS, THROUGHPUT_ARGS, FORMATS_ARGS, EVENTS_ARGS,
#   ATLAHS_ARGS (replace that script's arguments), FORMATS_PYTHON ($PYTHON; needs pyarrow and h5py),
#   FORMATS_ENV ($HOME/e8-env) and OTF2_ENV ($HOME/lgs-bench/formats-env): set up as in formats/README.md.
#
# --rehearsal  tests the driver with another --config: no check that the machine is idle, and the lock
#   is DIR/TIMING.lock instead of ~/lgs-bench/TIMING.lock. No time measured this way is a result; refused
#   with configs/paper.json.
set -euo pipefail
BENCH="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(dirname "$BENCH")"
ALL_STEPS="build,traces,gate,sizes,campaign,compressed,formats,events,atlahs,analyse"
BUILDS="base,final,final-noheap,final-nogroup,final-noprefetch,final-noall,final-readbits"
REAL_LOCK="$HOME/lgs-bench/TIMING.lock"
MIN_FREE_GB=30
# E2(b): all 29 traces would take days. Three recorded ones from small to large and MoE 8x8B (apart in the
# totals), the trace with the most ranks (hardest for a cache of decompressed frames) and the most regular one.
COMPRESSED_TRACES="atlahs_openmx_32-p32-n1.38822e6-inferred atlahs_llama7b_16_rt-p4-n5.32423e6-inferred stencil3d-p32768-n1e7-inferred alltoall-p64-n1e6-inferred atlahs_cloverleaf_8-p8-n1.32846e5-inferred atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred"
# E8: the same traces and LULESH.
FORMATS_TRACES="${COMPRESSED_TRACES/ atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred/} atlahs_lulesh_27-p27-n3.88218e6-inferred"

die() { echo "ERROR: $*" >&2; exit 1; }

export BENCH_WORK="${BENCH_WORK:-$HOME/lgs-bench}"
export BENCH_TRACES="${BENCH_TRACES:-$BENCH_WORK/traces}"
export PYTHONDONTWRITEBYTECODE=1
PY="${PYTHON:-python3}"
STEPS="$ALL_STEPS"; STATE=""; CONFIG="$BENCH/configs/paper.json"; DRY=0; REHEARSAL=0
while [ $# -gt 0 ]; do
  case "$1" in
    --steps) STEPS="$2"; shift 2 ;;
    --state) STATE="$2"; shift 2 ;;
    --config) CONFIG="$2"; shift 2 ;;
    --dry-run) DRY=1; shift ;;
    --rehearsal) REHEARSAL=1; shift ;;
    -h|--help) sed -n '2,26p' "$0"; exit 0 ;;
    *) die "unknown argument $1" ;;
  esac
done
STATE="${STATE:-$BENCH_WORK/paper-run}"
[ -f "$CONFIG" ] || die "no config $CONFIG"
CONFIG="$(cd "$(dirname "$CONFIG")" && pwd)/$(basename "$CONFIG")"
for s in ${STEPS//,/ }; do
  case ",$ALL_STEPS," in *",$s,"*) ;; *) die "unknown step $s (steps: $ALL_STEPS)" ;; esac
done
if [ "$REHEARSAL" = 1 ]; then
  [ "$CONFIG" != "$BENCH/configs/paper.json" ] || die "--rehearsal is for tests: not with configs/paper.json"
  LOCK="$STATE/TIMING.lock"
else
  LOCK="$REAL_LOCK"
fi
[ "$DRY" = 1 ] || [ ! -e "$REAL_LOCK" ] || die "$REAL_LOCK exists (a timed run is going on): not starting"

# prints a command; runs it unless --dry-run
run() { printf '+ '; printf '%q ' "$@"; printf '\n'; [ "$DRY" = 1 ] || "$@"; }

GIT=(git -c "safe.directory=$ROOT" -C "$ROOT")
final_commit() { "$PY" -c "import json;print(json.load(open('$BENCH_WORK/build/final/bench-build.json'))['commit'])"; }

# ------------------------------------------------------------------ state
record() { # key value: remembered on the first start, compared on every later one
  local file="$STATE/$1"
  if [ -f "$file" ]; then
    [ "$(cat "$file")" = "$2" ] || die "$1 was '$(cat "$file")' when $STATE was started, now '$2': use another --state"
  else
    echo "$2" > "$file"
  fi
}
harness_hash() { # of what builds, generates, checks and measures; not of the analysis and the other experiments
  (cd "$BENCH" && find build.sh gen_traces.py check_correctness.py run.py lib micro instrumentation workloads \
      configs/configs.json configs/builds.json -type f ! -name '*.md' ! -name '*.pyc' -print0 | LC_ALL=C sort -z |
    xargs -0 sha256sum | sha256sum | cut -c1-16)
}
if [ "$DRY" = 0 ]; then
  mkdir -p "$STATE/done" "$STATE/results"
  record harness "$(harness_hash)"
  record config "$CONFIG $(sha256sum "$CONFIG" | cut -d' ' -f1)"
  record rehearsal "$REHEARSAL"
  [ -z "$("${GIT[@]}" status --porcelain bench)" ] || echo "WARNING: bench/ has uncommitted changes"
fi

done_dir() { cat "$STATE/done/$1"; }
skip_if_done() { # step
  [ -f "$STATE/done/$1" ] || return 1
  local d; d="$(done_dir "$1")"
  [ -e "$d" ] || die "step $1 is marked done but $d is gone"
  echo "step $1: skipped, done before: $d"
}
mark() { [ "$DRY" = 1 ] || echo "$2" > "$STATE/done/$1"; }

# ------------------------------------------------------------------ timed steps
free_gb() {
  local drive="$BENCH_WORK"
  [ -d /mnt/c ] && grep -qi microsoft /proc/version && drive=/mnt/c
  df -B1 --output=avail "$drive" | tail -1 | awk '{printf "%d", $1 / 1e9}'
}
busy() { # prints what makes the machine busy, nothing if it is idle
  awk '$1 >= 1.0 {print "load average " $1}' /proc/loadavg
  # the second sample of top: CPU use now, not over the life of a process
  top -b -n 2 -d 2 -w 200 | awk '/^top -/ {n++} n == 2 && $1 ~ /^[0-9]+$/ && $9 > 20 && $12 != "top" {print "process " $1 " " $12 " at " $9 "% CPU"}'
}
release_lock() {
  if [ -f "$LOCK" ] && [ "$(cat "$LOCK")" = "$$" ]; then rm "$LOCK"; fi  # only the one this process made
}
take_lock() {
  if [ "$DRY" = 1 ]; then echo "+ take $LOCK (after checking: machine idle, ${MIN_FREE_GB} GB free)"; return; fi
  [ ! -e "$REAL_LOCK" ] || die "$REAL_LOCK exists: not starting a timed step"
  [ "$(free_gb)" -ge "$MIN_FREE_GB" ] || die "only $(free_gb) GB free, $MIN_FREE_GB GB are required"
  if [ "$REHEARSAL" = 1 ]; then
    echo "REHEARSAL: not checking whether the machine is idle"
  else
    local waited=0 why
    while why="$(busy)"; [ -n "$why" ]; do
      [ "$waited" -lt "${PAPER_WAIT:-900}" ] || die "the machine is busy, not timing:"$'\n'"$why"
      echo "waiting for an idle machine: $(echo "$why" | tr '\n' ';')"
      sleep 30; waited=$((waited + 30))
    done
  fi
  mkdir -p "$(dirname "$LOCK")"
  (set -C; echo "$$" > "$LOCK") || die "cannot create $LOCK: somebody else holds it"
  trap release_lock EXIT
  trap 'exit 130' INT TERM
}

# ------------------------------------------------------------------ steps
step_build() {
  run bash "$BENCH/build.sh" --builds "$BUILDS"
  mark build "$BENCH_WORK/build"
}

step_traces() {
  local atlahs="${BENCH_ATLAHS:-$BENCH_WORK/atlahs}"
  if grep -q '"atlahs:' "$CONFIG" && [ ! -d "$atlahs" ]; then
    die "the ATLAHS traces are not in $atlahs: run bash bench/atlahs/fetch.sh (or set BENCH_ATLAHS)"
  fi
  export BENCH_ATLAHS="$atlahs"
  # The GOAL text of stencil3d with 1e8 operations is not kept (8 GB): if the manifest has the trace
  # but not its version-4 file of this build, make that file through a pipe.
  local big=stencil3d-p64-n1e8-inferred
  if [ "$DRY" = 1 ]; then
    echo "+ (if $big lacks the version-4 file of this build) $PY $BENCH/lib/pipe_final.py --trace $big"
  elif grep -qE '100000000(\.0)?\b|1e8' "$CONFIG" && "$PY" -c "
import json, sys
e = json.load(open('$BENCH_TRACES/manifest.json'))['traces'].get('$big') if __import__('os').path.exists('$BENCH_TRACES/manifest.json') else None
sys.exit(0 if e and e.get('status') == 'ok' and e.get('final_commit') != '$(final_commit)' else 1)"; then
    run "$PY" "$BENCH/lib/pipe_final.py" --trace "$big" --min-free-gb "$MIN_FREE_GB"
  fi
  run "$PY" "$BENCH/gen_traces.py" --config "$CONFIG" --min-free-gb "$MIN_FREE_GB"
  mark traces "$BENCH_TRACES"
}

step_gate() {
  local out="$STATE/results/gate"
  run "$PY" "$BENCH/check_correctness.py" --config "$CONFIG" --out "$out"
  mark gate "$out"
}

step_sizes() {
  local out="$STATE/results/sizes" script config="$CONFIG"
  # the 29 traces; paper.json adds more sizes of one stencil for the break-even point, which would count twice in totals
  [ "$CONFIG" != "$BENCH/configs/paper.json" ] || config="$BENCH/configs/dsc.json"
  for script in size_breakdown entropy extremes distances aligned_records compressibility; do
    if [ "$DRY" = 0 ] && skip_if_done "sizes-$script"; then continue; fi
    local extra=(); [ "$script" = compressibility ] && extra=(--jobs 4)
    run "$PY" "$BENCH/formats/$script.py" ${SIZES_ARGS:---config "$config"} "${extra[@]}" --out "$out"
    mark "sizes-$script" "$out"
  done
  mark sizes "$out"
}

step_campaign() {
  export BENCH_RESULTS="$STATE/results/campaign"
  local previous=()
  if [ -d "$BENCH_RESULTS/raw" ]; then mapfile -t previous < <(find "$BENCH_RESULTS/raw" -mindepth 1 -maxdepth 1 -type d); fi
  [ "${#previous[@]}" -le 1 ] || die "several campaigns in $BENCH_RESULTS/raw: which one to resume?"
  # the report of step gate; without that step run.py checks everything itself
  local gate=()
  if [ "$DRY" = 1 ] || [ -f "$STATE/done/gate" ]; then gate=(--correctness "$STATE/results/gate/correctness.json"); fi
  take_lock
  if [ "${#previous[@]}" = 1 ]; then
    run "$PY" "$BENCH/run.py" --config "$CONFIG" "${gate[@]}" --resume "${previous[0]}"
  else
    run "$PY" "$BENCH/run.py" --config "$CONFIG" "${gate[@]}"
  fi
  release_lock
  unset BENCH_RESULTS
  if [ "$DRY" = 0 ]; then
    mark campaign "$(find "$STATE/results/campaign/raw" -mindepth 1 -maxdepth 1 -type d)"
  fi
}

step_compressed() {
  local out="$STATE/results/compressed"
  local zstd="$HOME/lgs-bench/zstd-src"
  [ "$DRY" = 1 ] || [ -d "$zstd" ] || die "no zstd sources: git clone --depth 1 --branch v1.5.5 https://github.com/facebook/zstd.git $zstd"
  take_lock
  if [ "$DRY" = 1 ] || ! skip_if_done compressed-simulate; then
    run "$PY" "$BENCH/formats/simulate_compressed.py" ${COMPRESSED_ARGS:-$COMPRESSED_TRACES --modes one,parallel} --out "$out"
    mark compressed-simulate "$out"
  fi
  # eight simulations in a row on one decompressed file; on all traces and variants it would take 6 hours
  if [ "$DRY" = 1 ] || ! skip_if_done compressed-sweep; then
    run "$PY" "$BENCH/formats/simulate_compressed.py" ${SWEEP_ARGS:-atlahs_llama7b_16_rt-p4-n5.32423e6-inferred --modes sweep --states warm --dests shm} --out "$out"
    mark compressed-sweep "$out"
  fi
  if [ "$DRY" = 1 ] || ! skip_if_done compressed-seekable; then
    run "$PY" "$BENCH/formats/seekable_bench.py" ${SEEKABLE_ARGS:-$COMPRESSED_TRACES --convert-v4} --out "$out"
    mark compressed-seekable "$out"
  fi
  if [ "$DRY" = 1 ] || ! skip_if_done compressed-throughput; then
    # two recorded traces: zstd -19 and xz take hours on all of them
    run "$PY" "$BENCH/formats/compressibility.py" --throughput \
        ${THROUGHPUT_ARGS:-atlahs_openmx_32-p32-n1.38822e6-inferred atlahs_llama7b_16_rt-p4-n5.32423e6-inferred} --out "$out"
    mark compressed-throughput "$out"
  fi
  release_lock
  mark compressed "$out"
}

step_formats() {
  local out="$STATE/results/formats" env="${FORMATS_ENV:-$HOME/e8-env}" otf2="${OTF2_ENV:-$HOME/lgs-bench/formats-env}"
  local python="${FORMATS_PYTHON:-$PY}"
  if [ "$DRY" = 0 ]; then
    PYTHONPATH="$env/site:$otf2/site" "$python" -c 'import numpy, pyarrow, h5py' ||
      die "$python has no numpy, pyarrow or h5py: see bench/formats/README.md"
    [ -x "$otf2/goal_to_otf2" ] || die "no $otf2/goal_to_otf2: see bench/formats/README.md"
  fi
  take_lock
  PYTHONPATH="$env/site:$otf2/site" LD_LIBRARY_PATH="$otf2/otf2/usr/lib/x86_64-linux-gnu" \
    run "$python" "$BENCH/formats/formats_access.py" ${FORMATS_ARGS:-$FORMATS_TRACES --convert-v4 --orders topo,random --long-records 1000000000 \
        --caches all --variants arrow,arrow-zstd-64k,parquet-64k,parquet-zstd-64k,hdf5-gzip-64k,chakra} \
        --otf2 "$otf2/goal_to_otf2" --env "$env" --out "$out"
  release_lock
  mark formats "$out"
}

step_events() {
  local out="$STATE/results/events"
  run bash "$BENCH/lgs_bugs/count_events.sh" ${EVENTS_ARGS:-} --out "$out"
  mark events "$out"
}

step_atlahs() {
  local out="$STATE/results/atlahs"
  run bash "$BENCH/atlahs/htsim_compare.sh"
  run "$PY" "$BENCH/atlahs/htsim_compare.py" run --results "$out" ${ATLAHS_ARGS:-}
  run "$PY" "$BENCH/atlahs/htsim_compare.py" summary --results "$out"
  mark atlahs "$out"
}

next_dir() { local i=1; while [ -e "$1-$i" ]; do i=$((i + 1)); done; echo "$1-$i"; }

step_analyse() { # cheap: always done again, each time into new directories
  local tables figures campaign="<campaign>" failed=0
  if [ "$DRY" = 0 ]; then
    [ -f "$STATE/done/campaign" ] || die "no finished campaign in $STATE"
    campaign="$(done_dir campaign)"
  fi
  tables="$(next_dir "$STATE/results/analyse")"
  figures="$(next_dir "$STATE/results/figures")"
  BENCH_RESULTS="$tables" run "$PY" "$BENCH/analyze.py" "$campaign" --out-name paper || failed=1
  run "$PY" "$BENCH/paper/figures.py" --campaign "$campaign" --events "$STATE/results/events" \
      --sizes "$STATE/results/sizes" --atlahs "$STATE/results/atlahs" --formats "$STATE/results/formats" --preview --out "$figures" || failed=1
  run "$PY" "$BENCH/paper/check_claims.py" --raw "$STATE/results" \
      --tex "${PAPER_TEX:-$ROOT/report/final-report/course_report.tex}" || failed=1
  return "$failed"
}

# bash reads a script while it runs it: in braces and with exit at the end, an edit during a run cannot reach it
{
FAILED=""
for s in ${STEPS//,/ }; do
  echo "=== step $s"
  if [ "$DRY" = 0 ]; then
    if [ "$s" != analyse ] && skip_if_done "$s"; then continue; fi
    if [ "$s" != build ] && [ "$s" != atlahs ]; then
      record final_commit "$(final_commit)"
    fi
  fi
  case "$s" in
    # analyse reports missing items: the steps after it still run
    analyse) "step_$s" || FAILED="$FAILED $s" ;;
    *) "step_$s" ;;
  esac
done
[ -z "$FAILED" ] || die "failed steps:$FAILED"
echo "done; state and results in $STATE"
exit 0
}
