# c1 -- FIFO equivalence gate (cycle 2 closed form vs cycle 1 scalar loop)

Tape: `/home/user/pumpfun-trial-fork/Data Analytics/2026-12-31/tape/dec27-5min`, 73,234 tradable landed rows, runtime 66.9s

| quantity | cycle 1 | cycle 2 | difference |
|---|---|---|---|
| round trips (rows) | 33,696 | 21,604 | -12,092 (granularity, see below) |
| total realised PnL (SOL) | +89.267579706 | +89.267579706 | 5.85e-11 |
| wallets | 4,684 | 4,684 | +0 |
| max per-wallet PnL difference (SOL) | -- | -- | 7.15e-12 |

Verdict: **PASS** (tolerance 1e-06 SOL absolute on both totals)

- pass -- same_wallet_set
- pass -- total_pnl_within_tol
- pass -- per_wallet_within_tol

## Why the row counts differ

Cycle 1 emits one row per *lot* closed, so a sell that closes three lots becomes three rows with its proceeds split across them. Cycle 2 emits one row per closing *sell*, splitting the proceeds by token share. The SOL totals are identical to floating-point noise; only the row weighting changes, which is why per-wallet median returns move (correlation 0.9673 across 4,684 shared wallets) while PnL does not.

Pooled round-trip median return: cycle 1 -0.0%, cycle 2 -0.0% -- expected to differ for the same reason, and reported here so the shift is visible rather than assumed.

