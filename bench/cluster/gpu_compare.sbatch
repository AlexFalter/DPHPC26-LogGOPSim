#!/bin/bash
# The same GPU experiments on any GPU type of the ETH D-INFK student cluster (GTX 1080 Ti, RTX 2080
# Ti, RTX 5060 Ti, GB10), so that the results compare across GPUs. Submit with
# bench/cluster/submit_gpu_compare.sh ACCOUNT GPU, or directly:
#   sbatch -A <course-tag> --gpus 5060ti:1 -t 3:00:00 bench/cluster/gpu_compare.sbatch
# Also runs outside Slurm on a machine with CUDA: bash bench/cluster/gpu_compare.sbatch
#
# Traces: 3D stencil (64 ranks, 1e7 operations), ATLAHS Llama 7B on 16 GPUs (5.3e6) and ATLAHS
# MoE 8x8B on 64 GPUs (1.1e7). Phases (PHASES=comma-separated subset, default all):
#   env       machine, GPU, PCIe link, driver and toolkit versions
#   build     main's txt2bin, the branch's (feature/disk-scan-conversion, CUDA scan), a copy of the
#             branch with our GPU passes (bench/gpu/gpu_write) and gpu_decode_bench
#   traces    the three traces and their reference files
#   identity  our GPU passes write the same bytes as the branch on this GPU, also in batches
#   convert   whole conversions: main, branch (CPU scan), branch (GPU scan), all passes on the GPU;
#             wall time and peak memory (bench/gpu/convert_large.py)
#   profile   where each conversion's time goes: CUDA start, copies, kernels, passes
#             (bench/gpu/profile_scan.py), with one thread and with all the job's CPUs
#   decode    reading and writing the binary file on the GPU (gpu_decode_bench): copy, pinned,
#             mapped and (GB10) direct access
#   sweep     one recorded simulation replayed for 1,024 latencies on the GPU and on the job's CPUs
#             (bench/gpu/latency_sweep), with LogGOPSim itself at 6 settings as the check
#
# Builds and traces are kept in $CACHE (default /scratch/users/$USER/lgs-gpu, else $TMPDIR), so
# only the first job per GPU type builds and only the first job overall makes the traces (~4 GB).
# Everything measured runs from the node's local disk. Results: bench/results/gpu-compare/<gpu>-<job>/.
#SBATCH --job-name=lgs-gpu
#SBATCH --output=lgs-gpu-%j.out
set -euo pipefail

REPO="${REPO:-${SLURM_SUBMIT_DIR:-$(pwd)}}"
cd "$REPO"
[ -f bench/gpu/gpu_write/apply.py ] || { echo "ERROR: run from the root of the cuda-experiments checkout" >&2; exit 1; }
PHASES="${PHASES:-all}"
[ "$PHASES" = all ] && PHASES="env,build,traces,identity,convert,profile,decode,sweep"
REPS="${REPS:-5}"
has() { case ",$PHASES," in *",$1,"*) return 0 ;; *) return 1 ;; esac; }
log() { echo "== $(date +%H:%M:%S) $*"; }

# ---------------------------------------------------------------- CUDA: one toolkit for every GPU
# 12.9 is the last version for the GTX 1080 Ti and knows the RTX 5060 Ti and the GB10.
if [ -f /etc/profile.d/modules.sh ]; then
  set +eu; . /etc/profile.d/modules.sh
  for m in ${CUDA_MODULE:-cuda/12.9 cuda/12.9.0 cuda}; do module add "$m" 2>/dev/null && command -v nvcc >/dev/null && break; done
  set -eu
fi
if ! command -v nvcc >/dev/null; then
  for d in "${CUDA_HOME:-}" /usr/local/cuda; do [ -n "$d" ] && [ -x "$d/bin/nvcc" ] && export PATH="$d/bin:$PATH" && break; done
fi
command -v nvcc >/dev/null || { echo "ERROR: no nvcc; set CUDA_MODULE (module avail cuda)" >&2; exit 1; }
CUDA_ROOT="$(cd "$(dirname "$(readlink -f "$(command -v nvcc)")")/.." && pwd)"
# The run-time compiler opens a second library (libnvrtc-builtins) by name: without this path, every
# kernel of gpu_decode_bench failed to compile on the 2080 Ti and 5060 Ti nodes (jobs 15789 and 15790).
export LD_LIBRARY_PATH="$CUDA_ROOT/lib64${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
ls "$CUDA_ROOT"/lib64/libnvrtc-builtins.so* >/dev/null 2>&1 || echo "WARNING: no libnvrtc-builtins in $CUDA_ROOT/lib64: decode will fail" >&2

smi() { nvidia-smi -i 0 --query-gpu="$1" --format=csv,noheader,nounits 2>/dev/null | head -1 | sed 's/^ *//; s/ *$//'; }
GPU_NAME="$(smi name)"
[ -n "$GPU_NAME" ] || { echo "ERROR: no NVIDIA GPU visible" >&2; exit 1; }
GPU="$(echo "$GPU_NAME" | sed -E 's/NVIDIA|GeForce|GTX|RTX//g' | tr -d ' ' | tr '[:upper:]' '[:lower:]')"
SM="$(smi compute_cap | tr -d .)"   # 6.1 -> 61; explicit, as CMake's "native" needs a recent CMake
CPUS="${SLURM_CPUS_PER_TASK:-$(nproc)}"
[ "$CPUS" -gt "$(nproc)" ] && CPUS="$(nproc)"
THREADS="${THREADS:-$CPUS}"

LOCAL="${TMPDIR:-/tmp}/lgs-gpu-${SLURM_JOB_ID:-$$}"
if [ -z "${CACHE:-}" ]; then
  CACHE="/scratch/users/$(id -un)/lgs-gpu"
  mkdir -p "$CACHE" 2>/dev/null && [ -w "$CACHE" ] || CACHE="$LOCAL/cache"
fi
OUT="$REPO/bench/results/gpu-compare/$GPU-${SLURM_JOB_ID:-local}"
mkdir -p "$LOCAL/tmp" "$CACHE/traces" "$OUT"
trap 'rm -rf "${LOCAL:?}"' EXIT
export LOGGOPSIM_GPU_CACHE="$LOCAL/gpu-cache"
# The GB10's GPU can only allocate memory that Linux is not using, so empty the page cache first.
[ -x /usr/bin/drop-caches ] && { /usr/bin/drop-caches || true; }

if has env; then
  { echo "gpu $GPU_NAME (sm_$SM), $CPUS CPUs, host $(hostname), job ${SLURM_JOB_ID:-local}"
    echo "commit $(git rev-parse --short HEAD 2>/dev/null), branch $(git rev-parse --short origin/feature/disk-scan-conversion 2>/dev/null)"
    echo "CUDA $CUDA_ROOT: $(ls "$CUDA_ROOT"/lib64/libnvrtc-builtins.so* 2>/dev/null | tail -1)"
    nvcc --version | tail -2; g++ --version | head -1; cmake --version | head -1 || true
    lscpu | grep -E 'Architecture|Model name|^CPU\(s\)|MHz|NUMA' || true
    free -g | head -2; df -h "$LOCAL" "$CACHE" || true; nvidia-smi; } > "$OUT/machine.txt" 2>&1 || true
  python3 - "$OUT/gpu.json" "$GPU" "$GPU_NAME" "$SM" "$CPUS" <<'PY'
import json, platform, subprocess, sys
out, gpu, name, sm, cpus = sys.argv[1:]
fields = ["driver_version", "memory.total", "pcie.link.gen.max", "pcie.link.width.max", "pcie.link.gen.gpumax",
          "pcie.link.gen.hostmax", "power.limit", "clocks.max.sm", "clocks.max.memory", "persistence_mode"]
info = {"gpu": gpu, "name": name, "sm": sm, "cpus": int(cpus), "host": platform.node(), "machine": platform.machine()}
for f in fields:  # one by one: an unknown or unsupported field must not lose the others
    r = subprocess.run(["nvidia-smi", "-i", "0", f"--query-gpu={f}", "--format=csv,noheader,nounits"], capture_output=True, text=True)
    info[f] = r.stdout.strip() if r.returncode == 0 else None
info["nvcc"] = subprocess.run(["nvcc", "--version"], capture_output=True, text=True).stdout.strip().splitlines()[-1]
cpu = [l.split(":", 1)[1].strip() for l in subprocess.run(["lscpu"], capture_output=True, text=True).stdout.splitlines() if l.startswith("Model name")]
info["cpu"] = " + ".join(cpu)
json.dump(info, open(out, "w"), indent=1)
PY
  cat "$OUT/machine.txt"
fi

# ---------------------------------------------------------------- build (cached per GPU type and commit)
MAIN_REF="$(git rev-parse --verify -q 'origin/master^{commit}')" && DSC_REF="$(git rev-parse --verify -q 'origin/feature/disk-scan-conversion^{commit}')" || {
  echo "ERROR: git fetch origin master feature/disk-scan-conversion first" >&2; exit 1; }
# Our sources as they are in the checkout, committed or not.
OURS="$(cat bench/gpu/gpu_write/apply.py bench/gpu/gpu_write/GpuWritePass.* bench/gpu/gpu_write/BatchScan.* bench/gpu/scan_marks.py \
        bench/gpu/gpu_decode_bench.cpp src/reading/decoding/gpu/* \
        bench/gpu/latency_sweep/*.cpp bench/gpu/latency_sweep/*.hpp bench/gpu/latency_sweep/*.cu bench/gpu/latency_sweep/{apply_recorder.py,build.sh} | sha256sum | cut -c1-10)"
BIN="$CACHE/bin/$(uname -m)-sm$SM-${MAIN_REF:0:7}-${DSC_REF:0:7}-$OURS"

source bench/cluster/toolchain.sh  # toolchain(); TOOLCHAIN=tools|conda forces a case
quietly() { local f="$OUT/$1.log"; shift; "$@" > "$f" 2>&1 || { tail -40 "$f" >&2; echo "ERROR: $* (log: $f)" >&2; return 1; }; rm -f "$f"; }

if has build && [ ! -f "$BIN/.complete" ]; then
  toolchain
  log "build for sm_$SM with $CPUS CPUs (kept in $BIN)"
  S="$LOCAL/src"; B="$LOCAL/build"; mkdir -p "$S/main" "$S/dsc" "$B" "$BIN"
  git archive "$MAIN_REF" | tar -x -C "$S/main"
  git archive "$DSC_REF" | tar -x -C "$S/dsc"
  cp -r "$S/dsc" "$S/ours"
  python3 bench/gpu/gpu_write/apply.py "$S/ours"
  ninja=(); command -v ninja >/dev/null && ninja=(-G Ninja)
  common=("${ninja[@]}" -DBUILD_TESTING=OFF -DLOGGOPSIM_BUILD_BENCHMARKS=OFF -DBUILD_ATLAHS=OFF -DLOGGOPSIM_WITH_LLVM=OFF
          -DCMAKE_DISABLE_FIND_PACKAGE_Clang=ON)
  [ -n "${GRAPHVIZ_ROOT:-}" ] && common+=("-DGRAPHVIZ_ROOT=$GRAPHVIZ_ROOT")
  cuda=(-DLOGGOPSIM_GPU_SCAN=CUDA "-DCMAKE_CUDA_COMPILER=$(command -v nvcc)" "-DCMAKE_CUDA_ARCHITECTURES=$SM")
  quietly build-main-configure cmake -S "$S/main/src" -B "$B/main" "${common[@]}"
  quietly build-main cmake --build "$B/main" --target txt2bin -j "$CPUS"
  for b in dsc ours; do
    quietly "build-$b-configure" cmake -S "$S/$b/src" -B "$B/$b" "${common[@]}" "${cuda[@]}"
    quietly "build-$b" cmake --build "$B/$b" --target txt2bin -j "$CPUS"
  done
  quietly build-decode-configure cmake -S "$REPO/src" -B "$B/decode" "${common[@]}" -DLOGGOPSIM_BUILD_CUDA=ON "-DCUDAToolkit_ROOT=$CUDA_ROOT"
  quietly build-decode cmake --build "$B/decode" --target gpu_decode_bench -j "$CPUS"
  for b in main dsc ours; do cp "$(find "$B/$b" -name txt2bin -type f -perm -u+x | head -1)" "$BIN/txt2bin-$b"; done
  cp "$(find "$B/decode" -name gpu_decode_bench -type f -perm -u+x | head -1)" "$BIN/"
  # Only the sweep phase needs these two, so a failure here must not cost the other measurements, as it
  # did on the GB10: its CUDA 13.5 no longer had a property that ReplayGpu.cu used.
  CUDA_ARCH="sm_$SM" CUDA_HOME="$CUDA_ROOT" quietly build-sweep bash bench/gpu/latency_sweep/build.sh "$B/sweep" --recorder "$S/main" &&
    cp "$B/sweep/latency_sweep" "$B/sweep/LogGOPSim-record" "$BIN/" || echo "WARNING: the latency sweep did not build, its phase will be skipped" >&2
  rm -rf "$S" "$B"
  touch "$BIN/.complete"
  log "build done"
elif has build; then
  log "build: cached in $BIN"
fi
[ -f "$BIN/.complete" ] || { echo "nothing built yet (PHASES must include build the first time)"; exit 0; }
# Binaries linked against the conda toolchain need its libraries at run time too.
if ! "$BIN/txt2bin-dsc" --help >/dev/null 2>&1; then toolchain; fi
mkdir -p "$LOCAL/bin"; cp "$BIN"/txt2bin-* "$BIN/gpu_decode_bench" "$LOCAL/bin/"
[ -x "$BIN/LogGOPSim-record" ] && cp "$BIN"/{latency_sweep,LogGOPSim-record} "$LOCAL/bin/"

# ---------------------------------------------------------------- traces (cached, then copied to the local disk)
NAMES=(stencil3d-p64-n1e7 llama7b_16_rt moe8x8b_64_rt)
if has traces; then
  C="$CACHE/traces"
  if [ ! -s "$C/stencil3d-p64-n1e7.goal" ]; then
    log "generate the stencil trace"
    python3 bench/workloads/goalgen.py stencil3d --ranks 64 --records 1e7 --jobs "$CPUS" -o "$LOCAL/tmp/s.goal" > /dev/null
    mv "$LOCAL/tmp/s.goal" "$C/stencil3d-p64-n1e7.goal"
  fi
  if [ ! -s "$C/moe8x8b_64_rt.goal" ] || [ ! -s "$C/llama7b_16_rt.goal" ]; then
    log "fetch the ATLAHS Llama and MoE traces (1.2 GB)"
    had=""; for n in llama7b_16 moe8x8b_64; do [ -e "$C/$n.goal" ] && had="$had $n"; done
    BENCH_ATLAHS="$C" bash bench/atlahs/fetch.sh --only llama7b_16,moe8x8b_64
    for n in llama7b_16 moe8x8b_64; do case " $had " in *" $n "*) ;; *) rm -f "$C/$n.goal" ;; esac; done  # only what was fetched now
  fi
  for n in "${NAMES[@]}"; do  # reference files: the branch's and main's CPU output
    [ -s "$C/$n.dsc.bin" ] && [ -s "$C/$n.sd.bin" ] && continue
    log "reference files of $n"
    if [ ! -e "$C/$n.dsc.bin" ]; then
      "$LOCAL/bin/txt2bin-dsc" -i "$C/$n.goal" -o "$LOCAL/tmp/r" --read scan-cpu --threads "$CPUS" > /dev/null
      mv "$LOCAL/tmp/r" "$C/$n.dsc.bin"
    fi
    if [ ! -e "$C/$n.sd.bin" ]; then
      "$LOCAL/bin/txt2bin-main" -i "$C/$n.goal" -o "$LOCAL/tmp/r" --format self-describing --threads "$CPUS" > /dev/null
      mv "$LOCAL/tmp/r" "$C/$n.sd.bin"
    fi
  done
  # The same bytes on every machine (x86 and aarch64, every GPU): compare with the local campaign.
  (cd "$C" && sha256sum -c "$REPO/bench/cluster/gpu_compare.sha256") > "$OUT/traces-sha256.txt" 2>&1 || \
    echo "WARNING: trace files differ from bench/cluster/gpu_compare.sha256, see traces-sha256.txt" >&2
fi
T="$LOCAL/traces"; mkdir -p "$T"
traces=()
for n in "${NAMES[@]}"; do
  [ -s "$CACHE/traces/$n.goal" ] || continue
  cp "$CACHE/traces/$n".{goal,dsc.bin,sd.bin} "$T/"; traces+=(--trace "$T/$n.goal")
done
[ ${#traces[@]} -gt 0 ] || { echo "no traces yet (PHASES must include traces the first time)"; exit 0; }

# ---------------------------------------------------------------- measurements
if has identity; then
  log "byte identity of the GPU passes on this GPU"
  : > "$OUT/identity.txt"
  for n in "${NAMES[@]}"; do
    for mode in off 1 all resident batched batched-64MiB; do
      env=(); [ "$mode" != off ] && env=(TXT2BIN_GPU_WRITE="${mode%-*}")
      [ "$mode" = batched-64MiB ] && env+=(TXT2BIN_GPU_BATCH=64)
      if env "${env[@]}" "$LOCAL/bin/txt2bin-ours" -i "$T/$n.goal" -o "$LOCAL/tmp/i" --read scan-gpu --threads "$THREADS" > "$LOCAL/tmp/log" 2>&1 \
         && cmp -s "$LOCAL/tmp/i" "$T/$n.dsc.bin" && ! grep -qi warning "$LOCAL/tmp/log"
      then echo "ok   $n scan-gpu $mode"; else echo "FAIL $n scan-gpu $mode: $(tail -1 "$LOCAL/tmp/log")"; fi >> "$OUT/identity.txt"
    done
  done
  rm -f "$LOCAL/tmp/i"; cat "$OUT/identity.txt"
fi

if has convert; then
  log "whole conversions with $THREADS threads"
  python3 bench/gpu/convert_large.py --main "$LOCAL/bin/txt2bin-main" --dsc "$LOCAL/bin/txt2bin-dsc" --dsc-gpu "$LOCAL/bin/txt2bin-ours" \
    "${traces[@]}" --threads "$THREADS" --reps "$REPS" --tools main-sd,dsc-auto,dsc-scan-gpu,dsc-gpu-resident \
    --tmp "$LOCAL/tmp" --out "$OUT/convert.jsonl" > "$OUT/convert.md" 2> "$OUT/convert.err" || \
    { echo "WARNING: convert failed (convert.err)" >&2; tail -5 "$OUT/convert.err" >&2; }
fi

if has profile; then
  log "profile of the conversions"
  t="1,$THREADS"; [ "$THREADS" = 1 ] && t=1
  python3 bench/gpu/profile_scan.py --txt2bin "$LOCAL/bin/txt2bin-ours" "${traces[@]}" --read scan-cpu,scan-gpu,scan-gpu+gr,scan-gpu+gr+t \
    --threads "$t" --reps "$REPS" --work "$LOCAL/tmp" --out "$OUT/profile.jsonl" > "$OUT/profile.md" 2> "$OUT/profile.err" || \
    { echo "WARNING: profile failed (profile.err)" >&2; tail -5 "$OUT/profile.err" >&2; }
fi

if has decode; then
  log "decode and encode on the GPU"
  D="$LOCAL/bin/gpu_decode_bench"
  for n in "${NAMES[@]}"; do
    f="$T/$n.sd.bin"
    for transfer in copy pinned mapped direct; do
      for kernel in specialized generic; do
        "$D" --trace "$f" --kernel "$kernel" --transfer "$transfer" --reps 20 --warmup 2 --validate >> "$OUT/decode.jsonl" 2>> "$OUT/decode.err" || \
          echo "not available: $n $transfer $kernel" >> "$OUT/decode.err"
      done
    done
    "$D" --trace "$f" --encode --reps 10 --warmup 1 >> "$OUT/encode.jsonl" 2>> "$OUT/decode.err" || echo "failed: encode $n" >> "$OUT/decode.err"
    "$D" --trace "$f" --reps 1 --warmup 0 --cpu-check >> "$OUT/cpu-check.jsonl" 2>> "$OUT/decode.err" || echo "failed: cpu-check $n" >> "$OUT/decode.err"
  done
fi

if has sweep && [ ! -x "$LOCAL/bin/LogGOPSim-record" ]; then
  echo "WARNING: no latency sweep, it did not build" >&2
elif has sweep; then
  log "latency sweep with $CPUS CPU threads"
  sweep=()
  for n in stencil3d-p64-n1e7 llama7b_16_rt; do [ -s "$T/$n.sd.bin" ] && sweep+=("$T/$n.sd.bin"); done  # one MoE simulation takes minutes
  OMP_NUM_THREADS="$CPUS" python3 bench/gpu/latency_sweep/evaluate.py --bin "$LOCAL/bin" --out "$OUT/latency-sweep" --work "$LOCAL/tmp" \
    --few --jobs "$(( (CPUS + 1) / 2 ))" "${sweep[@]}" > "$OUT/latency-sweep.log" 2>&1 || \
    { echo "WARNING: latency sweep failed (latency-sweep.log)" >&2; tail -5 "$OUT/latency-sweep.log" >&2; }
fi
log "done: $OUT"
