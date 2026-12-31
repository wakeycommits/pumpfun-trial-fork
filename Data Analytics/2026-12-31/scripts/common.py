"""Shared utilities for the Dec-27 / Dec-26 pumpfun scan pack.

TAPE SOURCE CONTRACT
--------------------
Every script takes ``--tape PATH`` which may be any of:

  * a ``.zip`` holding ``<subdir>/trades.{parquet,csv}`` plus optional aux tables
  * a directory holding those same files (either directly or one level down)
  * a single ``.csv`` / ``.csv.gz`` / ``.parquet`` with just the *trades* table

Aux tables (trade-detail, launches, events, graduations, liquidity) are
optional. Every script degrades gracefully and records which tables it had in
its output, so a thin tape never silently produces a fat claim.

UNITS
-----
Money is always SOL (float). ``sol_lamports`` is divided by 1e9 on load.
Price is always SOL per token. Never compare lamport-denominated and
SOL-denominated numbers; the canonical column is ``sol``.
"""
from __future__ import annotations

import io
import json
import math
import os
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# constants
# ---------------------------------------------------------------------------

SOL_MINT = "So11111111111111111111111111111111111111112"

AUX_TABLES = ("trade-detail", "launches", "events", "graduations", "liquidity")

#: per-side fee on the pump.fun bonding curve: 95 bps protocol + 30 bps creator.
#: Verified against trade-detail (protocol_fee_bps=95, creator_fee_bps=30).
CURVE_FEE_BPS = 125.0

#: per-side pump-amm (pumpswap) LP fee. Verified against trade-detail lp_fee_bps=25.
SWAP_FEE_BPS = 25.0

#: default adverse-selection haircut applied to *both* legs of a simulated fill.
#: A $7 (0.05 SOL) order against a 30-200 SOL pool is worth roughly 2-17 bps of
#: impact, so 20 bps per leg is deliberately conservative. s05 sweeps this.
DEFAULT_IMPACT_BPS = 20.0

TRADES_COLUMNS = {
    "sol_lamports": "sol_lamports",
    "token_amount": "token_amount",
}


# ---------------------------------------------------------------------------
# tape loading
# ---------------------------------------------------------------------------

def _find_member(names: Iterable[str], table: str) -> str | None:
    """Return the zip member for ``table``, preferring parquet over csv."""
    names = list(names)
    for ext in (".parquet", ".csv"):
        hits = [n for n in names
                if Path(n).name in (f"{table}{ext}", f"{table}{ext}.gz")
                and not n.startswith("__MACOSX")]
        if hits:
            # shortest path wins (shallowest directory)
            return sorted(hits, key=lambda s: (s.count("/"), s))[0]
    return None


def _read_any(fp_or_path, suffix: str) -> pd.DataFrame:
    suffix = suffix.lower()
    if suffix.endswith(".parquet"):
        return pd.read_parquet(fp_or_path)
    if suffix.endswith(".gz"):
        return pd.read_csv(fp_or_path, compression="gzip", low_memory=False)
    return pd.read_csv(fp_or_path, low_memory=False)


class Tape:
    """Lazy, format-agnostic handle on a pumpdata tape."""

    def __init__(self, path: str | os.PathLike):
        self.path = Path(path)
        if not self.path.exists():
            raise FileNotFoundError(self.path)
        self._zip: zipfile.ZipFile | None = None
        self._cache: dict[str, pd.DataFrame | None] = {}
        self._members: list[str] = []
        self.kind = "unknown"

        if self.path.is_file() and zipfile.is_zipfile(self.path):
            self.kind = "zip"
            self._zip = zipfile.ZipFile(self.path)
            self._members = self._zip.namelist()
        elif self.path.is_dir():
            self.kind = "dir"
            self._members = [str(p.relative_to(self.path))
                             for p in self.path.rglob("*") if p.is_file()]
        elif self.path.is_file():
            self.kind = "single-file"
        else:  # pragma: no cover
            raise ValueError(f"unsupported tape: {self.path}")

    # -- introspection ------------------------------------------------------
    def has(self, table: str) -> bool:
        if self.kind == "single-file":
            return table == "trades"
        return _find_member(self._members, table) is not None

    @property
    def tables(self) -> list[str]:
        return [t for t in ("trades",) + AUX_TABLES if self.has(t)]

    def describe(self) -> dict:
        return {
            "tape": str(self.path),
            "kind": self.kind,
            "tables": self.tables,
            "missing": [t for t in ("trades",) + AUX_TABLES if not self.has(t)],
        }

    # -- reading ------------------------------------------------------------
    def table(self, name: str) -> pd.DataFrame | None:
        if name in self._cache:
            return self._cache[name]
        df = self._read_table(name)
        self._cache[name] = df
        return df

    def _read_table(self, name: str) -> pd.DataFrame | None:
        if self.kind == "single-file":
            if name != "trades":
                return None
            return _read_any(self.path, self.path.name)
        member = _find_member(self._members, name)
        if member is None:
            return None
        if self._zip is not None:
            raw = self._zip.read(member)
            return _read_any(io.BytesIO(raw), member)
        return _read_any(self.path / member, member)


# ---------------------------------------------------------------------------
# normalisation
# ---------------------------------------------------------------------------

def load_trades(tape: Tape) -> pd.DataFrame:
    """Load the trades table into a normalised frame.

    Added columns: ``sol`` (float SOL), ``tokens`` (float), ``fee_sol``,
    ``tip_sol``, ``price`` (SOL per token, NaN where undefined),
    ``mayhem``/``failed``/``token_2022`` as bool, ``side`` as str.
    """
    raw = tape.table("trades")
    if raw is None:
        raise SystemExit(f"no trades table in {tape.path}")
    return normalize_trades(raw)


def normalize_trades(raw: pd.DataFrame) -> pd.DataFrame:
    """Normalise a *chunk* of the trades table. Same output as load_trades.

    Split out of ``load_trades`` so cycle 2's streaming reader can normalise one
    block at a time without ever holding a whole day in memory.
    """
    df = raw.copy()

    df["ts"] = pd.to_numeric(df["ts"], errors="coerce").astype("int64")
    for c in ("slot", "idx", "seq"):
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(-1).astype("int64")
    for c in ("mayhem", "failed", "token_2022", "migration_pool", "multi_hop"):
        if c in df.columns:
            df[c] = df[c].map(_to_bool)
    df["side"] = df.get("side", pd.Series(index=df.index, dtype="object")).astype("object")
    df["venue"] = df["venue"].astype(str)

    df["sol"] = pd.to_numeric(df.get("sol_lamports"), errors="coerce") / 1e9
    df["tokens"] = pd.to_numeric(df.get("token_amount"), errors="coerce")
    df["fee_sol"] = pd.to_numeric(df.get("fee_lamports"), errors="coerce").fillna(0) / 1e9
    df["tip_sol"] = pd.to_numeric(df.get("tip_lamports"), errors="coerce").fillna(0) / 1e9
    df["is_sol_pair"] = df.get("quote_mint", SOL_MINT).astype(str) == SOL_MINT

    # -- prices ------------------------------------------------------------
    # Two independent estimators, and the choice between them matters more
    # than anything else in this pack.
    #
    # `price_trade` = sol_lamports / token_amount. Cheap, but it silently
    # breaks on dust trades: a sell recorded as 11 lamports against 5.9e10
    # tokens implies a price 6 orders of magnitude below the pool. Left
    # unfiltered it manufactures 1e6x "returns" and destroys every mean.
    #
    # `price_res` reads the pool reserves instead. Decoded from the tape and
    # verified against realised trade prices (median ratio 1.000):
    #     curve     r1 = virtual SOL reserve (lamports), r2 = virtual token
    #               reserve (raw)  ->  price = r1 / (r2 * 1e9)
    #     pumpswap  r1/r2 are the two pool reserves, orientation given by
    #               pool_base_mint: SOL base -> r2/(r1*1e9), else r1/(r2*1e9)
    # Reserve prices survive dust trades because they are the pool's state,
    # not the trade's arithmetic.
    for c in ("r1", "r2"):
        df[c] = pd.to_numeric(df.get(c), errors="coerce")
    df["price_trade"] = np.where((df["tokens"] > 0) & (df["sol"] > 0),
                                 df["sol"] / df["tokens"], np.nan)
    ok = (df["r1"] > 1e3) & (df["r2"] > 1e3)
    # NOTE: the two venues encode reserves in *opposite* orders. Verified
    # empirically against realised trade prices (median ratio 0.999 for
    # pumpswap, 1.000 for curve, 95% of prints within 2x):
    #   curve     price = r1 / (r2 * 1e9)     r1 = virtual SOL (lamports)
    #   pumpswap  price = r2 / (r1 * 1e9)     r1 = token reserve, r2 = SOL lamports
    # pumpswap keeps that order whether or not pool_base_mint is SOL; keying off
    # pool_base_mint instead inverts ~32% of pools and manufactures ~1e6x
    # phantom returns at the curve->pumpswap migration boundary.
    curve_px = df["r1"] / (df["r2"] * 1e9)
    swap_px = df["r2"] / (df["r1"] * 1e9)
    df["price_res"] = np.where(ok, np.where(df["venue"] == "pumpswap", swap_px, curve_px), np.nan)

    df["price"] = df["price_res"]
    df["price_source"] = np.where(df["price_res"].notna(), "reserves", "trade")
    df["price"] = df["price"].fillna(df["price_trade"])
    return df


#: a price this far from its own coin's rolling median is treated as corruption
PRICE_JUMP_FACTOR = 50.0
ROLL_WINDOW = 15


def filter_price_outliers(df: pd.DataFrame,
                          jump: float = PRICE_JUMP_FACTOR,
                          window: int = ROLL_WINDOW) -> tuple[pd.DataFrame, dict]:
    """Drop physically implausible price prints.

    A coin may legitimately move 10x in this window, but not 50x between
    neighbouring prints without reversing immediately. We compare each print
    to the centred rolling median of its own coin's accepted prints and drop
    outliers, iterating until the survivor set is stable. Dropping prints
    loses volume information but never invents a return; keeping them does.
    """
    if df.empty:
        return df, {"dropped": 0, "kept": 0}
    d = df.sort_values(["mint", "slot", "idx", "seq"], kind="stable")
    keep = np.ones(len(d), dtype=bool)
    lp = np.log(d["price"].to_numpy(float))
    groups = [v for v in d.groupby("mint", sort=False).indices.values()]
    for _ in range(4):
        roll = np.full(len(d), np.nan)
        for idx in groups:
            roll[idx] = (pd.Series(lp[idx])
                         .rolling(window, center=True, min_periods=1).median()
                         .to_numpy(float))
        new_keep = np.abs(lp - roll) <= np.log(jump)
        # the last print always anchors the path (it is somebody's real exit);
        # the first print does not -- a pool-seeded launch print that is
        # orders of magnitude off the coin's own opening range is corruption,
        # and keeping it manufactures a fake entry price.
        for idx in groups:
            new_keep[idx[-1]] = True
        if (new_keep == keep).all():
            break
        keep = new_keep
    stats = {"dropped": int((~keep).sum()), "kept": int(keep.sum()),
             "dropped_share": float((~keep).mean())}
    return d[keep].copy(), stats


def sol_reserve(df: pd.DataFrame) -> np.ndarray:
    """SOL-side pool depth, in SOL, from the decoded reserve columns."""
    return np.where(df["venue"] == "pumpswap",
                    df["r2"].to_numpy(float) / 1e9,
                    df["r1"].to_numpy(float) / 1e9)


def tradable(tape: "Tape", *, mayhem_only: bool = False,
             dedupe: bool = True, price_filter: bool = True,
             min_pool_sol: float = 1.0):
    """The one entry point every analysis script uses.

    Loads the tape, keeps landed SOL-paired priceable rows, optionally filters
    implausible price prints, and reports what it did. Returns
    ``(landed, provenance)``.
    """
    df = load_trades(tape)
    L = landed_sol(df)
    prov = {"rows_raw": int(len(df)), "rows_after_landed": int(len(L))}
    if dedupe:
        before = len(L)
        L = L.drop_duplicates(["slot", "idx", "seq"])
        prov["duplicates_dropped"] = int(before - len(L))
    if price_filter:
        L, pstats = filter_price_outliers(L)
        prov.update({f"price_{k}": v for k, v in pstats.items()})
    if min_pool_sol > 0:
        # A print from a pool holding under ~1 SOL of depth is not a price
        # anybody could trade against: every remaining >10x price step in this
        # tape sits in such a pool. 0.05 SOL against 0.02 SOL of depth is not
        # a fill, it is the whole pool.
        d = sol_reserve(L)
        before = len(L)
        L = L[d >= min_pool_sol].copy()
        prov["min_pool_sol"] = min_pool_sol
        prov["thin_pool_dropped"] = int(before - len(L))
    if mayhem_only:
        L = L[L["mayhem"]].copy()
        prov["mayhem_only"] = True
    prov["rows_final"] = int(len(L))
    prov["price_source"] = L["price_source"].value_counts().to_dict()
    return L.reset_index(drop=True), prov


def _to_bool(x) -> bool:
    if isinstance(x, bool):
        return x
    if x is None:
        return False
    s = str(x).strip().lower()
    return s in ("true", "1", "t", "yes")


def landed_sol(df: pd.DataFrame) -> pd.DataFrame:
    """Landed, SOL-paired, priceable trades only -- the tradable universe."""
    m = (~df["failed"]) & df["is_sol_pair"] & df["price"].notna() & df["sol"].gt(0)
    out = df[m].copy()
    out["side"] = out["side"].fillna("").str.lower()
    return out.sort_values(["slot", "idx", "seq"], kind="stable").reset_index(drop=True)


def fee_bps(venue: str) -> float:
    return SWAP_FEE_BPS if str(venue) == "pumpswap" else CURVE_FEE_BPS


# ---------------------------------------------------------------------------
# price book: read-only price history per mint, for counterfactual fills
# ---------------------------------------------------------------------------

class PriceBook:
    """Per-mint observation history, for ``price as of slot X`` lookups.

    Uses the realised price of landed SOL-paired trades. A hypothetical order
    is priced off the last observation at or before the decision slot; the
    caller adds its own impact/fee haircut. This is the honest ceiling: a real
    order crowds into the same slot and pays worse, which is why every
    simulation carries an impact haircut that s05 sweeps.
    """

    def __init__(self, df: pd.DataFrame):
        self._d: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
        g = df.sort_values(["mint", "slot", "idx", "seq"], kind="stable")
        for mint, sub in g.groupby("mint", sort=False):
            self._d[mint] = (
                sub["slot"].to_numpy(np.int64),
                sub["price"].to_numpy(float),
                sub["venue"].to_numpy(object),
            )

    def has(self, mint: str) -> bool:
        return mint in self._d

    def as_of(self, mint: str, slot: int) -> tuple[float, str, int] | None:
        """Last observation with slot <= ``slot``. Returns (price, venue, slot)."""
        arr = self._d.get(mint)
        if arr is None:
            return None
        slots, prices, venues = arr
        i = int(np.searchsorted(slots, slot, side="right")) - 1
        if i < 0:
            return None
        return float(prices[i]), str(venues[i]), int(slots[i])

    def window(self, mint: str, lo: int, hi: int) -> tuple[np.ndarray, np.ndarray]:
        arr = self._d.get(mint)
        if arr is None:
            return np.empty(0), np.empty(0)
        slots, prices, _ = arr
        a = int(np.searchsorted(slots, lo, side="right"))
        b = int(np.searchsorted(slots, hi, side="right"))
        return slots[a:b], prices[a:b]


# ---------------------------------------------------------------------------
# counterfactual fill model
# ---------------------------------------------------------------------------

def net_return(p0: float, p1: float, venue_in: str, venue_out: str,
               impact_bps: float = DEFAULT_IMPACT_BPS) -> float:
    """Net fractional return of a buy-then-sell round trip.

    Entry pays ``impact`` + per-side fee; exit pays ``impact`` + per-side fee.
    Both legs are priced off realised market prices, so the result is the
    return a same-slot participant would have seen before crowding.
    """
    if not (p0 > 0 and p1 > 0):
        return float("nan")
    cin = p0 * (1.0 + impact_bps / 1e4) * (1.0 + fee_bps(venue_in) / 1e4)
    cout = p1 * (1.0 - impact_bps / 1e4) * (1.0 - fee_bps(venue_out) / 1e4)
    return cout / cin - 1.0


def simulate_exits(book: PriceBook, entries: pd.DataFrame, *,
                   delay_slots: int, hold_slots: int,
                   tp_bps: float | None = None,
                   sl_bps: float | None = None,
                   impact_bps: float = DEFAULT_IMPACT_BPS) -> pd.DataFrame:
    """Simulate one round trip per entry.

    ``entries`` needs columns ``mint`` and ``slot`` (the *signal* slot -- the
    slot in which the information became visible). The fill happens at
    ``slot + delay_slots``, i.e. ``delay_slots`` is the bot's reaction budget,
    the thing the speed sweep varies. Exit is ``hold_slots`` later, or the
    first take-profit / stop-loss touch on the observed path in between.

    Rows are returned for every entry, with a ``status`` column:
      filled    - normal round trip
      no_price  - coin had no observation at/after the fill slot (nothing to buy)
      stuck     - no observation at exit; marked out at the last observed price
    """
    recs: list[dict] = []
    for mint, slot in zip(entries["mint"].to_numpy(object),
                          entries["slot"].to_numpy(np.int64)):
        fill_slot = int(slot) + int(delay_slots)
        hit = book.as_of(mint, fill_slot)
        if hit is None:
            recs.append(dict(mint=mint, signal_slot=int(slot), fill_slot=fill_slot,
                             status="no_price", ret=np.nan))
            continue
        p0, v_in, obs_slot = hit
        target = fill_slot + int(hold_slots)
        slots, prices = book.window(mint, fill_slot, target)
        exit_slot, p1, v_out, status = target, None, None, "filled"

        # take-profit / stop-loss on the observed path, first touch wins
        if tp_bps is not None or sl_bps is not None:
            for s, p in zip(slots, prices):
                if s < fill_slot:
                    continue
                r = p / p0 - 1.0
                if tp_bps is not None and r * 1e4 >= tp_bps:
                    exit_slot, p1, status = int(s), float(p), "tp"
                    break
                if sl_bps is not None and r * 1e4 <= -sl_bps:
                    exit_slot, p1, status = int(s), float(p), "sl"
                    break

        if p1 is None:
            hit2 = book.as_of(mint, target)
            if hit2 is None:
                if len(prices) == 0:
                    continue
                p1, v_out, exit_slot = float(prices[-1]), v_in, int(slots[-1])
                status = "stuck"
            else:
                p1, v_out, _ = hit2

        recs.append(dict(
            mint=mint, signal_slot=int(slot), fill_slot=fill_slot,
            exit_slot=int(exit_slot),
            hold=int(exit_slot) - fill_slot,
            venue_in=v_in, venue_out=v_out,
            p0=p0, p1=float(p1), status=status,
            ret=net_return(p0, float(p1), v_in, v_out, impact_bps),
        ))
    return pd.DataFrame(recs)


# ---------------------------------------------------------------------------
# wallet round-trip reconstruction (FIFO)
# ---------------------------------------------------------------------------

def wallet_roundtrips(landed: pd.DataFrame) -> pd.DataFrame:
    """FIFO-match every (wallet, mint) into closed round trips.

    Cost basis is the SOL actually paid on each buy plus that buy's own tx fee
    and tip; proceeds are the SOL actually received on each sell minus that
    sell's tx fee and tip. Because both amounts come from the chain, the 125bps
    curve fee (or the pumpswap LP fee) is already inside them -- nothing is
    re-applied here. That is the main reason this reconstruction does not share
    the double-counting bug of the earlier fingerprint script.
    """
    d = landed[landed["side"].isin(("buy", "sell"))]
    out: list[dict] = []
    for (wallet, mint), sub in d.groupby(["wallet", "mint"], sort=False):
        sub = sub.sort_values(["slot", "idx", "seq"], kind="stable")
        lots: list[list[float]] = []  # [tokens_left, sol_per_token, open_slot]
        for row in sub.itertuples(index=False):
            if row.side == "buy":
                cost = row.sol + row.fee_sol + row.tip_sol
                lots.append([row.tokens, cost / row.tokens, row.slot])
            else:
                left = row.tokens
                proceeds_pool = row.sol - row.fee_sol - row.tip_sol
                while left > 0 and lots:
                    lot = lots[0]
                    take = min(left, lot[0])
                    if take <= 0:
                        lots.pop(0)
                        continue
                    frac = take / row.tokens
                    cost = take * lot[1]
                    proceeds = proceeds_pool * frac
                    out.append(dict(
                        wallet=wallet, mint=mint,
                        open_slot=int(lot[2]), close_slot=int(row.slot),
                        hold=int(row.slot) - int(lot[2]),
                        tokens=take, cost_sol=cost, proceeds_sol=proceeds,
                        pnl_sol=proceeds - cost,
                        ret=(proceeds / cost - 1.0) if cost > 0 else np.nan,
                        venue=row.venue, mayhem=bool(row.mayhem),
                        token_2022=bool(row.token_2022),
                    ))
                    lot[0] -= take
                    left -= take
                    if lot[0] <= 1e-9:
                        lots.pop(0)
    return pd.DataFrame(out)


def wallet_stats(rt: pd.DataFrame, landed: pd.DataFrame) -> pd.DataFrame:
    """Per-wallet aggregates, including peak concurrent capital deployed."""
    if rt.empty:
        return pd.DataFrame()

    # peak concurrent cost basis: the capital a wallet must have on hand
    peak = {}
    for wallet, sub in rt.groupby("wallet", sort=False):
        ev = []
        for r in sub.itertuples(index=False):
            ev.append((r.open_slot, 1, r.cost_sol))
            ev.append((r.close_slot, -1, -r.cost_sol))
        ev.sort()
        cur = best = 0.0
        for _, _, delta in ev:
            cur += delta
            best = max(best, cur)
        peak[wallet] = best

    g = rt.groupby("wallet")
    stats = pd.DataFrame({
        "n_rt": g.size(),
        "n_mints": g["mint"].nunique(),
        "median_ret": g["ret"].median(),
        "mean_ret": g["ret"].mean(),
        "win_rate": g["ret"].apply(lambda s: float((s > 0).mean())),
        "total_pnl_sol": g["pnl_sol"].sum(),
        "turnover_sol": g["cost_sol"].sum(),
        "median_cost_sol": g["cost_sol"].median(),
        "max_cost_sol": g["cost_sol"].max(),
        "median_hold_slots": g["hold"].median(),
    })
    stats["peak_capital_sol"] = pd.Series(peak)
    stats["pnl_per_turnover"] = stats["total_pnl_sol"] / stats["turnover_sol"].replace(0, np.nan)
    stats["mayhem_share"] = rt.groupby("wallet")["mayhem"].mean()
    stats["swap_share"] = rt.groupby("wallet")["venue"].apply(
        lambda s: float((s == "pumpswap").mean()))
    stats = stats.reset_index()
    return stats.sort_values("total_pnl_sol", ascending=False)


# ---------------------------------------------------------------------------
# statistics helpers
# ---------------------------------------------------------------------------

def bootstrap_ci(x: np.ndarray, n: int = 2000, alpha: float = 0.05,
                 seed: int = 12345) -> tuple[float, float]:
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, x.size, size=(n, x.size))
    means = x[idx].mean(axis=1)
    return (float(np.quantile(means, alpha / 2)), float(np.quantile(means, 1 - alpha / 2)))


def summarise_returns(x: np.ndarray) -> dict:
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return dict(n=0, mean=np.nan, median=np.nan, win_rate=np.nan,
                    lo=np.nan, hi=np.nan, p10=np.nan, p90=np.nan)
    lo, hi = bootstrap_ci(x)
    return dict(n=int(x.size), mean=float(x.mean()), median=float(np.median(x)),
                win_rate=float((x > 0).mean()), lo=lo, hi=hi,
                p10=float(np.quantile(x, 0.10)), p90=float(np.quantile(x, 0.90)))


def pct(x: float, digits: int = 1) -> str:
    return "n/a" if x is None or (isinstance(x, float) and not math.isfinite(x)) \
        else f"{x * 100:+.{digits}f}%"


def sol(x: float, digits: int = 4) -> str:
    return "n/a" if x is None or (isinstance(x, float) and not math.isfinite(x)) \
        else f"{x:+.{digits}f} SOL"


# ---------------------------------------------------------------------------
# CLI plumbing
# ---------------------------------------------------------------------------

def base_parser(description: str):
    import argparse
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--tape", required=True,
                   help="zip, directory, or single trades csv(.gz)/parquet")
    p.add_argument("--out", default="output", help="output directory")
    p.add_argument("--impact-bps", type=float, default=DEFAULT_IMPACT_BPS,
                   help=f"per-leg adverse-selection haircut (default {DEFAULT_IMPACT_BPS})")
    p.add_argument("--tag", default="", help="suffix for output filenames")
    return p


def ensure_out(path: str | os.PathLike) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def write_json(path: Path, obj) -> None:
    def _clean(o):
        if isinstance(o, (np.floating, np.integer)):
            return o.item()
        if isinstance(o, dict):
            return {k: _clean(v) for k, v in o.items()}
        if isinstance(o, (list, tuple)):
            return [_clean(v) for v in o]
        if isinstance(o, float) and not math.isfinite(o):
            return None
        return o
    path.write_text(json.dumps(_clean(obj), indent=2, sort_keys=True) + "\n")


def tagify(tag: str) -> str:
    return f"_{tag}" if tag else ""
