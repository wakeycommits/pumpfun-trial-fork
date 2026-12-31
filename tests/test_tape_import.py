"""The tape importer: mayhem tapes become a database replay can load."""

import csv
import gzip
import os
import tempfile
import unittest

from pumpfun.collect.tape_import import TOKEN_RESERVE_OFFSET, import_tape, read_tape
from pumpfun.sim.replay import load_universe

WSOL = "So11111111111111111111111111111111111111112"
WALLET_A = "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"
DEC26_HEADER = ("block_time,ts,event_ts,slot,idx,seq,venue,venue_code,failed,mint,pool,"
                "migration_pool,mayhem,token_2022,wallet,side,sol_lamports,token_amount,quote_mint,"
                "quote_amount,r1,r2,r3,quote_virtual_reserves,quote_real_reserves,pool_base_mint,"
                "pool_quote_mint,fee_lamports,tip_lamports,compute_units,multi_hop,error,epoch").split(",")
SHADOW_HEADER = "mint user is_buy sol tok vsol vtok rsol x slot idx".split()


def dec26_row(slot, idx, mint, user, side, sol, tok, vsol, vtok, rsol, failed=False, quote=WSOL):
    row = {h: "" for h in DEC26_HEADER}
    row.update(block_time="2026-12-26 05:49:41+00:00", ts="1798264181", slot=str(slot), idx=str(idx),
               seq="0", venue="curve", venue_code="c", failed=str(failed), mint=mint, mayhem="True",
               token_2022="True", wallet=user, side=side, sol_lamports=str(sol),
               token_amount=str(tok), quote_mint=quote, r1=str(vsol), r2=str(vtok), r3=str(rsol),
               quote_virtual_reserves=str(vsol), fee_lamports="5158", epoch="1125")
    return row


class TapeImportTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.db = os.path.join(self.dir, "tape.db")

    def write(self, header, rows, name="tape.csv.gz"):
        path = os.path.join(self.dir, name)
        with gzip.open(path, "wt", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=header)
            w.writeheader()
            w.writerows(rows)
        return path

    def dec26_tape(self):
        rows = [
            dec26_row(100, 1, "mintA", WALLET_A, "sell", 7_000_000, 100, 100_000_000, 1_000_000_000_000_000, 0),
            dec26_row(101, 1, "mintA", "other", "buy", 3_000_000, 50, 103_000_000, 999_999_999_999_950, 0),
            # a failed transaction moved no reserves and must be dropped
            dec26_row(102, 1, "mintA", "other", "buy", 1, 0, 0, 0, 0, failed=True),
            # a USDC-paired coin is not R1's universe
            dec26_row(103, 1, "mintB", WALLET_A, "sell", 7_000_000, 10, 100_000_000, 1_000_000_000_000_000, 0,
                      quote="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"),
        ]
        return self.write(DEC26_HEADER, rows)

    def test_layout_is_detected_from_the_header(self):
        self.assertEqual(read_tape(self.dec26_tape())["layout"], "dec26")
        shadow = self.write(SHADOW_HEADER, [dict(zip(SHADOW_HEADER, [
            "mintA", WALLET_A, "0", "7000000", "0", "100000000", "1000000000000000", "0", "0", "100", "1"]))],
            name="shadow.csv.gz")
        self.assertEqual(read_tape(shadow)["layout"], "shadow")

    def test_failed_and_foreign_quote_rows_are_dropped(self):
        tape = read_tape(self.dec26_tape())
        self.assertEqual(sorted(tape["mints"]), ["mintA"])
        self.assertEqual(tape["trades"], 2)
        self.assertEqual((tape["first_slot"], tape["last_slot"]), (100, 101))

    def test_import_builds_a_universe_replay_can_load(self):
        stats = import_tape(self.dec26_tape(), self.db)
        self.assertEqual((stats["coins"], stats["trades"]), (1, 2))
        universe = load_universe(self.db, include_mayhem=True)
        self.assertEqual(len(universe.coins), 1)
        coin = universe.coins[0]
        self.assertEqual([t.slot for t in coin.trades], [100, 101])
        # the create row describes the state before the first trade we saw
        self.assertEqual(coin.start_state.virtual_quote_reserves, 100_000_000 + 7_000_000)
        # real token reserves are rebuilt from the constant offset
        self.assertEqual(coin.trades[0].state_after.real_token_reserves,
                         1_000_000_000_000_000 - TOKEN_RESERVE_OFFSET)
        self.assertEqual(coin.rates.creator_bps, 30)          # placeholder creator pays the creator fee
        self.assertEqual(coin.trades[0].sol_amount, 7_000_000)

    def test_mayhem_coins_stay_out_unless_asked_for(self):
        import_tape(self.dec26_tape(), self.db)
        universe = load_universe(self.db)                     # default: the old behaviour
        self.assertEqual(universe.coins, [])
        self.assertEqual(universe.excluded["mayhem mode"], 1)

    def test_no_creator_fee_waives_the_creator_fee(self):
        import_tape(self.dec26_tape(), self.db, creator=None)
        coin = load_universe(self.db, include_mayhem=True).coins[0]
        self.assertEqual(coin.rates.creator_bps, 0)
        self.assertEqual(coin.creator, "11111111111111111111111111111111")

    def test_reimporting_overwrites_instead_of_doubling(self):
        import_tape(self.dec26_tape(), self.db)
        stats = import_tape(self.dec26_tape(), self.db)
        self.assertEqual(stats["trades"], 2)
        self.assertEqual(len(load_universe(self.db, include_mayhem=True).coins[0].trades), 2)


if __name__ == "__main__":
    unittest.main()
