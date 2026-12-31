#!/usr/bin/env python3
"""c2_validate -- what changed versus cycle 1, and is every change explained?

Cycle 2 was rebuilt for day-scale streaming. Rebuilding is exactly when numbers
quietly move, so this gate runs the new pipeline on cycle 1's own five-minute
tape and diffs it against cycle 1's committed results. Every probe cell must
either match to floating-point noise or be listed here as an *expected* shift
with the mechanism that causes it. An unexplained difference fails the gate --
that is the only way the diff stays trustworthy.

Expected shifts, classified by cause (nothing is excused by hand-waving):

  copy_bot / counter_bot   mirror wallets now come from c1's wallet table, whose
                           rows are one-per-sell instead of one-per-lot, so the
                           median-return ranking that selects the 12 bots differs
  whale_exit_crumb         cycle 2 builds probes per block and passes rt=None,
                           so the closed-round-trip leg of the signal is absent
  every probe, block-level signals now see one block at a time; entries are
                           confined to their own block by construction

Everything else is required to match cycle 1 to REL_TOL.

Outputs: c2_validation.json, c2_validation.md. Exit 0 = pass.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bootstrap  # noqa: E402

C, S = bootstrap.C, bootstrap.S

REL_TOL = 1e-9
IDENTICAL = {
    "launch_snipe": "pure function of the launches table and this block's trades",
    "first_spike": "pure function of the block's slot prices",
    "dip_after_spike": "pure function of the block's slot prices",
    "baseline_random": "seeded sample of observed (coin, slot) pairs",
}
EXPECTED_SHIFT = {
    "copy_bot": "mirror wallets re-selected from c1's one-row-per-sell wallet table",
    "counter_bot": "mirror wallets re-selected from c1's one-row-per-sell wallet table",
    "whale_exit_crumb": "built per block with rt=None: no closed-round-trip leg",
}


def main() -> int:
    ap = C.base_parser(__doc__)
    ap.set_defaults(tape=str(S.TAPE_DEFAULT), out=str(S.OUT_DEFAULT))
    ap.add_argument("--cycle1-csv", required=True,
                    help="cycle 1's 04_probes.csv on the same tape")
    a = ap.parse_args()
    out = C.ensure_out(a.out)
    tag = C.tagify(a.tag)

    new = pd.read_csv(out / f"c2_probes_gaps{tag}.csv")
    old = pd.read_csv(a.cycle1_csv)
    old = old.drop_duplicates(subset=["probe", "delay", "hold"])

    rows = []
    for r in new.itertuples(index=False):
        o = old[(old["probe"] == r.probe) & (old.delay == r.delay) &
                (old.hold == r.hold)]
        if o.empty:
            rows.append(dict(probe=r.probe, delay=r.delay, hold=r.hold,
                             n_old=np.nan, mean_old=np.nan, n_new=r.n,
                             mean_new=r.mean, rel_diff=np.nan, klass="new cell"))
            continue
        o = o.iloc[0]
        rel = (abs(r.mean - o["mean"]) / max(abs(o["mean"]), 1e-12))
        if r.probe in IDENTICAL:
            klass = ("match" if rel <= REL_TOL and int(r.n) == int(o["n"])
                     else "UNEXPLAINED")
        elif r.probe in EXPECTED_SHIFT:
            klass = "expected shift"
        else:
            klass = "UNEXPLAINED"
        rows.append(dict(probe=r.probe, delay=r.delay, hold=r.hold,
                         n_old=int(o["n"]), mean_old=float(o["mean"]),
                         n_new=int(r.n), mean_new=float(r.mean),
                         rel_diff=float(rel), klass=klass))
    d = pd.DataFrame(rows)
    d.to_csv(out / f"c2_validation_cells{tag}.csv", index=False)

    unexplained = d[d.klass == "UNEXPLAINED"]
    matched = d[d.klass == "match"]
    shifted = d[d.klass == "expected shift"]
    fifo = out / "c1_fifo_validation.json"
    fifo_pass = None
    if fifo.exists():
        import json
        fifo_pass = json.loads(fifo.read_text()).get("verdict") == "PASS"

    ok = len(unexplained) == 0 and (fifo_pass is not False)
    L = ["# c2_validation -- cycle 2 vs cycle 1 on the same five-minute tape", ""]
    L.append(f"Cycle 1 source: `{a.cycle1_csv}`  ")
    L.append(f"Cycle 2 source: `{out / f'c2_probes_gaps{tag}.csv'}`  ")
    L.append(f"Tolerance for 'identical' probes: {REL_TOL:g} relative on the mean, "
             "plus an exact row-count match.")
    L.append("")
    L.append(f"## Verdict: **{'PASS' if ok else 'FAIL'}**")
    L.append("")
    L.append(f"- cells matching cycle 1 exactly: **{len(matched)}**")
    L.append(f"- cells expected to shift, with a stated mechanism: **{len(shifted)}**")
    L.append(f"- unexplained cells: **{len(unexplained)}**")
    L.append(f"- FIFO equivalence gate (c1_validate): "
             f"**{fifo_pass if fifo_pass is not None else 'not run'}**")
    L.append("")
    if len(matched):
        L.append("## Cells that reproduce cycle 1")
        L.append("")
        L.append("| probe | delay | hold | n (1) | mean (1) | n (2) | mean (2) | rel diff |")
        L.append("|---|---|---|---|---|---|---|---|")
        for r in matched.itertuples(index=False):
            L.append(f"| {r.probe} | +{r.delay} | {r.hold} | {r.n_old:,} | "
                     f"{C.pct(r.mean_old)} | {r.n_new:,} | {C.pct(r.mean_new)} | "
                     f"{r.rel_diff:.1e} |")
        L.append("")
    L.append("## Cells that are expected to move, and why")
    L.append("")
    L.append("| probe | mechanism |")
    L.append("|---|---|")
    for k, v in EXPECTED_SHIFT.items():
        if (shifted.probe == k).any():
            ss = shifted[shifted.probe == k]
            L.append(f"| {k} | {v} (n {ss.n_old.min():,}->{ss.n_new.min():,}, "
                     f"mean {C.pct(float(ss.mean_old.mean()))}->"
                     f"{C.pct(float(ss.mean_new.mean()))}) |")
    L.append("")
    if len(unexplained):
        L.append("## UNEXPLAINED -- must be fixed before this is reported")
        L.append("")
        L.append("| probe | delay | hold | n (1) | mean (1) | n (2) | mean (2) | rel diff |")
        L.append("|---|---|---|---|---|---|---|---|")
        for r in unexplained.itertuples(index=False):
            L.append(f"| {r.probe} | +{r.delay} | {r.hold} | {r.n_old} | "
                     f"{r.mean_old} | {r.n_new} | {r.mean_new} | {r.rel_diff:.2e} |")
        L.append("")
    md = out / f"c2_validation{tag}.md"
    md.write_text("\n".join(L) + "\n")
    C.write_json(out / f"c2_validation{tag}.json", {
        "cycle1_csv": str(a.cycle1_csv), "rel_tol": REL_TOL,
        "n_match": int(len(matched)), "n_expected_shift": int(len(shifted)),
        "n_unexplained": int(len(unexplained)), "fifo_gate": fifo_pass,
        "verdict": "PASS" if ok else "FAIL",
        "unexplained": unexplained.to_dict(orient="records"),
    })
    print("\n".join(L))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
