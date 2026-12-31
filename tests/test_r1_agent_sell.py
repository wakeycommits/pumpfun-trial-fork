"""The R1 ruleset, as ported from shadowbot v2's locked rules.

The trigger numbers were checked against the original `r1_locked.py` on an hour of
live mayhem data: the same 177 (slot, mint) triggers, no extras and none missed.
"""

import unittest

from pumpfun.sim.engine import Buy, EngineConfig, run
from pumpfun.sim.market import TOKEN_TOTAL_SUPPLY, CurveState, FeeRates
from pumpfun.sim.replay import CoinHistory, Trade, Universe
from pumpfun.sim.strategies.r1_agent_sell import AGENT_WALLET, R1AgentSell

OTHER = "9xQeWvG816bUx9EPjHmaT23yvVM2ZWbrrpZb9PusVFin"
LPS = 1_000_000_000
TOKEN_OFFSET = 279_900_000_000_000
SOL = LPS


def curve(vsol_sol: float, vtok: int) -> CurveState:
    vtok_units = int(vtok)
    return CurveState(vtok_units, int(vsol_sol * SOL), vtok_units - TOKEN_OFFSET,
                      int(vsol_sol * SOL), TOKEN_TOTAL_SUPPLY)


class View:
    def __init__(self, mint, state=None):
        self.mint = mint
        self.create_slot = 0
        self.slots_since_create = 10_000
        self.state = state or curve(0.10, 1_000_000_000_000_000)


class Ctx:
    """Enough of the engine's Context for a decision, with no engine behind it."""

    def __init__(self, slot=0, pending=0):
        self.slot = slot
        self._pending = pending
        self.woken = []

    def pending_orders(self, mint):
        return self._pending

    def wake(self, mint, slot):
        self.woken.append((mint, slot))


def trade(slot, user, is_buy, sol, state_after, tokens=0, seq=0):
    quote = int(sol * SOL)
    return Trade(f"sig{slot}-{seq}", seq, slot, seq, is_buy, user, "sell" if not is_buy else "buy",
                 quote, tokens, 0, 0, state_after, quote)


def agent_sell(slot, sol, vsol_after, vtok_after):
    return trade(slot, AGENT_WALLET, False, sol, curve(vsol_after, vtok_after))


def agent_buy(slot, sol, vsol_after, vtok_after):
    return trade(slot, AGENT_WALLET, True, sol, curve(vsol_after, vtok_after))


class TriggerTests(unittest.TestCase):
    def setUp(self):
        self.s = R1AgentSell()
        self.view = View("mint1")

    def orders(self, t):
        return self.s.on_trade(self.view, t, None, Ctx(t.slot))

    def test_agent_sell_on_a_drained_quiet_curve_triggers(self):
        orders = self.orders(agent_sell(100, 0.007, 0.10, 1_000_000_000_000_000))
        self.assertEqual(len(orders), 1)
        self.assertIsInstance(orders[0], Buy)
        self.assertEqual(orders[0].quote, 2_000_000)          # 0.002 SOL
        self.assertEqual(orders[0].slippage_bps, 500)
        self.assertEqual(orders[0].reason, "r1 trigger")

    def test_agent_sell_below_the_size_threshold_does_not_trigger(self):
        self.assertEqual(self.orders(agent_sell(100, 0.005, 0.10, 1_000_000_000_000_000)), [])

    def test_curve_not_drained_enough_does_not_trigger(self):
        self.assertEqual(self.orders(agent_sell(100, 0.007, 0.16, 1_000_000_000_000_000)), [])

    def test_agent_buy_never_triggers(self):
        self.assertEqual(self.orders(agent_buy(100, 0.05, 0.10, 1_000_000_000_000_000)), [])

    def test_another_wallet_selling_never_triggers(self):
        t = trade(100, OTHER, False, 0.05, curve(0.10, 1_000_000_000_000_000))
        self.assertEqual(self.orders(t), [])

    def test_a_non_agent_trade_in_the_prior_10_slots_blocks_the_trigger(self):
        self.orders(trade(95, OTHER, True, 0.01, curve(0.5, 1_000_000_000_000_000)))   # inside the window
        self.assertEqual(self.orders(agent_sell(100, 0.007, 0.10, 1_000_000_000_000_000)), [])

    def test_a_non_agent_trade_11_slots_back_does_not_block(self):
        self.orders(trade(89, OTHER, True, 0.01, curve(0.5, 1_000_000_000_000_000)))
        orders = self.orders(agent_sell(100, 0.007, 0.10, 1_000_000_000_000_000))
        self.assertEqual(len(orders), 1)

    def test_one_position_at_a_time_across_coins(self):
        self.assertEqual(len(self.orders(agent_sell(100, 0.007, 0.10, 1_000_000_000_000_000))), 1)
        other = View("mint2")
        self.assertEqual(self.s.on_trade(other, agent_sell(200, 0.007, 0.10, 1_000_000_000_000_000),
                                         None, Ctx(200)), [])


class ExitTests(unittest.TestCase):
    def setUp(self):
        self.s = R1AgentSell()
        self.view = View("mint1")
        # Enter: the strategy only needs the trigger, the engine provides the fill.
        self.s.on_trade(self.view, agent_sell(100, 0.007, 0.10, 1_000_000_000_000_000), None, Ctx(100))
        self.s.entry["mint1"] = {"price": 1.0e-7, "slot": 101}

    def pos(self, tokens=1_000_000_000):
        class P:
            pass
        p = P()
        p.tokens = tokens
        return p

    def test_agent_buy_of_at_least_006_sells(self):
        orders = self.s.on_trade(self.view, agent_buy(120, 0.01, 0.2, 950_000_000_000_000), self.pos(), Ctx(120))
        self.assertEqual([o.reason for o in orders], ["agent buy"])

    def test_agent_buy_below_006_does_not_sell(self):
        orders = self.s.on_trade(self.view, agent_buy(120, 0.005, 0.11, 1_000_000_000_000_000), self.pos(), Ctx(120))
        self.assertEqual(orders, [])

    def test_take_profit_at_135x(self):
        # price 1.0e-10 -> 1.35e-10 is exactly the threshold
        state = curve(0.135, 1_000_000_000_000_000)         # 1.35e-7, exactly 1.35x
        orders = self.s.on_trade(self.view, trade(140, OTHER, True, 0.01, state), self.pos(), Ctx(140))
        self.assertEqual([o.reason for o in orders], ["take profit"])

    def test_take_profit_does_not_fire_at_130x(self):
        state = curve(0.130, 1_000_000_000_000_000)          # 1.30e-7
        orders = self.s.on_trade(self.view, trade(140, OTHER, True, 0.01, state), self.pos(), Ctx(140))
        self.assertEqual(orders, [])

    def test_take_profit_waits_for_the_entry_slot_to_pass(self):
        state = curve(0.135, 1_000_000_000_000_000)
        self.assertEqual(self.s.on_trade(self.view, trade(101, OTHER, True, 0.01, state), self.pos(), Ctx(101)), [])
        self.assertEqual(len(self.s.on_trade(self.view, trade(102, OTHER, True, 0.01, state), self.pos(), Ctx(102))), 1)

    def test_timeout_60_slots_after_the_entry_slot(self):
        self.assertEqual(self.s.on_tick(self.view, self.pos(), Ctx(160)), [])
        orders = self.s.on_tick(self.view, self.pos(), Ctx(161))
        self.assertEqual([o.reason for o in orders], ["timeout"])

    def test_entry_schedules_a_wake_for_the_timeout(self):
        ctx = Ctx(101)

        class P:
            tokens = 5
            quote_in = 2_000_000
        fill = type("F", (), {"mint": "mint1", "side": "buy", "landing_slot": 101})()
        self.s.on_fill(fill, P(), ctx)
        self.assertEqual(ctx.woken, [("mint1", 161)])

    def test_a_completed_curve_is_not_sold_into_and_frees_the_slot(self):
        dead = curve(0.10, TOKEN_OFFSET)                     # real token reserves are 0
        self.assertTrue(dead.complete)
        orders = self.s.on_trade(self.view, trade(140, OTHER, True, 0.01, dead), self.pos(), Ctx(140))
        self.assertEqual(orders, [])
        self.assertNotIn("mint1", self.s.open_mints)
        self.assertNotIn("mint1", self.s.entry)

    def test_no_exit_while_an_order_is_already_in_flight(self):
        orders = self.s.on_trade(self.view, agent_buy(120, 0.01, 0.2, 950_000_000_000_000),
                                 self.pos(), Ctx(120, pending=1))
        self.assertEqual(orders, [])


class EngineTests(unittest.TestCase):
    """The same rules through the real engine: timing, guard and fees."""

    RATES = FeeRates(95, 30)
    CREATE = 1000

    def coin(self, trades, observed_until=2000):
        start = curve(30.0, 1_073_000_000_000_000)
        history = CoinHistory("mintE", "name", "SYM", "creator", self.CREATE, "create-sig",
                              start, self.RATES, trades, observed_until)
        return Universe([history], {}, [(0, 10 ** 9)], {})

    def config(self, **kw):
        opts = dict(observe_delay_slots=0, land_slots=1, intra_slot="end",
                    base_fee=5_000, priority_fee=0, max_size_vs_reserves=1.0, seed=0)
        opts.update(kw)
        return EngineConfig(**opts)

    def trades(self, extra=None):
        """A quiet coin the agent drains at slot 1000, then `extra` slots of trades."""
        seq = 0

        def add(slot, user, is_buy, sol, vsol, vtok):
            nonlocal seq
            t = Trade(f"s{seq}", seq, slot, seq, is_buy, user, "x", int(sol * SOL), 0, 0, 0,
                      curve(vsol, vtok), int(sol * SOL))
            seq += 1
            return t

        out = [add(1000, AGENT_WALLET, False, 0.007, 0.10, 1_000_000_000_000_000)]
        out += [add(*e) for e in extra or []]
        return out

    def test_trigger_lands_one_slot_later_and_only_pays_the_base_fee_on_success(self):
        result = run(self.coin(self.trades()), R1AgentSell(), self.config())
        rt = result.round_trips[0]
        self.assertEqual(rt.first_decided_slot, 1000)
        self.assertEqual(rt.first_fill_slot, 1001)            # end of trigger slot + 1
        buy = [f for f in rt.fills if f.side == "buy"][0]
        self.assertEqual(buy.status, "filled")
        self.assertEqual(buy.tx_cost, 5_000)

    def test_the_guard_blocks_a_buy_when_the_price_jumps_and_costs_the_base_fee_only(self):
        # a big buy in the landing slot triples the price before our order lands
        extra = [(1001, OTHER, True, 0.2, 0.30, 990_000_000_000_000)]
        result = run(self.coin(self.trades(extra)), R1AgentSell(), self.config())
        rt = result.round_trips[0]
        self.assertIsNone(rt.first_fill_slot)
        buy = [f for f in rt.fills if f.side == "buy"][0]
        self.assertEqual(buy.status, "failed: slippage")
        self.assertEqual(buy.tx_cost, 5_000)
        self.assertEqual(rt.tx_costs, 5_000)                  # one base fee, no more
        self.assertEqual(rt.pnl, -5_000)

    def test_a_quiet_curve_that_is_not_drained_is_never_entered(self):
        trades = [Trade("s0", 0, 1000, 0, False, AGENT_WALLET, "sell", 7_000_000, 0, 0, 0,
                        curve(0.5, 1_000_000_000_000_000), 7_000_000)]
        result = run(self.coin(trades), R1AgentSell(), self.config())
        self.assertEqual(result.round_trips, [])

    def test_agent_buy_exits_one_slot_after_the_signal(self):
        extra = [(1050, AGENT_WALLET, True, 0.02, 0.105, 1_000_000_000_000_000)]
        result = run(self.coin(self.trades(extra)), R1AgentSell(), self.config())
        rt = result.round_trips[0]
        self.assertEqual(rt.exit_reason, "agent buy")
        self.assertEqual(rt.exit_slot, 1051)                 # signal slot + 1


if __name__ == "__main__":
    unittest.main()
