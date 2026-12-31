# R1: the Mayhem agent-sell strategy

`r1_agent_sell` is the *locked* R1 rule set from shadowbot v2, ported onto this
repository's engine so it can be backtested with this simulator's fills, latency, costs
and reporting instead of the bot's own paper numbers.

The rule set is about **Mayhem-mode** coins. A single agent wallet
(`BwWK17cbHxwWBKZkUYvzxLcNQ1YVyaFezduWbtm2de6s`) trades at the previous price and then
resets the coin's virtual SOL reserves, so on the coins where it drains the curve the
downside is truncated and the upside is not. R1 tries to buy right after that drain.

## The rules

| | |
| --- | --- |
| Trigger | the agent **sells** ≥ 0.006 SOL and leaves the curve at ≤ 0.15 SOL of virtual quote reserves |
| Quiet | no non-agent trade on that coin in the 10 slots before the trigger |
| Entry | 0.002 SOL, landing at the end of the slot after the trigger |
| Guard | the buy fails on chain, paying the base fee only, if the price at entry is > 5% above the trigger price |
| Exit | first of: the agent's next buy ≥ 0.006 SOL; take profit at 1.35×; 60 slots after the entry slot. A sell lands one slot after its signal |
| Cap | one position at a time, never two on the same coin |

Costs assumed by the rule set: a 5,000 lamport base fee per transaction, 125 bps of curve
fee each way (95 bps protocol + 30 bps creator), no priority fee.

## Running it

```bash
pumpfun import-tape <tape.csv.gz> --db data/mayhem.db
pumpfun sim --strategy r1_agent_sell --mayhem --db data/mayhem.db \
    --observe-delay 0 --land 1 --priority-fee 0.0001
```

`--observe-delay 0 --land 1` is what puts the buy at the end of `trigger + 1`, and the
sell at the end of `signal + 1`: an order decided in slot `s` lands in `s + 1`, which is
the timing the rule set is written for.

The priority fee is the single largest input to the result, so it is a command-line
argument rather than a constant, and `0.0001` SOL per transaction is the smallest figure
worth calling realistic. This strategy has to land in the slot after the agent's sell,
which is a fee auction it cannot win for free. Pass `--priority-fee 0` only to reproduce
the original bot's own cost model (5,000 lamports per transaction); that assumption is
what made the bot's paper numbers look plausible, and it is not a result.

## Why a tape import is needed

This repository's collector stores only coins whose create it saw, and its replay
excludes mayhem coins: an agent resets their virtual SOL reserves, so a trade's reserves
do not follow from the trade before it and the reserve chain that recovers on-chain order
does not exist for them. `pumpfun import-tape` therefore rebuilds the database from a
tape, and `--mayhem` admits those coins, ordering their trades by the collector's own
`(slot, event)` order. Every row of a tape still reports the true reserves after its
trade, which is all a fill or a rule needs.

Two layouts are read, detected from the header:

- **dec26** — the 33-column exports (`slot`, `idx`, `seq`, `failed`, `mayhem`, `wallet`,
  `side`, `sol_lamports`, `token_amount`, `r1`/`r2`/`r3` = virtual SOL / virtual token /
  real SOL reserves).
- **shadow** — shadowbot's own tape: `mint, user, is_buy, sol, tok, vsol, vtok, rsol, x,
  slot, idx`.

What the tapes do not carry is derived, and the derivations are listed at the top of
`pumpfun/collect/tape_import.py`: real token reserves come from the curve's constant
virtual-minus-real token offset (279,900,000,000,000 — checked on all 29,830 verified
trades in the bundled sample), real quote reserves from the recorded real SOL, and a
placeholder creator key so the 30 bps creator fee is charged (`--no-creator-fee` waives
it).

## Checking the port

The port was checked against the original `r1_locked.py` on an hour of live mayhem data,
by converting that hour to the bot's own tape layout and comparing the triggers each
admits (agent sell ≥ 0.006 SOL, post-trade virtual SOL ≤ 0.15, quiet 10 slots):

```
r1_locked triggers (depth+quiet): 177
port triggers: 177
only in r1_locked: 0      only in the port: 0      PARITY: IDENTICAL
```

The original admits 177 triggers, opens 85 of them and has the guard block 51 — the same
~40% blocked-by-guard rate the port reports below.

## Results: the cost is the result

Dec 26 random hour, 0.002 SOL per entry, `--observe-delay 0 --land 1`, varying only the
priority fee. A position is 2,000,000 lamports, so a per-transaction fee is a large share
of it:

| priority fee / transaction | share of an entry | entries | blocked by guard | total PnL | profit factor |
| --- | --- | --- | --- | --- | --- |
| 0 (the original bot's model) | 0% | 73 | 49 | −0.0010 SOL | 1.03 |
| 10,000 lamports | 0.5% | 73 | 49 | −0.0030 SOL | 0.96 |
| 50,000 lamports | 2.5% | 73 | 49 | −0.0108 SOL | 0.71 |
| 100,000 lamports | 5% | 73 | 49 | −0.0205 SOL | 0.50 |
| 500,000 lamports (this repo's default) | 25% | 73 | 49 | −0.0985 SOL | 0.05 |

Only the zero-fee row even approaches break-even, and that row is the bot's assumption
rather than a measurement. Every realistic fee puts the rule set under water, and it never
recovers as the fee rises.

The gross edge, with every cost added back, shows why no fee level rescues it:

| entry size | gross edge per trade, before all costs |
| --- | --- |
| 0.002 SOL | +3.8% |
| 0.01 SOL | −15.4% |
| 0.05 SOL | −46.5% |

A small entry keeps a positive gross edge but cannot carry a fixed per-transaction fee, nor
the 1,844,400 lamport one-time wallet rent (1.2% per trade over 73 entries). A large entry
dilutes the fee, but our own order moves a curve that the agent has just drained to a
median 0.095 SOL of virtual reserves, which takes the gross edge negative. The band where
both conditions hold is empty, so this is not a size that needs tuning: the trade does not
fit between its own impact and its own fees.

The two hours also disagree with each other, and on Dec 26 the sign flips with the latency
assumption alone — total PnL −0.0074 to +0.0076 SOL over `d=1 L=1` to `d=2 L=2`, on the
same trades. The rule set's own bar is n ≥ 300 buy attempts, mean return > 0 and t ≥ 2 on
hourly blocks; an hour is ~70 entries. Neither hour is a verdict on its own, but the
cost-versus-size squeeze above does not depend on either of them.

## Where this differs from the shadow bot

- **The guard** uses the engine's slippage check: a buy is sent with a 500 bps floor from
  the price at send time (the trigger slot), and fails on landing. The bot compares the
  price at entry against the trigger's recorded price, so the two differ only when more
  trades land in the trigger slot after the trigger.
- **The exits have no 5% floor.** The bot sends its sell and expects a fill at the
  landing curve price; the 5% guard is a buy-side rule. A wide 50% floor is used only so
  a sell the curve could not pay still fails.
- **Take profit** measures 1.35× against the price actually paid (`quote_in / tokens`,
  including our own impact and fees), not against the pre-entry curve price.
- **The bot's own buy stays in the pool.** The bot reported a "frozen" and an "own" column;
  this engine always carries our own quote forward, so a run here is the bot's "own" case.
- **A completed curve is not sold into.** The engine marks such a position when the coin's
  data ends, as it does at graduation.

## Caveats

- Entry size is 0.002 SOL against a curve that the agent has just drained to 0.15 SOL or
  less, so our own order moves the curve materially. `--max-size-vs-reserves 1.0` (the
  default for this strategy) is what allows it; other strategies cap entries at 2% of the
  curve.
- A fresh wallet pays 1,844,400 lamports of `user_volume_accumulator` rent once, and the
  engine charges 2,074,080 lamports of token-account rent per position that is refunded
  when the account closes. At 0.002 SOL a trade, the one-time cost (0.0018 SOL) is about
  1.2% per trade over 73 entries, and it is in the "one-time" line of the summary.
- A tape is a window: positions open when it ends are marked at the last state
  (`data_end`), and coins already past their create when the tape starts join mid-life.
- The tapes record no creator key, so the 30 bps creator fee is an assumption; if mayhem
  coins pay no creator fee, every result here is ~30 bps per side too pessimistic.
- A priority fee is not a rounding error at this size, and it is not modelled by the
  original rules: the rule set's cost model is a 5,000 lamport base fee and nothing else.
  Read every figure above against the fee row that produced it.
- The rule set was picked from 72 variants on Dec 26 and Dec 27, so those two days cannot
  test it. Dec 16 is the only untouched day in the hand-off, and it is the one to run.
