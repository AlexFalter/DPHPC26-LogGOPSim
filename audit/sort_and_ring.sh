#!/usr/bin/env bash
# Bug 1 at scale: schedgen's allreduce_ring and allreduce_recdoub patterns deadlock with the
# unstable std::sort (upstream and master) and complete with std::stable_sort. Compared with
# expected/sort_and_ring.txt.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
need_builds "$MASTER/schedgen" "$MASTER/txt2bin" "$UPSTREAM/txt2bin" "$STABLE/LogGOPSim"

work="$AUDIT_ROOT/work/ring"; mkdir -p "$work"; cd "$work"
out="$RESULTS/sort_and_ring.txt"; : > "$out"

outcome() { # simulator bin
  local log
  log=$("$1" -f "$2" -b 2>&1)
  local left; left=$(echo "$log" | grep -c 'queue on host')
  if [ "$left" -gt 0 ]; then
    echo "deadlock: leftover queues on $left hosts, first: $(echo "$log" | grep -m1 'queue on host')"
  else
    echo "$log" | grep -m1 'Maximum finishing time' | sed 's/ (.*//'
  fi
}

for spec in "allreduce_ring 16" "allreduce_ring 256" "allreduce_recdoub 1024" "allreduce_ring 2048"; do
  set -- $spec; n=${1}_$2
  [ -f $n.goal ] || "$MASTER/schedgen" --ptrn $1 --commsize $2 -o $n.goal > /dev/null 2>&1
  "$MASTER/txt2bin" -i $n.goal -o $n.bin --format self-describing > /dev/null 2>&1
  "$UPSTREAM/txt2bin" -i $n.goal -o $n.up.bin > /dev/null 2>&1
  printf '%-24s %-9s %s\n' $n upstream "$(outcome "$UPSTREAM/LogGOPSim" $n.up.bin)" >> "$out"
  printf '%-24s %-9s %s\n' $n master   "$(outcome "$MASTER/LogGOPSim" $n.bin)" >> "$out"
  printf '%-24s %-9s %s\n' $n stable   "$(outcome "$STABLE/LogGOPSim" $n.bin)" >> "$out"
done

cat "$out"
check_expected sort_and_ring "$out"
