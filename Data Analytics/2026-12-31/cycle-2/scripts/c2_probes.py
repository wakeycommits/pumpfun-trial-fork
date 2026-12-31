#!/usr/bin/env python3
"""c2 -- test each edge hypothesis one block of slots at a time.

Cycle 1 tested eight probes on five minutes of tape and got one number each.
That cannot answer the question the brief actually asks -- is an edge *consistent*
or is it one hot coin on one hot afternoon -- because a single aggregate hides
the difference between "up every hour" and "up once, hugely".

So the tape is cut into blocks of ``--block-slots`` slots (default 20,000, about
70 minutes at the observed 216 ms/slot) and every probe is evaluated inside each
block separately. Blocks are the unit of evidence:

* entries come only from the block's own core trades -- no cross-block leakage;
* prices come from the core *and* the next block, so an exit that lands past the
  boundary is priced off real prints instead of being marked stuck. The margin
  is checked against hold+delay, not assumed;
* the result is per-block means, not just a pooled mean, so an edge that only
  works in one block is visible as a sign-stability failure rather than averaged
  away.

Probe definitions are imported verbatim from cycle 1's ``probes.py`` -- not
copied -- so a definition cannot drift between cycles. Every probe still reads
only information available at its signal slot.

Outputs: c2_probes.csv, c2_probes_blocks.csv, c2_probes.md, c2_probes.json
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

DELAYS = (0, 1, 2, 3, 5)
HOLDS = (10, 50, 200)
CLIPS = (0.005, 0.01, 0.02, 0.05)   # SOL per entry; 0.05 SOL ~= $7 total capital
KEY_CELLS = ((0, 50), (3, 50))      # the two the brief cares about


def main() -> int:
    ap = C.base_parser(__doc__)
    ap.set_defaults(tape=str(S.TAPE_DEFAULT), out=str(S.OUT_DEFAULT))
    ap.add_argument("--wallets", default=None,
                    help="c1_wallets.csv to source mirror wallets from")
    ap.add_argument("--bottoms", type=int, default=12,
                    help="how many cheap profitable wallets to mirror")
    ap.add_argument("--block-slots", type=int, default=S.BANK_SLOTS,
                    help="slots per evaluation block")
    ap.add_argument("--mayhem-only", action="store_true")
    ap.add_argument("--shards", type=int, default=16)
    ap.add_argument("--chunk-rows", type=int, default=500_000)
    ap.add_argument("--keep-blocks", action="store_true")
    a = ap.parse_args()

    S.BANK_SLOTS = a.block_slots
    out = C.ensure_out(a.out)
    tag = C.tagify(a.tag)
    tmp = out / f"_c2_blocks{tag}"
    if tmp.exists():
        shutil.rmtree(tmp)
    t0 = time.time()

    info = S.discover(a.tape)
    S.log(f"c2: tape {a.tape} -> {info['kind']}, {info['shards']} trade shard(s), "
          f"blocks of {a.block_slots:,} slots, mayhem_only={a.mayhem_only}")

    wallets, cheap = B.pick_bots(
        Path(a.wallets) if a.wallets else out / f"c1_wallets{tag}.csv", a.bottoms)
    S.log(f"c2: mirroring {len(wallets)} wallets "
          f"({len(cheap)} cheap positive-median candidates found)")

    b = S.write_shards(
        S.stream_tradable(a.tape, chunk_rows=a.chunk_rows,
                          mayhem_only=a.mayhem_only),
        tmp, a.shards, key_fn=S.bank_key)
    S.log(f"c2: {b['rows']:,} tradable rows in {b['shards']} slot blocks "
          f"({time.time() - t0:.0f}s)")

    # ---- per block, per probe -------------------------------------------------
    rets: dict[tuple[str, int, int, str], list[np.ndarray]] = {}
    block_means: list[dict] = []
    entry_counts: dict[str, int] = {}
    n_blocks = 0
    for blk in S.iter_blocks(tmp, max(HOLDS), max(DELAYS)):
        n_blocks += 1
        core, prices = blk["core"], blk["prices"]
        book = C.PriceBook(prices)
        sp = P.slot_prices(core)
        entries = B.block_entries(C.Tape(a.tape), core, wallets)
        for name, e in entries.items():
            if e is not None and not e.empty:
                entry_counts[name] = entry_counts.get(name, 0) + len(e)

        for name, e in entries.items():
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
                        block_means.append(dict(
                            block=blk["id"], probe=name, kind=kind, delay=delay,
                            hold=hold, n=int(arr.size), mean=float(arr.mean()),
                            median=float(np.median(arr)),
                            win_rate=float((arr > 0).mean())))
        lo, hi = int(core["slot"].min()), int(core["slot"].max())
        S.log(f"  block {blk['id']:>3} ({n_blocks}, slots {lo:,}-{hi:,}, "
              f"{len(core):,} trades, lookahead={blk['has_lookahead']}): "
              f"{time.time() - t0:.0f}s")

    if not rets:
        raise SystemExit("c2: no probe produced a single fill -- check the tape")

    # ---- pool and compare -----------------------------------------------------
    rows = []
    for (name, delay, hold, kind), parts in sorted(rets.items()):
        x = np.concatenate(parts)
        q = B.quick(x)
        rec = dict(probe=name, delay=delay, hold=hold, kind=kind, **q)
        if kind == "probe" and (delay, hold) in KEY_CELLS:
            lo_ci, hi_ci = C.bootstrap_ci(x, n=500)
            rec["ci_lo"], rec["ci_hi"] = lo_ci, hi_ci
        rows.append(rec)
    res = pd.DataFrame(rows)

    blocks = pd.DataFrame(block_means)
    blocks.to_csv(out / f"c2_probes_blocks{tag}.csv", index=False)

    # pooled gap and per-block sign stability, probe vs its coin-matched placebo
    gap_rows = []
    for name in sorted(set(res["probe"])):
        for delay in DELAYS:
            for hold in HOLDS:
                c = res[(res["probe"] == name) & (res.delay == delay) &
                        (res.hold == hold)]
                pr = c[c.kind == "probe"]
                ct = c[c.kind == "matched_placebo"]
                if pr.empty or ct.empty:
                    continue
                bm = blocks[(blocks["probe"] == name) & (blocks.delay == delay) &
                            (blocks.hold == hold)]
                bp = bm[bm.kind == "probe"].set_index("block")["mean"]
                bc = bm[bm.kind == "matched_placebo"].set_index("block")["mean"]
                shared = bp.index.intersection(bc.index)
                gaps = (bp[shared] - bc[shared]).to_numpy(float)
                gap_rows.append(dict(
                    probe=name, delay=delay, hold=hold,
                    n=int(pr["n"].iloc[0]), mean=float(pr["mean"].iloc[0]),
                    median=float(pr["median"].iloc[0]),
                    win_rate=float(pr["win_rate"].iloc[0]),
                    ci_lo=pr["ci_lo"].iloc[0] if "ci_lo" in pr else np.nan,
                    ci_hi=pr["ci_hi"].iloc[0] if "ci_hi" in pr else np.nan,
                    placebo_mean=float(ct["mean"].iloc[0]),
                    placebo_n=int(ct["n"].iloc[0]),
                    gap=float(pr["mean"].iloc[0]) - float(ct["mean"].iloc[0]),
                    blocks=len(shared),
                    blocks_positive=int((gaps > 0).sum()),
                    stability=(float((gaps > 0).mean()) if len(shared) else np.nan),
                    gap_block_min=(float(gaps.min()) if len(gaps) else np.nan),
                    gap_block_max=(float(gaps.max()) if len(gaps) else np.nan),
                ))
    gaps = pd.DataFrame(gap_rows)

    # $7-scale: size every entry at a fixed clip and sweep clips. No compounding
    # here -- c2_logic owns the account simulation; this is the flat-size view.
    clips = []
    for r in gaps.itertuples(index=False):
        for clip in CLIPS:
            clips.append(dict(probe=r.probe, delay=r.delay, hold=r.hold, clip_sol=clip,
                              n=r.n, mean_ret=r.mean, pnl_sol=r.n * clip * r.mean,
                              turnover_sol=r.n * clip))
    clipdf = pd.DataFrame(clips)

    res.to_csv(out / f"c2_probes{tag}.csv", index=False)
    gaps.to_csv(out / f"c2_probes_gaps{tag}.csv", index=False)
    clipdf.to_csv(out / f"c2_probes_clips{tag}.csv", index=False)

    if not a.keep_blocks:
        shutil.rmtree(tmp, ignore_errors=True)

    # ---- report ---------------------------------------------------------------
    L = ["# c2 -- probe results by slot block", ""]
    L.append(f"Tape: `{a.tape}`, {b['rows']:,} tradable rows"
             f"{' (mayhem only)' if a.mayhem_only else ''}, "
             f"{n_blocks} block(s) of {a.block_slots:,} slots")
    L.append("")
    L.append(f"Impact haircut {a.impact_bps:g} bps per leg, as cycle 1. "
             f"Mirror wallets: {len(wallets)} cheap positive-median wallets from c1.")
    L.append("")
    L.append("`gap` is mean return minus the mean return of a **coin-matched** "
             "placebo: same coins, same number of entries, random slots on those "
             "same coins. A probe only beats the market's own drift on those coins "
             "by whatever is left after that subtraction.")
    L.append("")
    L.append(f"`stability` is the fraction of blocks where the probe beat its "
             f"placebo on the mean. With {n_blocks} block(s) "
             + ("this tape cannot measure stability at all -- one block is one "
                "observation, and that is the honest answer for a five-minute slice."
                if n_blocks < 3 else
                "anything below 0.6 means the edge is not a daily habit."))
    L.append("")
    if entry_counts:
        L.append("Entries per probe (before fills): " + ", ".join(
            f"{k} {v:,}" for k, v in sorted(entry_counts.items())))
        L.append("")
    L.append("## Slot+0 and slot+3, hold 50 -- the brief's two cells")
    L.append("")
    L.append("| probe | delay | n | mean | median | win% | 95% CI | placebo | gap | blocks + | stability |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in gaps[(gaps.delay.isin((0, 3))) & (gaps.hold == 50)].itertuples(index=False):
        ci = ("n/a" if not np.isfinite(getattr(r, "ci_lo", np.nan))
              else f"{100 * r.ci_lo:+.1f}..{100 * r.ci_hi:+.1f}%")
        L.append(f"| {r.probe} | +{r.delay} | {r.n:,} | {C.pct(r.mean)} | "
                 f"{C.pct(r.median)} | {100 * r.win_rate:.0f} | {ci} | "
                 f"{C.pct(r.placebo_mean)} | **{C.pct(r.gap)}** | "
                 f"{r.blocks_positive}/{r.blocks} | {r.stability:.2f} |")
    L.append("")
    L.append("## Flat-size $7 view (0.05 SOL clip, no compounding)")
    L.append("")
    L.append("| probe | delay | n | mean ret | PnL @0.05 SOL | PnL @0.01 SOL |")
    L.append("|---|---|---|---|---|---|")
    for r in gaps[(gaps.delay.isin((0, 3))) & (gaps.hold == 50)].itertuples(index=False):
        L.append(f"| {r.probe} | +{r.delay} | {r.n:,} | {C.pct(r.mean)} | "
                 f"{r.n * 0.05 * r.mean:+.3f} SOL | {r.n * 0.01 * r.mean:+.3f} SOL |")
    L.append("")
    L.append("## Full grid")
    L.append("")
    L.append("| probe | delay | hold | n | mean | gap | stability |")
    L.append("|---|---|---|---|---|---|---|")
    for r in gaps.itertuples(index=False):
        L.append(f"| {r.probe} | +{r.delay} | {r.hold} | {r.n:,} | {C.pct(r.mean)} | "
                 f"{C.pct(r.gap)} | {r.stability:.2f} |")
    L.append("")
    L.append(f"_Runtime {time.time() - t0:.0f}s. Blocks: "
             f"{', '.join(str(x) for x in sorted(blocks['block'].unique()))}._")
    md = out / f"c2_probes{tag}.md"
    md.write_text("\n".join(L) + "\n")
    C.write_json(out / f"c2_probes{tag}.json", {
        "tape": str(a.tape), "rows": int(b["rows"]), "blocks": n_blocks,
        "block_slots": a.block_slots, "mayhem_only": bool(a.mayhem_only),
        "impact_bps": a.impact_bps, "n_mirror_wallets": len(wallets),
        "entry_counts": entry_counts,
        "gaps": gaps.to_dict(orient="records"),
        "runtime_s": round(time.time() - t0, 1),
    })
    print("\n".join(L))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
