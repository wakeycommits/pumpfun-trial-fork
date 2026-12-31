#!/usr/bin/env python3
"""c0 -- what is actually in the tape, before anything is computed.

Run this first on every tape. It reads parquet footers and one timestamp
column, never the whole dataset, and writes a manifest the later stages and the
human both read. If a stage later disagrees with this manifest, the manifest
wins and the tape is suspect.

Answers, in order: which shards, how many rows (from footers), what columns,
what time range, which aux tables, and whether the day boundary is clean.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bootstrap
C, S = bootstrap.C, bootstrap.S


def ts_range(path) -> dict:
    """Min/max ts without reading the data where parquet stats allow it."""
    lo, hi, n = None, None, 0
    p = Path(path)
    files = S._shard_files(p)
    if p.is_file() and getattr(p, "suffix", "") == ".parquet":
        import pyarrow.parquet as pq
        pf = pq.ParquetFile(p)
        md = pf.metadata
        for i in range(md.num_row_groups):
            for j in range(md.num_columns):
                col = md.row_group(i).column(j)
                if col.path_in_schema == "ts" and col.statistics is not None:
                    lo = col.statistics.min if lo is None else min(lo, col.statistics.min)
                    hi = col.statistics.max if hi is None else max(hi, col.statistics.max)
        if lo is not None:
            return {"ts_min": int(lo), "ts_max": int(hi), "method": "parquet row-group stats"}
    # fallback: read the timestamp column only
    for chunk in S.raw_chunks(path, chunk_rows=1_000_000, columns=["ts"]):
        t = pd.to_numeric(chunk["ts"], errors="coerce").dropna()
        if t.empty:
            continue
        n += len(t)
        lo = int(t.min()) if lo is None else min(lo, int(t.min()))
        hi = int(t.max()) if hi is None else max(hi, int(t.max()))
    return {"ts_min": lo, "ts_max": hi, "ts_rows_read": n, "method": "ts column scan"}


def main() -> int:
    ap = C.base_parser(__doc__)
    a = ap.parse_args()
    out = C.ensure_out(a.out)
    info = S.discover(a.tape)
    rng = ts_range(a.tape)

    man = {**info, **rng}
    if rng.get("ts_min"):
        t0 = pd.to_datetime(rng["ts_min"], unit="s", utc=True)
        t1 = pd.to_datetime(rng["ts_max"], unit="s", utc=True)
        man["window_utc"] = f"{t0:%Y-%m-%d %H:%M:%S} .. {t1:%Y-%m-%d %H:%M:%S}"
        man["span_s"] = int(rng["ts_max"] - rng["ts_min"])
        man["span_h"] = round(man["span_s"] / 3600, 2)
        man["days_utc"] = sorted({int(t0.day), int(t1.day)})
        man["crosses_midnight"] = bool(t0.date() != t1.date())
    C.write_json(out / f"c0_manifest{C.tagify(a.tag)}.json", man)

    L = ["# c0 -- tape manifest", ""]
    L.append(f"- path: `{man['path']}`")
    L.append(f"- layout: **{man['kind']}**, {man['shards']} shard file(s)")
    if man.get("shard_names"):
        L.append(f"- first shards: {', '.join(man['shard_names'][:5])}")
    if man.get("rows_from_footers"):
        L.append(f"- **trade rows** (parquet footers, no data read): "
                 f"**{man['rows_from_footers']:,}**")
    if man.get("aux_rows_from_footers"):
        L.append(f"- aux-table rows (not trades): {man['aux_rows_from_footers']:,} "
                 f"in {', '.join(man.get('aux_files') or [])}")
    if man.get("crosses_midnight") is None and man.get("ts_rows_read"):
        L.append(f"- rows scanned for the time range: {man['ts_rows_read']:,}")
    if man.get("shards_with_unknown_rows"):
        L.append(f"- shards whose row count could not be read cheaply: "
                 f"{man['shards_with_unknown_rows']}")
    if man.get("window_utc"):
        L.append(f"- window (UTC): **{man['window_utc']}** "
                 f"({man['span_h']} h, {man['span_s']:,} s)")
        L.append(f"- crosses midnight: **{man['crosses_midnight']}** "
                 + ("(stages must filter by day, not assume one day per file)"
                    if man["crosses_midnight"] else ""))
        L.append(f"- UTC days touched: {man['days_utc']}")
    L.append(f"- time range method: {man.get('method')}")
    if man.get("columns"):
        L.append(f"- columns: {', '.join(man['columns'])}")
    L.append("")
    L.append("**Next:** feed this path to `c1_wallets.py`, then `c2_probes.py`. "
             "Nothing downstream should be trusted if this manifest is missing a "
             "column the stage needs — the stage will say so rather than guess.")
    md = out / f"c0_manifest{C.tagify(a.tag)}.md"
    md.write_text("\n".join(L) + "\n")
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
