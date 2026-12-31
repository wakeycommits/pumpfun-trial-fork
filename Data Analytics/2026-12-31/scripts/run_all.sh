#!/usr/bin/env bash
# Run the whole scan pack against one tape.
#
#   ./scripts/run_all.sh <tape> [outdir]
#
# <tape>  a dec-sample .zip, a directory of the extracted tables, or a single
#         trades .csv/.csv.gz/.parquet (aux tables then optional)
# [outdir] default: ./output
#
# Every stage writes <outdir>/<NN>_<name>.md (human) and .json (machine).
# The last line of RUNLOG.txt is what a reader should look for.
set -euo pipefail

TAPE=${1:-}
if [ -z "${TAPE}" ]; then
  echo "usage: $0 <tape.zip|dir|trades.csv[.gz]> [outdir]" >&2
  exit 2
fi
OUT=${2:-output}

# pick a python that has pandas: an explicit $PYTHON wins, otherwise the repo's
# own virtualenv, otherwise whatever python3 resolves to
PY=${PYTHON:-}
if [ -z "$PY" ]; then
  for cand in ../../../.venv/bin/python ../../.venv/bin/python ../.venv/bin/python .venv/bin/python; do
    if [ -x "$cand" ]; then PY="$cand"; break; fi
  done
fi
PY=${PY:-python3}

cd "$(dirname "$0")/.."
mkdir -p "$OUT"

if ! "$PY" - <<'EOF'
import sys
missing = []
for m in ("pandas", "numpy"):
    try:
        __import__(m)
    except ImportError:
        missing.append(m)
try:
    import pyarrow  # noqa: F401
except ImportError:
    pass  # only needed for .parquet tapes; csv tapes work without it
if missing:
    sys.exit("missing python packages: " + ", ".join(missing))
EOF
then
  echo "install deps first:  python -m pip install pandas numpy pyarrow" >&2
  exit 3
fi

{
  echo "### run_all $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo "### tape: $TAPE"
  echo "### out:  $OUT"
  echo "### python: $("$PY" -c 'import sys;print(sys.version.split()[0])')"
  # record library versions: a rerun in a different environment is only a
  # reproduction if we can say *which* environment
  echo "### libs:   $("$PY" -c 'import pandas,numpy;print("pandas",pandas.__version__,"numpy",numpy.__version__)' 2>/dev/null || echo unknown)"
} | tee "$OUT/RUNLOG.txt" >&2

for s in s01_integrity s02_wallets s03_bots s04_probes s05_speed s06_logic s07_report; do
  echo "=== $s ===" | tee -a "$OUT/RUNLOG.txt" >&2
  "$PY" "scripts/$s.py" --tape "$TAPE" --out "$OUT" 2>&1 | tee -a "$OUT/RUNLOG.txt" >&2
done

echo "### done $(date -u +%Y-%m-%dT%H:%M:%SZ)" | tee -a "$OUT/RUNLOG.txt" >&2
echo "report: $OUT/REPORT.md"
