# s01 -- tape integrity & coverage

Tape: `tape/dec27-5min`
Tables present: trades, launches, events, graduations, liquidity
Tables **missing**: trade-detail

## 1. Self-consistency

- rows: **134,877** · landed **79,651** · failed **55,226** (40.9% failure rate)
- wall clock: **299 s** (5.0 min) · slots 486736023–486737406 (1,383 slots)
- slot cadence: 4.63 slots/s
- duplicate (slot,idx,seq) keys: 0 raw / 0 landed
- negative sol/token amounts: 0 · non-positive prices: 0
- price source: {'reserves': 73234} (reserves preferred; trade-amount fallback only where reserves are absent)
- implausible price prints removed by the rolling-median filter: **30** (0.04% of landed)
- prints dropped for sitting in a pool under 1.0 SOL of depth: **2,910**
- price (SOL/token) p0.1%=2.919e-16 p99.9%=6.743e-08
- distinct ts values: 300 · largest gap: 1 s
- tx fee: median 5.01e-06 SOL, p99 1.05e-03 SOL · tip median 0.00e+00 SOL
  - interpretation: at a 0.05 SOL order the median tx fee is 1.00 bps of notional. Tx cost is not the binding constraint; the curve fee is.

## 2. Actual scope vs claimed scope

- mayhem rows: **11.6%** of the tape (15,680 of 134,877)
  - **this tape is NOT mayhem-filtered.** It is an all-coins slice, so mayhem-specific conclusions need the `mayhem` flag as a filter and inherit the smaller sample that implies.
- SOL-paired: 68.4% of rows; tradable (landed+SOL+priceable): **73,234** rows
- venue mix (landed, SOL): {'pumpswap': 54725, 'curve': 18509}
- side mix (landed, SOL): {'buy': 43028, 'sell': 30206}
- distinct: mints 1,555 · pools 914 · wallets **22,569**
- token-2022 share: 88.0%
- aux `launches`: 234 rows
- aux `graduations`: 5 rows
- aux `events`: 518 rows
- aux `liquidity`: 233 rows
- aux `trade-detail`: absent

## 3. What this tape can and cannot support

- launch rate: 47.0 new coins/min
- landed trade rate: 14696/min · 245/s
- wallets with >=2/5/20/50 landed trades: 8128/1807/364/118 (of 22,569)

**Verdict:**

- window is **short** (5.0 min). Any *rate* claimed here is extrapolated from a sample that cannot see the day's regime changes. Per-trade distributions are usable; per-day profitability is not, and s06 refuses to claim it.
- every downstream number is per-trade unless it says otherwise.

