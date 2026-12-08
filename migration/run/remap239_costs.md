# Remap onto the 239-lever tree (tree v4), 8 Dec 2026

Model gpt-5.4 (Azure), temperature 0, no cache hits (every answer new). December's answers are kept in `run/2026-12/`.
Dry-run estimate was $186.80; actual cost was about 55% of that.

| Source | Strategies | Calls | Cost (USD) | L3 lever | L2 family | STD | New (unplaced) | Errors |
|---|---|---|---|---|---|---|---|---|
| National plans | 9,825 | 414 | 20.78 | 7093 (72.2%) | 1620 (16.5%) | 1111 (11.3%) | 1 (0.0%) | 0 |
| Sector plans | 26,479 | 1180 | 53.03 | 21877 (82.6%) | 3732 (14.1%) | 869 (3.3%) | 1 (0.0%) | 0 |
| UNGA statements | 1,395 | 69 | 3.01 | 360 (25.8%) | 376 (27.0%) | 658 (47.2%) | 1 (0.1%) | 0 |
| Budget lines | 16,869 | 353 | 22.30 | 9761 (57.9%) | 1560 (9.2%) | 5291 (31.4%) | 257 (1.5%) | 0 |
| Added countries | 1,790 | 82 | 4.15 | 1170 (65.4%) | 378 (21.1%) | 241 (13.5%) | 1 (0.1%) | 0 |
| **Remap total** | | 2,098 | **103.27** | | | | | |



## Step S

s_run.py on ../data/migration_out (after the remap and run_migration.sh, with main's compare.py at 7b7aff9): 53 countries, 53 calls, **$2.65** (dry run $3.79), 0 errors. Wrote run/strengths.json.

**Total for the day: $105.92** (remap $103.27 + step S $2.65).
