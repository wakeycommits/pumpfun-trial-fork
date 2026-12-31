# s05 -- speed requirement per edge

Tape: `tape/dec27-5min` · 73,234 tradable prints · 1,555 coins · mayhem-only=False

Measured cadence on this tape: **216 ms per slot** (1,383 slots over 299 s). 'slot+N' below means N x 216 ms of reaction budget.

Impact haircut per leg: 20 bps. Fees: 125 bps/side on curve, 25 bps/side on pumpswap, taken from the tape's realised fee fields.

## Edge half-life

| probe | regime | edge at delay 0 (vs baseline) | half-life | verdict |
|---|---|---|---|---|
| copy_bot | fixed | -0.4% | n/a | never had a positive edge |
| copy_bot | tp50_sl30 | -0.4% | n/a | never had a positive edge |
| counter_bot | fixed | -1.9% | n/a | never had a positive edge |
| counter_bot | tp50_sl30 | -2.0% | n/a | never had a positive edge |
| dip_after_spike | fixed | -0.1% | n/a | never had a positive edge |
| dip_after_spike | tp50_sl30 | -0.1% | n/a | never had a positive edge |
| first_spike | fixed | -2.0% | n/a | never had a positive edge |
| first_spike | tp50_sl30 | -2.0% | n/a | never had a positive edge |
| launch_snipe | fixed | -2.0% | n/a | never had a positive edge |
| launch_snipe | tp50_sl30 | -2.0% | n/a | never had a positive edge |

## Mean edge vs baseline, by delay

Medians sit at minus the round-trip cost almost everywhere, so the median half-life is uninformative for the tail-driven probes. The mean edge is where the fat right tail shows up. A positive mean with a negative median is a lottery, not a consistent edge -- it needs many bets to pay, and it draws down for long stretches.

| probe | regime | +0 | +1 | +2 | +3 | +5 | +12 | +50 |
|---|---|---|---|---|---|---|---|---|
| copy_bot | fixed | +11.1% | +9.0% | +10.2% | +8.5% | +9.1% | +5.8% | +4.7% |
| copy_bot | tp50_sl30 | +4.4% | +1.4% | +5.4% | +5.3% | +6.8% | +3.4% | +3.1% |
| counter_bot | fixed | +6.6% | +7.4% | +6.1% | +7.7% | +8.2% | +5.3% | -0.3% |
| counter_bot | tp50_sl30 | +4.6% | +6.0% | +5.2% | +5.2% | +4.8% | +5.7% | +1.9% |
| dip_after_spike | fixed | +13.8% | +14.5% | +14.6% | +13.6% | +9.5% | +4.4% | -0.1% |
| dip_after_spike | tp50_sl30 | +4.9% | +4.0% | +7.3% | +8.8% | +4.8% | +1.1% | +0.3% |
| first_spike | fixed | +1.8% | +1.1% | +2.5% | +2.9% | +3.1% | +2.5% | -1.0% |
| first_spike | tp50_sl30 | -0.5% | -0.9% | -0.1% | -0.6% | +1.2% | +1.4% | +0.6% |
| launch_snipe | fixed | +1.3% | +1.0% | +1.2% | +1.0% | +2.3% | +4.1% | -1.3% |
| launch_snipe | tp50_sl30 | +1.9% | +1.3% | +0.1% | -0.7% | +0.7% | +4.2% | -1.3% |

## Does anything work at slot+2 / slot+3?

Median net return by delay, fixed-exit regime, best hold per delay. The brief's fallback target is delay 2-3.

| probe | +0 | +1 | +2 | +3 | +5 | +10 |
|---|---|---|---|---|---|---|
| launch_snipe | -2.9% | -2.9% | -2.9% | -2.9% | -2.9% |
| first_spike | -6.1% | -9.3% | -6.2% | -5.8% | -3.6% |
| dip_after_spike | -2.9% | -2.9% | -2.9% | -2.9% | -5.3% |
| copy_bot | -1.3% | -1.7% | -2.5% | -2.5% | -1.9% |
| counter_bot | -2.8% | -2.6% | -2.3% | -2.9% | -2.9% |
| baseline_random | -0.9% | -0.9% | -0.9% | -0.9% | -0.9% |

## Best achievable cell per probe

| probe | regime | delay | hold | n | median | mean | 95% CI | PnL @0.05 SOL |
|---|---|---|---|---|---|---|---|---|
| dip_after_spike | fixed | 1 | 50 | 250 | -8.3% | +20.3% | [+1.3%, +45.8%] | +0.0101 |
| counter_bot | fixed | 5 | 50 | 176 | -2.9% | +12.5% | [+0.5%, +26.3%] | +0.0062 |
| copy_bot | fixed | 0 | 50 | 178 | -2.4% | +12.2% | [+0.3%, +25.8%] | +0.0061 |
| launch_snipe | fixed | 2 | 50 | 217 | -2.9% | +8.5% | [-1.4%, +20.4%] | +0.0043 |
| dip_after_spike | tp50_sl30 | 3 | 20 | 250 | -2.9% | +7.8% | [+2.4%, +13.2%] | +0.0039 |
| copy_bot | tp50_sl30 | 5 | 50 | 178 | -0.8% | +7.4% | [+1.8%, +13.6%] | +0.0037 |
| counter_bot | tp50_sl30 | 12 | 50 | 176 | -2.9% | +6.8% | [+1.0%, +13.1%] | +0.0034 |
| first_spike | fixed | 8 | 50 | 738 | -10.4% | +5.3% | [-1.0%, +12.3%] | +0.0027 |
| launch_snipe | tp50_sl30 | 8 | 50 | 217 | -2.9% | +4.8% | [-0.3%, +10.1%] | +0.0024 |
| first_spike | tp50_sl30 | 5 | 50 | 738 | -19.2% | +1.3% | [-2.3%, +4.6%] | +0.0006 |

## Verdict

- **No probe holds half its edge out to slot+2.** Every rule that showed any advantage at delay 0 lost it inside one slot. Under this fill model there is no low-speed variant of these archetypes on this tape.
- A median return that sits at minus the round-trip cost (-2.9% on the curve) means the rule is a martingale plus fees: it is not losing to adverse selection, it is losing to the fee wall. That is the default state of every rule that does not carry information.

