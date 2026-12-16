#!/bin/bash
# Byte identity of the GPU passes (bench/gpu/gpu_write) with the branch's CPU passes.
#   check_identity.sh TXT2BIN TRACE_DIR [THREADS]
# TXT2BIN: a txt2bin built from a copy of feature/disk-scan-conversion patched by apply.py.
# TRACE_DIR: bench/gen_traces.py output (<id>.goal, <id>.dsc.bin, <id>.dsc-offset.bin); traces
# that are not there are skipped.
# Part 1: for TXT2BIN_GPU_WRITE=resident, batched (in one batch and in batches of 8 MiB of text), all
# and 1, the output must equal the campaign's reference files
# (several read modes, custom fields, offset encoding, forced disk scan; parse-once must fall back
# to the CPU passes with a warning). Part 2: the same binary with and without TXT2BIN_GPU_WRITE=all
# (resident, batched: with --read scan-gpu, so that the columns stay on the GPU) must write the same file
# and the same --report-schema, for every --encoding with the default and
# a tiny --memory-limit (fields then exceed their collection limit, and the scan goes to disk, or
# through the GPU in batches of 2 MiB).
# MODES=batched checks only that mode (comma-separated subset of resident,batched,all,1).
# Exit status 1 if anything differs.
set -u
G="$1"; T="$2"; THREADS="${3:-8}"
REPO="$(cd "$(dirname "$0")/../../.." && pwd)"
D="$(mktemp -d)"; trap 'rm -rf "$D"' EXIT
fail=0
MODES="${MODES:-resident,batched,all,1}"
wanted() { case ",$MODES," in *",$1,"*) return 0 ;; *) return 1 ;; esac; }
config_for() { case "$1" in *custom*) echo "$REPO/bench/workloads/dsc/custom_fields.toml" ;; *) echo "$REPO/bench/workloads/dsc/no_custom_fields.toml" ;; esac; }

check_ref() { # mode id read kind [VAR=value ...]
  local mode=$1 id=$2 read=$3 kind=$4; shift 4
  local ref="$T/$id.$kind.bin" enc=()
  [ "$kind" = dsc-offset ] && enc=(--encoding offset)
  [ -f "$ref" ] && [ -f "$T/$id.goal" ] || { echo "skip $id ($kind missing)"; return; }
  env TXT2BIN_GPU_WRITE="$mode" "$@" "$G" -i "$T/$id.goal" -o "$D/out.bin" --config "$(config_for "$id")" \
    --read "$read" --threads "$THREADS" "${enc[@]}" > "$D/out.txt" 2> "$D/err.txt"
  local rc=$?
  if [ $rc -ne 0 ]; then echo "FAIL rc=$rc $mode $id $read: $(tail -1 "$D/err.txt")"; fail=1; return; fi
  local warn=""; grep -q Warning "$D/err.txt" && warn=" (warning: $(grep -m1 Warning "$D/err.txt"))"
  if cmp -s "$D/out.bin" "$ref"; then echo "ok   $mode $id $read $kind $*$warn"
  else echo "DIFF $mode $id $read $kind $*"; fail=1; fi
}

echo "== part 1: against the reference files"
for mode in resident batched batched+8 all 1; do
  wanted "${mode%+*}" || continue
  batch=(); case "$mode" in *+*) batch=(TXT2BIN_GPU_BATCH="${mode#*+}") ;; esac
  mode="${mode%+*}"
  for id in stencil3d-p16-n1e4-inferred stencil3d-p64-n1e6-inferred stencil3d-p64-n1e6-wide alltoall-p64-n1e6-inferred \
            allreduce_rd-p64-n1e6-inferred pipeline_1f1b-p16-n1e6-inferred moe_alltoall-p32-n1e6-inferred \
            dp_nccl-p16-n1e6-inferred dp_nccl-p64-n1e7-inferred stencil3d-p64-n1e7-inferred stencil3d-p32768-n1e7-inferred \
            stencil3d-p16-n1e4-custom stencil3d-p64-n1e6-custom \
            $(cd "$T" && ls atlahs_*.goal 2>/dev/null | sed 's/\.goal$//'); do
    check_ref "$mode" "$id" scan-gpu dsc ${batch[@]+"${batch[@]}"}
  done
  [ ${#batch[@]} -gt 0 ] && continue
  check_ref "$mode" stencil3d-p64-n1e6-custom scan-cpu dsc-offset
  check_ref "$mode" stencil3d-p64-n1e6-inferred scan-cpu dsc-offset
  check_ref "$mode" stencil3d-p64-n1e6-inferred scan-cpu dsc TXT2BIN_FORCE_DISK_SCAN=1
  check_ref "$mode" stencil3d-p64-n1e6-inferred auto dsc TXT2BIN_FORCE_DISK_SCAN=1
  check_ref "$mode" stencil3d-p64-n1e6-inferred parse-once dsc
done

echo "== part 2: CPU passes vs GPU passes, same binary"
for MODE2 in all resident batched; do
wanted "$MODE2" || continue
for id in stencil3d-p64-n1e6-inferred stencil3d-p64-n1e6-custom alltoall-p64-n1e6-inferred \
          $(cd "$T" && ls atlahs_icon_64*.goal atlahs_dlrm_4_rt*.goal 2>/dev/null | sed 's/\.goal$//'); do
  [ -f "$T/$id.goal" ] || { echo "skip $id"; continue; }
  for enc in auto offset dictionary renumber auto-renumber; do
    for limit in "" "--memory-limit 2M"; do
      read=scan-gpu; [ "$MODE2" = all ] && read=scan-cpu
      args=(-i "$T/$id.goal" --config "$(config_for "$id")" --read $read --threads "$THREADS" --encoding "$enc" $limit --report-schema)
      "$G" "${args[@]}" -o "$D/cpu.bin" > "$D/cpu.txt" 2> "$D/cpu.err"; rc1=$?
      TXT2BIN_GPU_WRITE="$MODE2" "$G" "${args[@]}" -o "$D/gpu.bin" > "$D/gpu.txt" 2> "$D/gpu.err"; rc2=$?
      if [ $rc1 -ne 0 ] || [ $rc2 -ne 0 ]; then
        echo "FAIL rc $rc1/$rc2 $id $enc $limit: $(tail -1 "$D/cpu.err") / $(tail -1 "$D/gpu.err")"; fail=1; continue
      fi
      # With the tiny limit, the branch scans to disk on the CPU and says so; batches stay on the GPU.
      [ "$MODE2" = batched ] && [ -n "$limit" ] && sed -i '/^Input /d' "$D/cpu.txt" "$D/gpu.txt"
      if ! cmp "$D/cpu.bin" "$D/gpu.bin"; then echo "DIFF $MODE2 $id $enc $limit: the file"; fail=1
      elif diff -q "$D/cpu.txt" "$D/gpu.txt" > /dev/null; then echo "ok   $MODE2 $id $enc $limit"
      else echo "DIFF $MODE2 $id $enc $limit: only the report"; diff "$D/cpu.txt" "$D/gpu.txt" | head -5; fail=1; fi
    done
  done
done
done
echo "== $([ $fail = 0 ] && echo 'all identical' || echo 'DIFFERENCES FOUND')"
exit $fail
