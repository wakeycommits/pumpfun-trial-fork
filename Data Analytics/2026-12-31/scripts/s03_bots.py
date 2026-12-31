#!/usr/bin/env python3
"""s03 -- fingerprint the profitable bots, then name the edge each one is running.

The brief's step 2 is "figure out their edges". PnL alone does not tell you the
edge; behaviour does. For every wallet that cleared s02's bar this script
measures *how* it traded, not how much it made:

  entry_age_slots     slots between the coin's first appearance and the entry
                      -> launch sniper vs latecomer
  mm_score            how often its buy/sell flow alternates on the same coin
                      -> spread capture vs directional
  med_hold            reaction budget it needs
  exit_quality        exit price / best price the coin reached afterwards
                      -> does it sell into strength or hold the bag?
  whale_lag           slots since the last >=WHALE_SOL buy on the same coin
                      -> following size, or front-running it
  dev_flag            is it the creator/payer of a launch -> insider

Those features are then mapped to a named archetype by a small rule set. The
archetype is the *hypothesis*; s04 is where each one gets tested as a
counterfactual that a new wallet could actually execute.

Outputs: 03_bots.csv, 03_archetypes.md, 03_bots.json
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

WHALE_SOL = 0.5
NEAR_LAUNCH_SLOTS = 30
MIN_RT = 10


def slug(w: str) -> str:
    return re.sub(r"\W+", "", str(w))[:10]


def entry_age(rt: pd.DataFrame, first_slot: pd.Series) -> pd.Series:
    fs = rt["mint"].map(first_slot)
    return (rt["open_slot"] - fs).astype(float)


def mm_score(L: pd.DataFrame, wallets: set[str]) -> pd.Series:
    """Fraction of (wallet, coin) pairs where flow genuinely alternates.

    A round-tripper buys, waits, sells. A spread-capturer interleaves: buy,
    sell, buy, sell on the same coin with several sells per coin. Counting
    distinct alternating runs separates the two without guessing.
    """
    d = L[L["wallet"].isin(wallets) & L["side"].isin(("buy", "sell"))]
    out = {}
    for (wallet, mint), sub in d.groupby(["wallet", "mint"], sort=False):
        s = sub.sort_values(["slot", "idx", "seq"], kind="stable")["side"].to_numpy()
        if len(s) < 4:
            out.setdefault(wallet, []).append(0.0)
            continue
        switches = int((s[1:] != s[:-1]).sum())
        # 1.0 = perfectly interleaved (MM), 0.0 = one block of buys then sells
        out.setdefault(wallet, []).append(switches / (len(s) - 1))
    return pd.Series({w: float(np.mean(v)) for w, v in out.items()})


def classify(r) -> str:
    if r["dev_flag"]:
        return "insider / dev"
    if r["mm_score"] >= 0.55 and r["n_rt"] >= 30:
        return "spread capture (market maker)"
    if r["share_near_launch"] >= 0.5:
        return "launch sniper"
    if r["med_hold"] >= 200:
        return "swing / holder"
    if r["med_hold"] <= 60:
        return "fast scalper"
    return "patient reverter"


def main() -> int:
    ap = C.base_parser(__doc__)
    ap.add_argument("--roundtrips", default=None,
                    help="reuse 02_roundtrips.parquet instead of recomputing")
    a = ap.parse_args()
    out = C.ensure_out(a.out)
    tape = C.Tape(a.tape)
    L, prov = C.tradable(tape)

    rt_path = Path(a.roundtrips) if a.roundtrips else out / f"02_roundtrips{C.tagify(a.tag)}.parquet"
    if rt_path.exists():
        rt = pd.read_parquet(rt_path)
        print(f"[s03] reusing {rt_path}")
    else:
        rt = C.wallet_roundtrips(L)

    first_slot = L.groupby("mint")["slot"].min()
    launches = tape.table("launches")
    launch_slot = (launches.set_index("mint")["slot"].astype("int64")
                   if launches is not None else pd.Series(dtype="int64"))

    # -- per-round-trip features -------------------------------------------
    rt = rt.copy()
    rt["entry_age"] = entry_age(rt, first_slot)
    rt["near_launch"] = rt["entry_age"] <= NEAR_LAUNCH_SLOTS

    # ex-post: did the coin keep running after the bot left? (exit quality)
    best_after = {}
    for mint, sub in L.groupby("mint", sort=False):
        best_after[mint] = float(sub["price"].max())
    rt["coin_max_price"] = rt["mint"].map(best_after)
    exit_px = rt["proceeds_sol"] / rt["tokens"]
    rt["exit_vs_max"] = exit_px / rt["coin_max_price"]

    # whale lag: slots since the last >=WHALE_SOL buy on the same coin
    whales = (L[(L["side"] == "buy") & (L["sol"] >= WHALE_SOL)]
              .sort_values(["mint", "slot"])[["mint", "slot"]])
    whale_by_mint = {m: s.to_numpy(np.int64) for m, s in
                     whales.groupby("mint")["slot"]}
    lags = []
    for r in rt.itertuples(index=False):
        arr = whale_by_mint.get(r.mint)
        if arr is None:
            lags.append(np.nan)
            continue
        i = int(np.searchsorted(arr, r.open_slot, side="right")) - 1
        lags.append(float(r.open_slot - arr[i]) if i >= 0 else np.nan)
    rt["whale_lag"] = lags

    # -- per-wallet aggregation --------------------------------------------
    cand = (rt.groupby("wallet")
              .agg(n_rt=("ret", "size"),
                   med_ret=("ret", "median"),
                   mean_ret=("ret", "mean"),
                   win=("ret", lambda s: float((s > 0).mean())),
                   pnl=("pnl_sol", "sum"),
                   med_cost=("cost_sol", "median"),
                   med_hold=("hold", "median"),
                   med_entry_age=("entry_age", "median"),
                   share_near_launch=("near_launch", "mean"),
                   med_exit_vs_max=("exit_vs_max", "median"),
                   med_whale_lag=("whale_lag", "median"),
                   mayhem=("mayhem", "mean")))
    cand = cand[cand["n_rt"] >= MIN_RT].copy()

    devs = set()
    if launches is not None:
        for c in ("creator", "payer"):
            if c in launches.columns:
                devs |= set(launches[c].dropna().astype(str))
    cand["dev_flag"] = [w in devs for w in cand.index]
    cand["mm_score"] = mm_score(L, set(cand.index)).reindex(cand.index).fillna(0.0)

    # peak capital, recomputed here so s03 stands alone
    peaks = {}
    for wallet, sub in rt.groupby("wallet", sort=False):
        ev = []
        for r in sub.itertuples(index=False):
            ev.append((r.open_slot, 1, r.cost_sol))
            ev.append((r.close_slot, -1, -r.cost_sol))
        ev.sort()
        cur = best = 0.0
        for _, _, d in ev:
            cur += d
            best = max(best, cur)
        peaks[wallet] = best
    cand["peak_capital_sol"] = pd.Series(peaks).reindex(cand.index)
    cand["archetype"] = cand.apply(classify, axis=1)
    cand = cand.reset_index().sort_values("pnl", ascending=False)
    cand.to_csv(out / f"03_bots{C.tagify(a.tag)}.csv", index=False)

    # -- report ------------------------------------------------------------
    A = ["# s03 -- profitable bots and the edge each is running", ""]
    A.append(f"Population: **{len(cand):,} wallets with >={MIN_RT} closed round trips.** "
             "Archetype is assigned by the rule set in `s03_bots.py:classify`; it is a "
             "hypothesis generator, not a verdict.")
    A.append("")
    A.append("## Archetype census")
    A.append("")
    A.append("| archetype | wallets | med ret (pooled) | total PnL SOL | med hold | med entry age | med whale lag | mayhem% |")
    A.append("|---|---|---|---|---|---|---|---|")
    for arch, sub in sorted(cand.groupby("archetype"), key=lambda kv: -len(kv[1])):
        lag = sub["med_whale_lag"].median()
        lag_s = "n/a" if not np.isfinite(lag) else f"{lag:.0f}"
        A.append(f"| {arch} | {len(sub)} | {C.pct(float(sub['med_ret'].median()))} | "
                 f"{sub['pnl'].sum():+.3f} | {sub['med_hold'].median():.0f} | "
                 f"{sub['med_entry_age'].median():.0f} | {lag_s} | "
                 f"{100 * sub['mayhem'].mean():.0f} |")
    A.append("")

    A.append("## The wallets worth copying, and why")
    A.append("")
    A.append("Ranked by median round-trip return among wallets whose peak capital is "
             "under 0.35 SOL (~$50 of headroom around a $7 start). These are the ones a "
             "new account could actually shadow.")
    A.append("")
    A.append("| wallet | archetype | med ret | n rt | win% | med cost | peak cap | med hold | entry age | exit vs coin max |")
    A.append("|---|---|---|---|---|---|---|---|---|---|")
    cheap = cand[(cand["peak_capital_sol"] <= 0.35) & (cand["med_ret"] > 0)]
    for r in cheap.sort_values("med_ret", ascending=False).head(15).itertuples(index=False):
        A.append(f"| `{slug(r.wallet)}…` | {r.archetype} | {C.pct(r.med_ret)} | {r.n_rt} | "
                 f"{100 * r.win:.0f} | {r.med_cost:.3f} | {r.peak_capital_sol:.3f} | "
                 f"{r.med_hold:.0f} | {r.med_entry_age:.0f} | "
                 f"{100 * r.med_exit_vs_max:.0f}% |")
    A.append("")

    A.append("## Reading the features")
    A.append("")
    A.append(f"- **entry age**: median slots from a coin's first trade to the bot's buy. "
             f"Under {NEAR_LAUNCH_SLOTS} means it is fishing in launches; hundreds means it "
             "trades established coins.")
    A.append("- **exit vs coin max**: exit price divided by the highest price that coin ever "
             "reached in the window. Near 100% means it sold at the top; low means it left "
             "money (or got out before a dump it did not cause).")
    A.append(f"- **whale lag**: slots since the last >={WHALE_SOL} SOL buy on the same coin. "
             "0 means it is riding the same slot as size; large means it arrives late.")
    A.append("- **mm_score** >=0.55 with many round trips is spread capture: it is not "
             "predicting direction, it is selling liquidity to whoever does.")
    A.append("")
    A.append("## What this implies for a new $7 bot")
    A.append("")
    mm = cand[cand["archetype"] == "spread capture (market maker)"]
    if len(mm):
        A.append(f"- Spread capture is real but capital-hungry: {len(mm)} wallets, median peak "
                 f"capital {mm['peak_capital_sol'].median():.2f} SOL, median hold "
                 f"{mm['med_hold'].median():.0f} slots. At 0.05 SOL clips that is a different "
                 "business, and s04/s05 test whether a 0.05 SOL clip still clears fees.")
    sn = cand[cand["archetype"] == "launch sniper"]
    if len(sn):
        A.append(f"- Launch sniping: {len(sn)} wallets, median return "
                 f"{C.pct(float(sn['med_ret'].median()))}, median entry age "
                 f"{sn['med_entry_age'].median():.0f} slots, median peak capital "
                 f"{sn['peak_capital_sol'].median():.2f} SOL. Cheap to run, so this is the "
                 "high-priority probe.")
    fast = cand[cand["archetype"] == "fast scalper"]
    if len(fast):
        A.append(f"- Fast scalping: {len(fast)} wallets, pooled median "
                 f"{C.pct(float(fast['med_ret'].median()))}. Holds "
                 f"{fast['med_hold'].median():.0f} slots -- this is the archetype that "
                 "needs slot-level speed, so it is the wrong answer for the brief unless "
                 "nothing slower works.")
    A.append("")

    md = out / f"03_archetypes{C.tagify(a.tag)}.md"
    md.write_text("\n".join(A) + "\n")
    C.write_json(out / f"03_bots{C.tagify(a.tag)}.json", {
        "n_wallets": int(len(cand)),
        "archetypes": {k: int(v) for k, v in cand["archetype"].value_counts().items()},
        "cheap_candidates": cheap.sort_values("med_ret", ascending=False).head(25)[
            ["wallet", "archetype", "med_ret", "n_rt", "win", "med_cost",
             "peak_capital_sol", "med_hold", "med_entry_age", "mayhem"]].to_dict(orient="records"),
    })
    print("\n".join(A))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
