# Dec 27 tape — edge scan pack (report 1)

**Date folder:** 2026-12-31 · **Tape:** `tape/dec27-5min-sample-2026-12-27_2050-2055UTC_1550-1555EST-all-kinds.zip`
(2026-12-27 20:50–20:55 UTC, slots 486736023–486737406, 134,877 rows / 79,651 landed)

## Goal

The brief this pack serves:

> With ~$7 of starting capital and no speed advantage, is there any rule on pump.fun that
> makes money *consistently*? Prefer something that is **not** speed dependent. If nothing
> is, is there a **slot+2 or slot+3** version? Mayhem mode is the focus; note leads found
> elsewhere. Method: find the profitable bots active on the tape → work out their edges →
> use that list to find a place a *new* bot can fit (copy one, counterflow one, pick up its
> crumbs, extend its edge, or reapply its concept somewhere else) → test on the tape →
> logic-check for oversights and irreproducibility → finish with a list of edges and how
> each was found.

## Method, in the order the brief demanded

| stage | script | what it does |
|---|---|---|
| 0 | `common.py` | tape loading, price reconstruction, fill model, wallet FIFO, bootstrap |
| 1 | `s01_integrity.py` | audits the tape: duplicate keys, dust prints, scope (mayhem vs all-coins), what the window can and cannot support |
| 2 | `s02_wallets.py` | reconstructs every wallet's closed round trips (FIFO, chain-reported amounts), ranks by realised PnL **and** by median return, adds peak-concurrent-capital so the $7 filter is real |
| 3 | `s03_bots.py` | fingerprints the profitable wallets (entry age, MM-ness, hold, exit quality, whale lag, dev flag) and assigns an archetype — the hypothesis generator |
| 4 | `s04_probes.py` | turns each archetype into a rule a *new* wallet could run, and tests it: launch snipe, spike momentum, spike retrace, copy a bot, counterflow a bot, whale-exit crumbs, graduation drift, plus a random baseline |
| 5 | `s05_speed.py` | sweeps decision delay 0→50 slots × hold × two exit regimes; reports the edge half-life in slots **and milliseconds**, and whether anything survives to slot+2/+3 |
| 6 | `s06_logic.py` | six ways to break the result: fee identity, coin-matched placebo, slippage torture, cleaning sensitivity, a real $7 chronological equity run, concentration |
| 7 | `s07_report.py` | assembles `REPORT.md` from the artefacts, applies the status rules mechanically, writes the edge list with provenance |

## The three decisions that make the numbers trustworthy

1. **Prices come from pool reserves, not from trade amounts.** `sol_lamports / token_amount`
   looks obvious and is wrong: a sell recorded as 11 lamports against 5.9e10 tokens implies a
   price six orders of magnitude off the pool, and a handful of those manufacture million-percent
   "returns". The reserve columns decode exactly —
   curve `price = r1/(r2*1e9)`, pumpswap `price = r2/(r1*1e9)` (verified against realised trade
   prices: median ratio 1.000 and 0.999). `s01` prints how many prints the filter removes.
2. **Wallet PnL never re-applies a fee.** Costs and proceeds are the chain's own amounts, so the
   125 bps curve fee is already inside them. Open (unsold) lots are dropped, not marked to market,
   so a wallet holding a bag cannot look profitable.
3. **Every probe is compared to a coin-matched placebo**, not to a coin-blind baseline. Matching
   on coin is what separates "this rule carries information" from "this rule picks volatile coins".

## Status rules (no hand-waving)

* **CONFIRMED** — beats the coin-matched placebo by >2% at slot+0 *and* still positive at slot+3,
  survives 100 bps of slippage, the $7 account is up at every clip size, and the 3 best trades
  are under 60% of the profit.
* **LEAD** — beats the placebo but fails one of the above.
* **REJECTED** — does not beat its own placebo.

## Running it

```bash
cd 'Data Analytics/2026-12-31'
./scripts/run_all.sh tape/dec27-5min-sample-2026-12-27_2050-2055UTC_1550-1555EST-all-kinds.zip output
```

`output/REPORT.md` is the deliverable; `output/RUNLOG.txt` is the receipt. Every stage also
writes JSON so a later report can be regenerated without re-running the analysis.

Runtime on the 5-minute tape: ~90 s total (s02's FIFO dominates).

## What this tape cannot answer

It is five minutes of one afternoon. Confidence intervals here are *within-window*. Launch
sniping, bot-copying and counterflow all behave differently across the day; mayhem is only 11.6%
of this slice's rows, so nothing here is a mayhem-specific verdict yet. Report 1 is a search,
its job is to produce candidates and kill the ones that are plainly fake — confirmation needs
data the probes were not written against.
