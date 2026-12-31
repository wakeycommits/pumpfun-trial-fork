# s04 -- probe results

Tape: `tape/dec27-5min` · 73,234 tradable trades · 1,555 coins · mayhem-only=False

Fill model: entry at the last printed price at or before `signal_slot + delay`, exit at the last printed price at or before `entry + hold`. Fees are the realised venue fee (125 bps curve / 25 bps pumpswap) per leg, plus a 20 bps adverse-selection haircut per leg.

**The baseline row is the null.** It is a random observed (coin, slot) with the same fill model. A probe that does not beat `baseline_random` is measuring market drift, not an edge.

## Every probe, best configuration per delay

| probe | delay (slots) | hold | n | median | mean | win% | 95% CI of mean | PnL @0.05 SOL | vs baseline |
|---|---|---|---|---|---|---|---|---|---|
| launch_snipe | 0 | 10 | 217 | -2.9% | -2.4% | 29 | [-5.8%, +1.1%] | -0.0012 | -2.0% |
| launch_snipe | 1 | 10 | 217 | -2.9% | -2.9% | 30 | [-6.3%, +0.4%] | -0.0015 | -2.0% |
| launch_snipe | 2 | 10 | 217 | -2.9% | -3.3% | 29 | [-6.5%, -0.2%] | -0.0016 | -2.0% |
| launch_snipe | 3 | 10 | 217 | -2.9% | -3.4% | 27 | [-6.5%, -0.7%] | -0.0017 | -2.0% |
| launch_snipe | 5 | 10 | 217 | -2.9% | -1.4% | 28 | [-4.6%, +1.6%] | -0.0007 | -2.0% |
| launch_snipe | 10 | 10 | 217 | -2.9% | +1.0% | 29 | [-2.9%, +5.1%] | +0.0005 | -2.0% |
| first_spike | 0 | 10 | 738 | -3.4% | -2.6% | 38 | [-5.3%, +0.0%] | -0.0013 | -2.5% |
| first_spike | 1 | 10 | 738 | -3.0% | -1.3% | 39 | [-4.3%, +1.6%] | -0.0006 | -2.1% |
| first_spike | 2 | 10 | 738 | -2.9% | -0.7% | 39 | [-3.4%, +2.0%] | -0.0003 | -2.0% |
| first_spike | 3 | 10 | 738 | -2.9% | -0.7% | 37 | [-3.4%, +1.8%] | -0.0004 | -2.0% |
| first_spike | 5 | 10 | 738 | -2.9% | -1.0% | 38 | [-3.8%, +1.7%] | -0.0005 | -2.0% |
| first_spike | 10 | 10 | 738 | -2.9% | +1.2% | 37 | [-1.7%, +4.2%] | +0.0006 | -2.0% |
| dip_after_spike | 0 | 10 | 250 | -1.1% | +3.4% | 50 | [-1.4%, +8.2%] | +0.0017 | -0.2% |
| dip_after_spike | 1 | 10 | 250 | -2.3% | +5.5% | 47 | [-0.1%, +11.4%] | +0.0028 | -1.4% |
| dip_after_spike | 2 | 10 | 250 | -2.9% | +7.5% | 44 | [+1.8%, +13.1%] | +0.0037 | -2.0% |
| dip_after_spike | 3 | 10 | 250 | -2.9% | +6.6% | 41 | [+1.3%, +12.2%] | +0.0033 | -2.0% |
| dip_after_spike | 5 | 10 | 250 | -2.9% | +6.2% | 43 | [+0.7%, +12.0%] | +0.0031 | -2.0% |
| dip_after_spike | 10 | 10 | 250 | -2.9% | +3.6% | 40 | [-1.5%, +8.7%] | +0.0018 | -2.0% |
| copy_bot | 0 | 10 | 178 | -1.2% | +5.9% | 41 | [+1.0%, +11.1%] | +0.0030 | -0.3% |
| copy_bot | 1 | 10 | 178 | -1.4% | +3.5% | 39 | [-1.1%, +8.6%] | +0.0018 | -0.5% |
| copy_bot | 2 | 10 | 178 | -2.3% | +3.8% | 39 | [-1.0%, +9.2%] | +0.0019 | -1.4% |
| copy_bot | 3 | 10 | 178 | -1.5% | +1.9% | 39 | [-2.7%, +6.7%] | +0.0009 | -0.6% |
| copy_bot | 5 | 10 | 178 | -2.1% | +4.8% | 42 | [-0.1%, +10.0%] | +0.0024 | -1.2% |
| copy_bot | 10 | 10 | 178 | -2.5% | +4.2% | 39 | [-1.7%, +10.5%] | +0.0021 | -1.6% |
| counter_bot | 0 | 10 | 176 | -2.9% | -0.6% | 35 | [-5.2%, +4.2%] | -0.0003 | -2.0% |
| counter_bot | 1 | 10 | 176 | -2.9% | +0.5% | 37 | [-4.2%, +5.4%] | +0.0002 | -2.0% |
| counter_bot | 2 | 10 | 176 | -2.9% | -0.3% | 35 | [-5.4%, +4.9%] | -0.0001 | -2.0% |
| counter_bot | 3 | 10 | 176 | -2.8% | +0.4% | 39 | [-5.0%, +5.7%] | +0.0002 | -1.9% |
| counter_bot | 5 | 10 | 176 | -2.9% | +0.9% | 36 | [-4.3%, +5.7%] | +0.0004 | -2.0% |
| counter_bot | 10 | 10 | 176 | -2.9% | +3.4% | 38 | [-1.5%, +8.6%] | +0.0017 | -2.0% |
| whale_exit_crumb | 0 | 10 | 1500 | -1.0% | -2.1% | 11 | [-2.3%, -1.8%] | -0.0010 | -0.1% |
| whale_exit_crumb | 1 | 200 | 1500 | -0.9% | -0.6% | 26 | [-1.2%, -0.1%] | -0.0003 | -0.0% |
| whale_exit_crumb | 2 | 200 | 1500 | -0.8% | -0.3% | 29 | [-0.8%, +0.3%] | -0.0001 | +0.1% |
| whale_exit_crumb | 3 | 200 | 1500 | -0.7% | -0.2% | 30 | [-0.7%, +0.3%] | -0.0001 | +0.2% |
| whale_exit_crumb | 5 | 200 | 1500 | -0.8% | -0.1% | 28 | [-0.7%, +0.4%] | -0.0001 | +0.1% |
| whale_exit_crumb | 10 | 200 | 1500 | -0.7% | -0.3% | 28 | [-0.8%, +0.2%] | -0.0002 | +0.2% |
| graduation_drift | - | - | 0 | no fills | - | - | - | - | - |
| baseline_random | 0 | 200 | 1500 | -0.9% | +1.6% | 34 | [-1.7%, +5.0%] | +0.0008 | +0.0% |
| baseline_random | 1 | 200 | 1500 | -0.9% | +1.6% | 34 | [-1.7%, +5.0%] | +0.0008 | +0.0% |
| baseline_random | 2 | 200 | 1500 | -0.9% | +1.5% | 34 | [-1.8%, +5.3%] | +0.0008 | +0.0% |
| baseline_random | 3 | 200 | 1500 | -0.9% | +1.9% | 34 | [-1.6%, +5.8%] | +0.0009 | +0.0% |
| baseline_random | 5 | 200 | 1500 | -0.9% | +1.5% | 35 | [-1.6%, +5.1%] | +0.0008 | +0.0% |
| baseline_random | 10 | 200 | 1500 | -0.9% | +0.7% | 34 | [-2.3%, +3.9%] | +0.0003 | +0.0% |

## Verdicts

Baseline median return: **-0.9%**. Anything at or below that is the tape's background noise.

- **No probe clears the baseline with a confidence interval excluded from zero.** On this tape, under this fill model, none of the archetypes transfers to a new participant at any tested delay. That is a real result, not a bug, and s06 is where it gets challenged.

## Reading the delay axis

The brief asks whether any strategy is *not* speed dependent, and if not, whether slot+2/+3 survives. The delay axis answers that directly: a probe whose median holds up from delay 0 through delay 10 is not a latency play; one that collapses between delay 0 and delay 2 is.

