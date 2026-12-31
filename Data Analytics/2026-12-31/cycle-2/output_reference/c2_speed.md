# c2_speed -- does the edge survive a slow bot?

Tape: `/home/user/pumpfun-trial-fork/Data Analytics/2026-12-31/tape/dec27-5min`, 73,234 tradable rows, 1 block(s) of 20,000 slots

Measured slot rate on this tape: **216 ms/slot** (1,383 slots over 299s). So slot+2 is about 432 ms and slot+3 about 649 ms of reaction time.

| probe | hold | delay -> gap | slope/slot | slowest delay still positive | stability at that delay |
|---|---|---|---|---|---|
| copy_bot | 10 | +0:+2.1% +1:+1.3% +2:-0.4% +3:+1.8% +4:+2.4% +5:+8.7% +6:+9.2% | +1.39 pp/slot | +6 | 1.00 |
| copy_bot | 50 | +0:+18.3% +1:+21.4% +2:+24.5% +3:+24.0% +4:+20.2% +5:+34.9% +6:+46.5% | +3.84 pp/slot | +6 | 1.00 |
| dip_after_spike | 10 | +0:+5.7% +1:+9.2% +2:+10.7% +3:+10.1% +4:+9.9% +5:+7.9% +6:+4.6% | -0.23 pp/slot | +6 | 1.00 |
| dip_after_spike | 50 | +0:+26.4% +1:+26.2% +2:+18.2% +3:+17.4% +4:+13.3% +5:+10.6% +6:+10.9% | -2.95 pp/slot | +6 | 1.00 |
| launch_snipe | 10 | +0:-0.0% +1:-0.8% +2:-1.3% +3:-3.1% +4:-1.9% +5:-2.0% +6:-1.7% | -0.29 pp/slot | none | n/a |
| launch_snipe | 50 | +0:+1.3% +1:+0.4% +2:+0.9% +3:-1.8% +4:-0.7% +5:-2.1% +6:-2.6% | -0.65 pp/slot | +2 | 1.00 |
| whale_exit_crumb | 10 | +0:-1.3% +1:-0.6% +2:-0.2% +3:+0.0% +4:+0.1% +5:+0.3% +6:+0.2% | +0.23 pp/slot | +6 | 1.00 |
| whale_exit_crumb | 50 | +0:-1.1% +1:-0.4% +2:+0.1% +3:+0.1% +4:+0.1% +5:+0.2% +6:+0.1% | +0.17 pp/slot | +6 | 1.00 |

## Reading the slopes

- `copy_bot` hold 10: **not a race**: the gap *widens* by 7.2 pp out to slot +6, so reaction latency is not what pays this edge
- `copy_bot` hold 50: **not a race**: the gap *widens* by 28.2 pp out to slot +6, so reaction latency is not what pays this edge
- `dip_after_spike` hold 10: mild decay (1.1 pp over 6 slots) -- tolerates a slow bot
- `dip_after_spike` hold 50: **a race**: the gap falls 15.5 pp by slot +6, i.e. 2.95 pp per slot
- `launch_snipe` hold 10: no edge at slot+0 either -- nothing to be fast about
- `launch_snipe` hold 50: mild decay (3.9 pp over 6 slots) -- tolerates a slow bot
- `whale_exit_crumb` hold 10: no edge at slot+0 either -- nothing to be fast about
- `whale_exit_crumb` hold 50: no edge at slot+0 either -- nothing to be fast about

A flat gap curve does **not** mean the strategy is easy. In cycle 1 the same flatness showed up while the per-trade dispersion stayed enormous: the edge was paid by volatility, not by arriving first. `c2_logic` is where that distinction gets tested.

_Runtime 2s._
