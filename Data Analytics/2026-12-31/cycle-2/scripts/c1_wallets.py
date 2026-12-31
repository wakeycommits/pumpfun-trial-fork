#!/usr/bin/env python3
"""c1 -- who was profitable on the whole tape, and could a $7 account copy them.

Same accounting as cycle 1's s02, made day-scale:

* FIFO per (wallet, mint) via the vectorised matcher in `stream.py`. Cost basis
  is chain-reported SOL paid plus that buy's fee and tip; proceeds are SOL
  received minus that sell's fee and tip. Unmatched lots are dropped, so a
  wallet holding a bag cannot look profitable.
* Trades are hash-sharded on the wallet first. FIFO state is strictly
  per (wallet, mint), so every lot and every matching sell land in the same
  shard: the split is exact, not an approximation, and memory stays bounded
  no matter how big the tape is.
* `peak_capital_sol` is the maximum concurrent cost basis on an event-time
  sweep -- the money a wallet must have running, which is the binding
  constraint for a $7 (0.05 SOL) account.
* Row granularity differs from cycle 1: one row per closing *sell* rather than
  per lot closed. Per-wallet SOL totals are identical (checked to 1e-11 by
  `c1_validate.py`); per-wallet median returns shift slightly because the
  weighting of rows changes. That is disclosed, not hidden.

Outputs: c1_wallets.csv, c1_wallets.md, c1_wallets.json
"""
from __future__ import annotations

import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bootstrap  # noqa: E402

C, P = bootstrap.C, bootstrap.P
S = bootstrap.S

MIN_RT_RANK = 10          # minimum round trips before a wallet is ranked
MIN_RT_CONSISTENT = 20    # stricter bar for the consistency view
CAP_SOL = 0.35            # ~$7 entry plus a few concurrent slots and headroom


def wallet_extras(rt: pd.DataFrame, landed: pd.DataFrame) -> pd.DataFrame:
    """Open lots and single-coin concentration, as s02 computed them."""
    bought = landed[landed["side"] == "buy"].groupby(["wallet", "mint"])["tokens"].sum()
    sold = landed[landed["side"] == "sell"].groupby(["wallet", "mint"])["tokens"].sum()
    open_lots = bought - sold.reindex(bought.index).fillna(0.0)
    open_lots = open_lots[open_lots > bought * 0.02]
    n_open = open_lots.groupby(level=0).size().rename("n_open_lots")
    top_coin = (rt.groupby(["wallet", "mint"])["pnl_sol"].sum()
                  .groupby(level=0).max().rename("best_coin_pnl_sol"))
    out = pd.DataFrame(index=rt["wallet"].drop_duplicates())
    out = out.join(n_open).join(top_coin)
    out["n_open_lots"] = out["n_open_lots"].fillna(0).astype(int)
    return out.reset_index()


def main() -> int:
    ap = C.base_parser(__doc__)
    ap.set_defaults(tape=str(S.TAPE_DEFAULT), out=str(S.OUT_DEFAULT))
    ap.add_argument("--shards", type=int, default=16, help="wallet hash shards")
    ap.add_argument("--chunk-rows", type=int, default=500_000,
                    help="rows per streaming chunk")
    ap.add_argument("--keep-shards", action="store_true",
                    help="leave the intermediate shard parquets on disk")
    a = ap.parse_args()

    out = C.ensure_out(a.out)
    tag = C.tagify(a.tag)
    tmp = out / f"_c1_shards{tag}"
    if tmp.exists():
        shutil.rmtree(tmp)
    t0 = time.time()

    info = S.discover(a.tape)
    S.log(f"c1: tape {a.tape} -> {info['kind']}, {info['shards']} trade shard(s), "
          f"{info.get('rows_from_footers') or '?'} rows claimed by footers")

    # ---- pass 1: landed tradable trades, partitioned by wallet ------------
    seen = {"n": 0}

    def progress(d):
        seen["n"] += 1
        if seen["n"] % 20 == 0:
            S.log(f"  sharding chunk {seen['n']}: {d['kept']:,} tradable rows kept "
                  f"({d['thin']:,} thin, {d['px']:,} price-dropped)")

    shard_info = S.write_shards(
        S.stream_tradable(a.tape, chunk_rows=a.chunk_rows, progress=progress),
        tmp, a.shards)
    S.log(f"c1: sharded {shard_info['rows']:,} landed trades into "
          f"{shard_info['shards']} shards in {time.time() - t0:.0f}s")

    # ---- pass 2: FIFO per shard (exact: shards are wallet-disjoint) -------
    stats_parts, extras_parts, rets = [], [], []
    fifo_totals = dict(pairs=0, sells=0, bag_pairs=0, pairs_no_buy=0)
    n_shard_files = 0
    for fp in sorted(tmp.glob("shard-*.parquet")):
        n_shard_files += 1
        sub = pd.read_parquet(fp)
        rt, st = S.vector_fifo(sub)
        for k in fifo_totals:
            fifo_totals[k] += int(st.get(k, 0))
        if rt.empty:
            continue
        stats_parts.append(C.wallet_stats(rt, sub))
        extras_parts.append(wallet_extras(rt, sub))
        r = rt["ret"].to_numpy(float)
        rets.append(r[np.isfinite(r)].astype(np.float32))
        del sub, rt
        S.log(f"  shard {n_shard_files}/{shard_info['shards']} done "
              f"({time.time() - t0:.0f}s)")

    if not stats_parts:
        raise SystemExit("c1: no round trips reconstructed -- check the tape")

    stats = pd.concat(stats_parts, ignore_index=True)
    extras = pd.concat(extras_parts, ignore_index=True)
    stats = stats.merge(extras, on="wallet", how="left")
    stats["n_open_lots"] = stats["n_open_lots"].fillna(0).astype(int)
    stats["best_coin_share"] = np.where(
        stats["total_pnl_sol"] > 0,
        stats["best_coin_pnl_sol"] / stats["total_pnl_sol"], np.nan)
    stats = stats.sort_values("total_pnl_sol", ascending=False).reset_index(drop=True)
    stats.to_csv(out / f"c1_wallets{tag}.csv", index=False)

    allret = np.concatenate(rets) if rets else np.array([], dtype=np.float32)
    del rets
    pooled = {
        "n_roundtrips": int(allret.size),
        "median_ret": float(np.median(allret)) if allret.size else float("nan"),
        "mean_ret": float(allret.mean()) if allret.size else float("nan"),
        "win_rate": float((allret > 0).mean()) if allret.size else float("nan"),
        "p10_ret": float(np.quantile(allret, 0.10)) if allret.size else float("nan"),
        "p90_ret": float(np.quantile(allret, 0.90)) if allret.size else float("nan"),
    }

    if not a.keep_shards:
        shutil.rmtree(tmp, ignore_errors=True)

    # ---- report -----------------------------------------------------------
    rank = stats[stats["n_rt"] >= MIN_RT_RANK].copy()
    consist = rank[(rank["median_ret"] > 0) & (rank["n_rt"] >= MIN_RT_CONSISTENT)]
    cheap = consist[consist["peak_capital_sol"] <= CAP_SOL]
    L = ["# c1 -- wallet PnL on the tape", ""]
    L.append(f"Tape: `{a.tape}`  ")
    L.append(f"Tape layout: {info['kind']}, {info['shards']} trade shard(s), "
             f"{info['shards'] - info.get('shards_with_unknown_rows', 0)} row counts "
             f"known from footers  ")
    L.append(f"Landed tradable trades: **{shard_info['rows']:,}**  ")
    L.append(f"Round trips reconstructed: **{pooled['n_roundtrips']:,}** across "
             f"{stats['wallet'].nunique():,} wallets")
    L.append("")
    L.append(f"Pooled round-trip return: median {C.pct(pooled['median_ret'])}, "
             f"mean {C.pct(pooled['mean_ret'])}, win rate "
             f"{100 * pooled['win_rate']:.1f}%, "
             f"p10 {C.pct(pooled['p10_ret'])} / p90 {C.pct(pooled['p90_ret'])}")
    L.append("")
    L.append(f"- wallets with >=1 round trip: {len(stats):,}")
    L.append(f"- wallets with >={MIN_RT_RANK} round trips (rankable): {len(rank):,}")
    L.append(f"- positive *median* return with >={MIN_RT_CONSISTENT} round trips: "
             f"**{len(consist):,}** ({100 * len(consist) / max(len(rank), 1):.1f}% of rankable)")
    L.append(f"- ... and peak capital <= {CAP_SOL} SOL (~$7 scaled): **{len(cheap):,}**")
    L.append("")
    L.append("## Top by realised PnL")
    L.append("")
    L.append("| wallet | PnL SOL | n rt | med ret | win% | med cost | peak cap | med hold | mints | best coin | mayhem% |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rank.head(15).itertuples(index=False):
        L.append(f"| `{r.wallet[:10]}…` | {r.total_pnl_sol:+.4f} | {r.n_rt} | "
                 f"{C.pct(r.median_ret)} | {100 * r.win_rate:.0f} | "
                 f"{r.median_cost_sol:.3f} | {r.peak_capital_sol:.3f} | "
                 f"{r.median_hold_slots:.0f} | {r.n_mints} | "
                 f"{'n/a' if not np.isfinite(r.best_coin_share) else f'{100 * r.best_coin_share:.0f}%'} | "
                 f"{100 * r.mayhem_share:.0f} |")
    L.append("")
    L.append(f"## Consistency view -- median return, n>={MIN_RT_CONSISTENT}")
    L.append("")
    L.append("Sorting by PnL rewards one lucky coin. The brief asks for consistent "
             "profitability, so this table sorts by median round-trip return with a "
             "minimum sample, which is a much harder bar to clear.")
    L.append("")
    L.append("| wallet | med ret | n rt | mean ret | win% | med cost | peak cap | med hold | mints |")
    L.append("|---|---|---|---|---|---|---|---|---|")
    for r in consist.sort_values("median_ret", ascending=False).head(20).itertuples(index=False):
        L.append(f"| `{r.wallet[:10]}…` | {C.pct(r.median_ret)} | {r.n_rt} | "
                 f"{C.pct(r.mean_ret)} | {100 * r.win_rate:.0f} | "
                 f"{r.median_cost_sol:.3f} | {r.peak_capital_sol:.3f} | "
                 f"{r.median_hold_slots:.0f} | {r.n_mints} |")
    L.append("")
    L.append(f"## $7 feasibility -- peak capital <= {CAP_SOL} SOL")
    L.append("")
    if len(cheap):
        for r in cheap.sort_values("median_ret", ascending=False).head(20).itertuples(index=False):
            L.append(f"- `{r.wallet[:12]}…` med {C.pct(r.median_ret)} over {r.n_rt:,} rt, "
                     f"peak {r.peak_capital_sol:.3f} SOL, med cost {r.median_cost_sol:.4f}, "
                     f"hold {r.median_hold_slots:.0f} slots, {r.n_mints} coins")
    else:
        L.append("None. No wallet clears the median-return bar while staying inside a "
                 "$7-scale capital envelope on this tape -- the low-capital list that "
                 "cycle 1 proposed does not extend to the wider tape.")
    L.append("")
    L.append("## Is churn the edge?")
    L.append("")
    if len(rank) > 5:
        sp = np.corrcoef(np.log1p(rank["n_rt"]), rank["median_ret"].fillna(0))[0, 1]
        fast = rank[rank["n_rt"] >= rank["n_rt"].quantile(0.90)]
        L.append(f"Correlation between log(trade count) and median return: **{sp:+.2f}**. "
                 f"Top decile by count (n>={int(fast['n_rt'].min())}, {len(fast)} wallets): "
                 f"median-of-medians {C.pct(float(fast['median_ret'].median()))}, "
                 f"{100 * float((fast['median_ret'] > 0).mean()):.0f}% positive.")
    L.append("")
    L.append(f"FIFO provenance: {fifo_totals['pairs']:,} (wallet, coin) pairs, "
             f"{fifo_totals['bag_pairs']:,} of them sold tokens before buying them "
             f"(the per-sell reset case), {fifo_totals['pairs_no_buy']:,} sell rows "
             "with no prior buy in the window (position opened before the tape, "
             "correctly excluded).")
    L.append("")
    L.append(f"_Runtime: {time.time() - t0:.0f}s across {shard_info['shards']} wallet shards, "
             f"{a.chunk_rows:,}-row streaming chunks._")
    md = out / f"c1_wallets{tag}.md"
    md.write_text("\n".join(L) + "\n")
    C.write_json(out / f"c1_wallets{tag}.json", {
        "tape": str(a.tape), "kind": info.get("kind"),
        "tape_shards": info.get("shards"),
        "rows_from_footers": info.get("rows_from_footers"),
        "landed_rows": shard_info["rows"], "shards": shard_info["shards"],
        "fifo": fifo_totals, "pooled": pooled,
        "n_wallets": int(len(stats)), "n_rankable": int(len(rank)),
        "n_consistent": int(len(consist)), "n_cheap": int(len(cheap)),
        "runtime_s": round(time.time() - t0, 1),
    })
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
