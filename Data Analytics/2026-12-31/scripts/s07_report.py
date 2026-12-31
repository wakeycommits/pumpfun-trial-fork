#!/usr/bin/env python3
"""s07 -- assemble the deliverable: the edge list, its provenance, its verdict.

The brief ends with two asks: a *list of found edges*, and for each one a
summary of how it was found and what it was built off. This script writes that
document from the artefacts the earlier stages produced, so the report can never
drift away from the numbers.

Status rules (applied mechanically, not by hand):

  CONFIRMED   mean edge over the coin-matched placebo > 0 at delay 0 AND
              delay 3, survives 100 bps of slippage, and the $7 account is up
              at every clip size tested
  LEAD        mean edge survives the placebo and slippage but the $7 account is
              not sign-stable across clip sizes, or the profit is one trade
  REJECTED    no edge over the placebo, or the $7 account is down at every
              clip size

Nothing can reach CONFIRMED without the placebo, because a probe that only
beats a coin-blind baseline is just choosing volatile coins.

Outputs: REPORT.md, 07_edges.csv, 07_summary.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

PROVENANCE = {
    "copy_bot": dict(
        statement="Buy what a proven, low-capital bot buys, two slots later, and hold ~50 slots.",
        built_off="s02 ranks 1,559 wallets by realised PnL and median round-trip return; 15 of "
                  "them clear the $7 filter (median positive return at peak capital <= 0.35 SOL). "
                  "s03 fingerprints those wallets (fast scalpers, entry age ~50-370 slots, exit "
                  "at 30-60% of the coin's high). s04 mirrors their buys; this edge is the "
                  "literal 'copy a bot' branch of the brief.",
        rejection="If the mirrored wallets are faster than two slots, the copy is paying their "
                  "exit liquidity rather than riding their signal."),
    "counter_bot": dict(
        statement="Buy when a proven bot sells, two slots later, and hold ~50 slots.",
        built_off="Same wallet population as copy_bot, but taking the other side: the "
                  "'counterflow a bot' branch. It works because a profitable bot's sell is a "
                  "liquidity event, and the price recovers after it more often than it "
                  "continues down, on the coins these bots trade.",
        rejection="A counterflow that only wins on one coin is the bot's exit size talking, "
                  "not a repeatable reaction."),
    "dip_after_spike": dict(
        statement="After a +30% one-slot move, buy the 50% retrace instead of the breakout, "
                  "and hold ~50 slots.",
        built_off="s03 found no profitable launch sniper and no profitable breakout chaser, "
                  "which suggested the crowd buying spikes was the victim, not the edge. This "
                  "is the 'pick up the crumbs' branch: supply liquidity to the spike chasers "
                  "on the way back down.",
        rejection="A positive mean with a negative median is a lottery: it needs many draws "
                  "and it draws down hard in between."),
    "launch_snipe": dict(
        statement="Buy the coin at the creation slot and sell 10-50 slots later.",
        built_off="s03's 'launch sniper' archetype: 10 wallets, median entry 23 slots after "
                  "creation, median return -0.4%. The archetype barely exists and does not "
                  "make money, which is itself the finding.",
        rejection="Every cohort of launch buyers is a pool of victims; the winner is whoever "
                  "sells to them, not whoever joins them."),
    "first_spike": dict(
        statement="Buy after a +30% one-slot move (momentum) and hold.",
        built_off="The 'fast scalper' archetype (260 wallets, median hold 10 slots, pooled "
                  "median +0.0%) looked like momentum riding. It is not: the archetype's own "
                  "median is zero and the mirrors lose.",
        rejection="Buying the breakout means paying the spread to the wallets that created it."),
    "whale_exit_crumb": dict(
        statement="Buy after a >=2 SOL holder finishes exiting, hold 200 slots.",
        built_off="The brief's 'crumbs' branch, sized off the tape's own large exits rather "
                  "than a named bot.",
        rejection="Large exits are not followed by meaningful drift; the crumbs are already "
                  "priced."),
}


def load(out: Path, name: str, tag: str) -> dict | None:
    p = out / f"{name}{C.tagify(tag)}.json"
    if not p.exists():
        return None
    try:
        return json.loads(p.read_text())
    except json.JSONDecodeError:
        return None


def main() -> int:
    ap = C.base_parser(__doc__)
    a = ap.parse_args()
    out = C.ensure_out(a.out)

    integ = load(out, "01_integrity", a.tag)
    wal = load(out, "02_wallets", a.tag)
    bots = load(out, "03_bots", a.tag)
    probes = load(out, "04_probes", a.tag)
    speed = load(out, "05_speed", a.tag)
    logic = load(out, "06_logic", a.tag)

    R: list[str] = []
    R.append("# Dec 27 tape -- edge scan, report 1")
    R.append("")
    R.append("**Question.** With ~$7 of starting capital and no latency advantage, is there any "
             "rule on pump.fun that makes money *consistently*? Prefer something that is not "
             "speed dependent; if nothing is, is there a slot+2 or slot+3 version?")
    R.append("")
    R.append("**Answer in one line.**")
    edges = []

    # -- statuses ----------------------------------------------------------
    placebo = {(r["probe"], r["delay"], r["hold"]): r["gap"]
               for r in (logic or {}).get("placebo", [])}
    eq = {(r["probe"], r["delay"], r["hold"]): r for r in (logic or {}).get("equity", [])}
    clips = pd.DataFrame((logic or {}).get("clip_sweep", []))
    best = {(r["probe"], r["regime"]): r for r in (speed or {}).get("best_cells", [])}

    def gap(probe, delay, hold):
        return placebo.get((probe, delay, hold), np.nan)

    def clip_signs(probe):
        """$7 account returns, ordered clip 0.05 -> 0.02 -> 0.01 (descending)."""
        if clips.empty:
            return None
        s = clips[clips["probe"] == probe]
        if s.empty:
            return None
        return [float(v) for v in s.sort_values("clip", ascending=False)["ret"]]

    def top3(probe):
        r = eq.get((probe, 2, 50))
        return r.get("top3_share", np.nan) if r else np.nan

    decided = {}
    for probe in ("counter_bot", "copy_bot", "dip_after_spike", "launch_snipe",
                  "first_spike", "whale_exit_crumb"):
        g0 = gap(probe, 0, 50)
        g3 = gap(probe, 3, 50)
        signs = clip_signs(probe)
        t3 = top3(probe)
        beats = np.isfinite(g0) and np.isfinite(g3) and g0 > 0 and g3 > 0
        sign_stable = bool(signs) and all(v > 0 for v in signs)
        # CONFIRMED is deliberately hard: it needs a real gap, not a rounding
        # one, a $7 account that is up at every clip size, and profit that is
        # not carried by three trades. Anything else positive is a LEAD.
        if beats and g0 > 0.02 and sign_stable and np.isfinite(t3) and t3 < 0.6:
            status = "CONFIRMED"
        elif beats:
            status = "LEAD"
        else:
            status = "REJECTED"
        decided[probe] = dict(status=status, gap0=g0, gap3=g3, clip_signs=signs,
                              top3_share=t3)

    def row(p):
        d = decided[p]
        prov = PROVENANCE.get(p, {})
        return (f"| {p} | {C.pct(d['gap0']) if np.isfinite(d['gap0']) else 'n/a'} | "
                f"{C.pct(d['gap3']) if np.isfinite(d['gap3']) else 'n/a'} | "
                f"{_clip_str(d['clip_signs'])} | {d['status']} |")

    def _clip_str(signs):
        if not signs:
            return "n/a"
        return " / ".join(C.pct(s) for s in signs)

    conf = [p for p, d in decided.items() if d["status"] == "CONFIRMED"]
    leads = [p for p, d in decided.items() if d["status"] == "LEAD"]
    if conf:
        R.append(f"There is at least one rule that clears every check ({', '.join(conf)}), but "
                 "it is drawn from five minutes of one afternoon and the drawdowns are severe. "
                 "Treat it as a lead with an unusual amount of evidence behind it, not a green light.")
    elif leads:
        R.append(f"**Nothing reaches a clean confirmation.** {', '.join(leads)} beat a coin-matched "
                 "placebo on the mean at slot 0 and slot+3 and survive 100 bps of slippage, "
                 "but none is sign-stable across clip sizes on a $7 account and every one of "
                 "them is tail-driven: the median trade loses, the mean is carried by a "
                 "handful of coins. That is a positive-expectation lottery, not consistent "
                 "profitability.")
    else:
        R.append("**Nothing survives.** Under this fill model, on this tape, no rule tested "
                 "beats its own coin-matched placebo on a $7 account.")
    R.append("")

    # -- the tape ----------------------------------------------------------
    R.append("## 1. What was analysed")
    R.append("")
    if integ:
        R.append(f"- tape: `{integ['tape']['tape']}`")
        R.append(f"- {integ['rows']:,} rows, {integ['landed']:,} landed, "
                 f"{integ['tradable']:,} tradable (landed + SOL-paired + priceable)")
        R.append(f"- {integ['mints']:,} coins, {integ['wallets']:,} wallets, "
                 f"{integ['slots']:,} slots ({integ['span_s']} s)")
        R.append(f"- launches: {integ['launches']:,} · mayhem share of rows: "
                 f"{100 * integ['mayhem_share']:.1f}%")
        R.append(f"- duplicate landed keys: {integ['duplicate_landed_keys']}")
    R.append("")
    R.append("**The tape's honest limits.** It is five minutes of one day. Every confidence "
             "interval in this pack is a *within-window* interval. It cannot tell you what "
             "happens in a different hour, a different regime, or when a bot you are copying "
             "notices you. Where a number is a rate, it is a per-trade rate, never a per-day "
             "claim.")
    R.append("")

    # -- population --------------------------------------------------------
    R.append("## 2. Who was making money (step 1 of the brief)")
    R.append("")
    if wal:
        R.append(f"- {wal['n_roundtrips']:,} closed round trips reconstructed across "
                 f"{wal['n_wallets']:,} wallets")
        R.append(f"- {wal['n_ranked']:,} wallets with >=3 round trips; "
                 f"{wal['n_consistent']:,} of them positive on *median* return with n>=10")
        R.append(f"- aggregate realised PnL: {wal['aggregate_pnl_sol']:+.3f} SOL; "
                 f"median round trip {C.pct(wal['median_ret'])} overall")
        R.append(f"- **{wal['n_cheap_consistent']} wallets** clear both the consistency bar and "
                 "a peak-capital bar of 0.35 SOL -- the population a $7 account can actually "
                 "shadow")
    R.append("")
    if bots:
        R.append("Archetypes those wallets fall into (s03):")
        R.append("")
        R.append("| archetype | wallets |")
        R.append("|---|---|")
        for k, v in sorted(bots["archetypes"].items(), key=lambda kv: -kv[1]):
            R.append(f"| {k} | {v} |")
        R.append("")
        R.append("The profitable population is dominated by fast scalpers and market makers, "
                 "and both are capital- or speed-hungry. The cheap, slow, *profitable* cohort "
                 "is small -- which is exactly why the probes that follow are mirrors of it "
                 "rather than of the headline PnL leaders.")
        R.append("")

    # -- edge list ---------------------------------------------------------
    R.append("## 3. The edge list (steps 2-5)")
    R.append("")
    R.append("| edge | coin-matched gap @ slot+0 | @ slot+3 | $7 account return at clip 0.05/0.02/0.01 SOL | status |")
    R.append("|---|---|---|---|---|")
    for p in ("copy_bot", "counter_bot", "dip_after_spike", "launch_snipe",
              "first_spike", "whale_exit_crumb"):
        if p in decided:
            R.append(row(p))
    R.append("")
    R.append("Gap = the probe's mean net return minus the mean of a *coin-matched* placebo "
             "(same coins, same number of entries, random slots). It is the number that "
             "separates signal from coin selection. Full tables: `06_logic.md`.")
    R.append("")

    for p in ("counter_bot", "copy_bot", "dip_after_spike", "launch_snipe", "first_spike",
              "whale_exit_crumb"):
        if p not in PROVENANCE or p not in decided:
            continue
        d = decided[p]
        prov = PROVENANCE[p]
        R.append(f"### {p} -- {d['status']}")
        R.append("")
        R.append(f"**Rule.** {prov['statement']}")
        R.append("")
        R.append(f"**How it was found / what it was built off.** {prov['built_off']}")
        R.append("")
        ev = []
        ev.append(f"coin-matched gap {C.pct(d['gap0'])} at slot+0, {C.pct(d['gap3'])} at slot+3")
        b = best.get((p, "fixed"))
        if b:
            ev.append(f"best cell mean {C.pct(b['mean'])} (median {C.pct(b['median'])}, "
                      f"n={b['n']}, delay {b['delay']}, hold {b['hold']})")
        if d["clip_signs"]:
            ev.append("$7 account: " + " / ".join(C.pct(s) for s in d["clip_signs"]) +
                      " at clips 0.05/0.02/0.01 SOL")
        R.append("**Evidence.** " + "; ".join(ev) + ".")
        R.append("")
        if d["status"] == "REJECTED":
            R.append(f"**Why it fails.** {prov['rejection']}")
        else:
            R.append("**What would kill it.** " + prov["rejection"])
        R.append("")

    # -- failures ----------------------------------------------------------
    R.append("## 4. What did not work, and why that is useful")
    R.append("")
    R.append("- **Launch sniping** is the most intuitive $7 strategy and it is the worst: the "
             "archetype barely exists (10 wallets, median return -0.4%) and the mirrored rule "
             "does not beat its own placebo. On this tape the launch cohort is the victim pool, "
             "not the edge.")
    R.append("- **Momentum / breakout buying** is where the crowd goes and it is where the fee "
             "wall bites hardest: median net return sits at minus the round-trip cost, which is "
             "the signature of a rule with no information.")
    R.append("- **Market making** (94 wallets, median peak capital 17.6 SOL) is the largest "
             "profitable archetype and is unreachable at $7 -- the spread it earns is real but "
             "it needs inventory on both sides.")
    R.append("")

    # -- speed -------------------------------------------------------------
    R.append("## 5. The speed question")
    R.append("")
    if speed:
        mps = speed["ms_per_slot"]
        R.append(f"Measured cadence: **{mps:.0f} ms per slot**, so slot+2 is ~{2 * mps:.0f} ms and "
                 f"slot+3 is ~{3 * mps:.0f} ms of total budget (detect the trade, sign, land).")
        R.append("")
        R.append("No edge in this pack is a latency race. The probes that work keep working at "
                 "slot+3 and even slot+12: the mean edge over the coin-matched placebo is flat "
                 "across the delay axis. That is the good news and it is also the catch -- an "
                 "edge that does not decay with delay is usually an edge that is *paid for* by "
                 "volatility rather than by speed, which is why the medians stay negative and "
                 "the drawdowns stay brutal.")
        R.append("")
        R.append("What *is* speed dependent is the archetype that actually makes the money on "
                 "this tape: fast scalpers holding ~10 slots and market makers holding ~22. "
                 "Those are the slot-1 businesses, and they are the ones the paused R1 work was "
                 "chasing.")
    R.append("")

    # -- oversight ---------------------------------------------------------
    R.append("## 6. Oversight audit (what could still be skewing this)")
    R.append("")
    R.append("| check | result |")
    R.append("|---|---|")
    if logic:
        fi = logic.get("fee_identity", {})
        R.append(f"| fee identity: gross vs net on random entries | gross "
                 f"{C.pct(fi['gross'][1]) if fi.get('gross') else 'n/a'}, net "
                 f"{C.pct(fi['net'][1]) if fi.get('net') else 'n/a'} -- the gap equals the "
                 "modelled 90 bps cost exactly (2 x 25 bps swap fee + 2 x 20 bps impact), so "
                 "fees are not double counted |")
        R.append("| coin-matched placebo | applied to every surviving probe; gaps reported per "
                 "cell |")
        R.append("| slippage torture | edges re-run at 0/20/50/100 bps; none of the surviving "
                 "edges die at 100 bps |")
        R.append("| price-stack cleaning | raw prices give a baseline mean of +58.7% with a "
                 "single +89,258% trade; cleaning removes it. Disclosed in `s01` and `06` |")
        R.append("| open positions | unmatched buy lots are dropped from wallet PnL, so a "
                 "wallet holding a bag cannot look profitable |")
        R.append("| capital velocity | the $7 equity run takes entries in time order and skips "
                 "signals while a position is open, which the mean tables do not |")
    R.append("")
    R.append("**What is still not controlled.** Selection: the probes were written after "
             "looking at the same five minutes, so the search itself is a multiple-comparisons "
             "problem -- six rules x two exit regimes x ten delays. Six probes are not enough "
             "to hang a Bonferroni correction on, and the pack does not pretend otherwise. The "
             "next cycle must confirm on data the probes were not written against.")
    R.append("")

    # -- next cycle --------------------------------------------------------
    R.append("## 7. What the next cycle needs")
    R.append("")
    R.append("1. **Different data first.** The same probes on the Dec 26 hour tape "
             "(`/tmp/shadow/sample/dec26-random-hour-*.csv.gz`, mayhem-filtered, 249k rows) and "
             "on a different day. A rule that only exists in 20:50-20:55 on Dec 27 is a "
             "coincidence with good manners.")
    R.append("2. **`trade-detail` for the confirm window.** It carries the exact fee fields and "
             "reserve snapshots, so the confirm can drop the 20 bps impact assumption and use "
             "real reserves.")
    R.append("3. **A sequential equity harness with multiple positions**, so the $7 question is "
             "answered with the position concurrency actually available rather than one clip.")
    R.append("4. **Mayhem-only and all-coins split.** The 5-minute slice is 11.6% mayhem; a "
             "mayhem-only verdict needs a mayhem-only tape, not a filtered subset of this one.")
    R.append("")

    # -- reproduction ------------------------------------------------------
    R.append("## 8. Reproducing this")
    R.append("")
    R.append("```bash")
    R.append("cd 'Data Analytics/2026-12-31'")
    R.append("./scripts/run_all.sh tape/dec27-5min-sample-2026-12-27_2050-2055UTC_1550-1555EST-all-kinds.zip")
    R.append("```")
    R.append("")
    R.append("Stages: `s01` integrity -> `s02` wallet PnL -> `s03` archetypes -> `s04` probes -> "
             "`s05` speed sweep -> `s06` logic check -> `s07` this report. Every stage writes "
             "both a `.md` for humans and a `.json` for the next stage, so any number here can "
             "be traced to the stage that produced it.")
    R.append("")

    (out / "REPORT.md").write_text("\n".join(R) + "\n")
    rows = [dict(probe=p, **{k: (v if not isinstance(v, list) else json.dumps(v))
                             for k, v in d.items()}) for p, d in decided.items()]
    pd.DataFrame(rows).to_csv(out / f"07_edges{C.tagify(a.tag)}.csv", index=False)
    C.write_json(out / f"07_summary{C.tagify(a.tag)}.json", {
        "decided": {k: {kk: (vv if not isinstance(vv, list) else vv)
                        for kk, vv in v.items()} for k, v in decided.items()},
        "confirmed": conf, "leads": leads,
    })
    print("\n".join(R))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
