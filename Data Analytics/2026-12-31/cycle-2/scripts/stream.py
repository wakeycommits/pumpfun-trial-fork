"""Streaming readers for day-scale tapes.

Cycle 1 loaded a whole tape into RAM, which is fine for five minutes and fatal
for a day: the Dec 26 mayhem-filtered day alone is 5.3M rows and an all-coins
day is several times that.

This module never materialises a whole tape. It exposes:

  discover(path)            -> what is actually in this tape (rows, columns,
                               time range, tables) without reading the data
  stream_tradable(path, ...) -> iterator of normalised, filtered, tradable
                               DataFrame *chunks*, in file order

Two properties matter and are worth stating because they are not free:

1. **Chunking is not partition-agnostic.** The rolling-median price filter
   looks at a coin's neighbouring prints, so at a chunk boundary it sees less
   context than cycle 1 did. That costs a handful of prints per boundary and is
   disclosed in every report that uses it. Nothing else in the pipeline depends
   on chunk boundaries: wallet FIFO is sorted per (wallet, mint) after the
   shuffle, and probes are evaluated per time bucket with an explicit lookahead
   margin.

2. **Order is preserved, sorting is deferred.** Chunks come out in file order.
   Anything order-sensitive sorts its own data; nothing here assumes the tape
   is time-sorted on disk, because day shards frequently are not.
"""
from __future__ import annotations

import io
import os
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator

import numpy as np
import pandas as pd

import common as C

#: slots per evaluation bucket. A day is ~400k slots at the observed 216 ms/slot,
#: so this is roughly 70 minutes: big enough that one hot coin cannot dominate a
#: bucket, small enough to see whether an edge holds all day rather than once.
BANK_SLOTS = 20_000

#: columns any analysis needs; keeps parquet reads from pulling extras
NEEDED = [
    "block_time", "ts", "slot", "idx", "seq", "venue", "failed", "mint", "pool",
    "migration_pool", "mayhem", "token_2022", "wallet", "side", "sol_lamports",
    "token_amount", "quote_mint", "quote_amount", "r1", "r2", "fee_lamports",
    "tip_lamports", "multi_hop", "error",
]


# ---------------------------------------------------------------------------
# paths and logging
# ---------------------------------------------------------------------------

_DATE_DIR = Path(__file__).resolve().parents[2]      # .../Data Analytics/2026-12-31
TAPE_DEFAULT = _DATE_DIR / "tape" / "dec27-5min"
OUT_DEFAULT = _DATE_DIR / "output_cycle2"


def log(msg: str) -> None:
    """Timestamped progress line, flushed so a long run shows progress live."""
    import datetime as _dt
    print(f"[{_dt.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


# ---------------------------------------------------------------------------
# discovery
# ---------------------------------------------------------------------------

def _shard_files(path: Path) -> list[Path]:
    if path.is_file() and zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as z:
            return [Path(n) for n in z.namelist()
                    if n.endswith((".parquet", ".csv", ".csv.gz"))
                    and not n.startswith("__MACOSX")
                    and "trade" in Path(n).name.lower()]
    if path.is_dir():
        return sorted(p for p in path.rglob("*")
                      if p.is_file() and p.suffix in (".parquet", ".csv", ".gz"))
    return [path]


def _parquet_rows(path: Path, member: str | None = None) -> int | None:
    try:
        import pyarrow.parquet as pq
        if member is None:
            return int(pq.ParquetFile(path).metadata.num_rows)
    except Exception:
        return None
    return None


AUX_NAMES = ("launches", "graduations", "events", "liquidity", "trade-detail")


def _is_trades(name: str) -> bool:
    base = Path(name).name.lower()
    # "trades.parquet", "trade-detail.parquet", "pumpdata-2026-12-27-00000-of-00004.parquet"
    if any(base.startswith(a) for a in AUX_NAMES):
        return False
    return True


def discover(path: str | os.PathLike) -> dict:
    """Cheap inventory: per-table row counts from parquet footers, no data read.

    Trade shards are counted separately from aux tables (launches, events, ...)
    because a day bundle usually carries both, and summing them would overstate
    the trade count by a variable amount -- exactly the sort of quiet error that
    makes a "5M row tape" claim wrong.
    """
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"tape not found: {p}")
    files = _shard_files(p)
    kind = ("zip" if zipfile.is_zipfile(p) else "dir" if p.is_dir() else "file")
    trade_files = [f for f in files if _is_trades(str(f))]
    aux_files = [f for f in files if not _is_trades(str(f))]

    info = {"path": str(p), "kind": kind,
            "shards": len(trade_files),
            "shard_names": [f.name for f in trade_files[:8]],
            "aux_files": sorted({Path(f).name.split("-")[0] for f in aux_files})}

    def count(fs):
        total, unknown = 0, 0
        if kind == "zip":
            return None, len(fs)
        for f in fs:
            n = _parquet_rows(f) if f.suffix == ".parquet" else None
            if n is None:
                unknown += 1
            else:
                total += n
        return total, unknown

    rows, unknown = count(trade_files)
    info["rows_from_footers"] = rows
    info["shards_with_unknown_rows"] = unknown
    arows, _ = count(aux_files)
    info["aux_rows_from_footers"] = arows

    if kind != "zip" and trade_files:
        first = trade_files[0]
        if first.suffix == ".parquet":
            import pyarrow.parquet as pq
            info["columns"] = list(pq.ParquetFile(first).schema_arrow.names)
    return info


# ---------------------------------------------------------------------------
# chunk readers
# ---------------------------------------------------------------------------

def _iter_parquet_file(fp, chunk_rows: int, columns: list[str] | None) -> Iterator[pd.DataFrame]:
    import pyarrow.parquet as pq
    pf = pq.ParquetFile(fp)
    names = [c for c in (columns or NEEDED) if c in pf.schema_arrow.names]
    for batch in pf.iter_batches(batch_size=chunk_rows, columns=names):
        yield batch.to_pandas()


def _iter_csv_file(fp, chunk_rows: int, columns: list[str] | None,
                   compression=None) -> Iterator[pd.DataFrame]:
    for chunk in pd.read_csv(fp, chunksize=chunk_rows, low_memory=False,
                             compression=compression or "infer"):
        yield chunk


def raw_chunks(path: str | os.PathLike, chunk_rows: int = 500_000,
               columns: list[str] | None = None) -> Iterator[pd.DataFrame]:
    """Yield raw trades chunks from any supported tape layout."""
    p = Path(path)
    if p.is_file() and zipfile.is_zipfile(p):
        with zipfile.ZipFile(p) as z:
            for name in z.namelist():
                low = name.lower()
                if not low.endswith((".parquet", ".csv", ".csv.gz")):
                    continue
                if "trade" not in Path(name).name.lower():
                    continue
                data = z.read(name)
                if low.endswith(".parquet"):
                    yield from _iter_parquet_file(io.BytesIO(data), chunk_rows, columns)
                else:
                    comp = "gzip" if low.endswith(".gz") else None
                    yield from _iter_csv_file(io.BytesIO(data), chunk_rows, columns, comp)
        return
    if p.is_dir():
        for f in _shard_files(p):
            # a day bundle carries launches/events/graduations/liquidity next to
            # trades; feeding those to the trade normaliser is how row counts
            # and column sets silently go wrong
            if not _is_trades(str(f)):
                continue
            if f.suffix == ".parquet":
                yield from _iter_parquet_file(f, chunk_rows, columns)
            elif f.name.endswith(".csv.gz"):
                yield from _iter_csv_file(f, chunk_rows, columns, "gzip")
            elif f.suffix == ".csv":
                yield from _iter_csv_file(f, chunk_rows, columns, None)
        return
    if p.name.endswith(".csv.gz"):
        yield from _iter_csv_file(p, chunk_rows, columns, "gzip")
    elif p.suffix == ".csv":
        yield from _iter_csv_file(p, chunk_rows, columns, None)
    else:
        yield from _iter_parquet_file(p, chunk_rows, columns)


def stream_tradable(path: str | os.PathLike, *, chunk_rows: int = 500_000,
                    mayhem_only: bool = False,
                    min_pool_sol: float = 1.0,
                    price_filter: bool = True,
                    days: tuple[int, ...] | None = None,
                    progress=None) -> Iterator[pd.DataFrame]:
    """Yield normalised, landed, SOL-paired, price-cleaned chunks.

    ``days`` filters to specific UTC day-of-month values (e.g. (27,) for a tape
    that spilled past midnight), because a "24h file" is rarely exactly 24h.
    """
    kept = dropped_thin = dropped_px = seen = 0
    for raw in raw_chunks(path, chunk_rows=chunk_rows):
        seen += len(raw)
        df = C.normalize_trades(raw)
        if days is not None:
            dom = pd.to_datetime(df["ts"], unit="s", utc=True).dt.day
            df = df[dom.isin(days)]
            if df.empty:
                continue
        L = C.landed_sol(df)
        if L.empty:
            continue
        if mayhem_only:
            L = L[L["mayhem"]]
            if L.empty:
                continue
        before = len(L)
        if min_pool_sol > 0:
            d = C.sol_reserve(L)
            L = L[d >= min_pool_sol]
        dropped_thin += before - len(L)
        if L.empty:
            continue
        if price_filter:
            b2 = len(L)
            L, _ = C.filter_price_outliers(L)
            dropped_px += b2 - len(L)
        if L.empty:
            continue
        kept += len(L)
        if progress:
            progress(dict(seen=seen, kept=kept, thin=dropped_thin, px=dropped_px))
        yield L


def stream_stats(**kw) -> dict:
    """Run the stream to the end and return the cleaning ledger."""
    led = {"seen": 0, "kept": 0, "thin": 0, "px": 0}
    for _ in stream_tradable(**kw, progress=led.update):
        pass
    return led


# ---------------------------------------------------------------------------
# wallet-hash shuffle -- makes day-scale FIFO memory-bounded and exact
# ---------------------------------------------------------------------------

def wallet_shard(wallet: str, n: int) -> int:
    """Stable shard id for a wallet.

    FIFO matching is strictly per (wallet, mint), so hashing on the wallet keeps
    every lot and every matching sell in the same shard. That makes the split
    exact: no cross-shard state, no approximation. crc32 is used rather than
    hash() because Python randomises string hashing per process.
    """
    import zlib
    return zlib.crc32(str(wallet).encode()) % n


def bank_key(obj) -> np.ndarray:
    """Slot-block id per row (absolute, so blocks line up without knowing the
    tape's first slot). Accepts a chunk frame or a bare slot array."""
    slots = obj["slot"] if isinstance(obj, pd.DataFrame) else obj
    slots = np.asarray(pd.to_numeric(pd.Series(slots), errors="coerce")
                       .fillna(-1).to_numpy(), dtype=np.int64)
    return (slots // int(BANK_SLOTS)).astype(np.int64)


def write_shards(chunks: Iterator[pd.DataFrame], out_dir: Path, n_shards: int,
                 progress=None, key_fn=None) -> dict:
    """Partition tradable chunks into ``n_shards`` parquet files.

    ``key_fn`` maps a chunk to integer shard ids; the default is the wallet hash,
    which makes wallet FIFO exact. Time-bucketing passes ``bank_key`` instead so
    probes can be evaluated one block of slots at a time.
    """
    import pyarrow as pa
    import pyarrow.parquet as pq

    out_dir.mkdir(parents=True, exist_ok=True)
    writers: dict[int, tuple[object, object]] = {}
    schema = None
    rows = 0
    try:
        for chunk in chunks:
            if chunk.empty:
                continue
            chunk = chunk.copy()
            if key_fn is None:
                chunk["_shard"] = [wallet_shard(w, n_shards) for w in chunk["wallet"]]
            else:
                chunk["_shard"] = key_fn(chunk)
            for sid, sub in chunk.groupby("_shard", sort=True):
                sub = sub.drop(columns=["_shard"])
                tbl = pa.Table.from_pandas(sub, preserve_index=False)
                if sid not in writers:
                    path = out_dir / f"shard-{sid:03d}.parquet"
                    writers[sid] = (pq.ParquetWriter(path, tbl.schema), path)
                    schema = tbl.schema
                else:
                    # keep one schema even if a later chunk types a column differently
                    tbl = tbl.cast(writers[sid][0].schema)
                writers[sid][0].write_table(tbl)
            rows += len(chunk)
            if progress:
                progress(dict(sharded_rows=rows, shards_open=len(writers)))
    finally:
        for w, _ in writers.values():
            w.close()
    return {"rows": rows, "shards": len(writers), "dir": str(out_dir)}


# ---------------------------------------------------------------------------
# vectorised FIFO -- the day-scale replacement for C.wallet_roundtrips
# ---------------------------------------------------------------------------

def vector_fifo(landed: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """FIFO round trips, one row per *closing sell* instead of per lot closed.

    Cycle 1's `C.wallet_roundtrips` walks rows in Python: fine at 73k rows,
    hopeless at 5M. This is the same accounting in closed form.

    Two ideas make it exact rather than approximate:

    1. Per-token cost is constant within a lot, so the cost basis of any
       prefix of the bought tokens is a piecewise-linear curve. Interpolating
       it at cumulative-token positions prices a whole sell at once:
           cost(sell) = F(cum_tok_end) - F(cum_tok_start)
       with F anchored at (0 tokens, 0 SOL) -- without that anchor np.interp
       clamps and every sell that starts mid-lot prices at zero.
    2. Cycle 1 restarts matching on every sell, so a bag sold before its buy
       must not match that later buy. Tracking cumulative matched tokens
           M_i = min(M_{i-1} + sold_i, bought_at_i)
               = S_i + min(0, cummin_j(B_j - S_j))
       reproduces that per-sell reset exactly, with no scalar loop.

    Disclosed granularity differences vs cycle 1: a sell closing several lots
    is one row here and several there, and the reported hold runs from the
    earliest lot the sell touches. Per-wallet SOL totals agree exactly;
    per-wallet *median* returns differ slightly because the weighting of rows
    differs. `validate_cycle1()` checks this on the 5-min tape.
    """
    need = {"wallet", "mint", "side", "tokens", "sol", "fee_sol", "tip_sol",
            "slot", "idx", "seq", "venue", "mayhem"}
    missing = need - set(landed.columns)
    if missing:
        raise ValueError(f"vector_fifo needs columns: {sorted(missing)}")

    d = landed[landed["side"].isin(("buy", "sell"))].sort_values(
        ["wallet", "mint", "slot", "idx", "seq"], kind="stable")
    empty_stats = {"pairs": 0, "sells": 0, "bag_pairs": 0, "pairs_no_buy": 0}
    if d.empty:
        return pd.DataFrame(), empty_stats

    w = d["wallet"].to_numpy(object)
    m = d["mint"].to_numpy(object)
    side = d["side"].to_numpy(object)
    tok = d["tokens"].to_numpy(float)
    sol = d["sol"].to_numpy(float)
    fee = d["fee_sol"].to_numpy(float)
    tip = d["tip_sol"].to_numpy(float)
    slot = d["slot"].to_numpy(np.int64)
    ven = d["venue"].to_numpy(object)
    may = d["mayhem"].to_numpy(bool)
    t22 = (d["token_2022"].to_numpy(bool) if "token_2022" in d.columns
           else np.zeros(len(d), dtype=bool))

    new_pair = np.empty(len(d), dtype=bool)
    new_pair[0] = True
    new_pair[1:] = (w[1:] != w[:-1]) | (m[1:] != m[:-1])
    starts = np.flatnonzero(new_pair)
    ends = np.append(starts[1:], len(d))

    parts: list[pd.DataFrame] = []
    pairs = bags = no_buy = 0
    for a, b in zip(starts, ends):
        pairs += 1
        sl = slice(a, b)
        is_buy = side[sl] == "buy"
        if not is_buy.any():
            no_buy += int(len(side[sl]))
            continue
        bought = np.cumsum(np.where(is_buy, tok[sl], 0.0))
        spent = np.cumsum(np.where(is_buy, (sol + fee + tip)[sl], 0.0))
        sold = np.cumsum(np.where(is_buy, 0.0, tok[sl]))

        # cost curve: only lots that actually advance the token count
        adv = np.concatenate(([True], np.diff(bought) > 0)) & (bought > 0)
        adv = adv & is_buy
        if not adv.any():
            continue
        xp = np.concatenate(([0.0], bought[adv]))
        fp = np.concatenate(([0.0], spent[adv]))

        sell_pos = np.flatnonzero(~is_buy)
        if sell_pos.size == 0:
            continue
        s_tok = tok[sl][sell_pos]
        s_sold = sold[sell_pos]
        s_bought = bought[sell_pos]
        # cumulative matched tokens, index-aligned to the sells
        run_min = np.minimum.accumulate(s_bought - s_sold)
        matched_end = s_sold + np.minimum(0.0, run_min)
        if np.any(matched_end < 0):
            matched_end = np.maximum(matched_end, 0.0)
        matched_start = np.concatenate(([0.0], matched_end[:-1]))
        take = matched_end - matched_start
        # informational: this pair sold more than it had already bought, so the
        # per-sell reset (cycle 1's behaviour) is what the recurrence encodes
        if run_min.size and run_min.min() < 0:
            bags += 1
        ok = take > 1e-12
        if not ok.any():
            continue
        cost = np.interp(matched_end, xp, fp) - np.interp(matched_start, xp, fp)
        net = (sol - fee - tip)[sl][sell_pos]
        proc = net * np.divide(take, s_tok, out=np.zeros_like(take),
                               where=s_tok > 0)
        lot = np.searchsorted(xp, matched_start, side="right") - 1
        lot = np.clip(lot, 0, None)
        lot_rows = np.flatnonzero(adv)[np.minimum(lot, adv.sum() - 1)]
        parts.append(pd.DataFrame({
            "wallet": np.repeat(w[a], ok.sum()),
            "mint": np.repeat(m[a], ok.sum()),
            "open_slot": slot[sl][lot_rows][ok],
            "close_slot": slot[sl][sell_pos][ok],
            "tokens": take[ok],
            "cost_sol": cost[ok],
            "proceeds_sol": proc[ok],
            "venue": ven[sl][sell_pos][ok],
            "mayhem": may[sl][sell_pos][ok],
            "token_2022": t22[sl][sell_pos][ok],
        }))

    if not parts:
        return pd.DataFrame(), {"pairs": pairs, "sells": 0,
                                "bag_pairs": bags, "pairs_no_buy": no_buy}
    rt = pd.concat(parts, ignore_index=True)
    rt["hold"] = rt["close_slot"] - rt["open_slot"]
    rt["pnl_sol"] = rt["proceeds_sol"] - rt["cost_sol"]
    rt["ret"] = np.where(rt["cost_sol"] > 0,
                         rt["proceeds_sol"] / rt["cost_sol"] - 1.0, np.nan)
    return rt, {"pairs": pairs, "sells": int(len(rt)),
                "bag_pairs": bags, "pairs_no_buy": no_buy}


def validate_cycle1(tape_dir: str) -> dict:
    """Vectorised FIFO vs cycle 1's scalar FIFO on the same landed trades."""
    l, _ = C.tradable(C.Tape(tape_dir))
    old = C.wallet_roundtrips(l)
    new, stats = vector_fifo(l)
    j = old.groupby("wallet").pnl_sol.sum().align(
        new.groupby("wallet").pnl_sol.sum(), join="inner")
    mo = old.groupby("wallet").ret.median()
    mn = new.groupby("wallet").ret.median()
    shared = mo.index.intersection(mn.index)
    corr = (float(mo[shared].corr(mn[shared]))
            if len(shared) > 2 else float("nan"))
    return {
        "rows": int(len(l)),
        "roundtrips_old": int(len(old)),
        "roundtrips_new": int(len(new)),
        "pnl_total_old": float(old.pnl_sol.sum()),
        "pnl_total_new": float(new.pnl_sol.sum()),
        "pnl_total_abs_diff": float(abs(old.pnl_sol.sum() - new.pnl_sol.sum())),
        "wallets_old": int(old.wallet.nunique()),
        "wallets_new": int(new.wallet.nunique()),
        "per_wallet_max_abs_diff": float((j[0] - j[1]).abs().max()),
        "per_wallet_median_ret_corr": corr,
        "shared_wallets": int(len(shared)),
        "pooled_median_ret_old": float(old.ret.median()),
        "pooled_median_ret_new": float(new.ret.median()),
        "stats": stats,
    }


def iter_blocks(bucket_dir: Path, max_hold_slots: int, max_delay: int) -> Iterator[dict]:
    """Yield each slot-bucket with a lookahead block attached.

    Probes are built from ``core`` only; ``prices`` includes the next block so
    an exit that lands after the bucket boundary is priced off real prints
    instead of being marked "stuck" at the boundary. The margin is checked, not
    assumed: a block must cover the core's last slot plus the longest
    hold+delay, or this refuses to run.
    """
    files = sorted(bucket_dir.glob("shard-*.parquet"))
    need = max_hold_slots + max_delay
    for i, fp in enumerate(files):
        core = pd.read_parquet(fp)
        if core.empty:
            continue
        nxt = pd.read_parquet(files[i + 1]) if i + 1 < len(files) else None
        prices = core if nxt is None or nxt.empty else pd.concat(
            [core, nxt], ignore_index=True)
        core_max = int(core["slot"].max())
        have = int(prices["slot"].max())
        if nxt is not None and have < core_max + need:
            raise SystemExit(
                f"bucket {fp.name}: lookahead reaches slot {have:,} but needs "
                f"{core_max + need:,}; widen the bucket or shrink the hold grid")
        yield {"id": int(fp.stem.split("-")[-1]), "core": core, "prices": prices,
               "has_lookahead": nxt is not None and not nxt.empty}
