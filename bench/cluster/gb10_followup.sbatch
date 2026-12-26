#!/bin/bash
# GPU follow-ups on the GB10 node of the ETH D-INFK student cluster (bench/gpu/README.md, "GB10").
# Submit with bench/cluster/submit_gb10_followup.sh ACCOUNT [PHASES], or directly:
#   sbatch -A <course-tag> --gpus gb10:1 --time 23:55:00 \
#          --export=ALL,PHASES=all bench/cluster/gb10_followup.sbatch
#
# The GB10's CPU and GPU share one coherent LPDDR5x memory, so this job answers what the local
# RTX 2080 (PCIe 3.0) could not:
#   profile   where feature/disk-scan-conversion's --read scan-gpu spends its time when copying the
#             text costs no PCIe transfer (bench/gpu/profile_scan.py on a copy of the branch patched
#             by bench/gpu/gpu_write/apply.py: timing marks + our GPU write/statistics/dictionary
#             passes), how the CPU scan scales on 1, 4, 10 and 20 cores, and what the GPU passes save
#   large     main vs the branch on the ATLAHS recordings the branch's report could not convert
#             (Grok 256, Llama 7B 128: 64-bit tags, renumbered) and Grok 512 (16 GiB of text, more
#             than a quarter of RAM in columns, so the default scans to disk), warm and cold cache
#             (bench/gpu/convert_large.py)
#   gpu       our GPU decoder and packer (bench/gpu/gpu_decode_bench) reading the file in place
#             (--transfer direct) vs copying it, on 1e7-1e8 synthetic records and the large traces
#   campaign  the harness campaign bench/configs/dsc-gb10.json (thread scaling of both converters,
#             scan-gpu, parse-once, disk scan; adaptive repetitions with CIs) in the time left
# PHASES: comma-separated subset of env,build,fetch,traces,profile,large,gpu,campaign (default all).
# HUGE=0 skips the 31 GB of huge ATLAHS traces (phase large then has nothing to do).
#
# Heavy files live on the node's local disk ($TMPDIR, deleted at the end); only results (a few MB)
# go to bench/results/gb10/<job id>/ and bench/results/raw/<campaign>/ in the checkout.
#SBATCH --job-name=lgs-gb10-gpu
#SBATCH --output=lgs-gb10-gpu-%j.out
set -euo pipefail
. /etc/profile.d/modules.sh 2>/dev/null || true

REPO="${REPO:-${SLURM_SUBMIT_DIR:-$(pwd)}}"
cd "$REPO"
PHASES="${PHASES:-all}"
[ "$PHASES" = all ] && PHASES="env,build,fetch,traces,profile,large,gpu,campaign"
HUGE="${HUGE:-1}"
LOCAL="${TMPDIR:-/tmp}/lgs-gb10-${SLURM_JOB_ID:-$$}"
mkdir -p "$LOCAL"
export BENCH_WORK="$LOCAL/work" BENCH_SCRATCH="$LOCAL/scratch"
export BENCH_RESULTS="${BENCH_RESULTS:-$REPO/bench/results}"
export BENCH_ATLAHS="$BENCH_WORK/atlahs"
export JOBS="${SLURM_CPUS_PER_TASK:-$(nproc)}"
export LOGGOPSIM_GPU_CACHE="$LOCAL/gpu-cache"
OUT="$BENCH_RESULTS/gb10/${SLURM_JOB_ID:-local-$(date +%Y%m%d-%H%M%S)}"
mkdir -p "$OUT" "$BENCH_SCRATCH"
has() { case ",$PHASES," in *",$1,"*) return 0 ;; *) return 1 ;; esac; }
log() { echo "== $(date -Is) $*"; }

# Toolchain without root (bench/env/setup_env.sh, conda-forge, ~1.5 GB in ~/.lgs-bench-env/aarch64)
# and CUDA (a module if there is one, else /usr/local/cuda).
if [ ! -d "${BENCH_ENV:-$HOME/.lgs-bench-env}/$(uname -m)" ]; then
  log "no toolchain for $(uname -m) yet: creating it (once, ~10 min)"
  bash bench/env/setup_env.sh
fi
source bench/env/activate.sh
for m in ${CUDA_MODULE:-cuda/12.9 cuda/12.9.0 cuda}; do module add "$m" 2>/dev/null && command -v nvcc >/dev/null && break; done || true
# The GPU can only allocate memory that Linux is not using: empty the page cache first.
[ -x /usr/bin/drop-caches ] && { /usr/bin/drop-caches || true; }
for d in "${CUDA_HOME:-}" /usr/local/cuda; do
  if [ -n "$d" ] && [ -x "$d/bin/nvcc" ]; then export CUDA_HOME="$d" PATH="$d/bin:$PATH"; break; fi
done
command -v nvcc >/dev/null || { echo "ERROR: no nvcc (module load cuda? /usr/local/cuda?)" >&2; exit 1; }

if has env; then
  log "job ${SLURM_JOB_ID:-local} on $(hostname) ($(uname -m)), $JOBS cpus, phases $PHASES"
  { nproc; lscpu; free -g; df -h "$LOCAL"; nvidia-smi; nvcc --version
    cat /sys/fs/cgroup$(awk -F: '$1=="0"{print $3}' /proc/self/cgroup)/memory.max 2>/dev/null || true
    git -C "$REPO" log --oneline -1; git -C "$REPO" status --short | head -50; } > "$OUT/machine.txt" 2>&1 || true
  cat "$OUT/machine.txt"
fi

DSC_PROF="$BENCH_WORK/build/dsc-prof/txt2bin"
GPU_BENCH="$BENCH_WORK/cuda-build/gpu/gpu_decode_bench"
if has build; then
  # The builds the campaign needs (base and master too: correctness gate, trace generation), as run_all.sh.
  BUILDS="$(cd bench/lib && python3 -c "
import benchlib, grid
print(','.join(sorted(set(grid.builds_needed(benchlib.load_config('../configs/dsc-gb10.json'), None)) | {'main', 'dsc'})))")"
  log "build $BUILDS (dsc with the GPU scan), as the campaign does"
  bash bench/build.sh --builds "$BUILDS" --jobs "$JOBS"
  log "build the marked copy of dsc with the GPU passes (bench/gpu/gpu_write) for the scan profile"
  for d in "$BENCH_WORK/src/dsc-prof" "$BENCH_WORK/build/dsc-prof"; do
    [ ! -e "$d" ] || { echo "ERROR: $d exists from an earlier job: use a new BENCH_WORK (nothing is removed)" >&2; exit 1; }
  done
  mkdir -p "$BENCH_WORK/src/dsc-prof"
  (cd "$BENCH_WORK/src/dsc" && tar --exclude=./build --exclude=./report --exclude=./.git -cf - .) | (cd "$BENCH_WORK/src/dsc-prof" && tar -xf -)
  python3 bench/gpu/gpu_write/apply.py "$BENCH_WORK/src/dsc-prof"  # also applies scan_marks.py
  python3 - "$BENCH_WORK" <<'EOF'
import json, subprocess, sys
work = sys.argv[1]
args = json.load(open(f"{work}/build/dsc/bench-build.json"))["cmake_args"]
args = args.split() if isinstance(args, str) else list(args)
def moved(arg):  # the same configuration, on the marked copy of the sources, into its own build directory
    if arg == f"{work}/build/dsc":
        return f"{work}/build/dsc-prof"
    if arg.startswith(f"{work}/src/dsc/"):
        return f"{work}/src/dsc-prof/" + arg[len(f"{work}/src/dsc/"):]
    return arg
args = [moved(a) for a in args]
assert f"{work}/build/dsc-prof" in args, args
subprocess.run(["cmake", *args], check=True, stdout=open(f"{work}/build-dsc-prof.configure.log", "w"), stderr=subprocess.STDOUT)
subprocess.run(["cmake", "--build", f"{work}/build/dsc-prof", "--target", "txt2bin", "-j", "8"], check=True,
               stdout=open(f"{work}/build-dsc-prof.build.log", "w"), stderr=subprocess.STDOUT)
EOF
  log "build gpu_decode_bench from this checkout"
  cmake -S "$REPO/src" -B "$BENCH_WORK/cuda-build" -G Ninja -DCMAKE_BUILD_TYPE=Release -DLOGGOPSIM_BUILD_CUDA=ON \
    -DCUDAToolkit_ROOT="$CUDA_HOME" -DLOGGOPSIM_BUILD_BENCHMARKS=OFF -DBUILD_TESTING=OFF -DBUILD_ATLAHS=OFF \
    -DLOGGOPSIM_WITH_LLVM=OFF -DCMAKE_DISABLE_FIND_PACKAGE_Clang=ON \
    -DCMAKE_PROJECT_LogGOPSim_INCLUDE="$REPO/bench/micro/inject.cmake" > "$BENCH_WORK/build-cuda.configure.log" 2>&1
  cmake --build "$BENCH_WORK/cuda-build" --target gpu_decode_bench -j "$JOBS" > "$BENCH_WORK/build-cuda.build.log" 2>&1
  cp "$BENCH_WORK"/build-*.log "$OUT/" 2>/dev/null || true
fi

if has fetch; then
  log "fetch the ATLAHS traces$([ "$HUGE" = 1 ] && echo ' incl. the huge ones')"
  bash bench/atlahs/fetch.sh $([ "$HUGE" = 1 ] && echo --huge)
  cp "$BENCH_ATLAHS/SHA256SUMS" "$OUT/atlahs-SHA256SUMS"
  cp "$BENCH_ATLAHS"/*_rt.json "$OUT/" 2>/dev/null || true
fi

if has traces; then
  log "generate the campaign's traces"
  python3 bench/gen_traces.py --config bench/configs/dsc-gb10.json --jobs "$JOBS" || \
    echo "WARNING: some traces failed (see the manifest)" >&2
  cp "$BENCH_WORK/traces/manifest.json" "$OUT/trace-manifest.json" 2>/dev/null || true
fi

T="$BENCH_WORK/traces"
trace_file() { ls "$T"/$1 2>/dev/null | head -1; }

if has profile; then
  log "profile the branch's scan and our GPU passes (marked build), 1/4/10/20 threads"
  args=()
  for p in 'stencil3d-p64-n1e7-inferred.goal' 'atlahs_llama7b_16_rt-*.goal' 'atlahs_moe8x8b_64_rt-*.goal'; do
    f="$(trace_file "$p")"; [ -n "$f" ] && args+=(--trace "$f")
  done
  bash bench/gpu/gpu_write/check_identity.sh "$DSC_PROF" "$T" "$JOBS" > "$OUT/gpu-passes-identity.txt" 2>&1 || \
    echo "WARNING: the GPU passes wrote a different file (see gpu-passes-identity.txt)" >&2
  python3 bench/gpu/profile_scan.py --txt2bin "$DSC_PROF" "${args[@]}" --read scan-cpu,scan-gpu,scan-gpu+gw,scan-gpu+ga,scan-gpu+gr,scan-gpu+gr+w64,scan-gpu+gr+t,scan-cpu+ga \
    --threads 1,4,10,20 --reps 5 --work "$BENCH_SCRATCH" --out "$OUT/scan-profile.jsonl" > "$OUT/scan-profile.md" \
    2> "$OUT/scan-profile.err" || echo "WARNING: profile failed (see scan-profile.err)" >&2
fi

if has large; then
  args=()
  for n in grok_256_rt llama7b_128_rt grok_512_rt; do [ -s "$BENCH_ATLAHS/$n.goal" ] && args+=(--trace "$BENCH_ATLAHS/$n.goal"); done
  if [ ${#args[@]} -gt 0 ]; then
    log "convert the huge ATLAHS traces, warm and cold cache"
    python3 bench/gpu/convert_large.py --main "$BENCH_WORK/build/main/txt2bin" --dsc "$BENCH_WORK/build/dsc/txt2bin" \
      --dsc-gpu "$DSC_PROF" "${args[@]}" --threads 20 --reps 3 --cold --keep-main-sd \
      --tools main-sd,dsc-auto,dsc-scan-gpu,dsc-parse-once,dsc-auto-m4G,dsc-gpu-write,dsc-gpu-all,dsc-gpu-resident \
      --tmp "$BENCH_SCRATCH/large" --out "$OUT/convert-large.jsonl" > "$OUT/convert-large.md" 2>&1 || \
      echo "WARNING: large conversions failed (see convert-large.md)" >&2
  else
    echo "no huge traces (HUGE=0 or fetch skipped)"
  fi
fi

if has gpu; then
  log "GPU decoder/packer: copy vs direct vs mapped"
  files=()
  for r in 1e7 5e7 1e8; do f="$(trace_file "stencil3d-p64-n$r-inferred.sd.bin")"; [ -n "$f" ] && files+=("$f"); done
  for f in "$T"/atlahs_llama7b_16_rt-*.sd.bin "$T"/atlahs_moe8x8b_64_rt-*.sd.bin "$BENCH_ATLAHS"/*.sd.bin; do
    [ -s "$f" ] && files+=("$f")
  done
  for f in "${files[@]}"; do
    for transfer in copy direct mapped; do
      for kernel in specialized generic; do
        "$GPU_BENCH" --trace "$f" --kernel "$kernel" --transfer "$transfer" --reps 10 --warmup 2 --validate \
          >> "$OUT/gpu-decode.jsonl" 2>> "$OUT/gpu-decode.err" || echo "failed: $f $transfer $kernel" >> "$OUT/gpu-decode.err"
      done
    done
    for transfer in copy direct; do
      "$GPU_BENCH" --trace "$f" --encode --transfer "$transfer" --reps 5 --warmup 1 \
        >> "$OUT/gpu-encode.jsonl" 2>> "$OUT/gpu-encode.err" || echo "failed: encode $f $transfer" >> "$OUT/gpu-encode.err"
    done
    "$GPU_BENCH" --trace "$f" --kernel specialized --transfer copy --reps 1 --warmup 0 --cpu-check \
      >> "$OUT/gpu-cpu-check.jsonl" 2>> "$OUT/gpu-decode.err" || echo "failed: cpu-check $f" >> "$OUT/gpu-decode.err"
  done
fi

if has campaign; then
  # Budget: the job's remaining time (squeue %L: [D-]HH:MM:SS or MM:SS) minus 30 min for the analysis.
  left_h=$(python3 - "$(squeue -h -j "${SLURM_JOB_ID:-0}" -o %L 2>/dev/null || true)" <<'EOF'
import sys
t = sys.argv[1].strip()
days, _, clock = t.rpartition("-")
parts = [int(x) for x in clock.split(":")] if clock and clock[0].isdigit() else [4, 0, 0]
while len(parts) < 3:
    parts.insert(0, 0)
seconds = int(days or 0) * 86400 + parts[0] * 3600 + parts[1] * 60 + parts[2]
print(round(max(0.5, seconds / 3600 - 0.5), 2))
EOF
)
  log "harness campaign dsc-gb10 with a budget of $left_h h"
  python3 bench/run.py --config bench/configs/dsc-gb10.json --budget-hours "$left_h" 2>&1 | tee "$OUT/campaign.log" || true
  CAMP="$(sed -n 's/^campaign //p' "$OUT/campaign.log" | head -1)"
  if [ -n "$CAMP" ] && [ -d "$CAMP" ]; then
    echo "$CAMP" > "$OUT/campaign-dir.txt"
    # Generic tables (convert, convert_scaling) in bench/results/tables/gb10-<job>/.
    python3 bench/analyze.py "$CAMP" --out-name "gb10-${SLURM_JOB_ID:-local}" > "$OUT/analyze.log" 2>&1 || \
      echo "analysis failed (run bench/analyze.py $CAMP by hand)" >&2
  fi
fi
log "done; results in $OUT"
