#!/usr/bin/env python3
"""c1_validate -- prove the day-scale FIFO still computes cycle 1's numbers.

Cycle 2 replaced cycle 1's scalar FIFO with a closed form, because the scalar
one needs roughly an hour per day of tape. A faster matcher that quietly
disagrees with the old one would poison every number downstream, so this gate
runs both on a small tape and refuses to pass unless:

  * total realised PnL matches to <= 1e-6 SOL absolute, and
  * every wallet's realised PnL matches to <= 1e-6 SOL absolute, and
  * both find the same set of wallets.

Per-wallet *median* returns are reported but not gated: a sell closing several
lots is one row in cycle 2 and several in cycle 1, so the row weighting -- and
therefore the median -- legitimately differs. SOL totals are the invariant.

Exit code 0 = pass, 1 = fail. Writes c1_fifo_validation.json/.md.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bootstrap  # noqa: E402

C, S = bootstrap.C, bootstrap.S

TOL_SOL = 1e-6


def main() -> int:
    ap = C.base_parser(__doc__)
    ap.set_defaults(tape=str(S.TAPE_DEFAULT), out=str(S.OUT_DEFAULT))
    a = ap.parse_args()
    out = C.ensure_out(a.out)

    S.log(f"c1_validate: running both FIFOs on {a.tape}")
    t0 = time.time()
    r = S.validate_cycle1(a.tape)
    r["runtime_s"] = round(time.time() - t0, 1)

    checks = {
        "same_wallet_set": r["wallets_old"] == r["wallets_new"],
        "total_pnl_within_tol": r["pnl_total_abs_diff"] <= TOL_SOL,
        "per_wallet_within_tol": r["per_wallet_max_abs_diff"] <= TOL_SOL,
    }
    r["checks"] = checks
    r["verdict"] = "PASS" if all(checks.values()) else "FAIL"

    L = ["# c1 -- FIFO equivalence gate (cycle 2 closed form vs cycle 1 scalar loop)", ""]
    L.append(f"Tape: `{a.tape}`, {r['rows']:,} tradable landed rows, "
             f"runtime {r['runtime_s']}s")
    L.append("")
    L.append("| quantity | cycle 1 | cycle 2 | difference |")
    L.append("|---|---|---|---|")
    L.append(f"| round trips (rows) | {r['roundtrips_old']:,} | {r['roundtrips_new']:,} | "
             f"{r['roundtrips_new'] - r['roundtrips_old']:+,} (granularity, see below) |")
    L.append(f"| total realised PnL (SOL) | {r['pnl_total_old']:+.9f} | "
             f"{r['pnl_total_new']:+.9f} | {r['pnl_total_abs_diff']:.2e} |")
    L.append(f"| wallets | {r['wallets_old']:,} | {r['wallets_new']:,} | "
             f"{r['wallets_new'] - r['wallets_old']:+,} |")
    L.append(f"| max per-wallet PnL difference (SOL) | -- | -- | "
             f"{r['per_wallet_max_abs_diff']:.2e} |")
    L.append("")
    L.append(f"Verdict: **{r['verdict']}** "
             f"(tolerance {TOL_SOL:g} SOL absolute on both totals)")
    L.append("")
    for k, v in checks.items():
        L.append(f"- {'pass' if v else 'FAIL'} -- {k}")
    L.append("")
    L.append("## Why the row counts differ")
    L.append("")
    L.append("Cycle 1 emits one row per *lot* closed, so a sell that closes three "
             "lots becomes three rows with its proceeds split across them. Cycle 2 "
             "emits one row per closing *sell*, splitting the proceeds by token "
             "share. The SOL totals are identical to floating-point noise; only the "
             "row weighting changes, which is why per-wallet median returns move "
             f"(correlation {r['per_wallet_median_ret_corr']:.4f} across "
             f"{r['shared_wallets']:,} shared wallets) while PnL does not.")
    L.append("")
    L.append(f"Pooled round-trip median return: cycle 1 {C.pct(r['pooled_median_ret_old'])}, "
             f"cycle 2 {C.pct(r['pooled_median_ret_new'])} -- expected to differ for the "
             "same reason, and reported here so the shift is visible rather than assumed.")
    L.append("")
    md = out / "c1_fifo_validation.md"
    md.write_text("\n".join(L) + "\n")
    C.write_json(out / "c1_fifo_validation.json", r)
    print("\n".join(L))
    return 0 if r["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
