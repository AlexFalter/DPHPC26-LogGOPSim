#!/usr/bin/env bash
# Builds everything (unless --no-build) and runs every audit check; prints one PASS/DIFFERS line per
# check at the end. The checks take under 10 minutes on 8 cores, plus a few for the builds.
set -uo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$here/env.sh"

[ "${1:-}" = --no-build ] || "$here/build.sh" || exit 1
summary="$RESULTS/summary.txt"; : > "$summary"
for s in simulator_bugs sort_and_ring encoding_budget pipe_input run_differential large_traces; do
  echo "########## $s"
  "$here/$s.sh" 2>&1 | tee "$RESULTS/$s.log" | grep -E '^(PASS|DIFFERS|PROBLEMS|UPDATED|missing)' | tee -a "$summary"
done
echo; echo "########## summary ($summary)"; cat "$summary"
! grep -qE '^(DIFFERS|PROBLEMS|missing)' "$summary"
