#!/usr/bin/env bash
# Runs every hand-written trace in traces/simulator through each build and records the per-host
# times (or the error or leftover queues). The output is compared with expected/simulator_bugs.txt,
# which holds what the audit observed: a DIFFERS line means a simulator change altered a result.
# README.md lists, per trace, what the result should be under the model.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
need_builds "$UPSTREAM/txt2bin" "$MASTER/txt2bin" "$CANDIDATE/txt2bin" "$STABLE/LogGOPSim"

work="$AUDIT_ROOT/work/simulator"; mkdir -p "$work"; cd "$work"
out="$RESULTS/simulator_bugs.txt"; : > "$out"

result() { # simulator bin: the lines that state the outcome, on one line
  local log
  log=$("$1" -f "$2" 2>&1)
  echo "$log" | grep -E '^Host [0-9]+:|queue on host|rror|^ src:' | tr -s ' ' | tr '\n' ' ' | sed 's/ $//'
}
convert() { # txt2bin goal bin args...
  local t=$1 g=$2 b=$3; shift 3
  local log
  log=$("$t" -i "$g" -o "$b" "$@" 2>&1) || { echo "CONVERT FAILED: $(echo "$log" | tail -1)"; return 1; }
}

for g in "$AUDIT_DIR"/traces/simulator/*.goal; do
  n=$(basename "$g" .goal)
  {
    echo "== $n"
    r=$(convert "$UPSTREAM/txt2bin" "$g" $n.up.bin) && r=$(result "$UPSTREAM/LogGOPSim" $n.up.bin)
    printf '  %-10s %s\n' upstream "$r"
    r=$(convert "$MASTER/txt2bin" "$g" $n.m.bin --format self-describing) && r=$(result "$MASTER/LogGOPSim" $n.m.bin)
    printf '  %-10s %s\n' master "$r"
    r=$(convert "$CANDIDATE/txt2bin" "$g" $n.c.bin) && r=$(result "$CANDIDATE/LogGOPSim" $n.c.bin)
    printf '  %-10s %s\n' candidate "$r"
    [ -f $n.m.bin ] && r=$(result "$STABLE/LogGOPSim" $n.m.bin)
    printf '  %-10s %s\n' stable "$r"
  } >> "$out"
done

# Bug 1: the order in which rank 0's 15 simultaneously ready sends leave (their targets).
for v in master stable; do
  b="$MASTER"; [ $v = stable ] && b="$STABLE"
  printf 'h24_sort_order send order %-7s %s\n' $v \
    "$("$b/LogGOPSim" -f h24_sort_order.m.bin -v | grep -E '^\[0\] found send' | head -15 | awk '{printf "%s ", $5}' | sed 's/ $//')" >> "$out"
done

cat "$out"
check_expected simulator_bugs "$out"
