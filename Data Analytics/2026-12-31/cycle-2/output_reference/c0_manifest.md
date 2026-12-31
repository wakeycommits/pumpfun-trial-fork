# c0 -- tape manifest

- path: `/home/user/pumpfun-trial-fork/Data Analytics/2026-12-31/tape/dec27-5min`
- layout: **dir**, 1 shard file(s)
- first shards: trades.parquet
- **trade rows** (parquet footers, no data read): **134,877**
- aux-table rows (not trades): 990 in events.parquet, graduations.parquet, launches.parquet, liquidity.parquet
- window (UTC): **2026-12-27 20:50:00 .. 2026-12-27 20:54:59** (0.08 h, 299 s)
- crosses midnight: **False** 
- UTC days touched: [27]
- time range method: ts column scan
- columns: block_time, ts, event_ts, slot, idx, seq, venue, venue_code, failed, mint, pool, migration_pool, mayhem, token_2022, wallet, side, sol_lamports, token_amount, quote_mint, quote_amount, r1, r2, r3, quote_virtual_reserves, quote_real_reserves, pool_base_mint, pool_quote_mint, fee_lamports, tip_lamports, compute_units, multi_hop, error, epoch

**Next:** feed this path to `c1_wallets.py`, then `c2_probes.py`. Nothing downstream should be trusted if this manifest is missing a column the stage needs — the stage will say so rather than guess.
