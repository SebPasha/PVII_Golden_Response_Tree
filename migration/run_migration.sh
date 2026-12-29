#!/usr/bin/env bash
# Rebuild the migration of the earlier PV2 run onto mother tree v4, and its page.
#
#   ./run_migration.sh                                           # no model calls: uses the answers saved in run/
#   ./run_migration.sh pv2_data ../data/migration_out --paid     # also re-runs the mapping and the instrument pass
#                                                                 # (gpt-5.4, keys in workflow/.env; about $95, see README)
#
# Defaults: data from pv2_data/ here, outputs to ../data/migration_out/.
# The page is written to <out folder>/page/index.html, with rows_*.js and detail/ beside it.
set -euo pipefail
cd "$(dirname "$0")"

DATA=${1:-pv2_data}                 # the earlier run's data (union/ and llm/); a copy is in this folder
OUT=${2:-../data/migration_out}     # data/ is gitignored
PAID=${3:-}

if [ "$PAID" = "--paid" ]; then
  echo "== 1. national plans, placed by the objective crosswalk (input for the mapping)"
  python3 reshape.py "$DATA" "$OUT"
  echo "== 2. sector plans, UNGA statements, budgets"
  python3 sources.py "$DATA" "$OUT"
  for s in "" sector unga budget; do
    dir="$OUT${s:+/$s}"; suffix="${s:+_$s}"
    echo "== 3. mapping (step M) for ${s:-national plans}: dry run, then the real run"
    batch=""; [ "$s" = budget ] && batch="--batch 50"   # budget lines are short: 50 a call
    python3 map_run.py "$dir" $batch --dry-run --max-cost 100
    python3 map_run.py "$dir" $batch --max-cost 100
    echo "== 4. instrument pass for ${s:-national plans}"
    python3 inst_run.py "$dir" --mapping "$dir/mapping.csv" --max-cost 30
    cp "$dir/mapping.csv" "run/mapping$suffix.csv"
    cp "$dir/mapping_run.json" "run/mapping_run$suffix.json"
    cp "$dir/instrument.csv" "run/instrument$suffix.csv"
  done
fi

echo "== 5. national plans, placed by the mapping"
python3 reshape.py "$DATA" "$OUT" --mapping=run/mapping.csv --instrument=run/instrument.csv
echo "== 6. the other sources, placed by the mapping"
python3 sources.py "$DATA" "$OUT" --mapping=run
if compgen -G "added/*/" > /dev/null; then
  echo "== 6b. countries run through the current workflow (added/)"
  python3 add_country.py "$OUT" added/*/
fi
echo "== 6b2. storm tags kept only where the plan's words tie the response to the storm (run/storm_check.csv)"
python3 storm_check_run.py "$OUT" --apply
echo "== 6b3. the fix loop's answers, where a full run is saved: risks with their horizon, target groups, instruments"
for t in risk variables; do python3 loop_run.py "$OUT" --task $t --apply; done
echo "== 6b4. anti-corruption, court and similar reforms keep Democratic Backsliding, framed as risk or opportunity"
python3 backsliding.py "$OUT"
# 6c (restore_levers.py) is left out: the December remap had LV-177, LV-178 and LV-190 in the tree, so its
# wording rules would overrule the model's own placement; the script stays for the November answers in run/2026-11/.
echo "== 6d. plan and sector responses tied to the budget lines that fund them (clear matches only)"
python3 budget_links.py "$OUT"
echo "== 6e. regional messages and comparability checks"
python3 regional.py "$OUT"
echo "== 6f. country comparison over the whole database (case studies, strengths, peers; no model calls)"
python3 compare.py "$OUT"
echo "== 6g. the tree as an index with three components, and the four indices, as csv (no model calls)"
python3 tree_index.py "$OUT"
echo "== 7. the page"
python3 platform_page.py "$OUT" "$OUT/page/index.html"   # the platform page; it runs viewer.py for workbench.html
echo "done: open $OUT/page/index.html (keep rows_*.js and detail/ beside it when you publish it)"
