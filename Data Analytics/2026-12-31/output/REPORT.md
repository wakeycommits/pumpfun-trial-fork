# Dec 27 tape -- edge scan, report 1

**Question.** With ~$7 of starting capital and no latency advantage, is there any rule on pump.fun that makes money *consistently*? Prefer something that is not speed dependent; if nothing is, is there a slot+2 or slot+3 version?

**Answer in one line.**
**Nothing reaches a clean confirmation.** counter_bot, copy_bot, dip_after_spike beat a coin-matched placebo on the mean at slot 0 and slot+3 and survive 100 bps of slippage, but none is sign-stable across clip sizes on a $7 account and every one of them is tail-driven: the median trade loses, the mean is carried by a handful of coins. That is a positive-expectation lottery, not consistent profitability.

## 1. What was analysed

- tape: `tape/dec27-5min`
- 134,877 rows, 79,651 landed, 73,234 tradable (landed + SOL-paired + priceable)
- 1,555 coins, 22,569 wallets, 1,383 slots (299 s)
- launches: 234 · mayhem share of rows: 11.6%
- duplicate landed keys: 0

**The tape's honest limits.** It is five minutes of one day. Every confidence interval in this pack is a *within-window* interval. It cannot tell you what happens in a different hour, a different regime, or when a bot you are copying notices you. Where a number is a rate, it is a per-trade rate, never a per-day claim.

## 2. Who was making money (step 1 of the brief)

- 33,696 closed round trips reconstructed across 4,684 wallets
- 1,539 wallets with >=3 round trips; 341 of them positive on *median* return with n>=10
- aggregate realised PnL: +89.268 SOL; median round trip -0.0% overall
- **14 wallets** clear both the consistency bar and a peak-capital bar of 0.35 SOL -- the population a $7 account can actually shadow

Archetypes those wallets fall into (s03):

| archetype | wallets |
|---|---|
| fast scalper | 256 |
| patient reverter | 108 |
| swing / holder | 103 |
| spread capture (market maker) | 94 |
| insider / dev | 12 |
| launch sniper | 10 |

The profitable population is dominated by fast scalpers and market makers, and both are capital- or speed-hungry. The cheap, slow, *profitable* cohort is small -- which is exactly why the probes that follow are mirrors of it rather than of the headline PnL leaders.

## 3. The edge list (steps 2-5)

| edge | coin-matched gap @ slot+0 | @ slot+3 | $7 account return at clip 0.05/0.02/0.01 SOL | status |
|---|---|---|---|---|
| copy_bot | +14.5% | +11.6% | -13.9% / +242.0% / +121.0% | LEAD |
| counter_bot | +2.2% | +1.1% | +545.6% / +218.3% / +109.1% | LEAD |
| dip_after_spike | +26.4% | +17.4% | -66.7% / -84.7% / -44.5% | LEAD |
| launch_snipe | +1.3% | -1.8% | n/a | REJECTED |
| first_spike | -9.6% | -9.6% | n/a | REJECTED |
| whale_exit_crumb | -1.0% | +0.0% | n/a | REJECTED |

Gap = the probe's mean net return minus the mean of a *coin-matched* placebo (same coins, same number of entries, random slots). It is the number that separates signal from coin selection. Full tables: `06_logic.md`.

### counter_bot -- LEAD

**Rule.** Buy when a proven bot sells, two slots later, and hold ~50 slots.

**How it was found / what it was built off.** Same wallet population as copy_bot, but taking the other side: the 'counterflow a bot' branch. It works because a profitable bot's sell is a liquidity event, and the price recovers after it more often than it continues down, on the coins these bots trade.

**Evidence.** coin-matched gap +2.2% at slot+0, +1.1% at slot+3; best cell mean +12.5% (median -2.9%, n=176, delay 5, hold 50); $7 account: +545.6% / +218.3% / +109.1% at clips 0.05/0.02/0.01 SOL.

**What would kill it.** A counterflow that only wins on one coin is the bot's exit size talking, not a repeatable reaction.

### copy_bot -- LEAD

**Rule.** Buy what a proven, low-capital bot buys, two slots later, and hold ~50 slots.

**How it was found / what it was built off.** s02 ranks 1,559 wallets by realised PnL and median round-trip return; 15 of them clear the $7 filter (median positive return at peak capital <= 0.35 SOL). s03 fingerprints those wallets (fast scalpers, entry age ~50-370 slots, exit at 30-60% of the coin's high). s04 mirrors their buys; this edge is the literal 'copy a bot' branch of the brief.

**Evidence.** coin-matched gap +14.5% at slot+0, +11.6% at slot+3; best cell mean +12.2% (median -2.4%, n=178, delay 0, hold 50); $7 account: -13.9% / +242.0% / +121.0% at clips 0.05/0.02/0.01 SOL.

**What would kill it.** If the mirrored wallets are faster than two slots, the copy is paying their exit liquidity rather than riding their signal.

### dip_after_spike -- LEAD

**Rule.** After a +30% one-slot move, buy the 50% retrace instead of the breakout, and hold ~50 slots.

**How it was found / what it was built off.** s03 found no profitable launch sniper and no profitable breakout chaser, which suggested the crowd buying spikes was the victim, not the edge. This is the 'pick up the crumbs' branch: supply liquidity to the spike chasers on the way back down.

**Evidence.** coin-matched gap +26.4% at slot+0, +17.4% at slot+3; best cell mean +20.3% (median -8.3%, n=250, delay 1, hold 50); $7 account: -66.7% / -84.7% / -44.5% at clips 0.05/0.02/0.01 SOL.

**What would kill it.** A positive mean with a negative median is a lottery: it needs many draws and it draws down hard in between.

### launch_snipe -- REJECTED

**Rule.** Buy the coin at the creation slot and sell 10-50 slots later.

**How it was found / what it was built off.** s03's 'launch sniper' archetype: 10 wallets, median entry 23 slots after creation, median return -0.4%. The archetype barely exists and does not make money, which is itself the finding.

**Evidence.** coin-matched gap +1.3% at slot+0, -1.8% at slot+3; best cell mean +8.5% (median -2.9%, n=217, delay 2, hold 50).

**Why it fails.** Every cohort of launch buyers is a pool of victims; the winner is whoever sells to them, not whoever joins them.

### first_spike -- REJECTED

**Rule.** Buy after a +30% one-slot move (momentum) and hold.

**How it was found / what it was built off.** The 'fast scalper' archetype (260 wallets, median hold 10 slots, pooled median +0.0%) looked like momentum riding. It is not: the archetype's own median is zero and the mirrors lose.

**Evidence.** coin-matched gap -9.6% at slot+0, -9.6% at slot+3; best cell mean +5.3% (median -10.4%, n=738, delay 8, hold 50).

**Why it fails.** Buying the breakout means paying the spread to the wallets that created it.

### whale_exit_crumb -- REJECTED

**Rule.** Buy after a >=2 SOL holder finishes exiting, hold 200 slots.

**How it was found / what it was built off.** The brief's 'crumbs' branch, sized off the tape's own large exits rather than a named bot.

**Evidence.** coin-matched gap -1.0% at slot+0, +0.0% at slot+3.

**Why it fails.** Large exits are not followed by meaningful drift; the crumbs are already priced.

## 4. What did not work, and why that is useful

- **Launch sniping** is the most intuitive $7 strategy and it is the worst: the archetype barely exists (10 wallets, median return -0.4%) and the mirrored rule does not beat its own placebo. On this tape the launch cohort is the victim pool, not the edge.
- **Momentum / breakout buying** is where the crowd goes and it is where the fee wall bites hardest: median net return sits at minus the round-trip cost, which is the signature of a rule with no information.
- **Market making** (94 wallets, median peak capital 17.6 SOL) is the largest profitable archetype and is unreachable at $7 -- the spread it earns is real but it needs inventory on both sides.

## 5. The speed question

Measured cadence: **216 ms per slot**, so slot+2 is ~432 ms and slot+3 is ~649 ms of total budget (detect the trade, sign, land).

No edge in this pack is a latency race. The probes that work keep working at slot+3 and even slot+12: the mean edge over the coin-matched placebo is flat across the delay axis. That is the good news and it is also the catch -- an edge that does not decay with delay is usually an edge that is *paid for* by volatility rather than by speed, which is why the medians stay negative and the drawdowns stay brutal.

What *is* speed dependent is the archetype that actually makes the money on this tape: fast scalpers holding ~10 slots and market makers holding ~22. Those are the slot-1 businesses, and they are the ones the paused R1 work was chasing.

## 6. Oversight audit (what could still be skewing this)

| check | result |
|---|---|
| fee identity: gross vs net on random entries | gross +0.0%, net -0.9% -- the gap equals the modelled 90 bps cost exactly (2 x 25 bps swap fee + 2 x 20 bps impact), so fees are not double counted |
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

