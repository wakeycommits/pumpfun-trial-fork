# c2_logic -- can these edges be trusted?

Tape: `/home/user/pumpfun-trial-fork/Data Analytics/2026-12-31/tape/dec27-5min`, 73,234 tradable rows, 1 block(s)

Entry-boundary integrity: **pass** -- every entry slot falls inside the block it was built from, never in the lookahead block used only for exit prices.

## Verdicts

| probe | delay | hold | n | mean | gap vs placebo | median | win% | top coin | top trade | trim 1% | blocks + | $7 best final | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| copy_bot | +0 | 10 | 66 | +5.9% | +2.1% | -2.9% | 36 | 46% | 16% | +3.2% | 1/1 | 0.1273 SOL (2.55x @ 0.02, 66 fills) | **LEAD** |
| copy_bot | +0 | 50 | 66 | +24.6% | +18.3% | -7.9% | 36 | 42% | 21% | +14.8% | 1/1 | 0.8605 SOL (17.21x @ 0.05, 66 fills) | **LEAD** |
| copy_bot | +0 | 200 | 66 | +44.1% | +21.0% | -18.1% | 36 | 65% | 30% | +21.5% | 1/1 | 1.5038 SOL (30.08x @ 0.05, 66 fills) | **LEAD** |
| copy_bot | +3 | 10 | 66 | +0.3% | +1.8% | -2.9% | 36 | 616% | 13% | -1.6% | 1/1 | 0.0518 SOL (1.04x @ 0.01, 66 fills) | **LEAD** |
| copy_bot | +3 | 50 | 66 | +36.1% | +24.0% | -5.2% | 35 | 34% | 17% | +26.7% | 1/1 | 1.2411 SOL (24.82x @ 0.05, 66 fills) | **LEAD** |
| copy_bot | +3 | 200 | 66 | +48.8% | +21.6% | -18.1% | 32 | 77% | 34% | +21.4% | 1/1 | 1.6609 SOL (33.22x @ 0.05, 66 fills) | **LEAD** |
| dip_after_spike | +0 | 10 | 250 | +3.4% | +5.7% | -1.1% | 50 | 35% | 3% | +2.0% | 1/1 | 0.4704 SOL (9.41x @ 0.05, 250 fills) | **LEAD** |
| dip_after_spike | +0 | 50 | 250 | +18.9% | +26.4% | -8.2% | 41 | 41% | 18% | +5.9% | 1/1 | 0.9968 SOL (19.94x @ 0.02, 250 fills) | **LEAD** |
| dip_after_spike | +0 | 200 | 250 | +20.3% | +31.9% | -28.4% | 34 | 54% | 12% | +6.5% | 1/1 | 1.0661 SOL (21.32x @ 0.02, 250 fills) | **LEAD** |
| dip_after_spike | +3 | 10 | 250 | +6.6% | +10.1% | -2.9% | 41 | 21% | 4% | +4.6% | 1/1 | 0.3780 SOL (7.56x @ 0.02, 250 fills) | **LEAD** |
| dip_after_spike | +3 | 50 | 250 | +13.1% | +17.4% | -11.7% | 37 | 37% | 13% | +4.1% | 1/1 | 0.7066 SOL (14.13x @ 0.02, 250 fills) | **LEAD** |
| dip_after_spike | +3 | 200 | 250 | +18.8% | +31.4% | -23.7% | 32 | 62% | 9% | +7.9% | 1/1 | 0.9899 SOL (19.80x @ 0.02, 250 fills) | **LEAD** |
| launch_snipe | +0 | 10 | 217 | -2.4% | -0.0% | -2.9% | 29 | n/a | 5% | -3.4% | 0/1 | 0.0240 SOL (0.48x @ 0.005, 217 fills) | **REJECTED** |
| launch_snipe | +0 | 50 | 217 | +7.7% | +1.3% | -2.9% | 33 | 47% | 15% | +1.2% | 1/1 | 0.3823 SOL (7.65x @ 0.02, 217 fills) | **LEAD** |
| launch_snipe | +0 | 200 | 217 | +12.0% | +3.1% | -3.2% | 27 | 76% | 23% | -3.1% | 1/1 | 0.5724 SOL (11.45x @ 0.02, 217 fills) | **LEAD** |
| launch_snipe | +3 | 10 | 217 | -3.4% | -3.1% | -2.9% | 27 | n/a | 5% | -4.4% | 0/1 | 0.0195 SOL (0.39x @ 0.02, 26 fills) | **REJECTED** |
| launch_snipe | +3 | 50 | 217 | +6.7% | -1.8% | -2.9% | 32 | 53% | 16% | +0.5% | 1/1 | 0.3427 SOL (6.85x @ 0.02, 217 fills) | **REJECTED** |
| launch_snipe | +3 | 200 | 217 | +14.9% | +4.0% | -3.2% | 26 | 72% | 26% | -2.4% | 1/1 | 0.6967 SOL (13.93x @ 0.02, 217 fills) | **LEAD** |
| whale_exit_crumb | +0 | 10 | 1,500 | -2.2% | -1.3% | -1.1% | 10 | n/a | 14% | -2.3% | 0/1 | 0.0199 SOL (0.40x @ 0.02, 75 fills) | **REJECTED** |
| whale_exit_crumb | +0 | 50 | 1,500 | -1.9% | -1.1% | -1.0% | 15 | n/a | 6% | -2.2% | 0/1 | 0.0193 SOL (0.39x @ 0.02, 156 fills) | **REJECTED** |
| whale_exit_crumb | +0 | 200 | 1,500 | -1.5% | -1.2% | -1.3% | 20 | n/a | 2% | -1.9% | 0/1 | 0.0194 SOL (0.39x @ 0.02, 444 fills) | **REJECTED** |
| whale_exit_crumb | +3 | 10 | 1,500 | -0.9% | +0.0% | -0.9% | 21 | n/a | 8% | -1.1% | 0/1 | 0.0198 SOL (0.40x @ 0.02, 178 fills) | **REJECTED** |
| whale_exit_crumb | +3 | 50 | 1,500 | -0.8% | +0.1% | -0.9% | 27 | n/a | 4% | -1.1% | 0/1 | 0.0199 SOL (0.40x @ 0.02, 422 fills) | **REJECTED** |
| whale_exit_crumb | +3 | 200 | 1,500 | -0.3% | -0.0% | -0.7% | 29 | n/a | 2% | -0.8% | 0/1 | 0.0308 SOL (0.62x @ 0.005, 1,500 fills) | **REJECTED** |

## The $7 account, every clip

Start 0.05 SOL, one position at a time, fixed clip, compounding; fills the account cannot fund are skipped. `taken` is how many of the available fills a $7 account could actually afford.

A clip the account cannot fund more than a handful of times is marked `one-shot`: it is a bet, not a strategy, and it is excluded from the "best final" column in the verdict table above.

| probe | delay | hold | clip | taken | final SOL | multiple | max DD |
|---|---|---|---|---|---|---|---|
| copy_bot | +0 | 10 | 0.005 | 66 | 0.0693 | 1.39x | -17% |
| copy_bot | +0 | 10 | 0.01 | 66 | 0.0887 | 1.77x | -30% |
| copy_bot | +0 | 10 | 0.02 | 66 | 0.1273 | 2.55x | -59% |
| copy_bot | +0 | 10 | 0.05 | 1 (one-shot) | 0.0339 | 0.68x | -32% |
| copy_bot | +0 | 50 | 0.005 | 66 | 0.1310 | 2.62x | -19% |
| copy_bot | +0 | 50 | 0.01 | 66 | 0.2121 | 4.24x | -22% |
| copy_bot | +0 | 50 | 0.02 | 66 | 0.3742 | 7.48x | -24% |
| copy_bot | +0 | 50 | 0.05 | 66 | 0.8605 | 17.21x | -26% |
| copy_bot | +0 | 200 | 0.005 | 66 | 0.1954 | 3.91x | -17% |
| copy_bot | +0 | 200 | 0.01 | 66 | 0.3408 | 6.82x | -19% |
| copy_bot | +0 | 200 | 0.02 | 66 | 0.6315 | 12.63x | -20% |
| copy_bot | +0 | 200 | 0.05 | 66 | 1.5038 | 30.08x | -21% |
| copy_bot | +3 | 10 | 0.005 | 66 | 0.0509 | 1.02x | -22% |
| copy_bot | +3 | 10 | 0.01 | 66 | 0.0518 | 1.04x | -42% |
| copy_bot | +3 | 10 | 0.02 | 33 | 0.0135 | 0.27x | -77% |
| copy_bot | +3 | 10 | 0.05 | 1 (one-shot) | 0.0380 | 0.76x | -24% |
| copy_bot | +3 | 50 | 0.005 | 66 | 0.1691 | 3.38x | -15% |
| copy_bot | +3 | 50 | 0.01 | 66 | 0.2882 | 5.76x | -18% |
| copy_bot | +3 | 50 | 0.02 | 66 | 0.5264 | 10.53x | -19% |
| copy_bot | +3 | 50 | 0.05 | 66 | 1.2411 | 24.82x | -20% |
| copy_bot | +3 | 200 | 0.005 | 66 | 0.2111 | 4.22x | -16% |
| copy_bot | +3 | 200 | 0.01 | 66 | 0.3722 | 7.44x | -18% |
| copy_bot | +3 | 200 | 0.02 | 66 | 0.6944 | 13.89x | -19% |
| copy_bot | +3 | 200 | 0.05 | 66 | 1.6609 | 33.22x | -20% |
| dip_after_spike | +0 | 10 | 0.005 | 250 | 0.0920 | 1.84x | -27% |
| dip_after_spike | +0 | 10 | 0.01 | 250 | 0.1341 | 2.68x | -39% |
| dip_after_spike | +0 | 10 | 0.02 | 250 | 0.2181 | 4.36x | -51% |
| dip_after_spike | +0 | 10 | 0.05 | 250 | 0.4704 | 9.41x | -61% |
| dip_after_spike | +0 | 50 | 0.005 | 250 | 0.2867 | 5.73x | -18% |
| dip_after_spike | +0 | 50 | 0.01 | 250 | 0.5234 | 10.47x | -19% |
| dip_after_spike | +0 | 50 | 0.02 | 250 | 0.9968 | 19.94x | -22% |
| dip_after_spike | +0 | 50 | 0.05 | 1 (one-shot) | 0.0228 | 0.46x | -54% |
| dip_after_spike | +0 | 200 | 0.005 | 250 | 0.3040 | 6.08x | -33% |
| dip_after_spike | +0 | 200 | 0.01 | 250 | 0.5581 | 11.16x | -35% |
| dip_after_spike | +0 | 200 | 0.02 | 250 | 1.0661 | 21.32x | -36% |
| dip_after_spike | +0 | 200 | 0.05 | 1 (one-shot) | 0.0090 | 0.18x | -82% |
| dip_after_spike | +3 | 10 | 0.005 | 250 | 0.1320 | 2.64x | -15% |
| dip_after_spike | +3 | 10 | 0.01 | 250 | 0.2140 | 4.28x | -23% |
| dip_after_spike | +3 | 10 | 0.02 | 250 | 0.3780 | 7.56x | -31% |
| dip_after_spike | +3 | 10 | 0.05 | 1 (one-shot) | 0.0375 | 0.75x | -25% |
| dip_after_spike | +3 | 50 | 0.005 | 250 | 0.2142 | 4.28x | -28% |
| dip_after_spike | +3 | 50 | 0.01 | 250 | 0.3783 | 7.57x | -31% |
| dip_after_spike | +3 | 50 | 0.02 | 250 | 0.7066 | 14.13x | -32% |
| dip_after_spike | +3 | 50 | 0.05 | 1 (one-shot) | 0.0166 | 0.33x | -67% |
| dip_after_spike | +3 | 200 | 0.005 | 250 | 0.2850 | 5.70x | -37% |
| dip_after_spike | +3 | 200 | 0.01 | 250 | 0.5200 | 10.40x | -40% |
| dip_after_spike | +3 | 200 | 0.02 | 250 | 0.9899 | 19.80x | -42% |
| dip_after_spike | +3 | 200 | 0.05 | 1 (one-shot) | 0.0081 | 0.16x | -84% |
| launch_snipe | +0 | 10 | 0.005 | 217 | 0.0240 | 0.48x | -77% |
| launch_snipe | +0 | 10 | 0.01 | 88 | 0.0091 | 0.18x | -83% |
| launch_snipe | +0 | 10 | 0.02 | 47 | 0.0174 | 0.35x | -69% |
| launch_snipe | +0 | 10 | 0.05 | 1 (one-shot) | 0.0486 | 0.97x | -3% |
| launch_snipe | +0 | 50 | 0.005 | 217 | 0.1331 | 2.66x | -33% |
| launch_snipe | +0 | 50 | 0.01 | 217 | 0.2161 | 4.32x | -49% |
| launch_snipe | +0 | 50 | 0.02 | 217 | 0.3823 | 7.65x | -65% |
| launch_snipe | +0 | 50 | 0.05 | 1 (one-shot) | 0.0493 | 0.99x | -1% |
| launch_snipe | +0 | 200 | 0.005 | 217 | 0.1806 | 3.61x | -36% |
| launch_snipe | +0 | 200 | 0.01 | 217 | 0.3112 | 6.22x | -41% |
| launch_snipe | +0 | 200 | 0.02 | 217 | 0.5724 | 11.45x | -44% |
| launch_snipe | +0 | 200 | 0.05 | 1 (one-shot) | 0.0191 | 0.38x | -62% |
| launch_snipe | +3 | 10 | 0.005 | 172 | 0.0040 | 0.08x | -92% |
| launch_snipe | +3 | 10 | 0.01 | 56 | 0.0094 | 0.19x | -82% |
| launch_snipe | +3 | 10 | 0.02 | 26 | 0.0195 | 0.39x | -65% |
| launch_snipe | +3 | 10 | 0.05 | 1 (one-shot) | 0.0486 | 0.97x | -3% |
| launch_snipe | +3 | 50 | 0.005 | 217 | 0.1232 | 2.46x | -37% |
| launch_snipe | +3 | 50 | 0.01 | 217 | 0.1963 | 3.93x | -55% |
| launch_snipe | +3 | 50 | 0.02 | 217 | 0.3427 | 6.85x | -72% |
| launch_snipe | +3 | 50 | 0.05 | 1 (one-shot) | 0.0493 | 0.99x | -1% |
| launch_snipe | +3 | 200 | 0.005 | 217 | 0.2117 | 4.23x | -29% |
| launch_snipe | +3 | 200 | 0.01 | 217 | 0.3733 | 7.47x | -33% |
| launch_snipe | +3 | 200 | 0.02 | 217 | 0.6967 | 13.93x | -35% |
| launch_snipe | +3 | 200 | 0.05 | 1 (one-shot) | 0.0191 | 0.38x | -62% |
| whale_exit_crumb | +0 | 10 | 0.005 | 474 | 0.0050 | 0.10x | -90% |
| whale_exit_crumb | +0 | 10 | 0.01 | 201 | 0.0099 | 0.20x | -80% |
| whale_exit_crumb | +0 | 10 | 0.02 | 75 | 0.0199 | 0.40x | -60% |
| whale_exit_crumb | +0 | 10 | 0.05 | 1 (one-shot) | 0.0497 | 0.99x | -1% |
| whale_exit_crumb | +0 | 50 | 0.005 | 580 | 0.0048 | 0.10x | -90% |
| whale_exit_crumb | +0 | 50 | 0.01 | 385 | 0.0099 | 0.20x | -80% |
| whale_exit_crumb | +0 | 50 | 0.02 | 156 | 0.0193 | 0.39x | -61% |
| whale_exit_crumb | +0 | 50 | 0.05 | 1 (one-shot) | 0.0496 | 0.99x | -1% |
| whale_exit_crumb | +0 | 200 | 0.005 | 879 | 0.0049 | 0.10x | -93% |
| whale_exit_crumb | +0 | 200 | 0.01 | 695 | 0.0095 | 0.19x | -90% |
| whale_exit_crumb | +0 | 200 | 0.02 | 444 | 0.0194 | 0.39x | -86% |
| whale_exit_crumb | +0 | 200 | 0.05 | 1 (one-shot) | 0.0489 | 0.98x | -2% |
| whale_exit_crumb | +3 | 10 | 0.005 | 979 | 0.0050 | 0.10x | -90% |
| whale_exit_crumb | +3 | 10 | 0.01 | 439 | 0.0098 | 0.20x | -81% |
| whale_exit_crumb | +3 | 10 | 0.02 | 178 | 0.0198 | 0.40x | -61% |
| whale_exit_crumb | +3 | 10 | 0.05 | 1 (one-shot) | 0.0495 | 0.99x | -1% |
| whale_exit_crumb | +3 | 50 | 0.005 | 1,285 | 0.0037 | 0.07x | -93% |
| whale_exit_crumb | +3 | 50 | 0.01 | 584 | 0.0100 | 0.20x | -81% |
| whale_exit_crumb | +3 | 50 | 0.02 | 422 | 0.0199 | 0.40x | -64% |
| whale_exit_crumb | +3 | 50 | 0.05 | 1 (one-shot) | 0.0495 | 0.99x | -1% |
| whale_exit_crumb | +3 | 200 | 0.005 | 1,500 | 0.0308 | 0.62x | -63% |
| whale_exit_crumb | +3 | 200 | 0.01 | 1,500 | 0.0116 | 0.23x | -91% |
| whale_exit_crumb | +3 | 200 | 0.02 | 1,264 | 0.0168 | 0.34x | -91% |
| whale_exit_crumb | +3 | 200 | 0.05 | 1 (one-shot) | 0.0495 | 0.99x | -1% |

## Known biases, stated next to the numbers

- **Hindsight wallet selection.** `copy_bot` and `counter_bot` mirror wallets chosen by c1 from the *whole* tape. A live bot could not know which wallets would end up profitable, so those two are an upper bound. Fixing this needs a split-tape run: pick wallets on the first half, test on the second.
- **Shape of the PnL.** A large `top coin` share means the edge is one coin's move, and a large `trim 1%` collapse means it is one fill's move.
- **Median vs mean.** The median round trip sits near minus the round-trip cost; that is arithmetic, not a finding.
- **Coin shares above 100%.** `top coin` is a share of *total* PnL, so when total PnL is near zero and one coin carries the sample the ratio explodes past 100%. Read it as "this cell's PnL is one coin plus noise", not as a percentage of something real.
- **A +0.5 pp gap floor.** Anything below that is called REJECTED rather than LEAD; a one-basis-point gap is noise dressed as a finding.

_Runtime 2s._
