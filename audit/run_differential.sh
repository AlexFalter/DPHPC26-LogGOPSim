#!/usr/bin/env bash
# Differential test of the candidate against master on the small traces: the 17 simulator traces,
# 60 random traces and 48 syntax edge cases. PASS = no trace with a problem (see differential.py).
# Usage: audit/run_differential.sh [simulator|random|edge ...]
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
need_builds "$MASTER/txt2bin" "$MASTER/LogGOPSim" "$CANDIDATE/txt2bin" "$CANDIDATE/LogGOPSim"

sets=("$@"); [ ${#sets[@]} -gt 0 ] || sets=(simulator random edge)
status=0
for s in "${sets[@]}"; do
  log="$RESULTS/differential_$s.txt"
  echo "##### $s traces (log: $log)"
  python3 "$AUDIT_DIR/differential.py" "$AUDIT_DIR/traces/$s" "$AUDIT_ROOT/work/differential_$s" | tee "$log"
  if [ "${PIPESTATUS[0]}" = 0 ]; then echo "PASS     differential_$s"; else echo "PROBLEMS differential_$s"; status=1; fi
done
exit $status
