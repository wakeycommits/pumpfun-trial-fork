# s03 -- profitable bots and the edge each is running

Population: **583 wallets with >=10 closed round trips.** Archetype is assigned by the rule set in `s03_bots.py:classify`; it is a hypothesis generator, not a verdict.

## Archetype census

| archetype | wallets | med ret (pooled) | total PnL SOL | med hold | med entry age | med whale lag | mayhem% |
|---|---|---|---|---|---|---|---|
| fast scalper | 256 | +0.0% | +13.434 | 9 | 303 | 0 | 8 |
| patient reverter | 108 | +1.1% | +0.476 | 113 | 444 | 0 | 5 |
| swing / holder | 103 | +0.1% | +7.585 | 270 | 429 | 0 | 1 |
| spread capture (market maker) | 94 | +0.0% | +6.055 | 22 | 669 | 0 | 0 |
| insider / dev | 12 | +0.5% | +24.442 | 44 | 29 | 7 | 67 |
| launch sniper | 10 | +0.8% | +1.476 | 24 | 26 | 4 | 26 |

## The wallets worth copying, and why

Ranked by median round-trip return among wallets whose peak capital is under 0.35 SOL (~$50 of headroom around a $7 start). These are the ones a new account could actually shadow.

| wallet | archetype | med ret | n rt | win% | med cost | peak cap | med hold | entry age | exit vs coin max |
|---|---|---|---|---|---|---|---|---|---|
| `8WZwQJna2K…` | patient reverter | +218.3% | 14 | 79 | 0.009 | 0.039 | 68 | 93 | 46% |
| `DzdbZ96S21…` | fast scalper | +81.0% | 14 | 100 | 0.010 | 0.088 | 22 | 52 | 58% |
| `AvVBgxnros…` | fast scalper | +57.3% | 39 | 69 | 0.041 | 0.162 | 35 | 62 | 29% |
| `9VTpKcU8sU…` | fast scalper | +50.4% | 11 | 73 | 0.081 | 0.244 | 41 | 100 | 36% |
| `6igAm9uZ15…` | insider / dev | +34.1% | 13 | 62 | 0.030 | 0.062 | 35 | 0 | 67% |
| `9tGETPDgPF…` | insider / dev | +25.0% | 45 | 56 | 0.006 | 0.079 | 43 | 47 | 57% |
| `43nhvD3mXF…` | fast scalper | +18.8% | 18 | 78 | 0.013 | 0.035 | 6 | 37 | 20% |
| `5eWHMMLnFi…` | fast scalper | +11.6% | 12 | 75 | 0.049 | 0.049 | 20 | 108 | 43% |
| `6A5eVBzDdy…` | fast scalper | +3.7% | 26 | 69 | 0.002 | 0.005 | 52 | 326 | 70% |
| `8R8x2qdKrt…` | launch sniper | +3.6% | 11 | 100 | 0.010 | 0.110 | 327 | 15 | 82% |
| `8fyQcEzMuL…` | patient reverter | +3.6% | 14 | 64 | 0.002 | 0.009 | 123 | 236 | 91% |
| `6XxT3zFtX2…` | fast scalper | +3.0% | 12 | 83 | 0.099 | 0.099 | 4 | 102 | 81% |
| `8kW1rbYsMj…` | fast scalper | +2.0% | 18 | 56 | 0.074 | 0.215 | 43 | 565 | 81% |
| `3SFvQgCYt7…` | patient reverter | +1.4% | 59 | 61 | 0.000 | 0.001 | 96 | 529 | 78% |

## Reading the features

- **entry age**: median slots from a coin's first trade to the bot's buy. Under 30 means it is fishing in launches; hundreds means it trades established coins.
- **exit vs coin max**: exit price divided by the highest price that coin ever reached in the window. Near 100% means it sold at the top; low means it left money (or got out before a dump it did not cause).
- **whale lag**: slots since the last >=0.5 SOL buy on the same coin. 0 means it is riding the same slot as size; large means it arrives late.
- **mm_score** >=0.55 with many round trips is spread capture: it is not predicting direction, it is selling liquidity to whoever does.

## What this implies for a new $7 bot

- Spread capture is real but capital-hungry: 94 wallets, median peak capital 17.63 SOL, median hold 22 slots. At 0.05 SOL clips that is a different business, and s04/s05 test whether a 0.05 SOL clip still clears fees.
- Launch sniping: 10 wallets, median return +0.8%, median entry age 26 slots, median peak capital 1.12 SOL. Cheap to run, so this is the high-priority probe.
- Fast scalping: 256 wallets, pooled median +0.0%. Holds 9 slots -- this is the archetype that needs slot-level speed, so it is the wrong answer for the brief unless nothing slower works.

