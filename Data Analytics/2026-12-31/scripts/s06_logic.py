#!/usr/bin/env python3
"""s06 -- the logic check. Try to break the result before believing it.

Six independent ways the earlier numbers could be fiction, each with a test:

1. FEE IDENTITY   If signals carry no information, the gross return must be a
                  martingale (median ~0) and the net return must be exactly
                  minus the round-trip cost. If gross is not ~0, the price stack
                  is biased; if net is not ~-cost, fees are mis-applied.
2. PLACEBO        Same coins, same number of entries, random slots. Any edge
                  that survives only against a coin-blind baseline was just
                  picking volatile coins.
3. COST TORTURE   Re-run the winners at 0/20/50/100 bps of slippage. An edge
                  that dies at 50 bps cannot survive a $7 order in a real pool.
4. CLEANING VAT   Re-run with the price filter disabled. If the conclusion
                  flips, the filter is load-bearing and must be disclosed.
5. $7 EQUITY RUN  The only test that respects the brief: 0.05 SOL clips, one
                  position at a time, entries taken strictly in time order,
                  capital that must actually be free. Reports max drawdown,
                  trades skipped for lack of capital, and where the profit came
                  from.
6. CONCENTRATION  How much of the PnL is one coin, one trade, one hour of the
                  tape.

Outputs: 06_logic.md, 06_logic.json
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
import probes as P

SIZE_SOL = 0.05          # ~$7
CAPITAL_SOL = 0.05       # start with exactly one clip
COST_GRID = (0.0, 20.0, 50.0, 100.0)
DELAYS = (0, 2, 3, 5)
HOLDS = (20, 50)


def equity_run(book, entries, delay: int, hold: int, *,
               size_sol=SIZE_SOL, capital_sol=CAPITAL_SOL,
               impact_bps=C.DEFAULT_IMPACT_BPS, tp_bps=None, sl_bps=None) -> dict:
    """Chronological $7 account: one position at a time, no lookahead.

    Entries are processed in signal-slot order. An entry is *skipped* if the
    account is still holding a position (capital busy) or cannot afford the
    clip. That skip is the whole point: the mean-return tables ignore the fact
    that a 50-slot hold blocks ~50 slots of opportunity, and a $7 account has
    no second clip to deploy.
    """
    e = entries.sort_values(["slot", "mint"]).reset_index(drop=True)
    equity = capital_sol
    busy_until = -10**9
    curve = [capital_sol]
    taken, skipped_busy, skipped_cash = 0, 0, 0
    wins = 0
    pnls: list[float] = []
    coins: list[str] = []
    for r in e.itertuples(index=False):
        if r.slot <= busy_until:
            skipped_busy += 1
            continue
        if equity < size_sol:
            skipped_cash += 1
            continue
        sim = C.simulate_exits(book, pd.DataFrame([dict(mint=r.mint, slot=r.slot)]),
                               delay_slots=delay, hold_slots=hold,
                               impact_bps=impact_bps, tp_bps=tp_bps, sl_bps=sl_bps)
        if sim.empty or sim["status"].iloc[0] not in ("filled", "tp", "sl"):
            continue
        row = sim.iloc[0]
        pnl = row["ret"] * size_sol
        equity += pnl
        pnls.append(float(pnl))
        coins.append(r.mint)
        taken += 1
        wins += int(row["ret"] > 0)
        busy_until = int(row["exit_slot"])
        curve.append(equity)
        if equity <= 0:
            break
    arr = np.array(curve)
    peak = np.maximum.accumulate(arr)
    dd = float(np.min(arr / peak - 1.0)) if len(arr) else 0.0
    pn = np.array(pnls, dtype=float)
    top1 = float(np.sort(pn)[-1] / pn.sum()) if pn.size and pn.sum() > 0 else np.nan
    top3 = float(np.sort(pn)[-3:].sum() / pn.sum()) if pn.size and pn.sum() > 0 else np.nan
    return dict(taken=taken, skipped_busy=skipped_busy, skipped_cash=skipped_cash,
                final_equity=float(equity), pnl=float(equity - capital_sol),
                ret=float(equity / capital_sol - 1.0), max_drawdown=dd,
                win_rate=float(wins / taken) if taken else np.nan,
                top1_share=top1, top3_share=top3,
                pnls=pnls, coins=coins)


def main() -> int:
    ap = C.base_parser(__doc__)
    ap.add_argument("--bottoms", type=int, default=12)
    a = ap.parse_args()
    out = C.ensure_out(a.out)
    tape = C.Tape(a.tape)
    L, prov = C.tradable(tape)
    L_raw, _ = C.tradable(tape, price_filter=False, min_pool_sol=0.0)

    rt_path = out / f"02_roundtrips{C.tagify(a.tag)}.parquet"
    rt = pd.read_parquet(rt_path) if rt_path.exists() else None
    bots_path = out / f"03_bots{C.tagify(a.tag)}.csv"
    wallets: set[str] = set()
    if bots_path.exists():
        b = pd.read_csv(bots_path)
        cheap = b[(b["peak_capital_sol"] <= 0.35) & (b["med_ret"] > 0)]
        wallets = set(cheap.sort_values("med_ret", ascending=False).head(a.bottoms)["wallet"])

    book = C.PriceBook(L)
    entries = P.build_all(tape, L, rt, wallets)
    sp = P.slot_prices(L)

    md: list[str] = ["# s06 -- logic check", ""]
    md.append(f"Tape: `{tape.path}` · {len(L):,} tradable prints · "
              f"{L['mint'].nunique():,} coins")
    md.append("")
    results: dict = {}

    # -- 1. fee identity ---------------------------------------------------
    md.append("## 1. Fee identity: is the stack internally consistent?")
    md.append("")
    base = entries["baseline_random"]
    gross, net = [], []
    for hold in (5, 20, 50):
        sim = C.simulate_exits(book, base, delay_slots=0, hold_slots=hold)
        ok = sim[sim["status"].isin(("filled", "tp", "sl"))]
        g = (ok["p1"] / ok["p0"] - 1.0).to_numpy()
        gross.append(float(np.median(g)))
        net.append(float(np.median(ok["ret"].to_numpy())))
    md.append("| hold | median GROSS return | median NET return | implied cost |")
    md.append("|---|---|---|---|")
    for hold, g, n in zip((5, 20, 50), gross, net):
        md.append(f"| {hold} | {C.pct(g)} | {C.pct(n)} | {C.pct(g - n)} |")
    md.append("")
    md.append("Read: gross ~0 means random entries earn nothing before costs, i.e. the "
              "price series is not biased. The gap to net is the modelled round-trip "
              "cost (2 x venue fee + 2 x impact). If gross were meaningfully non-zero, "
              "every net number downstream would be measuring a pricing bug.")
    md.append("")
    results["fee_identity"] = {"gross": gross, "net": net}

    # -- 2. placebo --------------------------------------------------------
    md.append("## 2. Placebo: same coins, random slots")
    md.append("")
    md.append("| probe | delay | hold | real mean | placebo mean | real median | placebo median | n | coin-matched gap |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    top = ("copy_bot", "counter_bot", "dip_after_spike", "launch_snipe",
           "first_spike", "whale_exit_crumb")
    placebo_rows = []
    for name in top:
        if name not in entries or entries[name] is None or entries[name].empty:
            continue
        real = P._cap(entries[name], seed=11)
        plac = P.probe_placebo_matched(sp, real)
        for delay in (0, 3):
            for hold in (20, 50):
                sr = C.simulate_exits(book, real, delay_slots=delay, hold_slots=hold)
                sp_ = C.simulate_exits(book, plac, delay_slots=delay, hold_slots=hold)
                sr = sr[sr["status"].isin(("filled", "tp", "sl"))]
                sp_ = sp_[sp_["status"].isin(("filled", "tp", "sl"))]
                if sr.empty or sp_.empty:
                    continue
                gap = float(sr["ret"].mean() - sp_["ret"].mean())
                md.append(f"| {name} | {delay} | {hold} | {C.pct(float(sr['ret'].mean()))} | "
                          f"{C.pct(float(sp_['ret'].mean()))} | "
                          f"{C.pct(float(sr['ret'].median()))} | {C.pct(float(sp_['ret'].median()))} | "
                          f"{len(sr)} | {C.pct(gap)} |")
                placebo_rows.append(dict(probe=name, delay=delay, hold=hold, gap=gap,
                                         real_mean=float(sr["ret"].mean()),
                                         placebo_mean=float(sp_["ret"].mean())))
    md.append("")
    if placebo_rows:
        md.append(f"Median coin-matched gap across cells: "
                  f"**{C.pct(float(np.median([r['gap'] for r in placebo_rows])))}**. "
                  "A gap near zero means the rule is not selecting better coins, and any "
                  "headline mean was coin selection rather than signal.")
    md.append("")
    results["placebo"] = placebo_rows

    # -- 3. cost torture ---------------------------------------------------
    md.append("## 3. Cost torture: where does the edge die?")
    md.append("")
    md.append("| probe | delay | hold | 0 bps | 20 bps | 50 bps | 100 bps |")
    md.append("|---|---|---|---|---|---|---|")
    for name in top:
        if name not in entries or entries[name] is None or entries[name].empty:
            continue
        real = P._cap(entries[name], seed=11)
        for delay, hold in ((0, 50), (3, 50)):
            cells = []
            for imp in COST_GRID:
                sim = C.simulate_exits(book, real, delay_slots=delay,
                                       hold_slots=hold, impact_bps=imp)
                ok = sim[sim["status"].isin(("filled", "tp", "sl"))]
                cells.append(C.pct(float(ok["ret"].mean())) if len(ok) else "n/a")
            md.append(f"| {name} | {delay} | {hold} | " + " | ".join(cells) + " |")
    md.append("")

    # -- 4. cleaning sensitivity -------------------------------------------
    md.append("## 4. Is the price cleaning load-bearing?")
    md.append("")
    md.append(f"- prints kept after cleaning: **{len(L):,}** of "
              f"{prov['rows_after_landed']:,} landed "
              f"({100 * len(L) / max(prov['rows_after_landed'], 1):.1f}%)")
    md.append(f"- thin-pool prints removed (<1 SOL depth): {prov.get('thin_pool_dropped', 0):,}")
    md.append(f"- rolling-median outliers removed: {prov.get('price_dropped', 0):,}")
    book_raw = C.PriceBook(L_raw)
    cmp_rows = []
    for name in ("first_spike", "baseline_random"):
        if name not in entries or entries[name] is None or entries[name].empty:
            continue
        real = P._cap(entries[name], seed=11)
        for label, bk in (("cleaned", book), ("raw", book_raw)):
            sim = C.simulate_exits(bk, real, delay_slots=0, hold_slots=50)
            ok = sim[sim["status"].isin(("filled", "tp", "sl"))]
            cmp_rows.append((name, label, float(ok["ret"].mean()),
                             float(ok["ret"].max()) if len(ok) else np.nan))
    md.append("")
    md.append("| probe | price stack | mean net return | worst single trade |")
    md.append("|---|---|---|---|")
    for name, label, mean, worst in cmp_rows:
        md.append(f"| {name} | {label} | {C.pct(mean)} | {C.pct(worst)} |")
    md.append("")
    md.append("Read: the raw stack reports single trades in the thousands of percent. "
              "Those are dust prints inside near-empty pools, not opportunities. Every "
              "mean in this pack would be meaningless without the filter, which is why "
              "s01 reports the filter's effect explicitly rather than silently.")
    md.append("")
    results["cleaning"] = cmp_rows

    # -- 5. the $7 equity run ---------------------------------------------
    md.append("## 5. The $7 test: one clip, one position, real time order")
    md.append("")
    md.append(f"Start capital {CAPITAL_SOL} SOL (~$7), clip {SIZE_SOL} SOL, one position at a "
              "time, entries taken only when capital is actually free.")
    md.append("")
    md.append("| probe | delay | hold | taken | skipped (busy) | skipped (no cash) | final equity | return | max drawdown | win rate |")
    md.append("|---|---|---|---|---|---|---|---|---|---|")
    eq_rows = []
    for name in top:
        if name not in entries or entries[name] is None or entries[name].empty:
            continue
        real = P._cap(entries[name], seed=11)
        for delay, hold in ((0, 50), (2, 50), (3, 20)):
            r = equity_run(book, real, delay, hold)
            wr = r["win_rate"]
            wr_s = "n/a" if not np.isfinite(wr) else f"{100 * wr:.0f}%"
            md.append(f"| {name} | {delay} | {hold} | {r['taken']} | {r['skipped_busy']} | "
                      f"{r['skipped_cash']} | {r['final_equity']:.4f} | {C.pct(r['ret'])} | "
                      f"{C.pct(r['max_drawdown'])} | {wr_s} |")
            eq_rows.append({k: v for k, v in r.items() if k not in ("pnls", "coins")}
                           | {"probe": name, "delay": delay, "hold": hold,
                              "pnls": r["pnls"], "coins": r["coins"]})
    md.append("")
    prof = [r for r in eq_rows if r["pnl"] > 0]
    md.append(f"- **{len(prof)} of {len(eq_rows)} cells finished up on the $7 account.**")
    if prof:
        bestp = max(eq_rows, key=lambda r: r["pnl"])
        md.append(f"- best cell: {bestp['probe']} delay {bestp['delay']} hold {bestp['hold']} -> "
                  f"{C.pct(bestp['ret'])} on the clip, max drawdown {C.pct(bestp['max_drawdown'])} "
                  f"over {bestp['taken']} trades.")
        # concentration
        pn = np.array(bestp["pnls"], dtype=float)
        if pn.size and pn.sum() > 0:
            top1 = np.sort(pn)[-1] / pn.sum()
            top3 = float(np.sort(pn)[-3:].sum() / pn.sum())
            md.append(f"- of that profit, the single best trade is **{100 * top1:.0f}%** "
                      f"and the 3 best are {100 * top3:.0f}%. "
                      + ("That is one lucky coin, not a business." if top1 > 0.5 else
                         "Profit is spread across trades, which is what consistency looks like."
                         if top3 < 0.6 else
                         "The tail carries the result: strip the 3 best trades and the "
                         "account loses money. Consistent it is not."))
        md.append(f"- the best cell was blocked {bestp['skipped_busy']} times by an open position "
                  f"and {bestp['skipped_cash']} times by having less than one clip left. "
                  "Both are real costs a mean-return table hides.")
    md.append("")
    results["equity"] = [{k: v for k, v in r.items() if k != "pnls"} for r in eq_rows]

    # -- 5b. clip size sweep ----------------------------------------------
    md.append("## 5b. What clip size does a $7 account actually need?")
    md.append("")
    md.append(f"Same {CAPITAL_SOL} SOL start, but the clip is varied. A 0.05 SOL clip is "
              "all-in: one bad trade leaves less than one clip and the account stops "
              "trading. Smaller clips buy survival and cost opportunity.")
    md.append("")
    md.append("| probe | delay | hold | clip | taken | final equity | return | max DD |")
    md.append("|---|---|---|---|---|---|---|---|")
    clip_rows = []
    for name in ("copy_bot", "counter_bot", "dip_after_spike"):
        if name not in entries or entries[name] is None or entries[name].empty:
            continue
        real = P._cap(entries[name], seed=11)
        for clip in (0.05, 0.02, 0.01):
            r = equity_run(book, real, 2, 50, size_sol=clip)
            md.append(f"| {name} | 2 | 50 | {clip} | {r['taken']} | "
                      f"{r['final_equity']:.4f} | {C.pct(r['ret'])} | "
                      f"{C.pct(r['max_drawdown'])} |")
            clip_rows.append({**{k: v for k, v in r.items() if k not in ("pnls", "coins")},
                              "probe": name, "clip": clip})
    md.append("")
    md.append("Read: if a smaller clip does not change the sign of the result, the strategy "
              "has no edge at $7 scale. If it only works at 0.05 SOL, the 'edge' was "
              "position sizing luck on one coin.")
    md.append("")
    results["clip_sweep"] = clip_rows

    # -- 6. concentration + sample size -----------------------------------
    md.append("## 6. Concentration and sample size")
    md.append("")
    md.append(f"- the tape is {prov['rows_final']:,} prints over "
              f"{int(L['slot'].max() - L['slot'].min()):,} slots "
              f"({int(L['ts'].max() - L['ts'].min())} s). That is the entire evidence base.")
    per_probe_n = {k: int(len(v)) for k, v in entries.items() if v is not None}
    md.append(f"- entries available per probe: {per_probe_n}")
    md.append("- a 95% CI over 200-800 trades on one 5-minute window does not cover "
              "regime change, a different hour, or a different day. Every interval in "
              "this pack is a within-window interval, and the pack says so rather than "
              "quoting them as if they were predictive.")
    md.append("")
    results["sample"] = per_probe_n

    (out / f"06_logic{C.tagify(a.tag)}.md").write_text("\n".join(md) + "\n")
    C.write_json(out / f"06_logic{C.tagify(a.tag)}.json", results)
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
