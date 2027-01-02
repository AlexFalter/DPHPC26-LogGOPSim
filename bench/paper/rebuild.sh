#!/usr/bin/env bash
# Rebuilds the paper's result figures and tables from the committed raw data, compares them with the
# ones in report/final-report, and checks every number of claims.csv against the raw data and the text.
# No benchmark runs. Needs python3 with numpy.
#
# usage: bash bench/paper/rebuild.sh OUT_DIR
set -euo pipefail
[ $# -eq 1 ] || { sed -n '2,6p' "$0"; exit 2; }
mkdir -p "$1"
OUT="$(cd "$1" && pwd)"
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
R=bench/results
CAMPAIGN=$R/raw/20261230-123325-DESKTOP-FIJTQDO-paper
EXTRA=$R/raw/20261231-131441-DESKTOP-FIJTQDO-paper-extra
SECOND=$R/raw/20261231-183023-studgpu-node13-cluster-final  # the second machine
THREADS=$R/raw/20261231-212140-DESKTOP-FIJTQDO-paper-threads  # the converter on 1 to 8 threads
WAIT=$R/raw/20270102-021246-DESKTOP-FIJTQDO-paper-threads-wait  # the same with waiting threads that sleep at once
EVENTS=$R/event-counts/20261230-52351b2
ATLAHS=$R/atlahs-compare/20261226-DESKTOP-FIJTQDO
FORMATS=$R/formats/20261231-234803-DESKTOP-FIJTQDO-formats-access  # whole traces in dependency order
GPUS=$R/gpu-compare  # a prototype on an earlier version of the converter
ITEMS="fig-size fig-sim fig-mem tab-sim tab-groups tab-compress tab-formats tab-app-traces tab-app-ablation tab-app-ratios tab-app-memory tab-app-conv tab-app-threads tab-app-gpu tab-app-atlahs"
export PYTHONDONTWRITEBYTECODE=1

python3 bench/paper/figures.py --campaign $CAMPAIGN --sizes $R/sizes --events $EVENTS --atlahs $ATLAHS \
  --formats $FORMATS --extra $EXTRA --second $SECOND --threads $THREADS --gpu-compare $GPUS/1080ti-16046 --gpu-compare $GPUS/5060ti-15966 \
  --gpu-compare $GPUS/2080ti-15965 --gpu-compare $GPUS/2080-local --gpu-compare $GPUS/gb10-16045 --only "${ITEMS// /,}" --out "$OUT"
status=0
for item in $ITEMS; do  # the comments name the command and the day, so only the rest is compared
  if diff <(grep -v '^%' "$OUT/$item.tex") <(grep -v '^%' report/final-report/$item.tex) > "$OUT/$item.diff"; then
    echo "$item: same as in the report"
  else
    echo "$item: DIFFERS from the report, see $OUT/$item.diff"; status=1
  fi
done
python3 bench/paper/check_claims.py --tex report/final-report/course_report.tex report/final-report/appendix.tex report/final-report/tab-*.tex bench/paper/more_numbers.md \
  --raw $R/sizes $R/event-counts/20261231-52351b2-moe-G1 $R/event-counts/20261231-52351b2-moe-G0 $ATLAHS $R/atlahs-compare/20261227-DESKTOP-FIJTQDO-order \
  $R/atlahs-compare/20261231-DESKTOP-FIJTQDO-openmx $EVENTS $CAMPAIGN $R/compressed $R/formats \
  $R/gpu/20261230-123225-DESKTOP-FIJTQDO-legacy-vs-new $R/instructions/20261231-DESKTOP-FIJTQDO $EXTRA $SECOND $THREADS $WAIT $R/scaling \
  $R/gate/20261231-DESKTOP-FIJTQDO-other-parameters $R/atlahs-recorded $GPUS/1080ti-16046 $GPUS/2080-local || status=1
exit $status
