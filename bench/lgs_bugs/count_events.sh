#!/bin/bash
# E7: operations taken from the event queue (not timed). See count_events.py.
#   count_events.sh [options]      BENCH_WORK (default ~/lgs-bench), BENCH_TRACES, BENCH_RESULTS
export BENCH_WORK="${BENCH_WORK:-$HOME/lgs-bench}" PYTHONDONTWRITEBYTECODE=1
exec python3 "$(dirname "$0")/count_events.py" "$@"
