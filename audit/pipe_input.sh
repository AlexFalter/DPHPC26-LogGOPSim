#!/usr/bin/env bash
# The candidate reading its input from a pipe (-i /dev/stdin) in every read mode: the output must
# equal that of a normal file, and parse-each-pass, which needs to read the input twice, must refuse
# with a clear message. Compared with expected/pipe_input.txt.
set -uo pipefail
source "$(dirname "${BASH_SOURCE[0]}")/env.sh"
need_builds "$MASTER/schedgen" "$CANDIDATE/txt2bin"

work="$AUDIT_ROOT/work/pipe"; mkdir -p "$work"; cd "$work"
out="$RESULTS/pipe_input.txt"; : > "$out"
CFG=(--config "$AUDIT_DIR/configs/empty.toml")
[ -f bcast.goal ] || "$MASTER/schedgen" --ptrn binomialtreebcast --commsize 4096 --datasize 1024 -o bcast.goal > /dev/null 2>&1
"$CANDIDATE/txt2bin" -i bcast.goal -o ref.bin --encoding offset "${CFG[@]}" > /dev/null 2>&1
for read in auto parse-once parse-each-pass scan-cpu scan-disk; do
  rm -f p.bin
  # cat makes stdin a real pipe; a file redirect would be seekable and hide the difference.
  msg=$(cat bcast.goal | timeout 120 "$CANDIDATE/txt2bin" -i /dev/stdin -o p.bin --read $read --encoding offset "${CFG[@]}" 2>&1); rc=$?
  same=$( [ -f p.bin ] && cmp -s p.bin ref.bin && echo "output identical to the file input" || echo "no identical output" )
  printf -- '--read %-16s rc=%s  %s' $read $rc "$same" >> "$out"
  [ $rc = 0 ] && echo >> "$out" || echo "  ($(echo "$msg" | tail -1 | cut -c1-140))" >> "$out"
done
cat "$out"
check_expected pipe_input "$out"
