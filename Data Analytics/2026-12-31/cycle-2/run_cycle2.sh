#!/usr/bin/env bash
# Cycle 2 -- run the whole day-scale scan, in order, with a log you can read.
#
#   bash run_cycle2.sh [TAPE] [OUTDIR]
#
#   TAPE    tape directory (multiple parquet shards), a single trades csv.gz,
#           a parquet file, or a zip. Default: ../tape/dec27-5min (the small
#           slice committed in this repo).
#   OUTDIR  where the outputs go. Default: ../output_cycle2
#
# Everything is written into OUTDIR; nothing is written outside it except the
# shard scratch directories, which are removed as each stage finishes.
#
# The FIFO equivalence gate (c1_validate) reruns cycle 1's *scalar* matcher, which
# needs about an hour per million rows. It therefore runs automatically only when
# the tape is small (<= VALIDATE_MAX_ROWS rows), and can be forced on or off:
#
#   CYCLE2_VALIDATE=1 bash run_cycle2.sh     # force the gate
#   CYCLE2_VALIDATE=0 bash run_cycle2.sh     # skip it
#
# Python: set PYTHON to an interpreter that has pandas/numpy/pyarrow, e.g.
#   PYTHON=../.venv/bin/python bash run_cycle2.sh
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRIPTS="$HERE/scripts"
TAPE="${1:-$HERE/../tape/dec27-5min}"
OUT="${2:-$HERE/../output_cycle2}"
PYTHON="${PYTHON:-python3}"

VALIDATE_MAX_ROWS="${VALIDATE_MAX_ROWS:-300000}"
CYCLE2_VALIDATE="${CYCLE2_VALIDATE:-auto}"

# every stage cd's into scripts/, so resolve both paths now, not later
if [ -e "$TAPE" ]; then
  TAPE="$(cd "$(dirname "$TAPE")" && pwd)/$(basename "$TAPE")"
fi
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
mkdir -p "$OUT/logs"
RUNLOG="$OUT/RUNLOG.txt"

say() { printf '%s\n' "$*" | tee -a "$RUNLOG"; }

say "### cycle 2 run"
say "### started: $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
say "### tape:   $TAPE"
say "### out:    $OUT"
say "### python: $($PYTHON -V 2>&1)"

if ! "$PYTHON" -c "import pandas, numpy, pyarrow" 2>/dev/null; then
  say "### ERROR: $PYTHON lacks pandas/numpy/pyarrow."
  say "### create a venv first:  python3 -m venv .venv && .venv/bin/pip install -r $HERE/../requirements.txt"
  say "### then:                PYTHON=.venv/bin/python bash run_cycle2.sh"
  exit 2
fi
say "### libs: $( "$PYTHON" - <<'PY'
import numpy, pandas, pyarrow
print("python", ".".join(map(str, __import__("sys").version_info[:3])),
      "| pandas", pandas.__version__, "| numpy", numpy.__version__,
      "| pyarrow", pyarrow.__version__)
PY
)"

if [ ! -e "$TAPE" ]; then
  say "### ERROR: tape not found: $TAPE"
  exit 2
fi

# --- how big is this tape? decides whether the slow gate runs by default ------
ROWS=$("$PYTHON" - "$TAPE" "$SCRIPTS" <<'PY' 2>/dev/null || echo ""
import sys
sys.path.insert(0, sys.argv[2])
import bootstrap  # puts cycle-1 scripts (common, probes) on the path too
i = bootstrap.S.discover(sys.argv[1])
print(i.get("rows_from_footers") or 0)
PY
)
ROWS=${ROWS:-0}
say "### trade rows (from parquet footers): $ROWS"

case "$CYCLE2_VALIDATE" in
  1|true|yes) DO_VALIDATE=1 ;;
  0|false|no) DO_VALIDATE=0 ;;
  *) if [ "$ROWS" -gt 0 ] && [ "$ROWS" -le "$VALIDATE_MAX_ROWS" ]; then
       DO_VALIDATE=1
     else
       DO_VALIDATE=0
     fi ;;
esac
say "### FIFO equivalence gate: $([ "$DO_VALIDATE" = 1 ] && echo running || echo 'skipped (big tape; set CYCLE2_VALIDATE=1 to force)')"

FAILED=()
run_stage() {
  local name="$1"; shift
  local log="$OUT/logs/${name}.log"
  local t0 t1 rc
  say ""
  say "### stage: $name -- started $(date -u '+%H:%M:%SZ')"
  t0=$(date +%s)
  "$@" 2>&1 | tee "$log"
  rc=${PIPESTATUS[0]}
  t1=$(date +%s)
  if [ "$rc" -ne 0 ]; then
    say "### stage $name FAILED (exit $rc) after $((t1 - t0))s -- see $log"
    FAILED+=("$name")
  else
    say "### stage $name ok ($((t1 - t0))s)"
  fi
  return 0
}

cd "$SCRIPTS" || exit 2

run_stage c0_discover "$PYTHON" c0_discover.py --tape "$TAPE" --out "$OUT"

if [ "$DO_VALIDATE" = 1 ]; then
  run_stage c1_validate "$PYTHON" c1_validate.py --tape "$TAPE" --out "$OUT"
fi

run_stage c1_wallets  "$PYTHON" c1_wallets.py  --tape "$TAPE" --out "$OUT"
run_stage c2_probes   "$PYTHON" c2_probes.py   --tape "$TAPE" --out "$OUT"
run_stage c2_speed    "$PYTHON" c2_speed.py    --tape "$TAPE" --out "$OUT"
run_stage c2_logic    "$PYTHON" c2_logic.py    --tape "$TAPE" --out "$OUT"

if [ "$DO_VALIDATE" = 1 ]; then
  run_stage c2_validate "$PYTHON" c2_validate.py --tape "$TAPE" --out "$OUT" \
      --cycle1-csv "$HERE/../output/04_probes.csv"
fi

say ""
say "### finished: $(date -u '+%Y-%m-%dT%H:%M:%SZ')"
if [ ${#FAILED[@]} -eq 0 ]; then
  say "### result: all stages ok"
  say "### done"
  exit 0
fi
say "### result: FAILED stages: ${FAILED[*]}"
exit 1
