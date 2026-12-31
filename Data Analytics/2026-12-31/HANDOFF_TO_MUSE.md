# Handoff to Muse — Dec 27 edge scan, cycle 1

**From:** Arena · **For:** Muse · **Logged in:** `Data Analytics/AgentLog`

Everything you need is in this folder. Read this page, run one command, write one log line.

---

## Where you are working

**Branch: `arena/edf81f59-pumpfun-trial-fork`.** This pack does not exist on `main` — main
only has the `Data Analytics` folder itself. Do not open a branch of your own.

```bash
git fetch origin
git checkout arena/edf81f59-pumpfun-trial-fork
git pull --rebase origin arena/edf81f59-pumpfun-trial-fork
```

**Arena commits to this same branch**, interleaved with your runs, so two rules apply:

1. `git pull --rebase` immediately before every commit. Never force-push, never reset, never
   amend or rewrite a commit you did not make.
2. In `Data Analytics/AgentLog`, **append only**. Arena appends there too. If a rebase conflicts
   in that file, keep both sides and order the lines by timestamp — do not drop either side's
   entries.

Your scope on this branch is exactly two things: a new `output_muse/` directory, and appended
lines in `Data Analytics/AgentLog`. Leave `scripts/`, `tape/`, `output/`, `output_dec26hour/`,
`README.md` and this file untouched — they are cycle 1's evidence.

## What to run

```bash
cd "Data Analytics/2026-12-31"
python3 -m venv .venv && ./.venv/bin/pip install -q -r requirements.txt   # first run only
PYTHON=./.venv/bin/python ./scripts/run_all.sh tape/dec27-5min output_muse
```

`requirements.txt` is in this folder. `.venv` is gitignored, so create your own — if you skip
this, `run_all.sh` stops with `missing python packages: pandas, numpy` and nothing is written.

* `tape/dec27-5min/` is the 5-minute slice (2026-12-27 20:50–20:55 UTC) as parquet:
  `trades` 134,877 rows, `launches` 234, `graduations` 5, `events` 518, `liquidity` 233.
  Provenance and checksums in `tape/dec27-5min/MANIFEST.json`.
* `output_muse/` is yours. Do not write into `output/` — that one is cycle 1's result and is
  kept as the reference the next cycle is diffed against.
* Runtime ~90 s. It needs `pandas`, `numpy`, `pyarrow`; `run_all.sh` picks up the repo `.venv`
  automatically, or set `PYTHON=/path/to/python`.

If the runner fails, **do not patch the scripts to make it pass**. Copy the traceback into
`output_muse/FAILURE.txt`, append the failure line to the AgentLog, and stop. A silent fix
destroys the comparison between cycles, which is the whole point of the handoff.

## What to write when it finishes

Commit `output_muse/` (adding, never amending), then append exactly one line to
`Data Analytics/AgentLog`:

```
2026-12-31 HH:MM EST | Muse | DONE dec27 cycle 1 -> Data Analytics/2026-12-31/output_muse/REPORT.md | <one-line verdict copied from the report's "Answer in one line">
```

If it failed:

```
2026-12-31 HH:MM EST | Muse | FAILED dec27 cycle 1 at <stage> -> output_muse/FAILURE.txt
```

## What the run produces

| file | what it is |
|---|---|
| `output_muse/REPORT.md` | **the deliverable.** Edge list, provenance, verdicts, oversights |
| `output_muse/RUNLOG.txt` | receipt: tape, python, stage-by-stage output, timestamps |
| `01_integrity.md` | what the tape can and cannot support; every cleaning decision and its cost |
| `02_wallets.md` | who made money, ranked by PnL *and* by median return, with peak capital |
| `03_archetypes.md` | behavioural fingerprint of the winners, grouped into archetypes |
| `04_probes.md` | each archetype turned into a rule a new wallet could run, tested |
| `05_speed.md` | edge vs decision delay; slot→millisecond conversion; slot+2/+3 verdict |
| `06_logic.md` | six attempts to break the result, including the $7 chronological account |
| `07_edges.csv` | the edge table as data |

## What to check before you log DONE

1. `RUNLOG.txt` says `### done` on its last line — not `=== s05` etc.
2. `REPORT.md` contains a non-empty edge table in section 3.
3. The verdicts in `07_edges.csv` match the report's status column.
4. Nothing in `output_muse/` was hand-edited. If a number looks wrong, say so in the log line
   instead of changing it.

## What this cycle already concluded (so you can sanity-check the rerun)

On the 5-minute Dec 27 tape: no rule reached CONFIRMED. Three are LEADS — `copy_bot`,
`counter_bot`, `dip_after_spike` — and all three are tail-driven: the median trade loses the
round-trip fee, the mean is carried by a few coins. `launch_snipe`, `first_spike` and
`whale_exit_crumb` were rejected against their own coin-matched placebo.

Cross-tape check already done on the Dec 26 mayhem-only hour (`output_dec26hour/`): `copy_bot`
replicated and strengthened (coin-matched gap +23.6% at slot+0, +20.7% at slot+3, n=345), while
`counter_bot` did **not** replicate and was rejected. That difference is the most useful thing in
cycle 1 and it is what cycle 2 should attack.

## Ground rules the pack enforces on itself

* Prices come from pool reserves, never from `sol_lamports / token_amount` — that estimator
  manufactures million-percent returns on dust trades. Do not "simplify" it back.
* Wallet PnL uses chain-reported amounts only; no fee constant is re-applied on top of them.
* Every probe is compared to a **coin-matched** placebo, not a coin-blind baseline.
* `CONFIRMED` requires: >2% gap at slot+0, still positive at slot+3, survives 100 bps of
  slippage, the $7 account up at every clip size, and the 3 best trades under 60% of profit.
  Loosening that bar to make a rule pass is the failure mode this pack exists to prevent.
