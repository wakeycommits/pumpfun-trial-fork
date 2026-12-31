"""Shared block-probe machinery for the c2 stages.

c2_probes, c2_speed and c2_logic all need the same three things: which wallets
to mirror, how to turn one slot block into entries, and how to score one
(delay, hold) cell. They live here once so the stages cannot drift apart -- if
c2_speed scored cells differently from c2_probes, the sweep would be measuring
two different worlds.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import bootstrap

C, P, S = bootstrap.C, bootstrap.P, bootstrap.S

CAP_SOL = 0.35   # ~$7 at the cycle-1 conversion: 0.05 SOL entry + headroom


def pick_bots(path, n: int = 12) -> tuple[set[str], pd.DataFrame]:
    """Cheap, positive-median wallets from c1 -- the ones worth mirroring."""
    import pandas as pd
    from pathlib import Path
    path = Path(path)
    if not path.exists():
        S.log(f"blocks: no {path.name}; copy/counter probes will be empty")
        return set(), pd.DataFrame()
    w = pd.read_csv(path)
    cheap = w[(w["peak_capital_sol"] <= CAP_SOL) & (w["median_ret"] > 0)]
    cheap = cheap.sort_values("median_ret", ascending=False)
    return set(cheap.head(n)["wallet"]), cheap


def block_entries(tape: C.Tape, core: pd.DataFrame, wallets: set[str]) -> dict:
    """Build every probe's entries for one block, confined to the block's slots.

    Confinement matters: without it, `probe_launch` would re-emit a coin that
    launched in the previous block, and the same entry would be counted once per
    block it survives into.
    """
    lo, hi = int(core["slot"].min()), int(core["slot"].max())
    out = {}
    for name, e in P.build_all(tape, core, None, wallets).items():
        if e is None or e.empty:
            out[name] = e
            continue
        out[name] = e[(e["slot"] >= lo) & (e["slot"] <= hi)]
    return out


def cell_rets(book: C.PriceBook, ent: pd.DataFrame, delay: int, hold: int,
              impact_bps: float) -> pd.DataFrame:
    """One (delay, hold) cell: every fill, with its return."""
    sim = C.simulate_exits(book, ent, delay_slots=delay, hold_slots=hold,
                           impact_bps=impact_bps)
    if sim.empty:
        return sim
    ok = sim[sim["status"].isin(("filled", "tp", "sl"))].copy()
    return ok[np.isfinite(ok["ret"].to_numpy(float))]


def quick(x) -> dict:
    """Cheap summary; bootstrap CI is only worth spending on headline cells."""
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return dict(n=0, mean=np.nan, median=np.nan, win_rate=np.nan,
                    p10=np.nan, p90=np.nan)
    return dict(n=int(x.size), mean=float(x.mean()), median=float(np.median(x)),
                win_rate=float((x > 0).mean()),
                p10=float(np.quantile(x, 0.10)), p90=float(np.quantile(x, 0.90)))
