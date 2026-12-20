#!/bin/bash
#SBATCH --account=dphpc
#SBATCH --time=00:30:00
#SBATCH --gpus=5060ti:1

# Builds txt2bin with the CUDA GPU scan on a GPU node, runs the scan tests and times the
# conversion passes in each way txt2bin reads its input (--read). Submitted by cluster/run.sh, which also
# prepares ~/loggopsim-env (cluster/setup.sh). The RTX 5060 Ti needs CUDA 12.8 or newer.
set -euo pipefail
. /etc/profile.d/modules.sh
module add cuda

environment="$HOME/loggopsim-env"
# Appended, so that the system compilers and Python come first.
export PATH="$PATH:$environment/bin"
build=build-cuda
# The cluster gives a GPU job 3 CPUs.
threads="$(nproc)"

nvidia-smi --query-gpu=name,driver_version --format=csv,noheader
nvcc --version | tail -1

# Runs a step quietly, but prints its log if it fails.
quietly() {
    local log="$build/$1.log"
    shift
    "$@" > "$log" 2>&1 || { cat "$log"; echo "failed: $*"; return 1; }
}

# CMake compiles the kernels for this node's GPU, so it must configure here, not on the login node.
quietly configure cmake -S src -B "$build" -DLOGGOPSIM_GPU_SCAN=CUDA -DCMAKE_PREFIX_PATH="$environment" \
    -DTEST_PYTHON="$environment/bin/python"
grep "GPU scan" "$build/configure.log"
quietly build cmake --build "$build" --target txt2bin schedgen test_rank_source test_converter_config -j "$threads"

# Scanned ranks equal parsed ones (unit tests); the output equals parsing and the input really
# was scanned, on CPU threads and on the GPU (integration test).
ctest --test-dir "$build" -R "Scan|ScannedLines|RankSource|ConverterConfig" --output-on-failure
ctest --test-dir "$build" -L gpu --output-on-failure

traces="$build/traces"
mkdir -p "$traces"
"$build/schedgen" --ptrn binomialtreebcast --commsize 65536 -o "$traces/bcast_64k.goal" > /dev/null
python3 bench/traces/vary_fields.py sparse "$traces/bcast_64k.goal" "$traces/sparse_64k.goal"
echo "sparse_64k:"
python3 bench/conversion/conversion_passes.py "$traces/sparse_64k.goal" --threads "1,$threads" --build-dir "$build"
if [ -n "${GOAL:-}" ]; then
    echo "$GOAL:"
    python3 bench/conversion/conversion_passes.py "$GOAL" --config tests/data/atlahs_fields.toml \
        --threads "1,4,$threads" --build-dir "$build"
fi
