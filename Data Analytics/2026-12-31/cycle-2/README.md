# Cycle 2 — day-scale scan

Cycle 1 tested eight edge hypotheses on five minutes of tape and produced one
number each. That is enough to say *something* happened; it is not enough to
answer the actual question, which is whether an edge is **consistent** or whether
it was one hot coin on one hot afternoon. Cycle 2 exists to answer that, on a
full local tape, without ever loading the whole thing into memory.

**Goal:** find an edge that works on a $7 (0.05 SOL) account with a *slow* bot —
slot+3 (~650 ms) or worse — and stays positive across the whole day, not just on
average. Mayhem is the focus; anything found outside it gets flagged separately.

Cycle 1's folder is frozen. Cycle 2 imports `common.py` and `probes.py` from it
verbatim (`bootstrap.py`) so a probe definition cannot drift between cycles.

## What is different from cycle 1

| | cycle 1 | cycle 2 |
|---|---|---|
| memory | whole tape in RAM | streamed, sharded, bounded |
| FIFO matcher | scalar loop (~1 hour/day of tape) | closed form (validated, ~9 min / 5M rows) |
| evidence | one aggregate per probe | one aggregate **per slot block**, so stability is measurable |
| cross-checks | none | two gates that fail loudly (below) |

## The two gates

Both write their own report and **exit non-zero on failure**. If either fails,
the run is not a result.

1. **`c1_validate.py` — FIFO equivalence.** Runs cycle 1's scalar matcher and
   cycle 2's closed form on the same tape and requires per-wallet PnL to match
   to 1e-6 SOL and the wallet sets to be identical.
   *On the committed 5-minute slice: total PnL matches to 5.9e-11 SOL, max
   per-wallet difference 7.2e-12 SOL, same 4,684 wallets — PASS.*
2. **`c2_validate.py` — probe equivalence.** Diffs every probe cell against
   cycle 1's `output/04_probes.csv` and requires either an exact match or an
   entry in its list of *expected* shifts, each with the mechanism that causes
   it. Anything else is reported UNEXPLAINED and fails the gate.
   *On the 5-minute slice: 60 cells bit-identical, 45 cells in the two documented
   shift classes, 0 unexplained — PASS.*

`c1_validate` reruns the slow matcher, so it only runs automatically on small
tapes (`VALIDATE_MAX_ROWS`, default 300k rows). Force it with
`CYCLE2_VALIDATE=1`.

## Method, stage by stage

| stage | question it answers |
|---|---|
| `c0_discover.py` | what is actually in this tape: tables, rows, time window, whether the day boundary is clean. Nothing else may disagree with it. |
| `c1_wallets.py` | who made money — FIFO round trips per wallet, peak capital, single-coin concentration, the $7 feasibility filter |
| `c2_probes.py` | does each edge hypothesis beat a **coin-matched** placebo, and does it do so in every block? |
| `c2_speed.py` | is it a latency race? sweeps delay 0–6 slots and reports the slope of the gap, in slots **and** milliseconds |
| `c2_logic.py` | can it be trusted? trimming, one-coin/one-trade concentration, the $7 account simulation at four clip sizes, block stability, boundary integrity, and the verdict rules |

Probe definitions live in cycle 1's `probes.py`: `launch_snipe`, `first_spike`,
`dip_after_spike`, `copy_bot`, `counter_bot`, `whale_exit_crumb`,
`graduation_drift`, `baseline_random`.

## Running it

```bash
cd "Data Analytics/2026-12-31"
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt   # once

PYTHON=.venv/bin/python bash cycle-2/run_cycle2.sh <TAPE> <OUTDIR>
```

Defaults are the committed slice: tape `tape/dec27-5min`, out `output_cycle2`.
For a full local day tape pass its path explicitly and give the output its own
folder. `PYTHON` must point at an interpreter with pandas/numpy/pyarrow.

Runtime on the committed 5-minute slice is about 90 s, 67 s of which is the
slow FIFO gate. On a full day expect minutes-scale per stage, dominated by FIFO
matching at roughly 9 minutes per 5M landed rows, single-threaded.

## Outputs

`RUNLOG.txt` (versions + per-stage timing), `c0_manifest.{json,md}`,
`c1_wallets.{csv,md,json}`, `c1_fifo_validation.{json,md}`,
`c2_probes.{csv,md,json}`, `c2_probes_gaps.csv`, `c2_probes_blocks.csv`,
`c2_probes_clips.csv`, `c2_speed.{csv,md,json}`, `c2_logic.{csv,md,json}`,
`c2_logic_accounts.csv`, `c2_validation.{json,md}` + `c2_validation_cells.csv`,
and per-stage logs in `logs/`.

`output_reference/` is a committed run of this exact pipeline on the committed
5-minute slice — useful as a diff target when checking a fresh run, not as a
result in itself.

## Disclosures

Stated here rather than buried, because each one can move a number:

- **Chunked streaming is not boundary-neutral for one thing only**: the
  rolling-median price filter sees less context at a chunk edge, so a few prints
  per boundary are filtered differently than cycle 1 would filter them. Everything
  else is exact — wallet FIFO is sorted per (wallet, mint) after the shuffle, and
  probes are evaluated per block with a checked lookahead margin.
- **Round trips are counted per closing sell** here, not per lot closed as in
  cycle 1. SOL totals are identical (gated); per-wallet *median* returns shift
  slightly because the row weighting changes.
- **Block lookahead.** Entries come only from a block's own trades. Exit prices
  may come from the next block, and `iter_blocks` refuses to run if that block
  does not cover the longest hold+delay.
- **Hindsight wallet selection.** `copy_bot`/`counter_bot` mirror wallets picked
  from c1's whole-tape stats, which a live bot could not have known. Their results
  are an upper bound. Fixing it needs a split-tape run: select on the first half,
  test on the second.
- **No tape files are committed.** Tapes stay local; only outputs are.

## Verdict rules (used by `c2_logic.py`, stated so they can be argued with)

A cell is **CONFIRMED** only if all of: gap over the coin-matched placebo > 0;
the mean survives dropping the best 1% of fills; block stability ≥ 0.6 (needs ≥3
blocks, otherwise the check is `None` and confirmation is impossible); no single
coin supplies ≥50% of PnL; and the $7 account is up at a clip it can actually
keep funding. Gap below +0.5 pp is **REJECTED** outright. Everything in between
is a **LEAD**.
