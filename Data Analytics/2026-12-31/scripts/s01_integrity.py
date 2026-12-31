#!/usr/bin/env python3
"""s01 -- integrity & coverage audit of a tape.

Nothing downstream is allowed to trust the tape until this script passes. It
answers three questions, in this order:

1. Is the data self-consistent? (duplicate keys, impossible prices, negative
   amounts, failed rows masquerading as landed rows, feed gaps)
2. Is the tape's claimed scope the tape's actual scope? (mayhem-filtered vs
   all-coins, SOL-paired vs everything, which venues)
3. What can and cannot be concluded from it? (sample size per hypothesis)

Outputs: 01_integrity.md and 01_integrity.json in --out.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C


def main() -> int:
    ap = C.base_parser(__doc__)
    a = ap.parse_args()
    out = C.ensure_out(a.out)
    tape = C.Tape(a.tape)
    df = C.load_trades(tape)
    L, prov = C.tradable(tape)

    facts: dict = {"tape": tape.describe()}
    L_lines: list[str] = ["# s01 -- tape integrity & coverage", ""]

    def say(s: str = "") -> None:
        L_lines.append(s)

    say(f"Tape: `{tape.path}`")
    say(f"Tables present: {', '.join(tape.tables)}")
    if tape.describe()["missing"]:
        say(f"Tables **missing**: {', '.join(tape.describe()['missing'])}")
    say()

    # -- 1. consistency -----------------------------------------------------
    say("## 1. Self-consistency")
    say()
    say(f"- rows: **{len(df):,}** · landed **{int((~df['failed']).sum()):,}** · "
        f"failed **{int(df['failed'].sum()):,}** "
        f"({df['failed'].mean() * 100:.1f}% failure rate)")
    span = int(df["ts"].max() - df["ts"].min())
    say(f"- wall clock: **{span} s** ({span / 60:.1f} min) · "
        f"slots {int(df['slot'].min())}–{int(df['slot'].max())} "
        f"({int(df['slot'].max() - df['slot'].min()):,} slots)")
    say(f"- slot cadence: {int(df['slot'].max() - df['slot'].min()) / max(span, 1):.2f} slots/s")

    key = ["slot", "idx", "seq"]
    dup_all = int(df.duplicated(key).sum())
    dup_landed = int(L.duplicated(key).sum())
    say(f"- duplicate (slot,idx,seq) keys: {dup_all:,} raw / {dup_landed:,} landed")
    if dup_landed:
        say("  - **WARNING** duplicate landed keys will double-count volume; "
            "s02 deduplicates before reconstructing wallets.")

    neg = int((L["sol"] < 0).sum() + (L["tokens"] < 0).sum())
    zero_px = int((L["price"] <= 0).sum())
    wild = L["price"].quantile([0.001, 0.999])
    say(f"- negative sol/token amounts: {neg} · non-positive prices: {zero_px}")
    say(f"- price source: {prov['price_source']} (reserves preferred; trade-amount "
        "fallback only where reserves are absent)")
    say(f"- implausible price prints removed by the rolling-median filter: "
        f"**{prov.get('price_dropped', 0):,}** "
        f"({100 * prov.get('price_dropped_share', 0):.2f}% of landed)")
    say(f"- prints dropped for sitting in a pool under {prov.get('min_pool_sol')} SOL of "
        f"depth: **{prov.get('thin_pool_dropped', 0):,}**")
    say(f"- price (SOL/token) p0.1%={wild.iloc[0]:.3e} p99.9%={wild.iloc[1]:.3e}")

    ts_gap = np.diff(np.sort(df["ts"].unique()))
    say(f"- distinct ts values: {len(ts_gap) + 1:,} · largest gap: {int(ts_gap.max())} s")

    # fees actually charged, from the chain, not from a constant
    say(f"- tx fee: median {L['fee_sol'].median():.2e} SOL, p99 {L['fee_sol'].quantile(0.99):.2e} SOL "
        f"· tip median {L['tip_sol'].median():.2e} SOL")
    say("  - interpretation: at a 0.05 SOL order the median tx fee is "
        f"{L['fee_sol'].median() / 0.05 * 1e4:.2f} bps of notional. Tx cost is not "
        "the binding constraint; the curve fee is.")
    say()

    # -- 2. scope -----------------------------------------------------------
    say("## 2. Actual scope vs claimed scope")
    say()
    mayhem_share = df["mayhem"].mean()
    say(f"- mayhem rows: **{df['mayhem'].mean() * 100:.1f}%** of the tape "
        f"({int(df['mayhem'].sum()):,} of {len(df):,})")
    if 0.001 < mayhem_share < 0.999:
        say("  - **this tape is NOT mayhem-filtered.** It is an all-coins slice, so "
            "mayhem-specific conclusions need the `mayhem` flag as a filter and "
            "inherit the smaller sample that implies.")
    else:
        say("  - this tape is effectively mayhem-only or mayhem-free; treat the flag as "
            "constant, not as a variable.")
    say(f"- SOL-paired: {df['is_sol_pair'].mean() * 100:.1f}% of rows; tradable "
        f"(landed+SOL+priceable): **{len(L):,}** rows")
    say(f"- venue mix (landed, SOL): {L['venue'].value_counts().to_dict()}")
    say(f"- side mix (landed, SOL): {L['side'].value_counts().to_dict()}")
    say(f"- distinct: mints {L['mint'].nunique():,} · pools {L['pool'].nunique():,} · "
        f"wallets **{L['wallet'].nunique():,}**")
    say(f"- token-2022 share: {L['token_2022'].mean() * 100:.1f}%")

    for t in ("launches", "graduations", "events", "liquidity", "trade-detail"):
        tb = tape.table(t)
        say(f"- aux `{t}`: {'absent' if tb is None else f'{len(tb):,} rows'}")
    say()

    # -- 3. what the tape can support ---------------------------------------
    say("## 3. What this tape can and cannot support")
    say()
    L_ = L.copy()
    n_launch = tape.table("launches")
    n_launch = 0 if n_launch is None else len(n_launch)
    minutes = max(span / 60.0, 1e-9)
    say(f"- launch rate: {n_launch / minutes:.1f} new coins/min" if n_launch else
        "- launch rate: no launches table; launch-sniping probes fall back to "
        "first-appearance-of-mint, which is a weaker signal.")
    say(f"- landed trade rate: {len(L_) / minutes:.0f}/min · "
        f"{len(L_) / minutes / 60:.0f}/s")
    wallets_ge = {k: int((L_.groupby('wallet').size() >= k).sum()) for k in (2, 5, 20, 50)}
    say(f"- wallets with >=2/5/20/50 landed trades: "
        f"{wallets_ge[2]}/{wallets_ge[5]}/{wallets_ge[20]}/{wallets_ge[50]} "
        f"(of {L_['wallet'].nunique():,})")
    say()
    say("**Verdict:**")
    say()
    thin = span < 3600
    say(f"- window is {'**short**' if thin else 'long'} ({minutes:.1f} min). "
        + ("Any *rate* claimed here is extrapolated from a sample that cannot see "
           "the day's regime changes. Per-trade distributions are usable; "
           "per-day profitability is not, and s06 refuses to claim it."
           if thin else
           "Long enough for per-day rates, subject to s06's checks."))
    say("- every downstream number is per-trade unless it says otherwise.")
    say()

    md = out / f"01_integrity{C.tagify(a.tag)}.md"
    md.write_text("\n".join(L_lines) + "\n")
    facts.update(
        rows=int(len(df)), landed=int((~df["failed"]).sum()),
        tradable=int(len(L)), mints=int(L["mint"].nunique()),
        wallets=int(L["wallet"].nunique()), span_s=int(span),
        slots=int(df["slot"].max() - df["slot"].min()),
        mayhem_share=float(df["mayhem"].mean()),
        launches=n_launch,
        duplicate_landed_keys=dup_landed,
        venues=L["venue"].value_counts().to_dict(),
        tx_fee_median_sol=float(L["fee_sol"].median()),
    )
    C.write_json(out / f"01_integrity{C.tagify(a.tag)}.json", facts)
    print("\n".join(L_lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
