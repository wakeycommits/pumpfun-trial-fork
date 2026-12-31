"""
Import a Pump.fun trade tape into a collector database, so `pumpfun sim` can use it.

A "tape" is a flat CSV (optionally gzipped) of bonding-curve trades. Two layouts are
understood, detected from the header:

    dec26   33 columns, one row per transaction attempt. The mayhem-filtered exports
            look like this: block_time, ts, event_ts, slot, idx, seq, venue,
            venue_code, failed, mint, pool, migration_pool, mayhem, token_2022,
            wallet, side, sol_lamports, token_amount, quote_mint, quote_amount,
            r1, r2, r3, quote_virtual_reserves, quote_real_reserves, pool_base_mint,
            pool_quote_mint, fee_lamports, ...   (r1 = virtual SOL reserves,
            r2 = virtual token reserves, r3 = real SOL reserves)

    shadow  a live-capture tape, as written by the shadow bot:
            mint, user, is_buy, sol, tok, vsol, vtok, rsol, x, slot, idx

Why this exists: the collector only stores coins it saw created, and replay excludes
mayhem-mode coins (their virtual SOL reserves are reset by a trading agent, so the
reserve chain that puts trades back in on-chain order does not exist for them). A tape
of mayhem coins therefore cannot be loaded as-is. This module rebuilds the `coins`,
`trades` and `connections` rows those tapes do carry, and derives the columns they do
not carry. Every derivation is listed here, and nothing is invented silently:

- real_token_reserves: not in either layout. Pump's curve keeps a constant offset
  between virtual and real token reserves (279,900,000,000,000 on all 29,830 verified
  trades in the bundled sample), so real = virtual - offset.
- real_quote_reserves: the tape's real SOL when it reports one, else virtual SOL minus
  the 30 SOL virtual offset, and never zero. The engine uses this only to check that
  our own sell can be paid out of the curve.
- creator: not in either layout. A real coin pays a 30 bps creator fee, so a placeholder
  key is written and the standard 95 bps protocol + 30 bps creator rate applies. This
  reconstructs missing data rather than choosing a fee model; `--no-creator-fee` writes
  the zero key instead, which waives the 30 bps, if that is what you want to test.
- fee_basis_points on every trade: 95, the on-chain curve fee. Replay drops coins whose
  trades report anything else.
- token_amount: the shadow layout does not record it (0 is written). It is only used for
  the start state of a coin and for reporting, never for our fills.
- timestamps: the shadow layout records none, so every row gets slot x 0.4 s. Minutes
  derived from such a database use that nominal slot time.
- failed transactions are dropped (they moved no reserves); non-SOL quote mints are
  dropped; a `venue` other than `curve` is dropped.

Usage:
    pumpfun import-tape tape.csv.gz --db data/mayhem.db
    pumpfun import-tape tape.csv.gz --db data/mayhem.db --layout shadow
"""

import csv
import gzip
from pathlib import Path
from typing import Dict, Iterator, Optional

from pumpfun.collect.store import EventStore
from pumpfun.sim.market import (INITIAL_REAL_TOKEN_RESERVES, INITIAL_VIRTUAL_QUOTE_RESERVES,
                                INITIAL_VIRTUAL_TOKEN_RESERVES, TOKEN_TOTAL_SUPPLY, ZERO_PUBKEY,
                                ceil_div)
from pumpfun.sim.replay import NOMINAL_SECONDS_PER_SLOT

PROTOCOL_FEE_BPS = 95
CREATOR_FEE_BPS = 30
# Virtual minus real token reserves; a constant of the curve, checked against the
# bundled sample (pumpfun/samples/pump-sample.db.gz).
TOKEN_RESERVE_OFFSET = INITIAL_VIRTUAL_TOKEN_RESERVES - INITIAL_REAL_TOKEN_RESERVES

# No creator is recorded on a tape. A fixed, publicly recognisable key that is not the
# zero key, so `FeeRates.for_creator` charges the 30 bps creator fee like a real coin.
PLACEHOLDER_CREATOR = "TapeImportNoCreator1111111111111111111111111"

WSOL = "So11111111111111111111111111111111111111112"


def _open(path):
    return gzip.open(path, "rt", newline="") if str(path).endswith(".gz") else open(path, "rt", newline="")


def detect_layout(path) -> str:
    with _open(path) as fh:
        header = next(csv.reader(fh), [])
    header = [h.strip() for h in header]
    if "sol_lamports" in header and "side" in header:
        return "dec26"
    if "is_buy" in header and "vsol" in header and "vtok" in header:
        return "shadow"
    raise ValueError(f"unrecognised tape layout, header: {header[:12]}")


def _true(value) -> bool:
    return str(value).strip().lower() in ("true", "1", "1.0", "yes")


def _int(value, default: int = 0) -> int:
    try:
        s = str(value).strip()
        return int(float(s)) if s not in ("", "None", "nan") else default
    except (TypeError, ValueError):
        return default


def _reserves(vtok: int, vsol: int, rsol: int, token_offset: int):
    """(real_token, real_quote) as described in the module docstring."""
    real_token = max(vtok - token_offset, 0)
    if rsol > 0:
        real_quote = rsol
    elif vsol > INITIAL_VIRTUAL_QUOTE_RESERVES:
        real_quote = vsol - INITIAL_VIRTUAL_QUOTE_RESERVES
    else:
        real_quote = vsol
    return real_token, real_quote


def _dec26_rows(path) -> Iterator[dict]:
    with _open(path) as fh:
        for r in csv.DictReader(fh):
            if r.get("failed") and _true(r["failed"]):
                continue
            if r.get("venue") and r["venue"] != "curve":
                continue
            if r.get("quote_mint") and r["quote_mint"] not in (WSOL, ZERO_PUBKEY):
                continue
            if r.get("mayhem") is not None and r["mayhem"] != "" and not _true(r["mayhem"]):
                continue
            yield dict(mint=r["mint"], user=r["wallet"], is_buy=_true(r["side"] == "buy"),
                       sol=_int(r["sol_lamports"]), token=_int(r["token_amount"]),
                       vsol=_int(r["r1"]), vtok=_int(r["r2"]), rsol=_int(r["r3"]),
                       slot=_int(r["slot"]), idx=_int(r["idx"]) * 1000 + _int(r.get("seq")),
                       timestamp=_int(r.get("ts")))


def _shadow_rows(path) -> Iterator[dict]:
    with _open(path) as fh:
        for r in csv.DictReader(fh):
            yield dict(mint=r["mint"], user=r["user"], is_buy=_true(r["is_buy"]),
                       sol=_int(r["sol"]), token=_int(r.get("tok")),
                       vsol=_int(r["vsol"]), vtok=_int(r["vtok"]), rsol=_int(r.get("rsol")),
                       slot=_int(r["slot"]), idx=_int(r["idx"]), timestamp=0)


LAYOUTS = {"dec26": _dec26_rows, "shadow": _shadow_rows}


def read_tape(path, layout: str = "auto") -> Dict[str, list]:
    """Rows grouped per mint in tape order, with the slot range actually covered."""
    layout = detect_layout(path) if layout == "auto" else layout
    if layout not in LAYOUTS:
        raise ValueError(f"unknown layout {layout!r}; choose from {sorted(LAYOUTS)}")
    mints: Dict[str, list] = {}
    slots = []
    for row in LAYOUTS[layout](path):
        if not row["mint"] or row["vtok"] <= 0 or row["vsol"] <= 0:
            continue
        mints.setdefault(row["mint"], []).append(row)
        slots.append(row["slot"])
    if not slots:
        raise ValueError(f"no usable trades in {path}")
    for rows in mints.values():
        rows.sort(key=lambda r: (r["slot"], r["idx"]))
        if not any(r["timestamp"] for r in rows):
            # The shadow layout records no time. Give every row a time on the nominal
            # slot clock so slot seconds can still be measured from the database.
            for r in rows:
                r["timestamp"] = int(r["slot"] * NOMINAL_SECONDS_PER_SLOT)
    return dict(layout=layout, mints=mints, first_slot=min(slots), last_slot=max(slots),
                trades=sum(len(v) for v in mints.values()))


def import_tape(path, db_path, layout: str = "auto", creator: Optional[str] = PLACEHOLDER_CREATOR,
                token_offset: int = TOKEN_RESERVE_OFFSET) -> dict:
    """Build a collector database from a tape. Returns counts and the covered slot range."""
    tape = read_tape(path, layout)
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    if Path(db_path).exists():
        Path(db_path).unlink()          # a stale database would double every trade
    store = EventStore(db_path)
    creator_key = creator if creator is not None else ZERO_PUBKEY
    coin_rows = trade_rows = 0
    for mint, rows in tape["mints"].items():
        first = rows[0]
        real_token, _ = _reserves(first["vtok"], first["vsol"], first["rsol"], token_offset)
        # The create row describes the state the tape joins the coin in: the reserves
        # just before its first recorded trade.
        start_quote = first["vsol"] - (first["sol"] if first["is_buy"] else -first["sol"])
        start_vtok = first["vtok"] + (first["token"] if first["is_buy"] else -first["token"])
        start_vtok = start_vtok if start_vtok > 0 else first["vtok"]
        store.add_event("CreateEvent", dict(
            mint=mint, name=mint[:8], symbol=mint[:6], uri="", bonding_curve="",
            user=creator_key, creator=creator_key, token_program="",
            quote_mint=ZERO_PUBKEY, is_mayhem_mode=1, is_cashback_enabled=0, is_holder_reward=0,
            virtual_token_reserves=start_vtok,
            virtual_quote_reserves=max(start_quote, 0),
            real_token_reserves=max(start_vtok - token_offset, 0),
            token_total_supply=TOKEN_TOTAL_SUPPLY, creator_fee_bps=CREATOR_FEE_BPS, depth=0,
            timestamp=first["timestamp"]), f"tape-create-{mint}", 0, first["slot"])
        coin_rows += 1
        for i, r in enumerate(rows):
            real_token, real_quote = _reserves(r["vtok"], r["vsol"], r["rsol"], token_offset)
            stored = store.add_event("TradeEvent", dict(
                mint=mint, is_buy=int(r["is_buy"]), user=r["user"],
                ix_name="buy" if r["is_buy"] else "sell", quote_mint=ZERO_PUBKEY,
                sol_amount=r["sol"], quote_amount=r["sol"], token_amount=r["token"],
                virtual_sol_reserves=r["vsol"], virtual_quote_reserves=r["vsol"],
                virtual_token_reserves=r["vtok"], real_sol_reserves=r["rsol"],
                real_quote_reserves=real_quote, real_token_reserves=real_token,
                fee_basis_points=PROTOCOL_FEE_BPS, fee=ceil_div(r["sol"] * PROTOCOL_FEE_BPS, 10_000),
                creator_fee_basis_points=CREATOR_FEE_BPS,
                creator_fee=ceil_div(r["sol"] * CREATOR_FEE_BPS, 10_000),
                buyback_fee=0, mayhem_mode=1, creator=creator_key,
                cashback_fee_basis_points=0, cashback=0, timestamp=r["timestamp"]),
                f"tape-{mint}-{i}", i, r["slot"])
            trade_rows += int(stored)
    store.db.execute("INSERT INTO connections (connected_at, disconnected_at, first_slot, last_slot, reason) "
                     "VALUES (?, ?, ?, ?, ?)",
                     (0.0, 0.0, tape["first_slot"], tape["last_slot"], "tape import"))
    store.close()
    return dict(layout=tape["layout"], coins=coin_rows, trades=trade_rows,
                first_slot=tape["first_slot"], last_slot=tape["last_slot"])
