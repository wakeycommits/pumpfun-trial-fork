# s05 -- speed requirement per edge

Tape: `/tmp/shadow/sample/dec26-random-hour-486086267-486102904.csv.gz` · 99,209 tradable prints · 1,451 coins · mayhem-only=False

Measured cadence on this tape: **216 ms per slot** (16,637 slots over 3599 s). 'slot+N' below means N x 216 ms of reaction budget.

Impact haircut per leg: 20 bps. Fees: 125 bps/side on curve, 25 bps/side on pumpswap, taken from the tape's realised fee fields.

## Edge half-life

| probe | regime | edge at delay 0 (vs baseline) | half-life | verdict |
|---|---|---|---|---|
| copy_bot | fixed | +0.0% | n/a | median edge indistinguishable from noise |
| copy_bot | tp50_sl30 | +0.0% | n/a | median edge indistinguishable from noise |
| counter_bot | fixed | +0.0% | n/a | never had a positive edge |
| counter_bot | tp50_sl30 | +0.0% | n/a | never had a positive edge |
| dip_after_spike | fixed | -0.1% | n/a | never had a positive edge |
| dip_after_spike | tp50_sl30 | -0.0% | n/a | never had a positive edge |
| first_spike | fixed | +0.0% | n/a | never had a positive edge |
| first_spike | tp50_sl30 | +0.0% | n/a | never had a positive edge |
| launch_snipe | fixed | +0.0% | n/a | median edge indistinguishable from noise |
| launch_snipe | tp50_sl30 | +0.0% | n/a | median edge indistinguishable from noise |

## Mean edge vs baseline, by delay

Medians sit at minus the round-trip cost almost everywhere, so the median half-life is uninformative for the tail-driven probes. The mean edge is where the fat right tail shows up. A positive mean with a negative median is a lottery, not a consistent edge -- it needs many bets to pay, and it draws down for long stretches.

| probe | regime | +0 | +1 | +2 | +3 | +5 | +12 | +50 |
|---|---|---|---|---|---|---|---|---|
| copy_bot | fixed | +3.8% | +5.0% | +4.1% | +5.8% | +6.2% | +12.5% | -4.8% |
| copy_bot | tp50_sl30 | +5.3% | +7.8% | +5.8% | +7.0% | +5.7% | +7.6% | +0.6% |
| counter_bot | fixed | -1.2% | -0.4% | +0.1% | +1.7% | +0.9% | +0.8% | -3.3% |
| counter_bot | tp50_sl30 | +1.2% | +2.1% | +1.1% | +2.6% | +0.5% | -0.4% | +1.5% |
| dip_after_spike | fixed | -1.0% | -1.8% | -0.1% | +0.4% | +3.2% | +2.4% | +0.4% |
| dip_after_spike | tp50_sl30 | +1.1% | -0.6% | +1.4% | +2.4% | +3.7% | +2.8% | +2.0% |
| first_spike | fixed | +0.4% | +0.1% | +0.0% | -0.6% | -1.9% | +1.5% | -0.2% |
| first_spike | tp50_sl30 | +0.1% | -0.2% | -1.4% | -1.6% | -1.1% | +0.5% | -0.2% |
| launch_snipe | fixed | -1.4% | -1.2% | -0.8% | +0.1% | -1.9% | -1.2% | -2.9% |
| launch_snipe | tp50_sl30 | +0.4% | +0.6% | +0.5% | +0.7% | +0.7% | +0.7% | -1.0% |

## Does anything work at slot+2 / slot+3?

Median net return by delay, fixed-exit regime, best hold per delay. The brief's fallback target is delay 2-3.

| probe | +0 | +1 | +2 | +3 | +5 | +10 |
|---|---|---|---|---|---|---|
| launch_snipe | -2.9% | -2.9% | -2.9% | -2.9% | -2.9% |
| first_spike | -12.8% | -12.3% | -12.4% | -13.2% | -10.4% |
| dip_after_spike | -14.5% | -12.9% | -13.6% | -15.6% | -10.3% |
| copy_bot | -2.9% | -2.9% | -2.9% | -2.9% | -2.9% |
| counter_bot | -2.9% | -2.9% | -2.9% | -2.9% | -2.9% |
| baseline_random | -3.9% | -4.1% | -2.9% | -3.7% | -3.2% |

## Best achievable cell per probe

| probe | regime | delay | hold | n | median | mean | 95% CI | PnL @0.05 SOL |
|---|---|---|---|---|---|---|---|---|
| copy_bot | fixed | 1 | 50 | 345 | -4.9% | +20.5% | [+7.0%, +36.5%] | +0.0103 |
| copy_bot | tp50_sl30 | 1 | 50 | 345 | +2.2% | +10.8% | [+5.7%, +15.6%] | +0.0054 |
| dip_after_spike | fixed | 50 | 50 | 609 | -2.9% | +7.1% | [-5.7%, +28.9%] | +0.0035 |
| counter_bot | fixed | 20 | 20 | 233 | -2.9% | +4.6% | [-3.0%, +13.1%] | +0.0023 |
| counter_bot | tp50_sl30 | 1 | 50 | 233 | -2.9% | +4.2% | [-1.0%, +9.5%] | +0.0021 |
| first_spike | fixed | 0 | 50 | 1500 | -28.9% | +4.0% | [-7.9%, +20.3%] | +0.0020 |
| dip_after_spike | tp50_sl30 | 4 | 50 | 609 | -17.5% | +3.8% | [-0.3%, +8.1%] | +0.0019 |
| launch_snipe | tp50_sl30 | 3 | 50 | 1451 | -4.0% | +1.1% | [-1.2%, +3.3%] | +0.0006 |
| launch_snipe | fixed | 2 | 20 | 1451 | -2.9% | -0.1% | [-2.4%, +2.2%] | -0.0001 |
| first_spike | tp50_sl30 | 0 | 20 | 1500 | -12.0% | -0.4% | [-2.7%, +1.8%] | -0.0002 |

## Verdict

- **No probe holds half its edge out to slot+2.** Every rule that showed any advantage at delay 0 lost it inside one slot. Under this fill model there is no low-speed variant of these archetypes on this tape.
- A median return that sits at minus the round-trip cost (-2.9% on the curve) means the rule is a martingale plus fees: it is not losing to adverse selection, it is losing to the fee wall. That is the default state of every rule that does not carry information.

