"""
R1: buy the curve the Mayhem agent has just drained, sell into its next buy.

Ported from shadowbot v2's *locked* ruleset (the rule text in the project's
`reports/locked-r1-rules-2026-12-30.md`, the numbers in `r1_locked.py`'s `CHOSEN`):

    Trigger   a single agent wallet sells >= 0.006 SOL and leaves the curve at
              <= 0.15 SOL of virtual quote reserves ("depth")
    Quiet     no non-agent trade on that coin in the 10 slots before the trigger
    Entry     0.002 SOL, landing at the end of the slot after the trigger
    Guard     the buy fails on chain, paying the base fee only, if the price at
              entry is more than 5% above the price at the trigger
    Exit      first of: the agent's next buy >= 0.006 SOL; take profit at 1.35x
              the entry price; 60 slots after the entry slot. A sell lands one
              slot after its signal.
    Cap       one position at a time, never two on the same coin

The idea behind it: the agent trades at the previous price and then resets the
coin's virtual SOL reserves, which truncates the downside on the coins where it
drains the curve and leaves the upside intact. See the project notes for the
measurements this was picked from.

Timing maps onto the engine exactly: run with `--observe-delay 0 --land 1`, and an
order decided in slot s lands at the end of s+1, which is what the shadow bot does.
Set `--priority-fee 0`: the rule set's cost model is the 5,000 lamport base fee per
transaction, so a guarded-out buy costs exactly one base fee.

Differences from the shadow bot, and why:

- The guard uses the engine's own slippage check. A buy is sent with a 500 bps
  slippage floor computed from the price when it is sent (the trigger slot); if the
  price rose more than 5% before it lands it fails as `failed: slippage` and is
  charged the base fee, which is what a blocked buy costs on chain. The shadow bot
  compares the price at entry against the trigger's recorded price instead, so the
  two differ only when further trades land in the trigger slot after the trigger.
- Take profit measures 1.35x against the price actually paid (`quote_in / tokens`,
  so our own impact and fees are in it), not against the pre-entry curve price the
  shadow bot used.
- The shadow bot ignores its own buy in the pool for exits and reports that as the
  "frozen" column next to an "own" column; the engine always carries our own quote
  forward, so a run here is the "own" case.
- The size cap `--max-size-vs-reserves` must be raised for this strategy (see its
  help): 0.002 SOL is a large share of a curve that has just been drained to 0.15
  SOL, and the engine would otherwise shrink the order.
"""

from typing import Dict, Optional

from pumpfun.sim.engine import LAMPORTS_PER_SOL, Buy, Context, Position, Sell, Strategy
from pumpfun.sim.replay import CoinView, Trade

# The Mayhem agent: trades at the previous price, then resets the virtual SOL reserves.
AGENT_WALLET = "BwWK17cbHxwWBKZkUYvzxLcNQ1YVyaFezduWbtm2de6s"


class R1AgentSell(Strategy):
    name = "r1_agent_sell"
    default_size_sol = 0.002
    # The time stop is 60 slots after entry, so a coin needs about that much data
    # after its create to be worth simulating (the runner's 20-minute default does
    # not fit a rule set measured in slots).
    min_coverage_slots = 80

    def __init__(self, size_sol: float = 0.002, min_agent_sol: float = 0.006,
                 depth_sol: float = 0.15, quiet_slots: int = 10, guard_bps: int = 500,
                 take_profit: float = 1.35, max_hold_slots: int = 60,
                 exit_slippage_bps: int = 5000, agent: str = AGENT_WALLET):
        self.size = int(size_sol * LAMPORTS_PER_SOL)
        self.min_agent = int(min_agent_sol * LAMPORTS_PER_SOL)
        self.depth = int(depth_sol * LAMPORTS_PER_SOL)
        self.quiet_slots = quiet_slots
        self.guard_bps = guard_bps
        self.take_profit = take_profit
        self.max_hold_slots = max_hold_slots
        # The 5% guard is a buy-side rule: the bot sends its exit and expects a fill at
        # the curve price of the landing slot. A wide floor keeps that behaviour while
        # still failing a sell the curve could not have paid.
        self.exit_slippage_bps = exit_slippage_bps
        self.agent = agent
        self.last_other: Dict[str, int] = {}      # mint -> slot of its last non-agent trade
        self.entry: Dict[str, dict] = {}          # mint -> {"price", "slot"}
        self.open_mints = set()                   # positions and orders still in flight

    def params(self) -> dict:
        return {"size_sol": self.size / LAMPORTS_PER_SOL,
                "min_agent_sol": self.min_agent / LAMPORTS_PER_SOL,
                "depth_sol": self.depth / LAMPORTS_PER_SOL, "quiet_slots": self.quiet_slots,
                "guard_bps": self.guard_bps, "take_profit": self.take_profit,
                "max_hold_slots": self.max_hold_slots,
                "exit_slippage_bps": self.exit_slippage_bps}

    # -- helpers

    @staticmethod
    def _price(state) -> float:
        return state.virtual_quote_reserves / state.virtual_token_reserves

    def _sol(self, trade: Trade) -> int:
        """The trade's SOL amount, as the rule's threshold is written."""
        return trade.sol_amount if trade.sol_amount is not None else trade.quote_amount

    def _release(self, mint: str):
        self.entry.pop(mint, None)
        self.open_mints.discard(mint)

    def _exit_order(self, mint: str, reason: str) -> list:
        # The entry record stays until the position is actually empty: a sell can
        # still fail on slippage, and then the next trade or tick has to try again.
        return [Sell(1.0, self.exit_slippage_bps, reason=reason)]

    # -- hooks

    def on_trade(self, coin: CoinView, trade: Trade, pos: Optional[Position], ctx: Context):
        mint, slot = coin.mint, trade.slot
        is_agent = trade.user == self.agent
        if not is_agent:
            self.last_other[mint] = slot

        # A completed curve can no longer be sold into on the bonding curve: the engine
        # marks the position when the coin's data ends, and the position must give up
        # the single slot or the strategy would never trade again.
        if pos is not None and pos.tokens > 0 and trade.state_after.complete:
            self._release(mint)
            return []

        # Exits come first: an open position reacts to the trade that just happened.
        if pos is not None and pos.tokens > 0 and not ctx.pending_orders(mint):
            if is_agent and trade.is_buy and self._sol(trade) >= self.min_agent:
                return self._exit_order(mint, "agent buy")
            entry = self.entry.get(mint)
            if (entry is not None and slot > entry["slot"]
                    and self._price(trade.state_after) >= self.take_profit * entry["price"]):
                return self._exit_order(mint, "take profit")

        # Entry: only on an agent sell that drained the curve, on a quiet coin.
        if not is_agent or trade.is_buy:
            return []
        if self._sol(trade) < self.min_agent:
            return []
        if trade.state_after.virtual_quote_reserves > self.depth:
            return []
        if self.open_mints:                       # one position at a time, any coin
            return []
        last = self.last_other.get(mint)
        if last is not None and slot - last <= self.quiet_slots:
            return []
        self.open_mints.add(mint)
        return [Buy(self.size, self.guard_bps, reason="r1 trigger")]

    def on_fill(self, fill, pos: Position, ctx: Context):
        mint = fill.mint
        if pos.tokens > 0 and fill.side == "buy":
            # In: remember what was paid, and ask to be woken for the time stop.
            self.entry[mint] = {"price": pos.quote_in / pos.tokens, "slot": fill.landing_slot}
            ctx.wake(mint, fill.landing_slot + self.max_hold_slots)
            return []
        if pos.tokens == 0:
            self.entry.pop(mint, None)
            self.open_mints.discard(mint)          # sold out, or the entry never filled
        return []

    def on_tick(self, coin: CoinView, pos: Optional[Position], ctx: Context):
        if pos is None or pos.tokens == 0 or ctx.pending_orders(coin.mint):
            return []
        if coin.state.complete:
            self._release(coin.mint)
            return []
        entry = self.entry.get(coin.mint)
        if entry is not None and ctx.slot >= entry["slot"] + self.max_hold_slots:
            return self._exit_order(coin.mint, "timeout")
        return []
