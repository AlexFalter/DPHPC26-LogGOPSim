#!/usr/bin/env bash
# The candidate's default `--encoding auto` picks dictionary or offset encoding from a memory budget
# that is split among the threads, so the output bytes depend on --threads and --memory-limit
# (and, without a limit, on the machine's RAM). The trace has 40,000 distinct large sizes.
# Compared with expected/encoding_budget.txt.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
need_builds "$CANDIDATE/txt2bin"

work="$AUDIT_ROOT/work/encoding"; mkdir -p "$work"; cd "$work"
out="$RESULTS/encoding_budget.txt"; : > "$out"
[ -f dict.goal ] || python3 "$AUDIT_DIR/generators/gen_dict.py" dict.goal
"$CANDIDATE/txt2bin" -i dict.goal -o offset.bin --encoding offset --config "$AUDIT_DIR/configs/empty.toml" > /dev/null 2>&1
for lim in 64M 16M 4M 2M 1M; do
  for t in 1 2 8; do
    "$CANDIDATE/txt2bin" -i dict.goal -o d.bin --config "$AUDIT_DIR/configs/empty.toml" --threads $t --memory-limit $lim > /dev/null 2>&1
    picked="a dictionary for some fields"; cmp -s d.bin offset.bin && picked="offset only (same file as --encoding offset)"
    printf 'memory-limit %-4s threads %s  %9s bytes  %s\n' $lim $t $(stat -c %s d.bin) "$picked" >> "$out"
  done
done
cat "$out"
check_expected encoding_budget "$out"
