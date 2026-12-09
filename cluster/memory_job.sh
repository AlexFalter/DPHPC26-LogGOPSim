#!/bin/bash
#SBATCH --account=dphpc
#SBATCH --partition=interactive-cpu
#SBATCH --time=04:00:00

# Times the conversion of large traces under memory limits (txt2bin --memory-limit): scanned in
# memory, scanned to disk and parsed once, each with the limit that also bounds parsing and the
# dictionary pass. Builds txt2bin without a GPU scan and runs the scan tests first. Submitted by
# cluster/run.sh --memory, which also prepares ~/loggopsim-env (cluster/setup.sh). GOAL: the
# traces on the cluster, separated by spaces; those with the ATLAHS custom fields, such as the
# Llama recording, are read with tests/data/atlahs_fields.toml. The output and temporary files go
# to the node's local /tmp, as the home directory holds only about 20 GB.
set -euo pipefail

environment="$HOME/loggopsim-env"
# Appended, so that the system compilers and Python come first.
export PATH="$PATH:$environment/bin"
build=build-cpu
# The cluster gives a job 4 CPUs and 24 GB.
threads="$(nproc)"

# Runs a step quietly, but prints its log if it fails.
quietly() {
    local log="$build/$1.log"
    shift
    "$@" > "$log" 2>&1 || { cat "$log"; echo "failed: $*"; return 1; }
}

quietly configure cmake -S src -B "$build" -DLOGGOPSIM_GPU_SCAN=OFF -DCMAKE_PREFIX_PATH="$environment" \
    -DTEST_PYTHON="$environment/bin/python"
quietly build cmake --build "$build" --target txt2bin test_rank_source test_external_sort -j "$threads"
ctest --test-dir "$build" -R "Scan|ScannedLines|RankSource|ExternalSort" --output-on-failure | tail -3

temporary="/tmp/txt2bin-$SLURM_JOB_ID"
mkdir -p "$temporary"
trap 'rm -rf "${temporary:?}"' EXIT
df -h /tmp | tail -1
failed=0
for goal in $GOAL; do
    echo "$goal ($(du -h "$goal" | cut -f1)):"
    config=()
    # Read the whole sample so head can finish successfully under pipefail.
    if head -c 1000000 "$goal" | grep -E '(^|[[:space:]])gpu_id[[:space:]]' > /dev/null; then
        config=(--config tests/data/atlahs_fields.toml)
    fi
    # Read once, so that every run finds the text in the page cache rather than on the network.
    cat "$goal" > /dev/null
    # Enough memory for the scan's columns; little, so that --read=auto scans to disk and parsing
    # runs on fewer threads; less still.
    for limit in 16G 4G 1G 256M; do
        reads=auto,parse-once
        [ "$limit" = 16G ] && reads=auto,scan-disk,parse-once
        echo "--memory-limit $limit:"
        python3 bench/writing/conversion_passes.py "$goal" "${config[@]}" --threads "$threads" \
            --read "$reads" --memory-limit "$limit" --temporary-directory "$temporary" --build-dir "$build" || failed=1
    done
done
exit "$failed"
