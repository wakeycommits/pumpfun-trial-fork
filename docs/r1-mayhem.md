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
    --observe-delay 0 --land 1 --priority-fee 0
```

`--observe-delay 0 --land 1` is what puts the buy at the end of `trigger + 1`, and the
sell at the end of `signal + 1`: an order decided in slot `s` lands in `s + 1`, which is
the timing the rule set is written for. `--priority-fee 0` makes a guarded-out buy cost
exactly one base fee.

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

## Results

Two hours, 0.002 SOL per entry, `--observe-delay 0 --land 1 --priority-fee 0`:

| Hour | Coins / trades | Entries | Blocked by guard | Mean / trade | Median | Total PnL | Before costs | Profit factor |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dec 26, 05:49 UTC (random hour) | 1,504 / 128,541 | 73 | 49 (40%) | +0.7% | −7.2% | −0.0010 SOL | +0.0055 | 1.03 |
| Dec 31, live hour (shadowbot's tape) | 3,620 / 201,077 | 62 | 47 (43%) | −9.4% | −10.6% | −0.0142 SOL | −0.0086 | 0.57 |

On the Dec 26 hour the result also flips sign with the latency assumption — total PnL
−0.0074 to +0.0076 SOL over `d=1 L=1` to `d=2 L=2`, on the same trades. A rule set whose
sign depends on a one-slot assumption, measured on ~70 entries, has not been shown to
work or to fail.

The rule set's own bar is n ≥ 300 buy attempts, mean return > 0 and t ≥ 2 on hourly
blocks. An hour is ~70 entries, so it needs at least five hours, and preferably the whole
untouched test day, imported the same way before any of this means anything.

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
