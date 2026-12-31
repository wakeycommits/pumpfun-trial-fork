# s04 -- probe results

Tape: `/tmp/shadow/sample/dec26-random-hour-486086267-486102904.csv.gz` · 99,209 tradable trades · 1,451 coins · mayhem-only=False

Fill model: entry at the last printed price at or before `signal_slot + delay`, exit at the last printed price at or before `entry + hold`. Fees are the realised venue fee (125 bps curve / 25 bps pumpswap) per leg, plus a 20 bps adverse-selection haircut per leg.

**The baseline row is the null.** It is a random observed (coin, slot) with the same fill model. A probe that does not beat `baseline_random` is measuring market drift, not an edge.

## Every probe, best configuration per delay

| probe | delay (slots) | hold | n | median | mean | win% | 95% CI of mean | PnL @0.05 SOL | vs baseline |
|---|---|---|---|---|---|---|---|---|---|
| launch_snipe | 0 | 10 | 1451 | -2.9% | -0.3% | 37 | [-1.8%, +1.4%] | -0.0001 | +9.9% |
| launch_snipe | 1 | 10 | 1451 | -2.9% | -0.3% | 38 | [-1.9%, +1.5%] | -0.0001 | +9.9% |
| launch_snipe | 2 | 10 | 1451 | -2.9% | -0.1% | 37 | [-1.8%, +1.7%] | -0.0000 | +9.9% |
| launch_snipe | 3 | 10 | 1451 | -2.9% | -0.0% | 36 | [-1.8%, +1.7%] | -0.0000 | +9.9% |
| launch_snipe | 5 | 10 | 1451 | -2.9% | -0.5% | 36 | [-2.3%, +1.3%] | -0.0003 | +9.9% |
| launch_snipe | 10 | 10 | 1451 | -2.9% | -2.0% | 34 | [-3.7%, -0.3%] | -0.0010 | +9.9% |
| first_spike | 0 | 10 | 1500 | -4.7% | -1.8% | 38 | [-4.2%, +0.8%] | -0.0009 | +8.0% |
| first_spike | 1 | 10 | 1500 | -5.7% | -2.0% | 38 | [-4.3%, +0.3%] | -0.0010 | +7.0% |
| first_spike | 2 | 10 | 1500 | -5.1% | -1.2% | 38 | [-3.8%, +1.4%] | -0.0006 | +7.7% |
| first_spike | 3 | 10 | 1500 | -4.3% | -1.4% | 37 | [-4.0%, +1.3%] | -0.0007 | +8.4% |
| first_spike | 5 | 10 | 1500 | -4.0% | -1.8% | 36 | [-4.2%, +0.6%] | -0.0009 | +8.7% |
| first_spike | 10 | 10 | 1500 | -2.9% | -1.2% | 35 | [-3.6%, +1.2%] | -0.0006 | +9.9% |
| dip_after_spike | 0 | 10 | 609 | -6.4% | +1.0% | 39 | [-3.8%, +5.7%] | +0.0005 | +6.3% |
| dip_after_spike | 1 | 10 | 609 | -9.9% | -0.7% | 38 | [-5.5%, +3.9%] | -0.0004 | +2.8% |
| dip_after_spike | 2 | 10 | 609 | -8.6% | +0.5% | 38 | [-4.0%, +4.9%] | +0.0002 | +4.2% |
| dip_after_spike | 3 | 10 | 609 | -7.3% | +0.6% | 36 | [-3.6%, +5.0%] | +0.0003 | +5.5% |
| dip_after_spike | 5 | 10 | 609 | -4.3% | +2.4% | 37 | [-2.0%, +6.9%] | +0.0012 | +8.5% |
| dip_after_spike | 10 | 10 | 609 | -2.9% | +1.6% | 38 | [-2.9%, +6.3%] | +0.0008 | +9.9% |
| copy_bot | 0 | 10 | 345 | -2.9% | +2.3% | 44 | [-1.7%, +6.7%] | +0.0011 | +9.9% |
| copy_bot | 1 | 10 | 345 | -2.9% | +2.9% | 42 | [-1.3%, +7.3%] | +0.0014 | +9.9% |
| copy_bot | 2 | 10 | 345 | -2.9% | +2.7% | 41 | [-1.6%, +7.4%] | +0.0013 | +9.9% |
| copy_bot | 3 | 10 | 345 | -2.9% | +3.9% | 42 | [-0.5%, +8.8%] | +0.0020 | +9.9% |
| copy_bot | 5 | 10 | 345 | -2.9% | +2.7% | 39 | [-2.2%, +8.1%] | +0.0013 | +9.9% |
| copy_bot | 10 | 10 | 345 | -2.9% | +3.3% | 40 | [-1.6%, +8.9%] | +0.0016 | +9.9% |
| counter_bot | 0 | 10 | 233 | -2.9% | -1.5% | 26 | [-6.4%, +3.9%] | -0.0008 | +9.9% |
| counter_bot | 1 | 10 | 233 | -2.9% | +0.7% | 31 | [-4.0%, +6.1%] | +0.0003 | +9.9% |
| counter_bot | 2 | 10 | 233 | -2.9% | +1.2% | 31 | [-3.5%, +6.6%] | +0.0006 | +9.9% |
| counter_bot | 3 | 10 | 233 | -2.9% | -0.5% | 32 | [-4.5%, +3.5%] | -0.0002 | +9.9% |
| counter_bot | 5 | 10 | 233 | -2.9% | -0.5% | 32 | [-4.8%, +4.1%] | -0.0003 | +9.9% |
| counter_bot | 10 | 10 | 233 | -2.9% | -1.1% | 32 | [-4.8%, +3.2%] | -0.0005 | +9.9% |
| whale_exit_crumb | 0 | 10 | 53 | -2.9% | -5.0% | 21 | [-11.7%, +1.6%] | -0.0025 | +9.9% |
| whale_exit_crumb | 1 | 10 | 53 | -2.9% | -6.0% | 21 | [-12.2%, -0.3%] | -0.0030 | +9.9% |
| whale_exit_crumb | 2 | 10 | 53 | -2.9% | -7.0% | 21 | [-13.6%, -0.3%] | -0.0035 | +9.9% |
| whale_exit_crumb | 3 | 10 | 53 | -2.9% | -6.4% | 17 | [-13.0%, +0.7%] | -0.0032 | +9.9% |
| whale_exit_crumb | 5 | 10 | 53 | -2.9% | -1.0% | 19 | [-8.4%, +8.3%] | -0.0005 | +9.9% |
| whale_exit_crumb | 10 | 10 | 53 | -2.9% | -7.6% | 13 | [-16.1%, +1.8%] | -0.0038 | +9.9% |
| baseline_random | 0 | 10 | 1500 | -2.9% | -1.1% | 37 | [-2.9%, +0.8%] | -0.0006 | +9.9% |
| baseline_random | 1 | 10 | 1500 | -2.9% | -0.9% | 37 | [-2.8%, +1.0%] | -0.0005 | +9.9% |
| baseline_random | 2 | 10 | 1500 | -2.9% | +0.1% | 38 | [-1.9%, +2.0%] | +0.0000 | +9.9% |
| baseline_random | 3 | 10 | 1500 | -2.9% | -0.5% | 38 | [-2.5%, +1.5%] | -0.0003 | +9.9% |
| baseline_random | 5 | 10 | 1500 | -2.9% | -0.4% | 37 | [-2.3%, +1.5%] | -0.0002 | +9.9% |
| baseline_random | 10 | 10 | 1500 | -2.9% | -1.5% | 35 | [-3.3%, +0.4%] | -0.0007 | +9.9% |

## Verdicts

Baseline median return: **-12.7%**. Anything at or below that is the tape's background noise.

- **No probe clears the baseline with a confidence interval excluded from zero.** On this tape, under this fill model, none of the archetypes transfers to a new participant at any tested delay. That is a real result, not a bug, and s06 is where it gets challenged.

## Reading the delay axis

The brief asks whether any strategy is *not* speed dependent, and if not, whether slot+2/+3 survives. The delay axis answers that directly: a probe whose median holds up from delay 0 through delay 10 is not a latency play; one that collapses between delay 0 and delay 2 is.

