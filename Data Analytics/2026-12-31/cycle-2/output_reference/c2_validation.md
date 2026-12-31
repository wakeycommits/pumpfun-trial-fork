# c2_validation -- cycle 2 vs cycle 1 on the same five-minute tape

Cycle 1 source: `/home/user/pumpfun-trial-fork/Data Analytics/2026-12-31/cycle-2/../output/04_probes.csv`  
Cycle 2 source: `/tmp/cyc2run/c2_probes_gaps.csv`  
Tolerance for 'identical' probes: 1e-09 relative on the mean, plus an exact row-count match.

## Verdict: **PASS**

- cells matching cycle 1 exactly: **60**
- cells expected to shift, with a stated mechanism: **45**
- unexplained cells: **0**
- FIFO equivalence gate (c1_validate): **True**

## Cells that reproduce cycle 1

| probe | delay | hold | n (1) | mean (1) | n (2) | mean (2) | rel diff |
|---|---|---|---|---|---|---|---|
| baseline_random | +0 | 10 | 1,500 | -0.9% | 1,500 | -0.9% | 0.0e+00 |
| baseline_random | +0 | 50 | 1,500 | -0.2% | 1,500 | -0.2% | 0.0e+00 |
| baseline_random | +0 | 200 | 1,500 | +1.6% | 1,500 | +1.6% | 0.0e+00 |
| baseline_random | +1 | 10 | 1,500 | -0.9% | 1,500 | -0.9% | 0.0e+00 |
| baseline_random | +1 | 50 | 1,500 | -0.3% | 1,500 | -0.3% | 0.0e+00 |
| baseline_random | +1 | 200 | 1,500 | +1.6% | 1,500 | +1.6% | 0.0e+00 |
| baseline_random | +2 | 10 | 1,500 | -1.1% | 1,500 | -1.1% | 0.0e+00 |
| baseline_random | +2 | 50 | 1,500 | -0.1% | 1,500 | -0.1% | 0.0e+00 |
| baseline_random | +2 | 200 | 1,500 | +1.5% | 1,500 | +1.5% | 0.0e+00 |
| baseline_random | +3 | 10 | 1,500 | -1.1% | 1,500 | -1.1% | 0.0e+00 |
| baseline_random | +3 | 50 | 1,500 | -0.5% | 1,500 | -0.5% | 0.0e+00 |
| baseline_random | +3 | 200 | 1,500 | +1.9% | 1,500 | +1.9% | 0.0e+00 |
| baseline_random | +5 | 10 | 1,500 | -1.4% | 1,500 | -1.4% | 0.0e+00 |
| baseline_random | +5 | 50 | 1,500 | -0.6% | 1,500 | -0.6% | 0.0e+00 |
| baseline_random | +5 | 200 | 1,500 | +1.5% | 1,500 | +1.5% | 0.0e+00 |
| dip_after_spike | +0 | 10 | 250 | +3.4% | 250 | +3.4% | 0.0e+00 |
| dip_after_spike | +0 | 50 | 250 | +18.9% | 250 | +18.9% | 0.0e+00 |
| dip_after_spike | +0 | 200 | 250 | +20.3% | 250 | +20.3% | 0.0e+00 |
| dip_after_spike | +1 | 10 | 250 | +5.5% | 250 | +5.5% | 0.0e+00 |
| dip_after_spike | +1 | 50 | 250 | +20.3% | 250 | +20.3% | 0.0e+00 |
| dip_after_spike | +1 | 200 | 250 | +19.2% | 250 | +19.2% | 0.0e+00 |
| dip_after_spike | +2 | 10 | 250 | +7.5% | 250 | +7.5% | 0.0e+00 |
| dip_after_spike | +2 | 50 | 250 | +14.6% | 250 | +14.6% | 0.0e+00 |
| dip_after_spike | +2 | 200 | 250 | +16.9% | 250 | +16.9% | 0.0e+00 |
| dip_after_spike | +3 | 10 | 250 | +6.6% | 250 | +6.6% | 0.0e+00 |
| dip_after_spike | +3 | 50 | 250 | +13.1% | 250 | +13.1% | 0.0e+00 |
| dip_after_spike | +3 | 200 | 250 | +18.8% | 250 | +18.8% | 0.0e+00 |
| dip_after_spike | +5 | 10 | 250 | +6.2% | 250 | +6.2% | 0.0e+00 |
| dip_after_spike | +5 | 50 | 250 | +9.0% | 250 | +9.0% | 0.0e+00 |
| dip_after_spike | +5 | 200 | 250 | +15.5% | 250 | +15.5% | 0.0e+00 |
| first_spike | +0 | 10 | 738 | -2.6% | 738 | -2.6% | 0.0e+00 |
| first_spike | +0 | 50 | 738 | +5.0% | 738 | +5.0% | 0.0e+00 |
| first_spike | +0 | 200 | 738 | +4.7% | 738 | +4.7% | 0.0e+00 |
| first_spike | +1 | 10 | 738 | -1.3% | 738 | -1.3% | 0.0e+00 |
| first_spike | +1 | 50 | 738 | +4.6% | 738 | +4.6% | 0.0e+00 |
| first_spike | +1 | 200 | 738 | +5.0% | 738 | +5.0% | 0.0e+00 |
| first_spike | +2 | 10 | 738 | -0.7% | 738 | -0.7% | 0.0e+00 |
| first_spike | +2 | 50 | 738 | +4.8% | 738 | +4.8% | 0.0e+00 |
| first_spike | +2 | 200 | 738 | +5.0% | 738 | +5.0% | 0.0e+00 |
| first_spike | +3 | 10 | 738 | -0.7% | 738 | -0.7% | 0.0e+00 |
| first_spike | +3 | 50 | 738 | +4.7% | 738 | +4.7% | 0.0e+00 |
| first_spike | +3 | 200 | 738 | +3.9% | 738 | +3.9% | 0.0e+00 |
| first_spike | +5 | 10 | 738 | -1.0% | 738 | -1.0% | 0.0e+00 |
| first_spike | +5 | 50 | 738 | +4.2% | 738 | +4.2% | 0.0e+00 |
| first_spike | +5 | 200 | 738 | +3.8% | 738 | +3.8% | 0.0e+00 |
| launch_snipe | +0 | 10 | 217 | -2.4% | 217 | -2.4% | 0.0e+00 |
| launch_snipe | +0 | 50 | 217 | +7.7% | 217 | +7.7% | 0.0e+00 |
| launch_snipe | +0 | 200 | 217 | +12.0% | 217 | +12.0% | 0.0e+00 |
| launch_snipe | +1 | 10 | 217 | -2.9% | 217 | -2.9% | 0.0e+00 |
| launch_snipe | +1 | 50 | 217 | +6.7% | 217 | +6.7% | 0.0e+00 |
| launch_snipe | +1 | 200 | 217 | +11.8% | 217 | +11.8% | 0.0e+00 |
| launch_snipe | +2 | 10 | 217 | -3.3% | 217 | -3.3% | 0.0e+00 |
| launch_snipe | +2 | 50 | 217 | +8.5% | 217 | +8.5% | 0.0e+00 |
| launch_snipe | +2 | 200 | 217 | +13.4% | 217 | +13.4% | 0.0e+00 |
| launch_snipe | +3 | 10 | 217 | -3.4% | 217 | -3.4% | 0.0e+00 |
| launch_snipe | +3 | 50 | 217 | +6.7% | 217 | +6.7% | 0.0e+00 |
| launch_snipe | +3 | 200 | 217 | +14.9% | 217 | +14.9% | 0.0e+00 |
| launch_snipe | +5 | 10 | 217 | -1.4% | 217 | -1.4% | 0.0e+00 |
| launch_snipe | +5 | 50 | 217 | +7.8% | 217 | +7.8% | 0.0e+00 |
| launch_snipe | +5 | 200 | 217 | +16.2% | 217 | +16.2% | 0.0e+00 |

## Cells that are expected to move, and why

| probe | mechanism |
|---|---|
| copy_bot | mirror wallets re-selected from c1's one-row-per-sell wallet table (n 178->66, mean +6.5%->+27.5%) |
| counter_bot | mirror wallets re-selected from c1's one-row-per-sell wallet table (n 176->48, mean +1.4%->+0.8%) |
| whale_exit_crumb | built per block with rt=None: no closed-round-trip leg (n 1,500->1,500, mean -0.9%->-1.0%) |

