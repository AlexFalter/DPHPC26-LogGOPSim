#!/usr/bin/env bash
# Fetches GOAL traces of the ATLAHS trace collection (Shen et al., "ATLAHS: An Application-centric
# Network Simulator Toolchain for AI, HPC, and Distributed Storage", SC'25, arXiv 2505.08936;
# https://github.com/spcl/atlahs) into $BENCH_ATLAHS (default $BENCH_WORK/atlahs, i.e.
# ~/lgs-bench/atlahs), where campaign configs refer to them as workload "atlahs:<name>".
#
# usage: bench/atlahs/fetch.sh [--large] [--huge] [--only NAME,NAME,...]
#   --only fetches just these traces (names from the lists below, e.g. llama7b_16,moe8x8b_64)
#   --large adds the multi-GB traces (~6 GB more); --huge the recordings the branch's report could
#   not convert (Grok 256 and Llama 7B 128 GPUs, 64-bit tags) and Grok 512 (~31 GB more, plus as
#   much again for the renumbered copies; for the GB10 node's 850 GiB /tmp, not for a laptop)
#
# These are the paper's own GOAL schedules, produced by ATLAHS's generators from real recordings:
# AI traces from Nsight Systems reports of NCCL training/inference runs (Llama, Grok, MoE, MMaDA,
# vLLM, DLRM), HPC traces from PMPI traces of MPI applications (LULESH, HPCG, ICON, LAMMPS, OpenMX,
# CloverLeaf, MILC). They carry no custom fields. Plain HTTP, no checksums published: the sha256 of
# each file is written to SHA256SUMS next to it (record it with the results).
set -euo pipefail
BASE_URL="http://storage2.spcl.ethz.ch/traces"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="${BENCH_WORK:-$HERE/../.work}"
DEST="${BENCH_ATLAHS:-$WORK/atlahs}"
mkdir -p "$DEST"
cd "$DEST"

# name  path below $BASE_URL  (size of the GOAL text; ranks = GPUs or MPI processes)
LIST='
dlrm_4       ai/dlrm/dlrm_N4_GPU4_300GB_BS65536/dlrm.goal                                    1.4MB
cloverleaf_8 hpc/cloverleaf/cloverleaf_8/cloverleaf_8.goal                                  7MB
lammps_64    hpc/lammps/lammps_64/lammps_64.goal                                            49MB
openmx_32    hpc/openmx/openmx_32/openmx_32.goal                                            78MB
icon_64      hpc/icon/icon_64/icon_64.goal                                                  163MB
mmada_8      ai/mmada/mmada_N2_GPU8_stage3/mmada.goal                                       138MB
vllm_8       ai/vllm/Llama_3.1_70B_Instruct_N2_GPU8_TP8_Short_Prompts/vllm_llama_N2_GPU8_PP8.goal 154MB
hpcg_32      hpc/hpcg/hpcg_32/hpcg_32.goal                                                  207MB
lulesh_27    hpc/lulesh/lulesh_27/lulesh_27.goal                                            221MB
grok_32      ai/grok/Grok314B_N8_GPU32_TP4_PP1_CP1_VP1_EP8_ETP4_GBS256/grok.goal            245MB
llama7b_16   ai/llama/Llama7B_N4_GPU16_TP1_PP1_DP16_BS32/llama.goal                         384MB
milc_32      hpc/milc/milc_32/milc_32.goal                                                  564MB
moe8x8b_64   ai/moe/MoE8x8B_N16_GPU64_TP1_PP8_DP8_EP1_7B_BS32/moe.goal                      830MB
'
LARGE='
grok_128     ai/grok/Grok314B_N32_GPU128_TP4_PP1_CP1_VP1_EP8_ETP4_GBS256/grok.goal          2.5GB
llama13b_64  ai/llama/Llama13B_N16_GPU64_TP4_PP2_DP8_VPP5_BS32/llama.goal                   3.6GB
'
HUGE='
grok_256     ai/grok/Grok314B_N64_GPU256_TP4_PP1_CP1_VP1_EP8_ETP4_GBS512/grok.goal          7.8GB
llama7b_128  ai/llama/Llama7B_N32_GPU128_PP1_DP128_7B_BS128/llama.goal                    7.3GB
grok_512     ai/grok/Grok314B_N128_GPU512_TP4_PP1_CP1_VP1_EP8_ETP4_GBS1024/grok.goal        16GB
'
ONLY=""
while [ $# -gt 0 ]; do
  case "$1" in
    --large) LIST="$LIST$LARGE"; shift ;;
    --huge) LIST="$LIST$HUGE"; shift ;;
    --only) ONLY="${2:?--only needs a comma-separated list}"; LIST="$LIST$LARGE$HUGE"; shift 2 ;;
    *) echo "unknown argument $1" >&2; exit 2 ;;
  esac
done

while read -r name path _; do
  [ -n "$name" ] || continue
  if [ -n "$ONLY" ]; then case ",$ONLY," in *",$name,"*) ;; *) continue ;; esac; fi
  if [ -s "$name.goal" ]; then echo "have $name"; continue; fi
  echo "fetching $name"
  [ ! -e "$name.goal" ] || { echo "ERROR: $name.goal exists but is empty: not replacing it" >&2; exit 1; }
  curl --fail --retry 3 -s -o "$name.goal.$$.part" "$BASE_URL/$path"
  mv "$name.goal.$$.part" "$name.goal"
done <<< "$LIST"

# Tags beyond 32 bits (NCCL-derived tags of the AI traces; grok and the HPC traces fit): neither
# master's nor feature/disk-scan-conversion's txt2bin accepts them, upstream truncates them silently.
# <name>_rt.goal renumbers them order-preservingly (same matching, same simulation), see
# renumber_tags.py; <name>_rt.json says whether upstream's truncation would merge distinct tags.
for name in dlrm_4 llama7b_16 mmada_8 vllm_8 moe8x8b_64 grok_128 llama13b_64 grok_256 llama7b_128 grok_512; do
  [ -s "$name.goal" ] || continue
  [ -s "${name}_rt.goal" ] && continue
  echo "renumbering tags of $name"
  [ ! -e "${name}_rt.goal" ] && [ ! -e "${name}_rt.json" ] \
    || { echo "ERROR: ${name}_rt.goal (empty) or ${name}_rt.json exists: not replacing it" >&2; exit 1; }
  python3 "$HERE/renumber_tags.py" "$name.goal" "${name}_rt.goal.$$.part" --report "${name}_rt.json"
  mv "${name}_rt.goal.$$.part" "${name}_rt.goal"
done
sums=SHA256SUMS; [ ! -e "$sums" ] || sums="SHA256SUMS.$(date +%Y%m%d-%H%M%S)"
sha256sum ./*.goal > "$sums"
du -sh "$DEST"
