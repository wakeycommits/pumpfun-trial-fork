#!/usr/bin/env python3
"""s02 -- reconstruct every wallet's closed round trips, then rank the winners.

Method (and why it differs from naive PnL):

* FIFO matching per (wallet, mint). A "round trip" is a buy lot fully or partly
  closed by a later sell on the same coin.
* Cost basis = SOL the chain says the wallet paid, plus that buy's own tx fee
  and tip. Proceeds = SOL received, minus that sell's tx fee and tip. Because
  the amounts are chain-reported, the 125 bps curve fee and the 25 bps
  pumpswap LP fee are already inside the numbers. Re-applying a fee constant,
  as the earlier fingerprint script did, double-counts cost.
* Unmatched lots (still open at the end of the tape) are dropped from PnL and
  counted in `n_open_lots`, so a wallet that is merely holding a bag cannot
  look profitable.
* `peak_capital_sol` is the maximum concurrent cost basis, computed on an
  event-time sweep. This is the answer to "how much money does this bot need
  running" -- the binding constraint for a $7 account.

Outputs: 02_wallets.csv, 02_roundtrips.parquet, 02_wallets.md, 02_wallets.json
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

MIN_RT_FOR_RANKING = 3


def main() -> int:
    ap = C.base_parser(__doc__)
    a = ap.parse_args()
    out = C.ensure_out(a.out)
    tape = C.Tape(a.tape)
    L, prov = C.tradable(tape)

    rt = C.wallet_roundtrips(L)
    if rt.empty:
        raise SystemExit("no round trips reconstructed")

    # open lots: bought tokens never sold inside the window
    bought = L[L["side"] == "buy"].groupby(["wallet", "mint"])["tokens"].sum()
    sold = L[L["side"] == "sell"].groupby(["wallet", "mint"])["tokens"].sum()
    open_lots = (bought - sold.reindex(bought.index).fillna(0.0))
    open_lots = open_lots[open_lots > bought * 0.02]
    n_open = open_lots.groupby(level=0).size().rename("n_open_lots")

    stats = C.wallet_stats(rt, L)
    stats = stats.merge(n_open, left_on="wallet", right_index=True, how="left")
    stats["n_open_lots"] = stats["n_open_lots"].fillna(0).astype(int)

    # A wallet whose PnL is mostly one coin is not a repeatable edge.
    top_coin = (rt.groupby(["wallet", "mint"])["pnl_sol"].sum()
                  .groupby(level=0).max().rename("best_coin_pnl_sol"))
    stats = stats.merge(top_coin, left_on="wallet", right_index=True, how="left")
    stats["best_coin_share"] = np.where(
        stats["total_pnl_sol"] > 0,
        stats["best_coin_pnl_sol"] / stats["total_pnl_sol"], np.nan)

    stats = stats.sort_values("total_pnl_sol", ascending=False).reset_index(drop=True)
    stats.to_csv(out / f"02_wallets{C.tagify(a.tag)}.csv", index=False)
    rt.to_parquet(out / f"02_roundtrips{C.tagify(a.tag)}.parquet", index=False)

    # -- report ------------------------------------------------------------
    L_lines = ["# s02 -- who actually made money", ""]
    L_lines.append(
        f"Landing {len(L):,} tradable trades from {L['wallet'].nunique():,} wallets "
        f"into **{len(rt):,} closed round trips** across {rt['mint'].nunique():,} coins.")
    L_lines.append("")
    L_lines.append(f"- wallets with >=1 closed round trip: {len(stats):,}")
    L_lines.append(f"- wallets with >={MIN_RT_FOR_RANKING}: "
                   f"{int((stats['n_rt'] >= MIN_RT_FOR_RANKING).sum()):,} "
                   "(the only population worth ranking)")
    L_lines.append(f"- aggregate realised PnL across all wallets: "
                   f"**{rt['pnl_sol'].sum():+.4f} SOL**")
    L_lines.append(f"- median round trip: {C.pct(rt['ret'].median())}, "
                   f"win rate {100 * (rt['ret'] > 0).mean():.1f}%, "
                   f"n={len(rt):,}")
    L_lines.append("")

    rank = stats[stats["n_rt"] >= MIN_RT_FOR_RANKING].copy()
    L_lines.append("## Top by realised PnL")
    L_lines.append("")
    L_lines.append("| wallet | PnL SOL | n rt | med ret | win% | med cost | peak cap | med hold (slots) | best coin share | mayhem% |")
    L_lines.append("|---|---|---|---|---|---|---|---|---|---|")
    for r in rank.head(15).itertuples(index=False):
        L_lines.append(
            f"| `{r.wallet[:10]}…` | {r.total_pnl_sol:+.4f} | {r.n_rt} | "
            f"{C.pct(r.median_ret)} | {100 * r.win_rate:.0f} | "
            f"{r.median_cost_sol:.3f} | {r.peak_capital_sol:.3f} | "
            f"{r.median_hold_slots:.0f} | "
            f"{'n/a' if not np.isfinite(r.best_coin_share) else f'{100 * r.best_coin_share:.0f}%'} | "
            f"{100 * r.mayhem_share:.0f} |")
    L_lines.append("")

    consistent = rank[(rank["median_ret"] > 0) & (rank["n_rt"] >= 10)]
    L_lines.append("## Top by *median* round-trip return (n>=10) -- the consistency view")
    L_lines.append("")
    L_lines.append("Sorting by PnL rewards one lucky coin; sorting by median return with "
                   "a minimum sample rewards repeatability. This is the list that matters "
                   "for 'consistent profitability', the bar the brief actually set.")
    L_lines.append("")
    L_lines.append("| wallet | med ret | n rt | mean ret | win% | med cost | peak cap | med hold | mints |")
    L_lines.append("|---|---|---|---|---|---|---|---|---|")
    for r in consistent.sort_values("median_ret", ascending=False).head(20).itertuples(index=False):
        L_lines.append(
            f"| `{r.wallet[:10]}…` | {C.pct(r.median_ret)} | {r.n_rt} | "
            f"{C.pct(r.mean_ret)} | {100 * r.win_rate:.0f} | {r.median_cost_sol:.3f} | "
            f"{r.peak_capital_sol:.3f} | {r.median_hold_slots:.0f} | {r.n_mints} |")
    L_lines.append("")
    L_lines.append(f"**{len(consistent):,} of {len(rank):,} wallets "
                   f"({100 * len(consistent) / max(len(rank), 1):.0f}%) with n>=10 clear the "
                   "median-return bar.**")
    L_lines.append("")

    # capital reality check against the $7 (0.05 SOL) brief
    cheap = consistent[consistent["peak_capital_sol"] <= 0.35]
    L_lines.append("## $7 feasibility filter")
    L_lines.append("")
    L_lines.append("0.05 SOL ~= $7. A wallet needs peak capital under roughly 0.35 SOL "
                   "(0.05 entry x a few concurrent positions + headroom) to be a model for "
                   "a $7 start.")
    L_lines.append("")
    L_lines.append(f"- candidates passing median-return AND peak capital <= 0.35 SOL: "
                   f"**{len(cheap)}**")
    if len(cheap):
        for r in cheap.sort_values("median_ret", ascending=False).head(10).itertuples(index=False):
            L_lines.append(f"  - `{r.wallet[:12]}…` med {C.pct(r.median_ret)} over {r.n_rt} rt, "
                           f"peak {r.peak_capital_sol:.3f} SOL, hold {r.median_hold_slots:.0f} slots")
    L_lines.append("")

    # turnover vs return: the fast-bot question, answered in this tape
    fast = rank[rank["n_rt"] >= max(10, rank["n_rt"].quantile(0.90))]
    L_lines.append("## Are the fast bots winning?")
    L_lines.append("")
    if len(fast):
        L_lines.append(f"The top decile by trade count (n>={int(fast['n_rt'].min())}, "
                       f"{len(fast)} wallets) has median round-trip return "
                       f"{C.pct(float(fast['median_ret'].median()))} and mean "
                       f"{C.pct(float(fast['mean_ret'].mean()))}, with "
                       f"{100 * float((fast['median_ret'] > 0).mean()):.0f}% of them positive.")
        sp = np.corrcoef(np.log1p(rank["n_rt"]), rank["median_ret"].fillna(0))[0, 1]
        L_lines.append(f"Correlation between log(trade count) and median return: "
                       f"**{sp:+.2f}**. Negative means churn is not the edge here.")
    L_lines.append("")

    md = out / f"02_wallets{C.tagify(a.tag)}.md"
    md.write_text("\n".join(L_lines) + "\n")
    C.write_json(out / f"02_wallets{C.tagify(a.tag)}.json", {
        "n_roundtrips": int(len(rt)), "n_wallets": int(len(stats)),
        "n_ranked": int(len(rank)), "n_consistent": int(len(consistent)),
        "aggregate_pnl_sol": float(rt["pnl_sol"].sum()),
        "median_ret": float(rt["ret"].median()),
        "win_rate": float((rt["ret"] > 0).mean()),
        "n_cheap_consistent": int(len(cheap)),
        "top_wallets": rank.head(30)[["wallet", "n_rt", "median_ret", "mean_ret",
                                      "win_rate", "peak_capital_sol", "median_cost_sol",
                                      "median_hold_slots", "mayhem_share"]]
                              .to_dict(orient="records"),
    })
    print("\n".join(L_lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
