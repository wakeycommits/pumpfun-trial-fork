# c2 -- probe results by slot block

Tape: `/home/user/pumpfun-trial-fork/Data Analytics/2026-12-31/tape/dec27-5min`, 73,234 tradable rows, 1 block(s) of 20,000 slots

Impact haircut 20 bps per leg, as cycle 1. Mirror wallets: 12 cheap positive-median wallets from c1.

`gap` is mean return minus the mean return of a **coin-matched** placebo: same coins, same number of entries, random slots on those same coins. A probe only beats the market's own drift on those coins by whatever is left after that subtraction.

`stability` is the fraction of blocks where the probe beat its placebo on the mean. With 1 block(s) this tape cannot measure stability at all -- one block is one observation, and that is the honest answer for a five-minute slice.

Entries per probe (before fills): baseline_random 1,500, copy_bot 66, counter_bot 48, dip_after_spike 250, first_spike 738, graduation_drift 5, launch_snipe 217, whale_exit_crumb 1,500

## Slot+0 and slot+3, hold 50 -- the brief's two cells

| probe | delay | n | mean | median | win% | 95% CI | placebo | gap | blocks + | stability |
|---|---|---|---|---|---|---|---|---|---|---|
| baseline_random | +0 | 1,500 | -0.2% | -0.9% | 30 | -2.1..+1.6% | +1.2% | **-1.4%** | 0/1 | 0.00 |
| baseline_random | +3 | 1,500 | -0.5% | -0.9% | 30 | -2.3..+1.5% | +1.8% | **-2.3%** | 0/1 | 0.00 |
| copy_bot | +0 | 66 | +24.6% | -7.9% | 36 | -1.3..+57.6% | +6.3% | **+18.3%** | 1/1 | 1.00 |
| copy_bot | +3 | 66 | +36.1% | -5.2% | 35 | +4.2..+77.7% | +12.1% | **+24.0%** | 1/1 | 1.00 |
| counter_bot | +0 | 48 | +3.4% | -2.9% | 23 | -14.6..+26.8% | +36.5% | **-33.1%** | 0/1 | 0.00 |
| counter_bot | +3 | 48 | -0.3% | -2.9% | 23 | -15.2..+18.5% | +42.3% | **-42.6%** | 0/1 | 0.00 |
| dip_after_spike | +0 | 250 | +18.9% | -8.2% | 41 | +1.6..+45.1% | -7.4% | **+26.4%** | 1/1 | 1.00 |
| dip_after_spike | +3 | 250 | +13.1% | -11.7% | 37 | -0.7..+30.2% | -4.3% | **+17.4%** | 1/1 | 1.00 |
| first_spike | +0 | 738 | +5.0% | -19.4% | 37 | -1.7..+12.3% | +14.6% | **-9.6%** | 0/1 | 0.00 |
| first_spike | +3 | 738 | +4.7% | -18.3% | 37 | -1.7..+11.3% | +14.3% | **-9.6%** | 0/1 | 0.00 |
| launch_snipe | +0 | 217 | +7.7% | -2.9% | 33 | -1.1..+19.0% | +6.3% | **+1.3%** | 1/1 | 1.00 |
| launch_snipe | +3 | 217 | +6.7% | -2.9% | 32 | -2.2..+19.0% | +8.6% | **-1.8%** | 0/1 | 0.00 |
| whale_exit_crumb | +0 | 1,500 | -1.9% | -1.0% | 15 | -2.3..-1.6% | -0.8% | **-1.1%** | 0/1 | 0.00 |
| whale_exit_crumb | +3 | 1,500 | -0.8% | -0.9% | 27 | -1.1..-0.5% | -0.9% | **+0.1%** | 1/1 | 1.00 |

## Flat-size $7 view (0.05 SOL clip, no compounding)

| probe | delay | n | mean ret | PnL @0.05 SOL | PnL @0.01 SOL |
|---|---|---|---|---|---|
| baseline_random | +0 | 1,500 | -0.2% | -0.168 SOL | -0.034 SOL |
| baseline_random | +3 | 1,500 | -0.5% | -0.369 SOL | -0.074 SOL |
| copy_bot | +0 | 66 | +24.6% | +0.810 SOL | +0.162 SOL |
| copy_bot | +3 | 66 | +36.1% | +1.191 SOL | +0.238 SOL |
| counter_bot | +0 | 48 | +3.4% | +0.082 SOL | +0.016 SOL |
| counter_bot | +3 | 48 | -0.3% | -0.008 SOL | -0.002 SOL |
| dip_after_spike | +0 | 250 | +18.9% | +2.367 SOL | +0.473 SOL |
| dip_after_spike | +3 | 250 | +13.1% | +1.642 SOL | +0.328 SOL |
| first_spike | +0 | 738 | +5.0% | +1.843 SOL | +0.369 SOL |
| first_spike | +3 | 738 | +4.7% | +1.724 SOL | +0.345 SOL |
| launch_snipe | +0 | 217 | +7.7% | +0.831 SOL | +0.166 SOL |
| launch_snipe | +3 | 217 | +6.7% | +0.732 SOL | +0.146 SOL |
| whale_exit_crumb | +0 | 1,500 | -1.9% | -1.445 SOL | -0.289 SOL |
| whale_exit_crumb | +3 | 1,500 | -0.8% | -0.607 SOL | -0.121 SOL |

## Full grid

| probe | delay | hold | n | mean | gap | stability |
|---|---|---|---|---|---|---|
| baseline_random | +0 | 10 | 1,500 | -0.9% | +0.3% | 1.00 |
| baseline_random | +0 | 50 | 1,500 | -0.2% | -1.4% | 0.00 |
| baseline_random | +0 | 200 | 1,500 | +1.6% | +1.5% | 1.00 |
| baseline_random | +1 | 10 | 1,500 | -0.9% | +0.5% | 1.00 |
| baseline_random | +1 | 50 | 1,500 | -0.3% | -1.7% | 0.00 |
| baseline_random | +1 | 200 | 1,500 | +1.6% | +1.4% | 1.00 |
| baseline_random | +2 | 10 | 1,500 | -1.1% | +0.1% | 1.00 |
| baseline_random | +2 | 50 | 1,500 | -0.1% | -2.1% | 0.00 |
| baseline_random | +2 | 200 | 1,500 | +1.5% | +1.1% | 1.00 |
| baseline_random | +3 | 10 | 1,500 | -1.1% | +0.3% | 1.00 |
| baseline_random | +3 | 50 | 1,500 | -0.5% | -2.3% | 0.00 |
| baseline_random | +3 | 200 | 1,500 | +1.9% | +1.5% | 1.00 |
| baseline_random | +5 | 10 | 1,500 | -1.4% | -0.1% | 0.00 |
| baseline_random | +5 | 50 | 1,500 | -0.6% | -1.8% | 0.00 |
| baseline_random | +5 | 200 | 1,500 | +1.5% | +1.1% | 1.00 |
| copy_bot | +0 | 10 | 66 | +5.9% | +2.1% | 1.00 |
| copy_bot | +0 | 50 | 66 | +24.6% | +18.3% | 1.00 |
| copy_bot | +0 | 200 | 66 | +44.1% | +21.0% | 1.00 |
| copy_bot | +1 | 10 | 66 | +3.2% | +1.3% | 1.00 |
| copy_bot | +1 | 50 | 66 | +28.7% | +21.4% | 1.00 |
| copy_bot | +1 | 200 | 66 | +42.2% | +20.5% | 1.00 |
| copy_bot | +2 | 10 | 66 | +0.4% | -0.4% | 0.00 |
| copy_bot | +2 | 50 | 66 | +34.2% | +24.5% | 1.00 |
| copy_bot | +2 | 200 | 66 | +50.9% | +24.0% | 1.00 |
| copy_bot | +3 | 10 | 66 | +0.3% | +1.8% | 1.00 |
| copy_bot | +3 | 50 | 66 | +36.1% | +24.0% | 1.00 |
| copy_bot | +3 | 200 | 66 | +48.8% | +21.6% | 1.00 |
| copy_bot | +5 | 10 | 66 | +6.6% | +8.7% | 1.00 |
| copy_bot | +5 | 50 | 66 | +40.7% | +34.9% | 1.00 |
| copy_bot | +5 | 200 | 66 | +45.1% | +29.9% | 1.00 |
| counter_bot | +0 | 10 | 48 | -2.1% | -11.0% | 0.00 |
| counter_bot | +0 | 50 | 48 | +3.4% | -33.1% | 0.00 |
| counter_bot | +0 | 200 | 48 | +5.4% | -85.7% | 0.00 |
| counter_bot | +1 | 10 | 48 | -2.4% | -9.2% | 0.00 |
| counter_bot | +1 | 50 | 48 | +4.9% | -27.7% | 0.00 |
| counter_bot | +1 | 200 | 48 | +5.6% | -78.7% | 0.00 |
| counter_bot | +2 | 10 | 48 | -5.2% | -11.2% | 0.00 |
| counter_bot | +2 | 50 | 48 | -0.6% | -36.4% | 0.00 |
| counter_bot | +2 | 200 | 48 | -0.8% | -94.2% | 0.00 |
| counter_bot | +3 | 10 | 48 | -1.9% | -9.1% | 0.00 |
| counter_bot | +3 | 50 | 48 | -0.3% | -42.6% | 0.00 |
| counter_bot | +3 | 200 | 48 | +1.8% | -94.7% | 0.00 |
| counter_bot | +5 | 10 | 48 | -0.4% | -3.4% | 0.00 |
| counter_bot | +5 | 50 | 48 | +1.5% | -35.1% | 0.00 |
| counter_bot | +5 | 200 | 48 | +2.7% | -100.3% | 0.00 |
| dip_after_spike | +0 | 10 | 250 | +3.4% | +5.7% | 1.00 |
| dip_after_spike | +0 | 50 | 250 | +18.9% | +26.4% | 1.00 |
| dip_after_spike | +0 | 200 | 250 | +20.3% | +31.9% | 1.00 |
| dip_after_spike | +1 | 10 | 250 | +5.5% | +9.2% | 1.00 |
| dip_after_spike | +1 | 50 | 250 | +20.3% | +26.2% | 1.00 |
| dip_after_spike | +1 | 200 | 250 | +19.2% | +31.4% | 1.00 |
| dip_after_spike | +2 | 10 | 250 | +7.5% | +10.7% | 1.00 |
| dip_after_spike | +2 | 50 | 250 | +14.6% | +18.2% | 1.00 |
| dip_after_spike | +2 | 200 | 250 | +16.9% | +28.1% | 1.00 |
| dip_after_spike | +3 | 10 | 250 | +6.6% | +10.1% | 1.00 |
| dip_after_spike | +3 | 50 | 250 | +13.1% | +17.4% | 1.00 |
| dip_after_spike | +3 | 200 | 250 | +18.8% | +31.4% | 1.00 |
| dip_after_spike | +5 | 10 | 250 | +6.2% | +7.9% | 1.00 |
| dip_after_spike | +5 | 50 | 250 | +9.0% | +10.6% | 1.00 |
| dip_after_spike | +5 | 200 | 250 | +15.5% | +25.2% | 1.00 |
| first_spike | +0 | 10 | 738 | -2.6% | -5.2% | 0.00 |
| first_spike | +0 | 50 | 738 | +5.0% | -9.6% | 0.00 |
| first_spike | +0 | 200 | 738 | +4.7% | -25.2% | 0.00 |
| first_spike | +1 | 10 | 738 | -1.3% | -4.3% | 0.00 |
| first_spike | +1 | 50 | 738 | +4.6% | -9.5% | 0.00 |
| first_spike | +1 | 200 | 738 | +5.0% | -23.9% | 0.00 |
| first_spike | +2 | 10 | 738 | -0.7% | -2.8% | 0.00 |
| first_spike | +2 | 50 | 738 | +4.8% | -8.9% | 0.00 |
| first_spike | +2 | 200 | 738 | +5.0% | -22.9% | 0.00 |
| first_spike | +3 | 10 | 738 | -0.7% | -2.7% | 0.00 |
| first_spike | +3 | 50 | 738 | +4.7% | -9.6% | 0.00 |
| first_spike | +3 | 200 | 738 | +3.9% | -22.8% | 0.00 |
| first_spike | +5 | 10 | 738 | -1.0% | -4.0% | 0.00 |
| first_spike | +5 | 50 | 738 | +4.2% | -10.0% | 0.00 |
| first_spike | +5 | 200 | 738 | +3.8% | -25.1% | 0.00 |
| launch_snipe | +0 | 10 | 217 | -2.4% | -0.0% | 0.00 |
| launch_snipe | +0 | 50 | 217 | +7.7% | +1.3% | 1.00 |
| launch_snipe | +0 | 200 | 217 | +12.0% | +3.1% | 1.00 |
| launch_snipe | +1 | 10 | 217 | -2.9% | -0.8% | 0.00 |
| launch_snipe | +1 | 50 | 217 | +6.7% | +0.4% | 1.00 |
| launch_snipe | +1 | 200 | 217 | +11.8% | +3.4% | 1.00 |
| launch_snipe | +2 | 10 | 217 | -3.3% | -1.3% | 0.00 |
| launch_snipe | +2 | 50 | 217 | +8.5% | +0.9% | 1.00 |
| launch_snipe | +2 | 200 | 217 | +13.4% | +3.8% | 1.00 |
| launch_snipe | +3 | 10 | 217 | -3.4% | -3.1% | 0.00 |
| launch_snipe | +3 | 50 | 217 | +6.7% | -1.8% | 0.00 |
| launch_snipe | +3 | 200 | 217 | +14.9% | +4.0% | 1.00 |
| launch_snipe | +5 | 10 | 217 | -1.4% | -2.0% | 0.00 |
| launch_snipe | +5 | 50 | 217 | +7.8% | -2.1% | 0.00 |
| launch_snipe | +5 | 200 | 217 | +16.2% | +1.9% | 1.00 |
| whale_exit_crumb | +0 | 10 | 1,500 | -2.2% | -1.3% | 0.00 |
| whale_exit_crumb | +0 | 50 | 1,500 | -1.9% | -1.1% | 0.00 |
| whale_exit_crumb | +0 | 200 | 1,500 | -1.5% | -1.2% | 0.00 |
| whale_exit_crumb | +1 | 10 | 1,500 | -1.5% | -0.6% | 0.00 |
| whale_exit_crumb | +1 | 50 | 1,500 | -1.2% | -0.4% | 0.00 |
| whale_exit_crumb | +1 | 200 | 1,500 | -0.7% | -0.5% | 0.00 |
| whale_exit_crumb | +2 | 10 | 1,500 | -1.1% | -0.2% | 0.00 |
| whale_exit_crumb | +2 | 50 | 1,500 | -0.9% | +0.1% | 1.00 |
| whale_exit_crumb | +2 | 200 | 1,500 | -0.3% | -0.1% | 0.00 |
| whale_exit_crumb | +3 | 10 | 1,500 | -0.9% | +0.0% | 1.00 |
| whale_exit_crumb | +3 | 50 | 1,500 | -0.8% | +0.1% | 1.00 |
| whale_exit_crumb | +3 | 200 | 1,500 | -0.3% | -0.0% | 0.00 |
| whale_exit_crumb | +5 | 10 | 1,500 | -0.7% | +0.3% | 1.00 |
| whale_exit_crumb | +5 | 50 | 1,500 | -0.7% | +0.2% | 1.00 |
| whale_exit_crumb | +5 | 200 | 1,500 | -0.2% | +0.0% | 1.00 |

_Runtime 4s. Blocks: 24336._
