# c1 -- wallet PnL on the tape

Tape: `/home/user/pumpfun-trial-fork/Data Analytics/2026-12-31/tape/dec27-5min`  
Tape layout: dir, 1 trade shard(s), 1 row counts known from footers  
Landed tradable trades: **73,234**  
Round trips reconstructed: **21,604** across 4,684 wallets

Pooled round-trip return: median -0.0%, mean +20.7%, win rate 48.9%, p10 -26.1% / p90 +31.6%

- wallets with >=1 round trip: 4,684
- wallets with >=10 round trips (rankable): 374
- positive *median* return with >=20 round trips: **70** (18.7% of rankable)
- ... and peak capital <= 0.35 SOL (~$7 scaled): **3**

## Top by realised PnL

| wallet | PnL SOL | n rt | med ret | win% | med cost | peak cap | med hold | mints | best coin | mayhem% |
|---|---|---|---|---|---|---|---|---|---|---|
| `BwWK17cbHx…` | +49.6024 | 3256 | +27.8% | 72 | 0.018 | 13.376 | 33 | 160 | 14% | 100 |
| `EWpWyR25HF…` | +12.2285 | 11 | +33.0% | 73 | 1.569 | 5.012 | 40 | 8 | 36% | 100 |
| `25Fd3sGNqg…` | +11.4315 | 13 | +70.5% | 100 | 1.107 | 14.815 | 26 | 1 | 100% | 0 |
| `9zribN16Vb…` | +2.8651 | 38 | +55.0% | 76 | 0.099 | 0.586 | 22 | 32 | 16% | 100 |
| `7DT7WEqLxP…` | +1.4934 | 86 | +26.0% | 60 | 0.081 | 0.951 | 38 | 65 | 26% | 100 |
| `EHt5zA2uBb…` | +1.4789 | 50 | +23.1% | 56 | 0.158 | 0.795 | 30 | 34 | 30% | 100 |
| `611KMvszYE…` | +1.1641 | 14 | +1.8% | 50 | 0.679 | 4.672 | 117 | 1 | 100% | 0 |
| `2W5y5zozp2…` | +1.1269 | 14 | +2.4% | 57 | 1.033 | 2.760 | 80 | 1 | 100% | 0 |
| `AvVBgxnros…` | +1.0542 | 39 | +57.3% | 69 | 0.041 | 0.162 | 35 | 11 | 34% | 100 |
| `JCaBADDL7t…` | +0.7442 | 10 | +1.9% | 60 | 0.418 | 3.953 | 470 | 1 | 100% | 0 |
| `CbiyBm8iUp…` | +0.6806 | 23 | +0.5% | 74 | 6.824 | 28.221 | 46 | 1 | 100% | 0 |
| `Chx5Teh29W…` | +0.6278 | 14 | +20.2% | 71 | 0.293 | 0.621 | 2 | 5 | 104% | 100 |
| `FBkWM9rkHJ…` | +0.6222 | 37 | +0.2% | 70 | 10.397 | 41.630 | 45 | 1 | 100% | 0 |
| `4Ru3LoRxS2…` | +0.6012 | 11 | +4.9% | 82 | 0.728 | 3.166 | 6 | 7 | 45% | 0 |
| `FX6mzaanU1…` | +0.5595 | 13 | +0.9% | 54 | 0.488 | 4.672 | 142 | 1 | 100% | 0 |

## Consistency view -- median return, n>=20

Sorting by PnL rewards one lucky coin. The brief asks for consistent profitability, so this table sorts by median round-trip return with a minimum sample, which is a much harder bar to clear.

| wallet | med ret | n rt | mean ret | win% | med cost | peak cap | med hold | mints |
|---|---|---|---|---|---|---|---|---|
| `AvVBgxnros…` | +57.3% | 39 | +103.3% | 69 | 0.041 | 0.162 | 35 | 11 |
| `9zribN16Vb…` | +55.0% | 38 | +80.6% | 76 | 0.099 | 0.586 | 22 | 32 |
| `FZshhJ3NSC…` | +37.9% | 26 | +63.9% | 65 | 0.003 | 1.483 | 28 | 16 |
| `BwWK17cbHx…` | +27.8% | 3256 | +180.1% | 72 | 0.018 | 13.376 | 33 | 160 |
| `7DT7WEqLxP…` | +26.0% | 86 | +30.0% | 60 | 0.081 | 0.951 | 38 | 65 |
| `9tGETPDgPF…` | +25.9% | 32 | +54.5% | 62 | 0.012 | 0.101 | 51 | 6 |
| `EHt5zA2uBb…` | +23.1% | 50 | +34.5% | 56 | 0.158 | 0.795 | 30 | 34 |
| `89ucNf68tJ…` | +3.6% | 22 | +3.7% | 68 | 0.481 | 1.448 | 8 | 4 |
| `59W5bXqR4v…` | +2.3% | 22 | +3.4% | 59 | 0.722 | 3.414 | 90 | 12 |
| `555jopecEu…` | +2.2% | 25 | +2.4% | 68 | 0.446 | 4.054 | 7 | 3 |
| `EaCBSCbEhi…` | +2.1% | 23 | +2.2% | 83 | 0.514 | 3.339 | 8 | 3 |
| `2Daq4DHU5U…` | +1.9% | 32 | +1.7% | 78 | 0.559 | 2.977 | 26 | 2 |
| `6PKj33AVRs…` | +1.6% | 21 | +1.7% | 67 | 0.347 | 2.060 | 36 | 2 |
| `3SFvQgCYt7…` | +1.4% | 37 | +1.0% | 59 | 0.000 | 0.017 | 119 | 8 |
| `AiAbtdXhF7…` | +1.2% | 20 | +1.2% | 60 | 0.374 | 2.512 | 38 | 2 |
| `ssssswdk4R…` | +0.9% | 20 | +1.6% | 60 | 0.277 | 3.418 | 106 | 9 |
| `2Nn8nzykUk…` | +0.7% | 27 | -0.2% | 56 | 0.469 | 4.761 | 8 | 3 |
| `A73iaMcnQj…` | +0.7% | 21 | +1.2% | 57 | 0.496 | 2.508 | 15 | 2 |
| `4zFek9yZz4…` | +0.6% | 29 | -0.1% | 59 | 0.408 | 3.023 | 25 | 2 |
| `CbiyBm8iUp…` | +0.5% | 23 | +0.4% | 74 | 6.824 | 28.221 | 46 | 1 |

## $7 feasibility -- peak capital <= 0.35 SOL

- `AvVBgxnroseg…` med +57.3% over 39 rt, peak 0.162 SOL, med cost 0.0406, hold 35 slots, 11 coins
- `9tGETPDgPFzC…` med +25.9% over 32 rt, peak 0.101 SOL, med cost 0.0117, hold 51 slots, 6 coins
- `3SFvQgCYt7t1…` med +1.4% over 37 rt, peak 0.017 SOL, med cost 0.0001, hold 119 slots, 8 coins

## Is churn the edge?

Correlation between log(trade count) and median return: **-0.09**. Top decile by count (n>=46, 38 wallets): median-of-medians -0.0%, 32% positive.

FIFO provenance: 27,190 (wallet, coin) pairs, 2,625 of them sold tokens before buying them (the per-sell reset case), 6,365 sell rows with no prior buy in the window (position opened before the tape, correctly excluded).

_Runtime: 11s across 16 wallet shards, 500,000-row streaming chunks._
