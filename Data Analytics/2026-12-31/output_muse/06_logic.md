# s06 -- logic check

Tape: `tape/dec27-5min` · 73,234 tradable prints · 1,555 coins

## 1. Fee identity: is the stack internally consistent?

| hold | median GROSS return | median NET return | implied cost |
|---|---|---|---|
| 5 | +0.0% | -0.9% | +0.9% |
| 20 | +0.0% | -0.9% | +0.9% |
| 50 | +0.0% | -0.9% | +0.9% |

Read: gross ~0 means random entries earn nothing before costs, i.e. the price series is not biased. The gap to net is the modelled round-trip cost (2 x venue fee + 2 x impact). If gross were meaningfully non-zero, every net number downstream would be measuring a pricing bug.

## 2. Placebo: same coins, random slots

| probe | delay | hold | real mean | placebo mean | real median | placebo median | n | coin-matched gap |
|---|---|---|---|---|---|---|---|---|
| copy_bot | 0 | 20 | +10.1% | +0.4% | +0.1% | -2.9% | 178 | +9.7% |
| copy_bot | 0 | 50 | +12.2% | -2.3% | -2.4% | -3.8% | 178 | +14.5% |
| copy_bot | 3 | 20 | +8.1% | -1.9% | -1.8% | -2.9% | 178 | +10.1% |
| copy_bot | 3 | 50 | +8.0% | -3.5% | -2.9% | -5.3% | 178 | +11.6% |
| counter_bot | 0 | 20 | +5.6% | +1.5% | -2.8% | -2.8% | 176 | +4.1% |
| counter_bot | 0 | 50 | +9.8% | +7.6% | -2.9% | -3.8% | 176 | +2.2% |
| counter_bot | 3 | 20 | +6.5% | +2.5% | -2.2% | -2.9% | 176 | +4.0% |
| counter_bot | 3 | 50 | +11.3% | +10.3% | -2.9% | -3.3% | 176 | +1.1% |
| dip_after_spike | 0 | 20 | +12.8% | -2.2% | -2.9% | -13.3% | 250 | +15.0% |
| dip_after_spike | 0 | 50 | +18.9% | -7.4% | -8.2% | -22.2% | 250 | +26.4% |
| dip_after_spike | 3 | 20 | +14.9% | -2.7% | -2.9% | -10.1% | 250 | +17.5% |
| dip_after_spike | 3 | 50 | +13.1% | -4.3% | -11.7% | -20.3% | 250 | +17.4% |
| launch_snipe | 0 | 20 | +0.3% | +0.8% | -2.9% | -2.9% | 217 | -0.5% |
| launch_snipe | 0 | 50 | +7.7% | +6.3% | -2.9% | -2.9% | 217 | +1.3% |
| launch_snipe | 3 | 20 | -0.2% | +1.2% | -2.9% | -2.9% | 217 | -1.4% |
| launch_snipe | 3 | 50 | +6.7% | +8.6% | -2.9% | -2.9% | 217 | -1.8% |
| first_spike | 0 | 20 | +0.8% | +7.8% | -6.1% | -2.9% | 738 | -7.0% |
| first_spike | 0 | 50 | +5.0% | +14.6% | -19.4% | -4.3% | 738 | -9.6% |
| first_spike | 3 | 20 | +1.7% | +6.4% | -5.8% | -2.9% | 738 | -4.6% |
| first_spike | 3 | 50 | +4.7% | +14.3% | -18.3% | -4.2% | 738 | -9.6% |
| whale_exit_crumb | 0 | 20 | -2.1% | -1.0% | -1.3% | -0.9% | 1500 | -1.1% |
| whale_exit_crumb | 0 | 50 | -1.8% | -0.8% | -1.0% | -0.9% | 1500 | -1.0% |
| whale_exit_crumb | 3 | 20 | -0.8% | -1.0% | -0.9% | -0.9% | 1500 | +0.2% |
| whale_exit_crumb | 3 | 50 | -0.7% | -0.7% | -0.9% | -0.9% | 1500 | +0.0% |

Median coin-matched gap across cells: **+1.2%**. A gap near zero means the rule is not selecting better coins, and any headline mean was coin selection rather than signal.

## 3. Cost torture: where does the edge die?

| probe | delay | hold | 0 bps | 20 bps | 50 bps | 100 bps |
|---|---|---|---|---|---|---|
| copy_bot | 0 | 50 | +12.7% | +12.2% | +11.5% | +10.4% |
| copy_bot | 3 | 50 | +8.5% | +8.0% | +7.4% | +6.3% |
| counter_bot | 0 | 50 | +10.3% | +9.8% | +9.2% | +8.1% |
| counter_bot | 3 | 50 | +11.8% | +11.3% | +10.7% | +9.6% |
| dip_after_spike | 0 | 50 | +19.4% | +18.9% | +18.2% | +17.0% |
| dip_after_spike | 3 | 50 | +13.6% | +13.1% | +12.5% | +11.3% |
| launch_snipe | 0 | 50 | +8.1% | +7.7% | +7.0% | +5.9% |
| launch_snipe | 3 | 50 | +7.2% | +6.7% | +6.1% | +5.0% |
| first_spike | 0 | 50 | +5.4% | +5.0% | +4.4% | +3.3% |
| first_spike | 3 | 50 | +5.1% | +4.7% | +4.0% | +3.0% |
| whale_exit_crumb | 0 | 50 | -1.4% | -1.8% | -2.3% | -3.3% |
| whale_exit_crumb | 3 | 50 | -0.3% | -0.7% | -1.3% | -2.3% |

## 4. Is the price cleaning load-bearing?

- prints kept after cleaning: **73,234** of 76,174 landed (96.1%)
- thin-pool prints removed (<1 SOL depth): 2,910
- rolling-median outliers removed: 30

| probe | price stack | mean net return | worst single trade |
|---|---|---|---|
| first_spike | cleaned | +5.0% | +1265.8% |
| first_spike | raw | +4.1% | +1265.8% |
| baseline_random | cleaned | -0.2% | +661.6% |
| baseline_random | raw | +58.7% | +89258.1% |

Read: the raw stack reports single trades in the thousands of percent. Those are dust prints inside near-empty pools, not opportunities. Every mean in this pack would be meaningless without the filter, which is why s01 reports the filter's effect explicitly rather than silently.

## 5. The $7 test: one clip, one position, real time order

Start capital 0.05 SOL (~$7), clip 0.05 SOL, one position at a time, entries taken only when capital is actually free.

| probe | delay | hold | taken | skipped (busy) | skipped (no cash) | final equity | return | max drawdown | win rate |
|---|---|---|---|---|---|---|---|---|---|
| copy_bot | 0 | 50 | 8 | 59 | 111 | 0.0243 | -51.4% | -76.9% | 38% |
| copy_bot | 2 | 50 | 14 | 110 | 54 | 0.0431 | -13.9% | -70.0% | 29% |
| copy_bot | 3 | 20 | 7 | 31 | 140 | 0.0475 | -5.0% | -25.8% | 29% |
| counter_bot | 0 | 50 | 9 | 52 | 115 | 0.0372 | -25.6% | -72.4% | 22% |
| counter_bot | 2 | 50 | 24 | 152 | 0 | 0.3228 | +545.6% | -60.8% | 42% |
| counter_bot | 3 | 20 | 13 | 38 | 125 | 0.0252 | -49.6% | -70.0% | 31% |
| dip_after_spike | 0 | 50 | 1 | 13 | 236 | 0.0228 | -54.5% | -54.5% | 0% |
| dip_after_spike | 2 | 50 | 1 | 14 | 235 | 0.0166 | -66.7% | -66.7% | 0% |
| dip_after_spike | 3 | 20 | 1 | 7 | 242 | 0.0375 | -25.1% | -25.1% | 0% |
| launch_snipe | 0 | 50 | 1 | 6 | 210 | 0.0493 | -1.3% | -1.3% | 0% |
| launch_snipe | 2 | 50 | 1 | 6 | 210 | 0.0493 | -1.3% | -1.3% | 0% |
| launch_snipe | 3 | 20 | 1 | 3 | 213 | 0.0373 | -25.4% | -25.4% | 0% |
| first_spike | 0 | 50 | 27 | 711 | 0 | 0.1357 | +171.4% | -80.9% | 30% |
| first_spike | 2 | 50 | 26 | 712 | 0 | 1.0144 | +1928.9% | -9.9% | 54% |
| first_spike | 3 | 20 | 1 | 11 | 726 | 0.0399 | -20.3% | -20.3% | 0% |
| whale_exit_crumb | 0 | 50 | 1 | 60 | 1439 | 0.0498 | -0.4% | -0.4% | 0% |
| whale_exit_crumb | 2 | 50 | 4 | 250 | 1246 | 0.0493 | -1.4% | -2.5% | 50% |
| whale_exit_crumb | 3 | 20 | 1 | 34 | 1465 | 0.0498 | -0.4% | -0.4% | 0% |

- **3 of 18 cells finished up on the $7 account.**
- best cell: first_spike delay 2 hold 50 -> +1928.9% on the clip, max drawdown -9.9% over 26 trades.
- of that profit, the single best trade is **45%** and the 3 best are 91%. The tail carries the result: strip the 3 best trades and the account loses money. Consistent it is not.
- the best cell was blocked 712 times by an open position and 0 times by having less than one clip left. Both are real costs a mean-return table hides.

## 5b. What clip size does a $7 account actually need?

Same 0.05 SOL start, but the clip is varied. A 0.05 SOL clip is all-in: one bad trade leaves less than one clip and the account stops trading. Smaller clips buy survival and cost opportunity.

| probe | delay | hold | clip | taken | final equity | return | max DD |
|---|---|---|---|---|---|---|---|
| copy_bot | 2 | 50 | 0.05 | 14 | 0.0431 | -13.9% | -70.0% |
| copy_bot | 2 | 50 | 0.02 | 23 | 0.1710 | +242.0% | -63.3% |
| copy_bot | 2 | 50 | 0.01 | 23 | 0.1105 | +121.0% | -40.3% |
| counter_bot | 2 | 50 | 0.05 | 24 | 0.3228 | +545.6% | -60.8% |
| counter_bot | 2 | 50 | 0.02 | 24 | 0.1591 | +218.3% | -40.3% |
| counter_bot | 2 | 50 | 0.01 | 24 | 0.1046 | +109.1% | -25.8% |
| dip_after_spike | 2 | 50 | 0.05 | 1 | 0.0166 | -66.7% | -66.7% |
| dip_after_spike | 2 | 50 | 0.02 | 17 | 0.0077 | -84.7% | -86.8% |
| dip_after_spike | 2 | 50 | 0.01 | 24 | 0.0278 | -44.5% | -56.0% |

Read: if a smaller clip does not change the sign of the result, the strategy has no edge at $7 scale. If it only works at 0.05 SOL, the 'edge' was position sizing luck on one coin.

## 6. Concentration and sample size

- the tape is 73,234 prints over 1,383 slots (299 s). That is the entire evidence base.
- entries available per probe: {'launch_snipe': 217, 'first_spike': 738, 'dip_after_spike': 250, 'copy_bot': 178, 'counter_bot': 176, 'whale_exit_crumb': 1500, 'graduation_drift': 5, 'baseline_random': 1500}
- a 95% CI over 200-800 trades on one 5-minute window does not cover regime change, a different hour, or a different day. Every interval in this pack is a within-window interval, and the pack says so rather than quoting them as if they were predictive.

