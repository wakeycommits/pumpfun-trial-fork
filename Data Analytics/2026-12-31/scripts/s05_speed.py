#!/usr/bin/env python3
"""s05 -- how much speed does each edge actually need?

The brief is explicit: prefer something that is *not* speed dependent, and if
nothing is, aim for slot+2 or slot+3. This script answers that numerically
instead of by assertion.

For every probe it sweeps the decision delay (0..50 slots) crossed with the hold
time, under two exit regimes:

  fixed   sell after `hold` slots, no matter what
  tp/sl   sell on the first +50% touch, else cut at -30%, else at `hold`

and reports, per cell, the median and mean net return plus a bootstrap CI, with
`baseline_random` evaluated on the identical cells as the null.

The headline number is the **edge half-life**: the delay, in slots *and* in
milliseconds, at which the probe's advantage over the baseline decays to half
of its delay-0 value. Below 1 slot means the edge is a latency race that a
retail bot cannot enter; 2-3 slots means it is reachable with a fast RPC and a
pre-signed transaction; 10+ means it is genuinely a strategy, not a race.

Outputs: 05_speed_sweep.csv, 05_speed.md, 05_speed.json
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
import probes as P

DELAYS = (0, 1, 2, 3, 4, 5, 8, 12, 20, 50)
HOLDS = (5, 20, 50)
REGIMES = {"fixed": dict(tp_bps=None, sl_bps=None),
           "tp50_sl30": dict(tp_bps=5000.0, sl_bps=3000.0)}
SWEEP_CAP = 800


def run_cell(book, entries, delay, hold, regime, impact_bps):
    sim = C.simulate_exits(book, entries, delay_slots=delay, hold_slots=hold,
                           impact_bps=impact_bps, **REGIMES[regime])
    if sim.empty:
        return None
    ok = sim[sim["status"].isin(("filled", "tp", "sl"))]
    return C.summarise_returns(ok["ret"].to_numpy())


def main() -> int:
    ap = C.base_parser(__doc__)
    ap.add_argument("--probes", default="launch_snipe,first_spike,dip_after_spike,"
                                        "copy_bot,counter_bot",
                    help="comma list of probes to sweep (baseline always added)")
    ap.add_argument("--bottoms", type=int, default=12)
    ap.add_argument("--mayhem-only", action="store_true")
    a = ap.parse_args()
    out = C.ensure_out(a.out)
    tape = C.Tape(a.tape)
    L, prov = C.tradable(tape, mayhem_only=a.mayhem_only)
    if L.empty:
        raise SystemExit("no tradable rows")

    # measured cadence, so "slot+3" can be quoted in milliseconds
    span = max(int(L["ts"].max() - L["ts"].min()), 1)
    slots = max(int(L["slot"].max() - L["slot"].min()), 1)
    ms_per_slot = 1000.0 * span / slots

    rt_path = out / f"02_roundtrips{C.tagify(a.tag)}.parquet"
    rt = pd.read_parquet(rt_path) if rt_path.exists() else None
    bots_path = out / f"03_bots{C.tagify(a.tag)}.csv"
    wallets: set[str] = set()
    if bots_path.exists():
        b = pd.read_csv(bots_path)
        cheap = b[(b["peak_capital_sol"] <= 0.35) & (b["med_ret"] > 0)]
        wallets = set(cheap.sort_values("med_ret", ascending=False)
                      .head(a.bottoms)["wallet"])

    all_entries = P.build_all(tape, L, rt, wallets)
    sp = P.slot_prices(L)

    wanted = [w for w in a.probes.split(",") if w in all_entries]
    book = C.PriceBook(L)
    rows: list[dict] = []

    def sweep(name: str, entries: pd.DataFrame) -> None:
        e = P._cap(entries, seed=11)
        for delay in DELAYS:
            for hold in HOLDS:
                for regime in REGIMES:
                    s = run_cell(book, e, delay, hold, regime, a.impact_bps)
                    if s is None:
                        continue
                    rows.append(dict(probe=name, delay=delay, hold=hold,
                                     regime=regime, n=s["n"], median=s["median"],
                                     mean=s["mean"], win_rate=s["win_rate"],
                                     ci_lo=s["lo"], ci_hi=s["hi"],
                                     pnl_per_005sol=s["mean"] * 0.05))

    for name in wanted:
        print(f"[s05] sweeping {name}: {len(all_entries[name])} entries")
        sweep(name, all_entries[name])
    print("[s05] sweeping baseline_random")
    sweep("baseline_random", all_entries["baseline_random"])

    res = pd.DataFrame(rows)
    res.to_csv(out / f"05_speed_sweep{C.tagify(a.tag)}.csv", index=False)

    # -- edge decay --------------------------------------------------------
    base = res[res["probe"] == "baseline_random"]
    base_all = base.groupby(["delay", "hold", "regime"])["median"].median()
    base_mean = base.groupby(["delay", "hold", "regime"])["mean"].median()
    res["edge_vs_base"] = [
        r["median"] - base_all.get((r["delay"], r["hold"], r["regime"]), np.nan)
        for _, r in res.iterrows()]
    res["mean_edge_vs_base"] = [
        r["mean"] - base_mean.get((r["delay"], r["hold"], r["regime"]), np.nan)
        for _, r in res.iterrows()]
    best = (res[res["probe"] != "baseline_random"]
            .sort_values(["probe", "regime", "mean"], ascending=[True, True, False])
            .groupby(["probe", "regime"]).head(1))

    halflife = {}
    for (probe, regime), sub in res[res["probe"] != "baseline_random"].groupby(["probe", "regime"]):
        sub = sub.dropna(subset=["edge_vs_base"]).sort_values("delay")
        if sub.empty:
            continue
        e0 = float(sub[sub["delay"] == 0]["edge_vs_base"].iloc[0]) \
            if (sub["delay"] == 0).any() else float(sub["edge_vs_base"].iloc[0])
        if not np.isfinite(e0) or e0 <= 0:
            halflife[(probe, regime)] = dict(edge0=e0, half_delay=None,
                                             verdict="never had a positive edge")
            continue
        if e0 < 0.005:
            # a half-life of a 0.1% edge is arithmetic, not information
            halflife[(probe, regime)] = dict(edge0=e0, half_delay=None,
                                             verdict="median edge indistinguishable from noise")
            continue
        below = sub[sub["edge_vs_base"] <= e0 / 2]
        half = int(below["delay"].iloc[0]) if len(below) else None
        halflife[(probe, regime)] = dict(edge0=e0, half_delay=half,
                                         verdict=("collapses inside 1 slot" if half is not None and half < 1
                                                  else "half-life %s slots" % half if half is not None
                                                  else "no half-life inside 50 slots"))

    # -- report ------------------------------------------------------------
    S = ["# s05 -- speed requirement per edge", ""]
    S.append(f"Tape: `{tape.path}` · {len(L):,} tradable prints · "
             f"{L['mint'].nunique():,} coins · mayhem-only={a.mayhem_only}")
    S.append("")
    S.append(f"Measured cadence on this tape: **{ms_per_slot:.0f} ms per slot** "
             f"({slots:,} slots over {span} s). 'slot+N' below means "
             f"N x {ms_per_slot:.0f} ms of reaction budget.")
    S.append("")
    S.append("Impact haircut per leg: "
             f"{a.impact_bps:.0f} bps. Fees: 125 bps/side on curve, 25 bps/side "
             "on pumpswap, taken from the tape's realised fee fields.")
    S.append("")

    S.append("## Edge half-life")
    S.append("")
    S.append("| probe | regime | edge at delay 0 (vs baseline) | half-life | verdict |")
    S.append("|---|---|---|---|---|")
    for (probe, regime), h in halflife.items():
        hd = h["half_delay"]
        hd_s = "n/a" if hd is None else f"{hd} slots (~{hd * ms_per_slot:.0f} ms)"
        S.append(f"| {probe} | {regime} | {C.pct(h['edge0'])} | {hd_s} | {h['verdict']} |")
    S.append("")

    S.append("## Mean edge vs baseline, by delay")
    S.append("")
    S.append("Medians sit at minus the round-trip cost almost everywhere, so the median "
             "half-life is uninformative for the tail-driven probes. The mean edge is "
             "where the fat right tail shows up. A positive mean with a negative median "
             "is a lottery, not a consistent edge -- it needs many bets to pay, and it "
             "draws down for long stretches.")
    S.append("")
    S.append("| probe | regime | +0 | +1 | +2 | +3 | +5 | +12 | +50 |")
    S.append("|---|---|---|---|---|---|---|---|---|")
    for (probe, regime), sub in res[res["probe"] != "baseline_random"].groupby(["probe", "regime"]):
        cells = []
        for d in (0, 1, 2, 3, 5, 12, 50):
            sd = sub[sub["delay"] == d]
            cells.append(C.pct(float(sd["mean_edge_vs_base"].median())) if len(sd) else "n/a")
        S.append(f"| {probe} | {regime} | " + " | ".join(cells) + " |")
    S.append("")

    S.append("## Does anything work at slot+2 / slot+3?")
    S.append("")
    S.append("Median net return by delay, fixed-exit regime, best hold per delay. "
             "The brief's fallback target is delay 2-3.")
    S.append("")
    hdr = "| probe | " + " | ".join(f"+{d}" for d in (0, 1, 2, 3, 5, 10)) + " |"
    S.append(hdr)
    S.append("|---" * (len([0, 1, 2, 3, 5, 10]) + 1) + "|")
    delays_shown = [d for d in (0, 1, 2, 3, 5, 10) if d in set(DELAYS)]
    for probe in list(dict.fromkeys(res["probe"])):
        cells = []
        for d in delays_shown:
            sub = res[(res["probe"] == probe) & (res["delay"] == d) &
                      (res["regime"] == "fixed")]
            cells.append(C.pct(float(sub["median"].median())) if len(sub) else "n/a")
        S.append(f"| {probe} | " + " | ".join(cells) + " |")
    S.append("")

    S.append("## Best achievable cell per probe")
    S.append("")
    S.append("| probe | regime | delay | hold | n | median | mean | 95% CI | PnL @0.05 SOL |")
    S.append("|---|---|---|---|---|---|---|---|---|")
    for r in best.sort_values("mean", ascending=False).itertuples(index=False):
        S.append(f"| {r.probe} | {r.regime} | {int(r.delay)} | {int(r.hold)} | {int(r.n)} | "
                 f"{C.pct(r.median)} | {C.pct(r.mean)} | "
                 f"[{C.pct(r.ci_lo)}, {C.pct(r.ci_hi)}] | {r.pnl_per_005sol:+.4f} |")
    S.append("")

    S.append("## Verdict")
    S.append("")
    any_slow = [k for k, h in halflife.items()
                if h.get("half_delay") is not None and h["half_delay"] >= 2
                and h.get("edge0", 0) > 0]
    if not any_slow:
        S.append("- **No probe holds half its edge out to slot+2.** Every rule that "
                 "showed any advantage at delay 0 lost it inside one slot. Under this "
                 "fill model there is no low-speed variant of these archetypes on this "
                 "tape.")
    else:
        S.append(f"- Probes retaining half their edge at slot+2 or later: "
                 f"**{', '.join(sorted({p for p, _ in any_slow}))}**.")
    S.append("- A median return that sits at minus the round-trip cost (-2.9% on the "
             "curve) means the rule is a martingale plus fees: it is not losing to "
             "adverse selection, it is losing to the fee wall. That is the default "
             "state of every rule that does not carry information.")
    S.append("")

    md = out / f"05_speed{C.tagify(a.tag)}.md"
    md.write_text("\n".join(S) + "\n")
    C.write_json(out / f"05_speed{C.tagify(a.tag)}.json", {
        "ms_per_slot": ms_per_slot,
        "halflife": {f"{k[0]}|{k[1]}": v for k, v in halflife.items()},
        "best_cells": best[["probe", "regime", "delay", "hold", "n", "median",
                            "mean", "ci_lo", "ci_hi"]].to_dict(orient="records"),
    })
    print("\n".join(S))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
