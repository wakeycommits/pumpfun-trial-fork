# s03 -- profitable bots and the edge each is running

Population: **143 wallets with >=10 closed round trips.** Archetype is assigned by the rule set in `s03_bots.py:classify`; it is a hypothesis generator, not a verdict.

## Archetype census

| archetype | wallets | med ret (pooled) | total PnL SOL | med hold | med entry age | med whale lag | mayhem% |
|---|---|---|---|---|---|---|---|
| fast scalper | 67 | -0.0% | +339.941 | 19 | 69 | 41 | 100 |
| launch sniper | 41 | -17.6% | +18.158 | 93 | 2 | 7 | 100 |
| patient reverter | 21 | -4.8% | +22.995 | 83 | 73 | 49 | 100 |
| swing / holder | 9 | -0.7% | +18.354 | 286 | 156 | 560 | 100 |
| spread capture (market maker) | 5 | -0.2% | +1.647 | 3 | 185 | 80 | 100 |

## The wallets worth copying, and why

Ranked by median round-trip return among wallets whose peak capital is under 0.35 SOL (~$50 of headroom around a $7 start). These are the ones a new account could actually shadow.

| wallet | archetype | med ret | n rt | win% | med cost | peak cap | med hold | entry age | exit vs coin max |
|---|---|---|---|---|---|---|---|---|---|
| `7Fg2zRkDQn…` | swing / holder | +183.4% | 46 | 83 | 0.014 | 0.197 | 203 | 775 | 19% |
| `8kCi2fdanA…` | patient reverter | +81.4% | 57 | 68 | 0.009 | 0.049 | 65 | 63 | 41% |
| `4eYkMDHJJz…` | swing / holder | +60.9% | 39 | 77 | 0.008 | 0.249 | 829 | 153 | 53% |
| `EpUh9qAm3y…` | fast scalper | +58.2% | 18 | 72 | 0.030 | 0.059 | 12 | 103 | 10% |
| `D4idTX5htn…` | fast scalper | +47.3% | 11 | 73 | 0.016 | 0.075 | 30 | 47 | 49% |
| `9tGETPDgPF…` | fast scalper | +39.0% | 65 | 85 | 0.016 | 0.296 | 22 | 39 | 49% |
| `CfQ7v7cUVw…` | patient reverter | +38.4% | 20 | 75 | 0.010 | 0.142 | 172 | 208 | 45% |
| `DYe2fLRf2t…` | patient reverter | +37.9% | 13 | 92 | 0.082 | 0.164 | 116 | 65 | 38% |
| `GkntpkVGg7…` | fast scalper | +33.0% | 17 | 76 | 0.082 | 0.238 | 39 | 73 | 53% |
| `Eesr4e82Nw…` | patient reverter | +31.9% | 11 | 73 | 0.008 | 0.165 | 82 | 241 | 23% |
| `ASmJ4p18zN…` | fast scalper | +25.9% | 16 | 88 | 0.001 | 0.003 | 8 | 69 | 5% |
| `32QzQCMWDE…` | swing / holder | +25.6% | 35 | 60 | 0.005 | 0.045 | 228 | 1224 | 36% |
| `EzPKM7uL9e…` | launch sniper | +17.9% | 21 | 67 | 0.016 | 0.033 | 45 | 29 | 62% |
| `Bnjt41FRQL…` | launch sniper | +16.2% | 22 | 64 | 0.097 | 0.164 | 12 | 18 | 77% |
| `BwEFTWXS2G…` | fast scalper | +14.2% | 19 | 74 | 0.082 | 0.158 | 20 | 43 | 55% |

## Reading the features

- **entry age**: median slots from a coin's first trade to the bot's buy. Under 30 means it is fishing in launches; hundreds means it trades established coins.
- **exit vs coin max**: exit price divided by the highest price that coin ever reached in the window. Near 100% means it sold at the top; low means it left money (or got out before a dump it did not cause).
- **whale lag**: slots since the last >=0.5 SOL buy on the same coin. 0 means it is riding the same slot as size; large means it arrives late.
- **mm_score** >=0.55 with many round trips is spread capture: it is not predicting direction, it is selling liquidity to whoever does.

## What this implies for a new $7 bot

- Spread capture is real but capital-hungry: 5 wallets, median peak capital 0.35 SOL, median hold 3 slots. At 0.05 SOL clips that is a different business, and s04/s05 test whether a 0.05 SOL clip still clears fees.
- Launch sniping: 41 wallets, median return -17.6%, median entry age 2 slots, median peak capital 0.06 SOL. Cheap to run, so this is the high-priority probe.
- Fast scalping: 67 wallets, pooled median -0.0%. Holds 19 slots -- this is the archetype that needs slot-level speed, so it is the wrong answer for the brief unless nothing slower works.

