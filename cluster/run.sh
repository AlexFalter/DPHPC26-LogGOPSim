#!/bin/sh
# Runs a job on the student cluster: copies this checkout there, installs the build tools once
# (cluster/setup.sh) and runs the job, then prints its output.
#
# usage: cluster/run.sh [GOAL]             tests the CUDA GPU scan on a GPU node (cluster/job.sh)
#        cluster/run.sh --memory GOAL...   times traces under memory limits (cluster/memory_job.sh)
#   GOAL  traces on the cluster to time, e.g. the Llama recording, with the ATLAHS custom fields
#         (tests/data/atlahs_fields.toml)
set -eu
cd "$(dirname "$0")/.."
job=job.sh
output=build-cuda
if [ "${1:-}" = --memory ]; then
    shift
    job=memory_job.sh
    output=build-cpu
fi
# Excluded paths survive --delete, so the cluster's build directories (build-cuda and build-cpu,
# which also hold the jobs' output and logs) are reused between runs.
rsync -a --delete --exclude /build --exclude /build-cuda --exclude /build-cpu --exclude /report/old-report/build --exclude .git \
    --exclude __pycache__ ./ student-cluster:LogGOPSim/
ssh student-cluster 'sh LogGOPSim/cluster/setup.sh'
ssh student-cluster "cd LogGOPSim && mkdir -p $output && { sbatch --wait --output=$output/job.out \
    --export=ALL,GOAL='$*' cluster/$job > /dev/null; status=\$?; cat $output/job.out; exit \$status; }"
