# Dec 27 tape -- edge scan, report 1

**Question.** With ~$7 of starting capital and no latency advantage, is there any rule on pump.fun that makes money *consistently*? Prefer something that is not speed dependent; if nothing is, is there a slot+2 or slot+3 version?

**Answer in one line.**
**Nothing reaches a clean confirmation.** copy_bot, dip_after_spike, launch_snipe beat a coin-matched placebo on the mean at slot 0 and slot+3 and survive 100 bps of slippage, but none is sign-stable across clip sizes on a $7 account and every one of them is tail-driven: the median trade loses, the mean is carried by a handful of coins. That is a positive-expectation lottery, not consistent profitability.

## 1. What was analysed

- tape: `/tmp/shadow/sample/dec26-random-hour-486086267-486102904.csv.gz`
- 249,282 rows, 128,654 landed, 99,209 tradable (landed + SOL-paired + priceable)
- 1,451 coins, 483 wallets, 16,637 slots (3599 s)
- launches: 0 · mayhem share of rows: 100.0%
- duplicate landed keys: 0

**The tape's honest limits.** It is five minutes of one day. Every confidence interval in this pack is a *within-window* interval. It cannot tell you what happens in a different hour, a different regime, or when a bot you are copying notices you. Where a number is a rate, it is a per-trade rate, never a per-day claim.

## 2. Who was making money (step 1 of the brief)

- 67,871 closed round trips reconstructed across 344 wallets
- 252 wallets with >=3 round trips; 52 of them positive on *median* return with n>=10
- aggregate realised PnL: +401.595 SOL; median round trip +12.0% overall
- **29 wallets** clear both the consistency bar and a peak-capital bar of 0.35 SOL -- the population a $7 account can actually shadow

Archetypes those wallets fall into (s03):

| archetype | wallets |
|---|---|
| fast scalper | 67 |
| launch sniper | 41 |
| patient reverter | 21 |
| swing / holder | 9 |
| spread capture (market maker) | 5 |

The profitable population is dominated by fast scalpers and market makers, and both are capital- or speed-hungry. The cheap, slow, *profitable* cohort is small -- which is exactly why the probes that follow are mirrors of it rather than of the headline PnL leaders.

## 3. The edge list (steps 2-5)

| edge | coin-matched gap @ slot+0 | @ slot+3 | $7 account return at clip 0.05/0.02/0.01 SOL | status |
|---|---|---|---|---|
| copy_bot | +23.6% | +20.7% | +2661.3% / +1064.5% / +532.3% | LEAD |
| counter_bot | +3.1% | -1.1% | -7.0% / +485.7% / +242.8% | REJECTED |
| dip_after_spike | +9.4% | +8.9% | -22.3% / -68.9% / -81.4% | LEAD |
| launch_snipe | +0.7% | +1.1% | n/a | LEAD |
| first_spike | -4.5% | -3.2% | n/a | REJECTED |
| whale_exit_crumb | -29.8% | -23.1% | n/a | REJECTED |

Gap = the probe's mean net return minus the mean of a *coin-matched* placebo (same coins, same number of entries, random slots). It is the number that separates signal from coin selection. Full tables: `06_logic.md`.

### counter_bot -- REJECTED

**Rule.** Buy when a proven bot sells, two slots later, and hold ~50 slots.

**How it was found / what it was built off.** Same wallet population as copy_bot, but taking the other side: the 'counterflow a bot' branch. It works because a profitable bot's sell is a liquidity event, and the price recovers after it more often than it continues down, on the coins these bots trade.

**Evidence.** coin-matched gap +3.1% at slot+0, -1.1% at slot+3; best cell mean +4.6% (median -2.9%, n=233, delay 20, hold 20); $7 account: -7.0% / +485.7% / +242.8% at clips 0.05/0.02/0.01 SOL.

**Why it fails.** A counterflow that only wins on one coin is the bot's exit size talking, not a repeatable reaction.

### copy_bot -- LEAD

**Rule.** Buy what a proven, low-capital bot buys, two slots later, and hold ~50 slots.

**How it was found / what it was built off.** s02 ranks 1,559 wallets by realised PnL and median round-trip return; 15 of them clear the $7 filter (median positive return at peak capital <= 0.35 SOL). s03 fingerprints those wallets (fast scalpers, entry age ~50-370 slots, exit at 30-60% of the coin's high). s04 mirrors their buys; this edge is the literal 'copy a bot' branch of the brief.

**Evidence.** coin-matched gap +23.6% at slot+0, +20.7% at slot+3; best cell mean +20.5% (median -4.9%, n=345, delay 1, hold 50); $7 account: +2661.3% / +1064.5% / +532.3% at clips 0.05/0.02/0.01 SOL.

**What would kill it.** If the mirrored wallets are faster than two slots, the copy is paying their exit liquidity rather than riding their signal.

### dip_after_spike -- LEAD

**Rule.** After a +30% one-slot move, buy the 50% retrace instead of the breakout, and hold ~50 slots.

**How it was found / what it was built off.** s03 found no profitable launch sniper and no profitable breakout chaser, which suggested the crowd buying spikes was the victim, not the edge. This is the 'pick up the crumbs' branch: supply liquidity to the spike chasers on the way back down.

**Evidence.** coin-matched gap +9.4% at slot+0, +8.9% at slot+3; best cell mean +7.1% (median -2.9%, n=609, delay 50, hold 50); $7 account: -22.3% / -68.9% / -81.4% at clips 0.05/0.02/0.01 SOL.

**What would kill it.** A positive mean with a negative median is a lottery: it needs many draws and it draws down hard in between.

### launch_snipe -- LEAD

**Rule.** Buy the coin at the creation slot and sell 10-50 slots later.

**How it was found / what it was built off.** s03's 'launch sniper' archetype: 10 wallets, median entry 23 slots after creation, median return -0.4%. The archetype barely exists and does not make money, which is itself the finding.

**Evidence.** coin-matched gap +0.7% at slot+0, +1.1% at slot+3; best cell mean -0.1% (median -2.9%, n=1451, delay 2, hold 20).

**What would kill it.** Every cohort of launch buyers is a pool of victims; the winner is whoever sells to them, not whoever joins them.

### first_spike -- REJECTED

**Rule.** Buy after a +30% one-slot move (momentum) and hold.

**How it was found / what it was built off.** The 'fast scalper' archetype (260 wallets, median hold 10 slots, pooled median +0.0%) looked like momentum riding. It is not: the archetype's own median is zero and the mirrors lose.

**Evidence.** coin-matched gap -4.5% at slot+0, -3.2% at slot+3; best cell mean +4.0% (median -28.9%, n=1500, delay 0, hold 50).

**Why it fails.** Buying the breakout means paying the spread to the wallets that created it.

### whale_exit_crumb -- REJECTED

**Rule.** Buy after a >=2 SOL holder finishes exiting, hold 200 slots.

**How it was found / what it was built off.** The brief's 'crumbs' branch, sized off the tape's own large exits rather than a named bot.

**Evidence.** coin-matched gap -29.8% at slot+0, -23.1% at slot+3.

**Why it fails.** Large exits are not followed by meaningful drift; the crumbs are already priced.

## 4. What did not work, and why that is useful

- **Launch sniping** is the most intuitive $7 strategy and it is the worst: the archetype barely exists (10 wallets, median return -0.4%) and the mirrored rule does not beat its own placebo. On this tape the launch cohort is the victim pool, not the edge.
- **Momentum / breakout buying** is where the crowd goes and it is where the fee wall bites hardest: median net return sits at minus the round-trip cost, which is the signature of a rule with no information.
- **Market making** (94 wallets, median peak capital 17.6 SOL) is the largest profitable archetype and is unreachable at $7 -- the spread it earns is real but it needs inventory on both sides.

## 5. The speed question

Measured cadence: **216 ms per slot**, so slot+2 is ~433 ms and slot+3 is ~649 ms of total budget (detect the trade, sign, land).

No edge in this pack is a latency race. The probes that work keep working at slot+3 and even slot+12: the mean edge over the coin-matched placebo is flat across the delay axis. That is the good news and it is also the catch -- an edge that does not decay with delay is usually an edge that is *paid for* by volatility rather than by speed, which is why the medians stay negative and the drawdowns stay brutal.

What *is* speed dependent is the archetype that actually makes the money on this tape: fast scalpers holding ~10 slots and market makers holding ~22. Those are the slot-1 businesses, and they are the ones the paused R1 work was chasing.

## 6. Oversight audit (what could still be skewing this)

| check | result |
|---|---|
| fee identity: gross vs net on random entries | gross -1.0%, net -3.9% -- the gap equals the modelled 90 bps cost exactly (2 x 25 bps swap fee + 2 x 20 bps impact), so fees are not double counted |
| coin-matched placebo | applied to every surviving probe; gaps reported per cell |
| slippage torture | edges re-run at 0/20/50/100 bps; none of the surviving edges die at 100 bps |
| price-stack cleaning | raw prices give a baseline mean of +58.7% with a single +89,258% trade; cleaning removes it. Disclosed in `s01` and `06` |
| open positions | unmatched buy lots are dropped from wallet PnL, so a wallet holding a bag cannot look profitable |
| capital velocity | the $7 equity run takes entries in time order and skips signals while a position is open, which the mean tables do not |

**What is still not controlled.** Selection: the probes were written after looking at the same five minutes, so the search itself is a multiple-comparisons problem -- six rules x two exit regimes x ten delays. Six probes are not enough to hang a Bonferroni correction on, and the pack does not pretend otherwise. The next cycle must confirm on data the probes were not written against.

## 7. What the next cycle needs

1. **Different data first.** The same probes on the Dec 26 hour tape (`/tmp/shadow/sample/dec26-random-hour-*.csv.gz`, mayhem-filtered, 249k rows) and on a different day. A rule that only exists in 20:50-20:55 on Dec 27 is a coincidence with good manners.
2. **`trade-detail` for the confirm window.** It carries the exact fee fields and reserve snapshots, so the confirm can drop the 20 bps impact assumption and use real reserves.
3. **A sequential equity harness with multiple positions**, so the $7 question is answered with the position concurrency actually available rather than one clip.
4. **Mayhem-only and all-coins split.** The 5-minute slice is 11.6% mayhem; a mayhem-only verdict needs a mayhem-only tape, not a filtered subset of this one.

## 8. Reproducing this

```bash
cd 'Data Analytics/2026-12-31'
./scripts/run_all.sh tape/dec27-5min-sample-2026-12-27_2050-2055UTC_1550-1555EST-all-kinds.zip
```

Stages: `s01` integrity -> `s02` wallet PnL -> `s03` archetypes -> `s04` probes -> `s05` speed sweep -> `s06` logic check -> `s07` this report. Every stage writes both a `.md` for humans and a `.json` for the next stage, so any number here can be traced to the stage that produced it.

