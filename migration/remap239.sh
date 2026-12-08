set -euo pipefail
OUT=../data/remap239
python3 reshape.py pv2_data $OUT
python3 sources.py pv2_data $OUT
for s in "" sector unga budget; do
  dir="$OUT${s:+/$s}"; suffix="${s:+_$s}"; batch=""; [ "$s" = budget ] && batch="--batch 50"
  python3 map_run.py "$dir" $batch --max-cost 100
  cp "$dir/mapping.csv" "run/mapping$suffix.csv"
  if [ -z "$s" ]; then cp "$dir/mapping_run.json" run/mapping_run_national_paid.json; cp "$dir/mapping_run.json" run/mapping_run.json; else cp "$dir/mapping_run.json" "run/mapping_run$suffix.json"; fi
done
python3 map_run.py added --added --max-cost 30
echo REMAP_DONE
