#!/usr/bin/env python3
"""c2_speed -- is the surviving edge a latency race, or does it just need speed?

The brief asks for an edge with low speed requirements, and specifically asks
whether *any* strategy is not speed-dependent at all. "Speed" has two different
meanings and they get conflated constantly:

* **reaction latency** -- how many slots after the signal you can still get in.
  If the edge decays as delay grows, it is a race and only fast bots can farm it.
* **holding period** -- how long the money is at risk. A strategy can tolerate a
  slow reaction and still be a churn strategy.

This stage measures the first one properly. For every probe that cleared its
coin-matched placebo in c2_probes, it walks delay 0..N slots at two hold lengths
and reports the *slope* of the gap against delay:

  slope ~ 0, gap > 0 at the slowest delay  -> not a race; a slow bot can take it
  gap collapsing to 0 within a few slots   -> a race; the brief's slot+3 target
                                              is the only hope, and marginal
  gap negative at every delay              -> not an edge at all

Everything is still evaluated per slot block, so a delay curve that only exists
in one block is visible. The tape's own slot rate is measured (not assumed) to
convert slots into milliseconds.

Outputs: c2_speed.csv, c2_speed_blocks.csv, c2_speed.md, c2_speed.json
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

DELAYS = (0, 1, 2, 3, 4, 5, 6)
HOLDS = (10, 50)
GAP_FLOOR = -1e-9


def survivors(path: Path) -> list[str]:
    """Probes that beat their coin-matched placebo at slot+0 or slot+3."""
    if not path.exists():
        return []
    g = pd.read_csv(path)
    keep = g[(g["hold"] == 50) & (g["delay"].isin((0, 3))) & (g["gap"] > GAP_FLOOR)]
    return sorted(set(keep["probe"]))


def main() -> int:
    ap = C.base_parser(__doc__)
    ap.set_defaults(tape=str(S.TAPE_DEFAULT), out=str(S.OUT_DEFAULT))
    ap.add_argument("--wallets", default=None)
    ap.add_argument("--bottoms", type=int, default=12)
    ap.add_argument("--block-slots", type=int, default=S.BANK_SLOTS)
    ap.add_argument("--mayhem-only", action="store_true")
    ap.add_argument("--shards", type=int, default=16)
    ap.add_argument("--chunk-rows", type=int, default=500_000)
    ap.add_argument("--keep-blocks", action="store_true")
    a = ap.parse_args()

    S.BANK_SLOTS = a.block_slots
    out = C.ensure_out(a.out)
    tag = C.tagify(a.tag)
    t0 = time.time()

    keep = survivors(out / f"c2_probes_gaps{tag}.csv")
    if not keep:
        S.log("c2_speed: no probe beat its placebo at slot+0 or slot+3 -- "
              "nothing to sweep, writing an empty result")
        empty = pd.DataFrame(columns=["probe", "delay", "hold", "n", "mean", "gap"])
        empty.to_csv(out / f"c2_speed{tag}.csv", index=False)
        (out / f"c2_speed{tag}.md").write_text(
            "# c2_speed\n\nNo probe survived c2_probes, so there is no delay "
            "curve to sweep. That is a result, not a failure: nothing on this "
            "tape is worth asking the latency question about.\n")
        C.write_json(out / f"c2_speed{tag}.json", {"survivors": [], "rows": []})
        return 0
    S.log(f"c2_speed: sweeping {keep}")

    tmp = out / f"_c2_speed_blocks{tag}"
    if tmp.exists():
        shutil.rmtree(tmp)
    wallets, _ = B.pick_bots(
        Path(a.wallets) if a.wallets else out / f"c1_wallets{tag}.csv", a.bottoms)

    b = S.write_shards(
        S.stream_tradable(a.tape, chunk_rows=a.chunk_rows,
                          mayhem_only=a.mayhem_only),
        tmp, a.shards, key_fn=S.bank_key)
    S.log(f"c2_speed: {b['rows']:,} rows in {b['shards']} blocks")

    rets: dict[tuple[str, int, int, str], list[np.ndarray]] = {}
    block_rows: list[dict] = []
    clock_s = clock_slots = 0.0
    n_blocks = 0
    for blk in S.iter_blocks(tmp, max(HOLDS), max(DELAYS)):
        n_blocks += 1
        core, prices = blk["core"], blk["prices"]
        # measure the tape's own slot rate rather than trusting a constant
        t = pd.to_numeric(core["ts"], errors="coerce")
        ds, dt = int(core["slot"].max()) - int(core["slot"].min()), float(t.max() - t.min())
        if ds > 0 and dt > 0:
            clock_s += dt
            clock_slots += ds
        book = C.PriceBook(prices)
        sp = P.slot_prices(core)
        entries = B.block_entries(C.Tape(a.tape), core, wallets)
        for name in keep:
            e = entries.get(name)
            if e is None or e.empty:
                continue
            ctrl = P.probe_placebo_matched(sp, e)
            for kind, ent in (("probe", e), ("matched_placebo", ctrl)):
                if ent is None or ent.empty:
                    continue
                for delay in DELAYS:
                    for hold in HOLDS:
                        sim = B.cell_rets(book, ent, delay, hold, a.impact_bps)
                        if sim.empty:
                            continue
                        arr = sim["ret"].to_numpy(float)
                        rets.setdefault((name, delay, hold, kind), []).append(arr)
                        block_rows.append(dict(block=blk["id"], probe=name, kind=kind,
                                               delay=delay, hold=hold, n=int(arr.size),
                                               mean=float(arr.mean())))
        S.log(f"  block {blk['id']:>3} swept ({time.time() - t0:.0f}s)")

    if not rets:
        raise SystemExit("c2_speed: survivors produced no fills")

    rows = []
    for (name, delay, hold, kind), parts in sorted(rets.items()):
        x = np.concatenate(parts)
        rows.append(dict(probe=name, delay=delay, hold=hold, kind=kind, **B.quick(x)))
    res = pd.DataFrame(rows)
    bdf = pd.DataFrame(block_rows)
    bdf.to_csv(out / f"c2_speed_blocks{tag}.csv", index=False)

    curve = []
    for name in keep:
        for hold in HOLDS:
            g = []
            for delay in DELAYS:
                pr = res[(res["probe"] == name) & (res.delay == delay) &
                         (res.hold == hold) & (res.kind == "probe")]
                ct = res[(res["probe"] == name) & (res.delay == delay) &
                         (res.hold == hold) & (res.kind == "matched_placebo")]
                if pr.empty or ct.empty:
                    continue
                bp = bdf[(bdf["probe"] == name) & (bdf.delay == delay) &
                         (bdf.hold == hold) & (bdf.kind == "probe")].set_index("block")["mean"]
                bc = bdf[(bdf["probe"] == name) & (bdf.delay == delay) &
                         (bdf.hold == hold) & (bdf.kind == "matched_placebo")].set_index("block")["mean"]
                shared = bp.index.intersection(bc.index)
                gaps = (bp[shared] - bc[shared]).to_numpy(float)
                g.append(dict(probe=name, hold=hold, delay=delay,
                              n=int(pr["n"].iloc[0]), mean=float(pr["mean"].iloc[0]),
                              placebo=float(ct["mean"].iloc[0]),
                              gap=float(pr["mean"].iloc[0]) - float(ct["mean"].iloc[0]),
                              blocks=len(shared),
                              stability=(float((gaps > 0).mean()) if len(gaps) else np.nan)))
            if len(g) < 2:
                continue
            d = pd.DataFrame(g)
            slope = float(np.polyfit(d["delay"], d["gap"], 1)[0])
            d["slope_per_slot"] = slope
            # the slowest delay that still clears the placebo
            pos = d[d["gap"] > GAP_FLOOR]
            d["slowest_positive_delay"] = int(pos["delay"].max()) if len(pos) else -1
            curve.append(d)
    sp = pd.concat(curve, ignore_index=True) if curve else pd.DataFrame()
    sp.to_csv(out / f"c2_speed{tag}.csv", index=False)

    ms_per_slot = (1000.0 * clock_s / clock_slots) if clock_slots else float("nan")
    if not a.keep_blocks:
        shutil.rmtree(tmp, ignore_errors=True)

    L = ["# c2_speed -- does the edge survive a slow bot?", ""]
    L.append(f"Tape: `{a.tape}`, {b['rows']:,} tradable rows, {n_blocks} block(s) "
             f"of {a.block_slots:,} slots")
    L.append("")
    L.append(f"Measured slot rate on this tape: **{ms_per_slot:.0f} ms/slot** "
             f"({clock_slots:,.0f} slots over {clock_s:,.0f}s). "
             f"So slot+2 is about {2 * ms_per_slot:.0f} ms and slot+3 about "
             f"{3 * ms_per_slot:.0f} ms of reaction time.")
    L.append("")
    L.append("| probe | hold | delay -> gap | slope/slot | slowest delay still positive | stability at that delay |")
    L.append("|---|---|---|---|---|---|")
    if not sp.empty:
        for (name, hold), d in sp.groupby(["probe", "hold"], sort=True):
            d = d.sort_values("delay")
            seq = " ".join(f"+{r.delay}:{C.pct(r.gap)}" for r in d.itertuples(index=False))
            last = d.sort_values("delay").iloc[-1]
            sd = int(last["slowest_positive_delay"])
            stab = (d[d.delay == sd]["stability"].iloc[0] if sd >= 0 else np.nan)
            L.append(f"| {name} | {hold} | {seq} | {100 * last['slope_per_slot']:+.2f} pp/slot | "
                     f"{'+' + str(sd) if sd >= 0 else 'none'} | "
                     f"{'n/a' if not np.isfinite(stab) else f'{stab:.2f}'} |")
    L.append("")
    L.append("## Reading the slopes")
    L.append("")
    if not sp.empty:
        for (name, hold), d in sp.groupby(["probe", "hold"], sort=True):
            last = d.sort_values("delay").iloc[-1]
            g0 = float(d[d.delay == 0]["gap"].iloc[0])
            gN = float(d.sort_values("delay").iloc[-1]["gap"])
            slope = float(last["slope_per_slot"])
            decay = g0 - gN          # positive = the gap shrinks as you slow down
            if g0 <= 0:
                verdict = "no edge at slot+0 either -- nothing to be fast about"
            elif decay <= 0:
                verdict = (f"**not a race**: the gap *widens* by "
                           f"{100 * abs(decay):.1f} pp out to slot "
                           f"+{int(last['delay'])}, so reaction latency is not what "
                           "pays this edge")
            elif abs(decay) < 0.05:
                verdict = (f"mild decay ({100 * decay:.1f} pp over {len(d) - 1} slots) -- "
                           "tolerates a slow bot")
            else:
                verdict = (f"**a race**: the gap falls {100 * decay:.1f} pp by slot "
                           f"+{int(last['delay'])}, i.e. {100 * abs(slope):.2f} pp per slot")
            L.append(f"- `{name}` hold {hold}: {verdict}")
    L.append("")
    L.append("A flat gap curve does **not** mean the strategy is easy. In cycle 1 "
             "the same flatness showed up while the per-trade dispersion stayed "
             "enormous: the edge was paid by volatility, not by arriving first. "
             "`c2_logic` is where that distinction gets tested.")
    L.append("")
    L.append(f"_Runtime {time.time() - t0:.0f}s._")
    md = out / f"c2_speed{tag}.md"
    md.write_text("\n".join(L) + "\n")
    C.write_json(out / f"c2_speed{tag}.json", {
        "tape": str(a.tape), "rows": int(b["rows"]), "blocks": n_blocks,
        "ms_per_slot": ms_per_slot, "survivors": keep,
        "cells": (sp.to_dict(orient="records") if not sp.empty else []),
        "runtime_s": round(time.time() - t0, 1),
    })
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
