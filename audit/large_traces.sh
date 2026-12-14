#!/usr/bin/env bash
# Larger traces: nine schedgen workloads and one generated trace of 480,000 operations (node-range
# pieces, disk-scan windows and spilled sort runs under a small memory limit).
# For each trace the candidate converts it in 11 read-mode/thread/memory settings and with each
# encoding; every encoding is simulated with each decoder and the -v log is compared with master's.
# PASS = every log identical. The number of distinct output files across the read settings is
# reported too: 1 is expected, except for `giant`, where --memory-limit changes the encoding `auto`
# picks (see the report).
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
need_builds "$MASTER/schedgen" "$MASTER/txt2bin" "$MASTER/LogGOPSim" "$CANDIDATE/txt2bin" "$CANDIDATE/LogGOPSim"

work="$AUDIT_ROOT/work/large"; mkdir -p "$work"; cd "$work"
out="$RESULTS/large_traces.txt"; : > "$out"
CFG=(--config "$AUDIT_DIR/configs/empty.toml")

gen() { [ -f $1.goal ] || "$MASTER/schedgen" --ptrn $2 --commsize $3 --datasize $4 -o $1.goal > /dev/null 2>&1; }
gen bcast_4096 binomialtreebcast 4096 1024
gen dissem_1024 dissemination 1024 64
gen a2a_128 linear_alltoall 128 4096
gen a2av_64 linear_alltoallv 64 70000
gen resnet_64 resnet 64 1024
gen pring_64 pipelinedring 64 64
gen bisect_512 random_bisect 512 512
gen chained_256 chained_dissem 256 8      # writes peers outside num_ranks: master rejects it
gen gather_512 gather 512 128
[ -f giant.goal ] || python3 "$AUDIT_DIR/generators/gen_giant.py" giant.goal

logsum() { "$@" -v 2>&1 | grep -v '^PERFORMANCE' | sha256sum | cut -c1-16; }
fails=0
for g in *.goal; do
  n=${g%.goal}
  if ! "$MASTER/txt2bin" -i $g -o $n.m.bin --format self-describing \
        --custom-fields "$AUDIT_DIR/configs/empty.toml" > $n.m.log 2>&1; then
    echo "== $n: master rejects it: $(tail -1 $n.m.log)" | tee -a "$out"; continue
  fi
  ref=$(logsum "$MASTER/LogGOPSim" -f $n.m.bin)
  echo "== $n  ($(stat -c %s $g) bytes of text)  $("$MASTER/LogGOPSim" -f $n.m.bin -b 2>&1 | grep -m1 -E 'Maximum|queue on')" | tee -a "$out"
  declare -A seen=()
  for v in "parse-once 1" "parse-once 8" "parse-each-pass 8" "scan-cpu 1" "scan-cpu 8" "scan-disk 1" "scan-disk 8" \
           "scan-disk 8 --memory-limit 1M" "scan-disk 8 --memory-limit 4M" "auto 8 --memory-limit 1M" "parse-once 8 --memory-limit 1M"; do
    set -- $v; read=$1; t=$2; shift 2
    how=$("$CANDIDATE/txt2bin" -i $g -o $n.x.bin --read $read --threads $t "${CFG[@]}" --report-schema "$@" 2>&1 | grep -m1 '^Input')
    d=$(sha256sum $n.x.bin | cut -c1-16); seen[$d]=1
    printf '   %-36s %s  %s\n' "--read $read -t $t $*" "$d" "${how:0:110}" | tee -a "$out"
  done
  echo "   distinct output files across these settings: ${#seen[@]}" | tee -a "$out"
  unset seen
  for enc in offset auto dictionary; do
    "$CANDIDATE/txt2bin" -i $g -o $n.$enc.bin --encoding $enc "${CFG[@]}" > /dev/null 2>&1 \
      || { echo "   --encoding $enc: conversion failed" | tee -a "$out"; fails=$((fails+1)); continue; }
    for dec in plan jit templated_node; do
      got=$(LOGGOPSIM_DECODER=$dec LOGGOPSIM_JIT_CACHE="$work/jit" logsum "$CANDIDATE/LogGOPSim" -f $n.$enc.bin)
      if [ "$got" = "$ref" ]; then r="log identical"; else r="LOG DIFFERS"; fails=$((fails+1)); fi
      printf '   simulate %-10s decoder %-15s %s  (%s bytes; master %s)\n' $enc $dec "$r" \
        $(stat -c %s $n.$enc.bin) $(stat -c %s $n.m.bin) | tee -a "$out"
    done
  done
done
[ $fails = 0 ] && echo "PASS     large_traces" || { echo "PROBLEMS large_traces: $fails"; exit 1; }
