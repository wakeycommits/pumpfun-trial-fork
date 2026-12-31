# s06 -- logic check

Tape: `/tmp/shadow/sample/dec26-random-hour-486086267-486102904.csv.gz` · 99,209 tradable prints · 1,451 coins

## 1. Fee identity: is the stack internally consistent?

| hold | median GROSS return | median NET return | implied cost |
|---|---|---|---|
| 5 | +0.0% | -2.9% | +2.9% |
| 20 | -1.0% | -3.9% | +2.8% |
| 50 | -9.8% | -12.3% | +2.6% |

Read: gross ~0 means random entries earn nothing before costs, i.e. the price series is not biased. The gap to net is the modelled round-trip cost (2 x venue fee + 2 x impact). If gross were meaningfully non-zero, every net number downstream would be measuring a pricing bug.

## 2. Placebo: same coins, random slots

| probe | delay | hold | real mean | placebo mean | real median | placebo median | n | coin-matched gap |
|---|---|---|---|---|---|---|---|---|
| copy_bot | 0 | 20 | +4.8% | -5.6% | -2.9% | -6.1% | 345 | +10.3% |
| copy_bot | 0 | 50 | +19.0% | -4.7% | -8.9% | -10.4% | 345 | +23.6% |
| copy_bot | 3 | 20 | +5.3% | -6.6% | -2.9% | -4.5% | 345 | +12.0% |
| copy_bot | 3 | 50 | +18.6% | -2.1% | -2.9% | -10.6% | 345 | +20.7% |
| counter_bot | 0 | 20 | -0.4% | -3.9% | -2.9% | -7.1% | 233 | +3.4% |
| counter_bot | 0 | 50 | +2.3% | -0.9% | -2.9% | -12.0% | 233 | +3.1% |
| counter_bot | 3 | 20 | +1.2% | -3.5% | -2.9% | -6.8% | 233 | +4.8% |
| counter_bot | 3 | 50 | +2.6% | +3.7% | -2.9% | -10.6% | 233 | -1.1% |
| dip_after_spike | 0 | 20 | +3.5% | -1.6% | -14.5% | -14.4% | 609 | +5.1% |
| dip_after_spike | 0 | 50 | +0.8% | -8.6% | -30.9% | -41.0% | 609 | +9.4% |
| dip_after_spike | 3 | 20 | -0.1% | -3.6% | -15.6% | -9.9% | 609 | +3.4% |
| dip_after_spike | 3 | 50 | +2.2% | -6.8% | -28.7% | -38.7% | 609 | +8.9% |
| launch_snipe | 0 | 20 | -0.4% | -4.0% | -2.9% | -2.9% | 1451 | +3.6% |
| launch_snipe | 0 | 50 | -2.5% | -3.2% | -9.6% | -4.3% | 1451 | +0.7% |
| launch_snipe | 3 | 20 | -0.4% | -4.3% | -2.9% | -2.9% | 1451 | +3.9% |
| launch_snipe | 3 | 50 | -2.3% | -3.4% | -9.9% | -3.7% | 1451 | +1.1% |
| first_spike | 0 | 20 | -1.0% | +5.5% | -12.8% | -5.7% | 1500 | -6.5% |
| first_spike | 0 | 50 | +4.0% | +8.5% | -28.9% | -18.0% | 1500 | -4.5% |
| first_spike | 3 | 20 | -2.8% | +2.2% | -13.2% | -7.6% | 1500 | -5.0% |
| first_spike | 3 | 50 | +2.1% | +5.3% | -28.0% | -18.2% | 1500 | -3.2% |
| whale_exit_crumb | 0 | 20 | -9.4% | +3.7% | -2.9% | -2.9% | 53 | -13.1% |
| whale_exit_crumb | 0 | 50 | -14.1% | +15.7% | -2.9% | -9.0% | 53 | -29.8% |
| whale_exit_crumb | 3 | 20 | -12.5% | +5.1% | -2.9% | -4.9% | 53 | -17.6% |
| whale_exit_crumb | 3 | 50 | -17.9% | +5.2% | -2.9% | -11.7% | 53 | -23.1% |

Median coin-matched gap across cells: **+3.3%**. A gap near zero means the rule is not selecting better coins, and any headline mean was coin selection rather than signal.

## 3. Cost torture: where does the edge die?

| probe | delay | hold | 0 bps | 20 bps | 50 bps | 100 bps |
|---|---|---|---|---|---|---|
| copy_bot | 0 | 50 | +19.4% | +19.0% | +18.2% | +17.1% |
| copy_bot | 3 | 50 | +19.1% | +18.6% | +17.9% | +16.7% |
| counter_bot | 0 | 50 | +2.7% | +2.3% | +1.7% | +0.7% |
| counter_bot | 3 | 50 | +3.0% | +2.6% | +2.0% | +1.0% |
| dip_after_spike | 0 | 50 | +1.2% | +0.8% | +0.2% | -0.8% |
| dip_after_spike | 3 | 50 | +2.6% | +2.2% | +1.6% | +0.6% |
| launch_snipe | 0 | 50 | -2.1% | -2.5% | -3.1% | -4.0% |
| launch_snipe | 3 | 50 | -1.9% | -2.3% | -2.9% | -3.9% |
| first_spike | 0 | 50 | +4.4% | +4.0% | +3.4% | +2.4% |
| first_spike | 3 | 50 | +2.5% | +2.1% | +1.5% | +0.5% |
| whale_exit_crumb | 0 | 50 | -13.8% | -14.1% | -14.6% | -15.5% |
| whale_exit_crumb | 3 | 50 | -17.6% | -17.9% | -18.4% | -19.2% |

## 4. Is the price cleaning load-bearing?

- prints kept after cleaning: **99,209** of 128,528 landed (77.2%)
- thin-pool prints removed (<1 SOL depth): 29,319
- rolling-median outliers removed: 0

| probe | price stack | mean net return | worst single trade |
|---|---|---|---|
| first_spike | cleaned | +4.0% | +8461.3% |
| first_spike | raw | +0.5% | +8461.3% |
| baseline_random | cleaned | +2.3% | +999.8% |
| baseline_random | raw | -1.2% | +999.8% |

Read: the raw stack reports single trades in the thousands of percent. Those are dust prints inside near-empty pools, not opportunities. Every mean in this pack would be meaningless without the filter, which is why s01 reports the filter's effect explicitly rather than silently.

## 5. The $7 test: one clip, one position, real time order

Start capital 0.05 SOL (~$7), clip 0.05 SOL, one position at a time, entries taken only when capital is actually free.

| probe | delay | hold | taken | skipped (busy) | skipped (no cash) | final equity | return | max drawdown | win rate |
|---|---|---|---|---|---|---|---|---|---|
| copy_bot | 0 | 50 | 9 | 31 | 305 | 0.0433 | -13.5% | -56.2% | 44% |
| copy_bot | 2 | 50 | 141 | 204 | 0 | 1.3806 | +2661.3% | -48.2% | 43% |
| copy_bot | 3 | 20 | 6 | 24 | 315 | 0.0418 | -16.4% | -49.0% | 67% |
| counter_bot | 0 | 50 | 2 | 2 | 229 | 0.0499 | -0.1% | -2.8% | 50% |
| counter_bot | 2 | 50 | 3 | 3 | 227 | 0.0465 | -7.0% | -13.0% | 33% |
| counter_bot | 3 | 20 | 1 | 0 | 232 | 0.0497 | -0.7% | -0.7% | 0% |
| dip_after_spike | 0 | 50 | 6 | 18 | 585 | 0.0443 | -11.3% | -77.4% | 17% |
| dip_after_spike | 2 | 50 | 7 | 20 | 582 | 0.0389 | -22.3% | -80.2% | 14% |
| dip_after_spike | 3 | 20 | 8 | 6 | 595 | 0.0315 | -37.0% | -74.5% | 38% |
| launch_snipe | 0 | 50 | 1 | 25 | 1425 | 0.0240 | -52.0% | -52.0% | 0% |
| launch_snipe | 2 | 50 | 1 | 25 | 1425 | 0.0247 | -50.5% | -50.5% | 0% |
| launch_snipe | 3 | 20 | 1 | 24 | 1426 | 0.0421 | -15.9% | -15.9% | 0% |
| first_spike | 0 | 50 | 1 | 4 | 1495 | 0.0338 | -32.4% | -32.4% | 0% |
| first_spike | 2 | 50 | 1 | 4 | 1495 | 0.0338 | -32.4% | -32.4% | 0% |
| first_spike | 3 | 20 | 1 | 0 | 1499 | 0.0182 | -63.6% | -63.6% | 0% |
| whale_exit_crumb | 0 | 50 | 1 | 0 | 52 | 0.0063 | -87.4% | -87.4% | 0% |
| whale_exit_crumb | 2 | 50 | 1 | 0 | 52 | 0.0051 | -89.7% | -89.7% | 0% |
| whale_exit_crumb | 3 | 20 | 1 | 0 | 52 | 0.0099 | -80.2% | -80.2% | 0% |

- **1 of 18 cells finished up on the $7 account.**
- best cell: copy_bot delay 2 hold 50 -> +2661.3% on the clip, max drawdown -48.2% over 141 trades.
- of that profit, the single best trade is **38%** and the 3 best are 87%. The tail carries the result: strip the 3 best trades and the account loses money. Consistent it is not.
- the best cell was blocked 204 times by an open position and 0 times by having less than one clip left. Both are real costs a mean-return table hides.

## 5b. What clip size does a $7 account actually need?

Same 0.05 SOL start, but the clip is varied. A 0.05 SOL clip is all-in: one bad trade leaves less than one clip and the account stops trading. Smaller clips buy survival and cost opportunity.

| probe | delay | hold | clip | taken | final equity | return | max DD |
|---|---|---|---|---|---|---|---|
| copy_bot | 2 | 50 | 0.05 | 141 | 1.3806 | +2661.3% | -48.2% |
| copy_bot | 2 | 50 | 0.02 | 141 | 0.5823 | +1064.5% | -32.1% |
| copy_bot | 2 | 50 | 0.01 | 141 | 0.3161 | +532.3% | -28.8% |
| counter_bot | 2 | 50 | 0.05 | 3 | 0.0465 | -7.0% | -13.0% |
| counter_bot | 2 | 50 | 0.02 | 120 | 0.2928 | +485.7% | -59.2% |
| counter_bot | 2 | 50 | 0.01 | 120 | 0.1714 | +242.8% | -47.0% |
| dip_after_spike | 2 | 50 | 0.05 | 7 | 0.0389 | -22.3% | -80.2% |
| dip_after_spike | 2 | 50 | 0.02 | 13 | 0.0155 | -68.9% | -85.7% |
| dip_after_spike | 2 | 50 | 0.01 | 17 | 0.0093 | -81.4% | -88.3% |

Read: if a smaller clip does not change the sign of the result, the strategy has no edge at $7 scale. If it only works at 0.05 SOL, the 'edge' was position sizing luck on one coin.

## 6. Concentration and sample size

- the tape is 99,209 prints over 16,637 slots (3599 s). That is the entire evidence base.
- entries available per probe: {'launch_snipe': 1451, 'first_spike': 1500, 'dip_after_spike': 609, 'copy_bot': 345, 'counter_bot': 233, 'whale_exit_crumb': 53, 'graduation_drift': 0, 'baseline_random': 1500}
- a 95% CI over 200-800 trades on one 5-minute window does not cover regime change, a different hour, or a different day. Every interval in this pack is a within-window interval, and the pack says so rather than quoting them as if they were predictive.

