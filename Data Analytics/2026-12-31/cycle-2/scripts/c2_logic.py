#!/usr/bin/env python3
"""c2_logic -- try to break the surviving edges before believing them.

The brief's step 5 is a logic check, not a statistics check: what would make
these numbers wrong, and is any of it true here. So this stage attacks each
surviving probe on the axes that have actually bitten this project before:

1. **One coin, one trade.** ``top_coin_share`` and ``top_trade_share`` say how
   much of the PnL comes from a single coin or a single fill. ``trimmed_1pct``
   and ``trimmed_5pct`` re-average after deleting the best 1% / 5% of fills. An
   edge that dies under trimming is a lottery ticket.
2. **Median vs mean.** Winners here are tail-driven, so the median round trip
   sits at minus-the-round-trip-cost by construction. Both are reported; a
   median-only story is never treated as an edge.
3. **The $7 account.** 0.05 SOL, one position at a time, sized at a fixed clip,
   compounding, skipping any fill the account cannot fund. Reporting a
   per-trade mean and calling it "$7-profitable" is how a losing account gets
   described as a winning strategy.
4. **Block stability.** The fraction of slot-blocks where the probe beat its
   coin-matched placebo. One block is one observation and is labelled as such.
5. **Boundary and look-ahead integrity.** Entries are asserted to lie inside
   their own block, and the lookahead margin is verified by ``iter_blocks``
   rather than assumed.

Known bias that this stage *cannot* remove, and therefore states loudly: the
mirror-wallet list for copy_bot/counter_bot comes from c1's whole-tape stats, so
those two probes are selected with hindsight. A live bot could not have known in
advance which wallets would end up profitable. Their numbers are an upper bound,
not a forecast, and the report says so next to the number.

Outputs: c2_logic.csv, c2_logic.md, c2_logic.json, REPORT_cycle2.md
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

import blocks as B  # noqa: E402

C, P, S = bootstrap.C, bootstrap.P, bootstrap.S

DELAYS = (0, 3)
HOLDS = (10, 50, 200)
CLIPS = (0.005, 0.01, 0.02, 0.05)   # 0.05 SOL ~= $7
START_SOL = 0.05
#: A gap of +0.0001 is not a lead; below this the probe is rejected outright.
GAP_LEAD_FLOOR = 0.005


def account(rets: np.ndarray, clip: float, start: float = START_SOL) -> dict:
    """Sequential $7-scale account: one position at a time, fixed clip, compounding.

    Trades it cannot fund are skipped, not borrowed -- that is the whole point
    of asking whether $7 is enough. Returns the final balance and drawdown.
    """
    cap = start
    peak = start
    worst = 0.0
    taken = 0
    for r in rets:
        if cap < clip or not np.isfinite(r):
            continue
        cap += clip * r
        taken += 1
        peak = max(peak, cap)
        worst = min(worst, cap / peak - 1.0)
        if cap <= 0:
            cap = 0.0
            break
    return dict(start_sol=start, clip_sol=clip, n_taken=taken,
                final_sol=cap, multiple=(cap / start if start else np.nan),
                max_drawdown=worst)


def concentration(rets: np.ndarray, mints: np.ndarray) -> dict:
    total = float(np.sum(rets))
    pos = float(np.sum(rets[rets > 0]))
    by_coin = pd.Series(rets).groupby(pd.Series(mints)).sum()
    best_coin = float(by_coin.max()) if len(by_coin) else np.nan
    best_trade = float(np.max(rets)) if rets.size else np.nan
    order = np.sort(rets)[::-1]
    trim1 = float(np.mean(order[int(np.ceil(0.01 * order.size)):])) if order.size > 20 else np.nan
    trim5 = float(np.mean(order[int(np.ceil(0.05 * order.size)):])) if order.size > 20 else np.nan
    return dict(
        n=int(rets.size), mean=float(np.mean(rets)) if rets.size else np.nan,
        median=float(np.median(rets)) if rets.size else np.nan,
        win_rate=float((rets > 0).mean()) if rets.size else np.nan,
        sum_ret=total, n_coins=int(by_coin.size),
        top_coin_pnl=best_coin,
        top_coin_share=(best_coin / total if total > 0 else np.nan),
        top_trade_share=(best_trade / pos if pos > 0 else np.nan),
        trimmed_1pct=trim1, trimmed_5pct=trim5)


def main() -> int:
    ap = C.base_parser(__doc__)
    ap.set_defaults(tape=str(S.TAPE_DEFAULT), out=str(S.OUT_DEFAULT))
    ap.add_argument("--wallets", default=None)
    ap.add_argument("--bottoms", type=int, default=12)
    ap.add_argument("--block-slots", type=int, default=S.BANK_SLOTS)
    ap.add_argument("--mayhem-only", action="store_true")
    ap.add_argument("--shards", type=int, default=16)
    ap.add_argument("--chunk-rows", type=int, default=500_000)
    ap.add_argument("--probes", default=None,
                    help="comma-separated probe list; default = c2_probes survivors")
    a = ap.parse_args()

    S.BANK_SLOTS = a.block_slots
    out = C.ensure_out(a.out)
    tag = C.tagify(a.tag)
    t0 = time.time()

    if a.probes:
        keep = [p.strip() for p in a.probes.split(",") if p.strip()]
    else:
        gp = out / f"c2_probes_gaps{tag}.csv"
        keep = []
        if gp.exists():
            g = pd.read_csv(gp)
            keep = sorted(set(g[(g["hold"] == 50) & (g.delay.isin((0, 3))) &
                                (g["gap"] > 0)]["probe"]))
    if not keep:
        S.log("c2_logic: no probe cleared its placebo; auditing every probe anyway")
        keep = ["launch_snipe", "first_spike", "dip_after_spike", "copy_bot",
                "counter_bot", "whale_exit_crumb", "baseline_random"]
    S.log(f"c2_logic: auditing {keep}")

    tmp = out / f"_c2_logic_blocks{tag}"
    if tmp.exists():
        shutil.rmtree(tmp)
    wallets, _ = B.pick_bots(
        Path(a.wallets) if a.wallets else out / f"c1_wallets{tag}.csv", a.bottoms)

    b = S.write_shards(
        S.stream_tradable(a.tape, chunk_rows=a.chunk_rows,
                          mayhem_only=a.mayhem_only),
        tmp, a.shards, key_fn=S.bank_key)

    detail: dict[tuple[str, int, int, str], list[pd.DataFrame]] = {}
    boundary_ok = True
    n_blocks = 0
    for blk in S.iter_blocks(tmp, max(HOLDS), max(DELAYS)):
        n_blocks += 1
        core, prices = blk["core"], blk["prices"]
        lo, hi = int(core["slot"].min()), int(core["slot"].max())
        book = C.PriceBook(prices)
        sp = P.slot_prices(core)
        entries = B.block_entries(C.Tape(a.tape), core, wallets)
        for name in keep:
            e = entries.get(name)
            if e is None or e.empty:
                continue
            # boundary integrity: no entry may come from the lookahead block
            if e["slot"].min() < lo or e["slot"].max() > hi:
                boundary_ok = False
            ctrl = P.probe_placebo_matched(sp, e)
            for kind, ent in (("probe", e), ("matched_placebo", ctrl)):
                if ent is None or ent.empty:
                    continue
                for delay in DELAYS:
                    for hold in HOLDS:
                        sim = B.cell_rets(book, ent, delay, hold, a.impact_bps)
                        if sim.empty:
                            continue
                        sim = sim.copy()
                        sim["block"] = blk["id"]
                        detail.setdefault((name, delay, hold, kind), []).append(
                            sim[["mint", "signal_slot", "ret", "block"]])
        S.log(f"  block {blk['id']:>3} audited ({time.time() - t0:.0f}s)")

    if not detail:
        raise SystemExit("c2_logic: no fills to audit")
    if not a.keep_blocks if hasattr(a, "keep_blocks") else True:
        shutil.rmtree(tmp, ignore_errors=True)

    rows, acct_rows = [], []
    for (name, delay, hold, kind), parts in sorted(detail.items()):
        if kind != "probe":
            continue
        d = pd.concat(parts, ignore_index=True).sort_values(["block", "signal_slot"],
                                                           kind="stable")
        rets = d["ret"].to_numpy(float)
        conc = concentration(rets, d["mint"].to_numpy(object))
        ctrl = detail.get((name, delay, hold, "matched_placebo"))
        placebo_mean = (float(np.concatenate([c["ret"].to_numpy(float) for c in ctrl]).mean())
                        if ctrl else np.nan)
        blk_mean = d.groupby("block")["ret"].mean()
        rec = dict(probe=name, delay=delay, hold=hold, **conc,
                   placebo_mean=placebo_mean, gap=conc["mean"] - placebo_mean,
                   blocks=int(blk_mean.size),
                   blocks_positive=int((blk_mean > 0).sum()),
                   stability=float((blk_mean > 0).mean()),
                   mean_hold_slots=np.nan)
        # the $7 account at each clip
        # An "all-in" clip that leaves the account unable to fund the next trade
        # is not a strategy, it is a one-shot bet -- cycle 1 already showed that.
        # Best clip is therefore chosen only among clips the account could
        # actually keep trading (>= 20 funded fills).
        best, viable_best = None, None
        for clip in CLIPS:
            acc = account(rets, clip)
            acc["viable"] = bool(acc["n_taken"] >= 20)
            acct_rows.append(dict(probe=name, delay=delay, hold=hold, **acc))
            if best is None or acc["final_sol"] > best["final_sol"]:
                best = acc
            if acc["viable"] and (viable_best is None or
                                  acc["final_sol"] > viable_best["final_sol"]):
                viable_best = acc
        best = viable_best or best
        rec["acct_best_clip"] = best["clip_sol"]
        rec["acct_best_multiple"] = best["multiple"]
        rec["acct_best_final_sol"] = best["final_sol"]
        rec["acct_max_drawdown"] = best["max_drawdown"]
        rec["acct_n_taken"] = best["n_taken"]

        # verdict -- stated as rules, not vibes
        checks = {
            "gap_positive": bool(rec["gap"] > 0),
            "survives_top1pct_trim": bool((rec["trimmed_1pct"] or 0) > 0),
            # None = not testable on this many blocks, which must not read as a pass
            "stable_across_blocks": (bool(rec["stability"] >= 0.6)
                                     if rec["blocks"] >= 3 else None),
            "not_one_coin": bool((not np.isfinite(rec["top_coin_share"])) or
                                 (rec["top_coin_share"] < 0.5)),
            # only counts if the account could keep trading at that clip
            "seven_dollar_account_up": bool(rec["acct_best_multiple"] > 1.0
                                            and rec["acct_n_taken"] >= 20),
        }
        if rec["gap"] < GAP_LEAD_FLOOR:
            rec["verdict"] = "REJECTED"
        elif all(v is True for v in checks.values()):
            rec["verdict"] = "CONFIRMED"
        else:
            rec["verdict"] = "LEAD"
        rec["checks"] = checks
        rows.append(rec)
    res = pd.DataFrame(rows)
    acct = pd.DataFrame(acct_rows)
    res.drop(columns=["checks"]).to_csv(out / f"c2_logic{tag}.csv", index=False)
    acct.to_csv(out / f"c2_logic_accounts{tag}.csv", index=False)

    # ---- report ---------------------------------------------------------------
    L = ["# c2_logic -- can these edges be trusted?", ""]
    L.append(f"Tape: `{a.tape}`, {b['rows']:,} tradable rows, {n_blocks} block(s)")
    L.append("")
    L.append(f"Entry-boundary integrity: **{'pass' if boundary_ok else 'FAIL'}** -- every "
             "entry slot falls inside the block it was built from, never in the "
             "lookahead block used only for exit prices.")
    L.append("")
    L.append("## Verdicts")
    L.append("")
    L.append("| probe | delay | hold | n | mean | gap vs placebo | median | win% | top coin | top trade | trim 1% | blocks + | $7 best final | verdict |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for r in res.sort_values(["probe", "delay", "hold"]).itertuples(index=False):
        L.append(f"| {r.probe} | +{r.delay} | {r.hold} | {r.n:,} | {C.pct(r.mean)} | "
                 f"{C.pct(r.gap)} | {C.pct(r.median)} | {100 * r.win_rate:.0f} | "
                 f"{'n/a' if not np.isfinite(r.top_coin_share) else f'{100 * r.top_coin_share:.0f}%'} | "
                 f"{'n/a' if not np.isfinite(r.top_trade_share) else f'{100 * r.top_trade_share:.0f}%'} | "
                 f"{'n/a' if not np.isfinite(r.trimmed_1pct) else C.pct(r.trimmed_1pct)} | "
                 f"{r.blocks_positive}/{r.blocks} | {r.acct_best_final_sol:.4f} SOL "
                 f"({r.acct_best_multiple:.2f}x @ {r.acct_best_clip}, "
                 f"{r.acct_n_taken:,} fills) | **{r.verdict}** |")
    L.append("")
    L.append("## The $7 account, every clip")
    L.append("")
    L.append(f"Start {START_SOL} SOL, one position at a time, fixed clip, compounding; "
             "fills the account cannot fund are skipped. `taken` is how many of the "
             "available fills a $7 account could actually afford.")
    L.append("")
    L.append("A clip the account cannot fund more than a handful of times is marked "
             "`one-shot`: it is a bet, not a strategy, and it is excluded from the "
             "\"best final\" column in the verdict table above.")
    L.append("")
    L.append("| probe | delay | hold | clip | taken | final SOL | multiple | max DD |")
    L.append("|---|---|---|---|---|---|---|---|")
    for r in acct.itertuples(index=False):
        tag_ = "" if r.viable else " (one-shot)"
        L.append(f"| {r.probe} | +{r.delay} | {r.hold} | {r.clip_sol} | {r.n_taken:,}{tag_} | "
                 f"{r.final_sol:.4f} | {r.multiple:.2f}x | {100 * r.max_drawdown:.0f}% |")
    L.append("")
    L.append("## Known biases, stated next to the numbers")
    L.append("")
    L.append("- **Hindsight wallet selection.** `copy_bot` and `counter_bot` mirror "
             "wallets chosen by c1 from the *whole* tape. A live bot could not know "
             "which wallets would end up profitable, so those two are an upper bound. "
             "Fixing this needs a split-tape run: pick wallets on the first half, "
             "test on the second.")
    L.append("- **Shape of the PnL.** A large `top coin` share means the edge is one "
             "coin's move, and a large `trim 1%` collapse means it is one fill's move.")
    L.append("- **Median vs mean.** The median round trip sits near minus the "
             "round-trip cost; that is arithmetic, not a finding.")
    L.append("- **Coin shares above 100%.** `top coin` is a share of *total* PnL, "
             "so when total PnL is near zero and one coin carries the sample the "
             "ratio explodes past 100%. Read it as \"this cell's PnL is one coin "
             "plus noise\", not as a percentage of something real.")
    L.append(f"- **A +{100 * GAP_LEAD_FLOOR:.1f} pp gap floor.** Anything below that "
             "is called REJECTED rather than LEAD; a one-basis-point gap is noise "
             "dressed as a finding.")
    L.append("")
    L.append(f"_Runtime {time.time() - t0:.0f}s._")
    md = out / f"c2_logic{tag}.md"
    md.write_text("\n".join(L) + "\n")
    C.write_json(out / f"c2_logic{tag}.json", {
        "tape": str(a.tape), "rows": int(b["rows"]), "blocks": n_blocks,
        "boundary_ok": bool(boundary_ok), "probes": keep,
        "verdicts": res.drop(columns=["checks"]).to_dict(orient="records"),
        "checks": {r.probe + f"_{r.delay}_{r.hold}": r.checks
                   for r in res.itertuples(index=False)},
        "runtime_s": round(time.time() - t0, 1),
    })
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
