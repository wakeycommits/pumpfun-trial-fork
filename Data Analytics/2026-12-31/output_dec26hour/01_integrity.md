# s01 -- tape integrity & coverage

Tape: `/tmp/shadow/sample/dec26-random-hour-486086267-486102904.csv.gz`
Tables present: trades
Tables **missing**: trade-detail, launches, events, graduations, liquidity

## 1. Self-consistency

- rows: **249,282** · landed **128,654** · failed **120,628** (48.4% failure rate)
- wall clock: **3599 s** (60.0 min) · slots 486086267–486102904 (16,637 slots)
- slot cadence: 4.62 slots/s
- duplicate (slot,idx,seq) keys: 0 raw / 0 landed
- negative sol/token amounts: 0 · non-positive prices: 0
- price source: {'reserves': 99209} (reserves preferred; trade-amount fallback only where reserves are absent)
- implausible price prints removed by the rolling-median filter: **0** (0.00% of landed)
- prints dropped for sitting in a pool under 1.0 SOL of depth: **29,319**
- price (SOL/token) p0.1%=9.476e-16 p99.9%=1.161e-12
- distinct ts values: 3,600 · largest gap: 1 s
- tx fee: median 1.47e-05 SOL, p99 4.05e-04 SOL · tip median 0.00e+00 SOL
  - interpretation: at a 0.05 SOL order the median tx fee is 2.94 bps of notional. Tx cost is not the binding constraint; the curve fee is.

## 2. Actual scope vs claimed scope

- mayhem rows: **100.0%** of the tape (249,282 of 249,282)
  - this tape is effectively mayhem-only or mayhem-free; treat the flag as constant, not as a variable.
- SOL-paired: 51.6% of rows; tradable (landed+SOL+priceable): **99,209** rows
- venue mix (landed, SOL): {'curve': 99209}
- side mix (landed, SOL): {'buy': 54193, 'sell': 45016}
- distinct: mints 1,451 · pools 0 · wallets **483**
- token-2022 share: 100.0%
- aux `launches`: absent
- aux `graduations`: absent
- aux `events`: absent
- aux `liquidity`: absent
- aux `trade-detail`: absent

## 3. What this tape can and cannot support

- launch rate: no launches table; launch-sniping probes fall back to first-appearance-of-mint, which is a weaker signal.
- landed trade rate: 1654/min · 28/s
- wallets with >=2/5/20/50 landed trades: 380/274/149/99 (of 483)

**Verdict:**

- window is **short** (60.0 min). Any *rate* claimed here is extrapolated from a sample that cannot see the day's regime changes. Per-trade distributions are usable; per-day profitability is not, and s06 refuses to claim it.
- every downstream number is per-trade unless it says otherwise.

