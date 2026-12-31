#!/usr/bin/env python3
"""s04 -- turn each bot archetype into a testable counterfactual, and test it.

s03 names *how* the winners trade. This script asks the only question that
matters for a new account: **if I had stood where they stood, but arrived
`delay` slots later, what would I have earned?**

Every probe is a pure function of information available at the decision slot:
no probe is allowed to look at a price that had not printed yet. Each probe
produces (mint, signal_slot) pairs; `common.simulate_exits` converts those into
round trips with fees and an adverse-selection haircut on both legs.

Probes
------
launch_snipe      buy a coin the moment it is created (launches table)
first_spike       buy after a >=X% 1-slot move up (momentum)
dip_after_spike   buy the retrace of a >=X% 1-slot move up (mean reversion)
copy_bot          buy when a *profitable, cheap* bot from s03 buys
counter_bot       buy when that bot sells (counterflow)
whale_exit_crumb  buy after a >=2 SOL holder finishes exiting a coin
graduation_drift  buy at bond-curve graduation / migration
baseline_random   buy a random observed (coin, slot) -- the null hypothesis

The baseline is not decoration: any probe whose median return does not clear
the baseline plus fees is not an edge, it is the market's drift.

Outputs: 04_probes.csv, 04_probes.md, 04_probes.json
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

#: coarse grid used for discovery; s05 refines around whatever survives
DELAYS = (0, 1, 2, 3, 5, 10)
HOLDS = (10, 50, 200)
MAX_ENTRIES = 1500
SPIKE_BPS = 3000.0     # +30% in one slot
RETRACE = 0.5          # give back half the spike
SPIKE_WINDOW = 40      # slots to look for the retrace
WHALE_SOL = 2.0


# Probe builders live in probes.py so s04/s05/s06 share one definition.
import probes as P



# ---------------------------------------------------------------------------
# evaluation
# ---------------------------------------------------------------------------

def evaluate(book: C.PriceBook, entries: pd.DataFrame, name: str,
             mayhem_only: bool = False, impact_bps: float = C.DEFAULT_IMPACT_BPS,
             delays=DELAYS, holds=HOLDS) -> list[dict]:
    rows = []
    if entries is None or entries.empty:
        return rows
    for delay in delays:
        for hold in holds:
            sim = C.simulate_exits(book, entries, delay_slots=delay,
                                   hold_slots=hold, impact_bps=impact_bps)
            if sim.empty:
                continue
            ok = sim[sim["status"].isin(("filled", "tp", "sl"))]
            s = C.summarise_returns(ok["ret"].to_numpy())
            stuck = float((sim["status"] == "stuck").mean()) if len(sim) else np.nan
            rows.append(dict(probe=name, delay=delay, hold=hold,
                             mayhem_only=mayhem_only,
                             n=int(s["n"]), mean=s["mean"], median=s["median"],
                             win_rate=s["win_rate"], ci_lo=s["lo"], ci_hi=s["hi"],
                             p10=s["p10"], p90=s["p90"],
                             pnl_per_005sol=s["mean"] * 0.05,
                             stuck_rate=stuck))
    return rows


def main() -> int:
    ap = C.base_parser(__doc__)
    ap.add_argument("--bottoms", type=int, default=12,
                    help="how many cheap profitable bots to mirror")
    ap.add_argument("--mayhem-only", action="store_true",
                    help="restrict probes to mayhem-flagged coins")
    a = ap.parse_args()
    out = C.ensure_out(a.out)
    tape = C.Tape(a.tape)
    L, prov = C.tradable(tape, mayhem_only=a.mayhem_only)
    if L.empty:
        raise SystemExit("no tradable rows (mayhem filter may be too strict for this tape)")

    rt_path = out / f"02_roundtrips{C.tagify(a.tag)}.parquet"
    rt = pd.read_parquet(rt_path) if rt_path.exists() else C.wallet_roundtrips(L)

    bots_path = out / f"03_bots{C.tagify(a.tag)}.csv"
    wallets: set[str] = set()
    if bots_path.exists():
        b = pd.read_csv(bots_path)
        cheap = b[(b["peak_capital_sol"] <= 0.35) & (b["med_ret"] > 0)]
        wallets = set(cheap.sort_values("med_ret", ascending=False)
                      .head(a.bottoms)["wallet"])
    else:
        print("[s04] no 03_bots.csv; copy/counter probes will be skipped")

    book = C.PriceBook(L)
    entries = P.build_all(tape, L, rt, wallets)

    rows: list[dict] = []
    for name, e in entries.items():
        print(f"[s04] {name}: {0 if e is None else len(e)} entries")
        rows.extend(evaluate(book, e, name, mayhem_only=a.mayhem_only,
                             impact_bps=a.impact_bps))
    res = pd.DataFrame(rows)
    res.to_csv(out / f"04_probes{C.tagify(a.tag)}.csv", index=False)

    # -- report ------------------------------------------------------------
    M = ["# s04 -- probe results", ""]
    M.append(f"Tape: `{tape.path}` · {len(L):,} tradable trades · "
             f"{L['mint'].nunique():,} coins · mayhem-only={a.mayhem_only}")
    M.append("")
    M.append("Fill model: entry at the last printed price at or before "
             "`signal_slot + delay`, exit at the last printed price at or before "
             "`entry + hold`. Fees are the realised venue fee (125 bps curve / "
             f"25 bps pumpswap) per leg, plus a {a.impact_bps:.0f} bps "
             "adverse-selection haircut per leg.")
    M.append("")
    M.append("**The baseline row is the null.** It is a random observed (coin, slot) "
             "with the same fill model. A probe that does not beat `baseline_random` "
             "is measuring market drift, not an edge.")
    M.append("")

    base = res[res["probe"] == "baseline_random"]
    best_base = float(base["median"].median()) if len(base) else np.nan

    M.append("## Every probe, best configuration per delay")
    M.append("")
    M.append("| probe | delay (slots) | hold | n | median | mean | win% | 95% CI of mean | PnL @0.05 SOL | vs baseline |")
    M.append("|---|---|---|---|---|---|---|---|---|---|")
    for probe, sub in res.groupby("probe", sort=False):
        sub = sub.dropna(subset=["median"])
        if sub.empty:
            M.append(f"| {probe} | - | - | 0 | no fills | - | - | - | - | - |")
            continue
        for delay, sd in sub.groupby("delay"):
            sd = sd.dropna(subset=["median"])
            if sd.empty:
                continue
            r = sd.loc[sd["median"].idxmax()]
            M.append(f"| {probe} | {int(r['delay'])} | {int(r['hold'])} | {int(r['n'])} | "
                     f"{C.pct(r['median'])} | {C.pct(r['mean'])} | "
                     f"{100 * r['win_rate']:.0f} | [{C.pct(r['ci_lo'])}, {C.pct(r['ci_hi'])}] | "
                     f"{r['pnl_per_005sol']:+.4f} | "
                     f"{C.pct(r['median'] - best_base)} |")
    M.append("")

    M.append("## Verdicts")
    M.append("")
    M.append(f"Baseline median return: **{C.pct(best_base)}**. Anything at or below that "
             "is the tape's background noise.")
    M.append("")
    strong = res[(res["probe"] != "baseline_random") &
                 (res["median"] > max(best_base, 0.02)) &
                 (res["ci_lo"] > 0) & (res["n"] >= 50)]
    if strong.empty:
        M.append("- **No probe clears the baseline with a confidence interval "
                 "excluded from zero.** On this tape, under this fill model, none of "
                 "the archetypes transfers to a new participant at any tested delay. "
                 "That is a real result, not a bug, and s06 is where it gets challenged.")
    else:
        M.append("Probes with median above baseline, CI(mean) > 0, n>=50:")
        M.append("")
        M.append("| probe | delay | hold | n | median | mean |")
        M.append("|---|---|---|---|---|---|")
        for r in strong.sort_values("median", ascending=False).itertuples(index=False):
            M.append(f"| {r.probe} | {int(r.delay)} | {int(r.hold)} | {int(r.n)} | "
                     f"{C.pct(r.median)} | {C.pct(r.mean)} |")
    M.append("")
    M.append("## Reading the delay axis")
    M.append("")
    M.append("The brief asks whether any strategy is *not* speed dependent, and if not, "
             "whether slot+2/+3 survives. The delay axis answers that directly: a probe "
             "whose median holds up from delay 0 through delay 10 is not a latency play; "
             "one that collapses between delay 0 and delay 2 is.")
    M.append("")

    md = out / f"04_probes{C.tagify(a.tag)}.md"
    md.write_text("\n".join(M) + "\n")
    C.write_json(out / f"04_probes{C.tagify(a.tag)}.json", {
        "baseline_median": best_base,
        "n_rows": int(len(res)),
        "strong": strong[["probe", "delay", "hold", "n", "median", "mean", "ci_lo",
                          "ci_hi", "pnl_per_005sol"]].to_dict(orient="records"),
    })
    print("\n".join(M))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
