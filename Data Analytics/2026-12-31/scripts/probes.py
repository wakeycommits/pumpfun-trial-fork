"""Probe builders -- one per testable edge hypothesis.

A probe is a pure function of information available at its signal slot. It
returns (mint, signal_slot) pairs; the fill model in ``common`` turns those
into round trips. Nothing here may read a future price.

Probes are named after the archetype they came from in s03, so every tested
rule has a documented provenance: observation -> archetype -> probe -> test.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

import common as C

SPIKE_BPS = 3000.0     # +30% in one slot
RETRACE = 0.5          # give back half the spike
SPIKE_WINDOW = 40      # slots to look for the retrace
WHALE_SOL = 2.0
MAX_ENTRIES = 1500


def _cap(df: pd.DataFrame, seed: int = 7) -> pd.DataFrame:
    if df is None or len(df) <= MAX_ENTRIES:
        return df
    return df.sample(MAX_ENTRIES, random_state=seed).reset_index(drop=True)


def slot_prices(L: pd.DataFrame) -> pd.DataFrame:
    """Last price per (mint, slot). The only series the probes may read."""
    return (L.groupby(["mint", "slot"], sort=True)["price"].last()
              .reset_index().sort_values(["mint", "slot"], kind="stable"))


def probe_launch(L: pd.DataFrame, tape: C.Tape) -> pd.DataFrame:
    launches = tape.table("launches")
    if launches is not None and "slot" in launches.columns:
        e = launches[["mint", "slot"]].dropna()
        e["slot"] = e["slot"].astype("int64")
        e = e[e["mint"].isin(set(L["mint"]))]
        return _cap(e.drop_duplicates("mint"))
    return _cap(L.groupby("mint")["slot"].min().reset_index())


def probe_first_spike(sp: pd.DataFrame) -> pd.DataFrame:
    d = sp.copy()
    d["prev"] = d.groupby("mint")["price"].shift(1)
    d = d[d["prev"] > 0]
    d["move_bps"] = (d["price"] / d["prev"] - 1.0) * 1e4
    return _cap(d[d["move_bps"] >= SPIKE_BPS][["mint", "slot"]])


def probe_dip_after_spike(sp: pd.DataFrame) -> pd.DataFrame:
    out: list[dict] = []
    spikes = probe_first_spike(sp)
    pv = {m: (s["slot"].to_numpy(np.int64), s["price"].to_numpy(float))
          for m, s in sp.groupby("mint")}
    for r in spikes.itertuples(index=False):
        arr = pv.get(r.mint)
        if arr is None:
            continue
        slots, prices = arr
        i = int(np.searchsorted(slots, r.slot, side="left"))
        if i >= len(slots):
            continue
        target = prices[i] * (1.0 - RETRACE)
        j = int(np.searchsorted(slots, r.slot + SPIKE_WINDOW, side="right"))
        seg = prices[i:j]
        hits = np.flatnonzero(seg <= target)
        if hits.size:
            out.append(dict(mint=r.mint, slot=int(slots[i + hits[0]])))
    return _cap(pd.DataFrame(out))


def probe_wallet_flow(L: pd.DataFrame, wallets: set[str], side: str) -> pd.DataFrame:
    d = L[(L["wallet"].isin(wallets)) & (L["side"] == side)]
    return _cap(d[["mint", "slot"]].drop_duplicates())


def probe_whale_exit_crumb(L: pd.DataFrame, rt: pd.DataFrame | None) -> pd.DataFrame:
    e = L[(L["side"] == "sell") & (L["sol"] >= WHALE_SOL)][["mint", "slot"]]
    if rt is not None and len(rt):
        big = rt[rt["cost_sol"] >= WHALE_SOL][["mint", "close_slot"]]
        e = pd.concat([e, big.rename(columns={"close_slot": "slot"})])
    if e.empty:
        return e
    return _cap(e.drop_duplicates())


def probe_graduation(tape: C.Tape, L: pd.DataFrame) -> pd.DataFrame:
    g = tape.table("graduations")
    if g is None or "slot" not in g.columns:
        return pd.DataFrame(columns=["mint", "slot"])
    e = g[["mint", "slot"]].dropna()
    e["slot"] = e["slot"].astype("int64")
    return _cap(e.drop_duplicates())


def probe_baseline(L: pd.DataFrame) -> pd.DataFrame:
    """Null hypothesis: a random observed (coin, slot), capped, seeded."""
    return _cap(L[["mint", "slot"]].drop_duplicates(), seed=99)


def probe_placebo_matched(sp: pd.DataFrame, entries: pd.DataFrame,
                          seed: int = 4242) -> pd.DataFrame:
    """Same coins, same number of entries, random slots.

    This is the control that separates "my signal is informative" from "those
    particular coins happened to be volatile". Matching on coin is the point:
    a signal that only works by selecting volatile coins is exposed here.
    """
    if entries is None or entries.empty:
        return pd.DataFrame(columns=["mint", "slot"])
    rng = np.random.default_rng(seed)
    slots_by = {m: s.to_numpy(np.int64) for m, s in sp.groupby("mint")["slot"]}
    out = []
    for m in entries["mint"].to_numpy(object):
        arr = slots_by.get(m)
        if arr is None or arr.size == 0:
            continue
        out.append(dict(mint=m, slot=int(arr[rng.integers(0, arr.size)])))
    return pd.DataFrame(out)


def build_all(tape: C.Tape, L: pd.DataFrame, rt: pd.DataFrame | None,
              wallets: set[str]) -> dict[str, pd.DataFrame]:
    sp = slot_prices(L)
    return {
        "launch_snipe": probe_launch(L, tape),
        "first_spike": probe_first_spike(sp),
        "dip_after_spike": probe_dip_after_spike(sp),
        "copy_bot": probe_wallet_flow(L, wallets, "buy"),
        "counter_bot": probe_wallet_flow(L, wallets, "sell"),
        "whale_exit_crumb": probe_whale_exit_crumb(L, rt),
        "graduation_drift": probe_graduation(tape, L),
        "baseline_random": probe_baseline(L),
    }
