#!/bin/bash
# Reproducers for LogGOPSim timing bugs (see README.md). Converts each GOAL program, simulates it
# with the default LogGOPS parameters (L=2500 o=1500 g=1000 G=6 O=0 S=65535) and compares every
# host's finishing time with the value the LogGOPS model gives by hand.
#   run.sh BUILD_DIR      (holds txt2bin and LogGOPSim, e.g. ~/lgs-bench/build/main)
# Prints one line per case; exit status 1 if any case differs from the expected times.
set -u
B="$1"; HERE="$(cd "$(dirname "$0")" && pwd)"
D="$(mktemp -d)"; trap 'rm -rf "$D"' EXIT
fail=0
check() { # goal "extra args" "expected Host lines" description
  local goal=$1 extra=$2 expected=$3 what=$4
  "$B/txt2bin" -i "$HERE/$goal.goal" -o "$D/$goal.bin" > /dev/null 2>&1 || { echo "FAIL $goal: txt2bin failed"; fail=1; return; }
  local got
  got=$("$B/LogGOPSim" -f "$D/$goal.bin" $extra 2>&1 | grep -E '^Host' | tr '\n' ' ' | sed 's/ $//')
  if [ "$got" = "$expected" ]; then echo "ok    $goal $extra: $got  ($what)"
  else echo "WRONG $goal $extra: got '$got', expected '$expected'  ($what)"; fail=1; fi
}
check t1_same_cpu "" "Host 0: 2000" "control: dependency on the same CPU"
check t1_cross_cpu "" "Host 0: 2000" "calc on cpu 1 requires a calc on cpu 0"
check t2_recv_same_cpu "" "Host 0: 1500 Host 1: 5642" "control: receive and calc on cpu 0"
check t2_recv_other_cpu "" "Host 0: 1500 Host 1: 5642" "receive and calc on cpu 1, send on cpu 0"
check t3_zero_bytes "" "Host 0: 3000 Host 1: 7000" "two 0-byte messages"
check t3_zero_bytes "-G 2000" "Host 0: 3000 Host 1: 7000" "two 0-byte messages, G > g"
check t4_rndv_uq_cpu0 "" "Host 0: 1000100 Host 1: 1601494" "control: rendezvous, unexpected, all on cpu 0"
check t4_rndv_uq_cpu1 "" "Host 0: 1000100 Host 1: 1601494" "rendezvous, unexpected, sender on cpu 1"
check t5_rndv_uq_4gib_minus "" "Host 0: 1000100 Host 1: 25770805264" "control: rendezvous of 2^32-1 bytes, unexpected"
check t5_rndv_uq_4gib "" "Host 0: 1000100 Host 1: 25770805276" "rendezvous of 2^32+1 bytes, unexpected"
exit $fail
