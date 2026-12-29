# Migration: the earlier PV2 run on mother tree v4

These scripts take the strategies of the earlier 45-country PV2 run and put them into the current
method: the current strategy format, one plan edition at a time, placed on mother tree v4 (198 levers when it was first run; the tree has 239 since 7 December 2026, and all four sources were remapped onto it on 8 December 2026).
They cover four sources: national plans, sector plans, UNGA general-debate statements and budget
programme lines. They also build the page that shows the result (mother tree by region, country
explorer, Audit tab).

## Run it

The earlier run's data is in `pv2_data/` (59 MB: `union/` strategies, documents and budget rows, and
the per-country `llm/` workbooks the scripts read; a copy of the matching parts of `PV2/data`). You need
Python 3.9+ and `pip install -r ../requirements.txt`.

    cd migration
    ./run_migration.sh

This takes about two minutes and makes no model calls. It uses the mapping and instrument answers from the paid runs, which are saved in
`run/`. The page lands in `../data/migration_out/page/index.html`, with `rows_*.js`, `detail/` and the app files
(`manifest.webmanifest`, `sw.js`, `icon*`) beside it; keep those together when you publish it.

To redo the paid steps as well (gpt-5.4 through Azure, keys in `workflow/.env` as in the main README):

    ./run_migration.sh pv2_data ../data/migration_out --paid

`rescore_run.py` (9 Dec 2026) re-reads each country's latest national plan, response by response with up to three of
its passages, on the concept note's four orientation levels and on five levels of how urgently the risk is described;
its answers are saved in `run/rescore.csv`, which `regional.py` turns into the two index cards on the Regional tab.
The run cost $5.66 in all (gpt-5.4; 6,475 answers, dry run $11). A response with no paragraph and no quote is left out. Eight
countries have no paragraph files and are read from quotes alone; `--quote-check` measured that such readings run
about 0.1 lower on both indices (`run/rescore_quote_check.csv`), so they keep their own value on the page but stay
out of the region means.

`loop_run.py` (25 Dec 2026) is the fix loop: a runner model answers a sample with a
prompt from `loop/`, two critic models list what is wrong, a decision owner accepts or rejects each point, and an
editor turns accepted points into rules that are added to the prompt for the next cycle. It has two tasks, `risk`
(which risks a response is tied to, as a threat or an opportunity, and over what horizon; all three plan sources)
and `variables` (target group and instrument where they are blank). `--dry-run` prices the loop and the full run,
`--full` reads every response with the final rules, and `--apply` writes the result into the tables with no model
calls; `run_migration.sh` runs `--apply` as step 6b3 and leaves the tables as they are where no full run is saved.
Step 6b4 (`backsliding.py`, no model calls) then keeps Democratic Backsliding on anti-corruption, court and similar
reforms, each framed as a risk or an opportunity in `run/backsliding_frames.csv`.

Each mapping run prices itself with a dry run first and stops at its `--max-cost`. Answers are
cached, so a run that stops can be started again and pays only for what is missing. The paid runs of
17 to 19 November 2026 cost about $93: national plans $17, sector plans $46.56, UNGA $2.63,
budgets $17.06, instrument pass $9.51.

## The steps

| Step | Script | Model calls | What it does |
|---|---|---|---|
| 1 | `reshape.py` | none | National plans and visions. The earlier run pooled every edition of a country's plan; this splits each strategy back by the documents its passages come from (`llm/<c>/<c>_strategy_rows.xlsx`), so a strategy found in three editions gives three rows. Periods come from `union/documents.csv`, with hand fixes in `PERIOD_FIX`. Objective, target and instrument come from `tree/inputs/strategy_decomposition.csv`. Without `--mapping` it places strategies by `objective_crosswalk.csv` (a fixed objective-label table). |
| 2 | `sources.py` | none | Sector plans (`llm/<c>/sector/<c>_sector_responses.xlsx`), UNGA statements (`llm/<c>/unga/<c>_unga_statements.xlsx`) and budget programme lines (`union/budget_rows.csv`), in the same columns, under `<out>/sector`, `unga` and `budget`. Budget overhead lines (administration, personnel) go to General Governance by rule. Budget amounts are also read in one unit (`amount_base`, `budget_units.py`); unreadable names, repeated lines, heading totals and surplus tables are dropped, each line gets its kind, heading and national totals and, in years whose lines give 90–102% of the stated total, its share; `<out>/budget_coverage.csv` lists coverage before and after and what each rule removed. Thailand's function, agency and Central Fund items (`thai_budget_extra_items.csv`, read by hand with table and page) are lines of their own kind, never counted. Sector periods have hand fixes in `PERIOD_FIX`. |
| 3 | `map_run.py` | gpt-5.4 | The workflow's step M (`workflow/prompts/M_map_v4.txt`) on every distinct strategy, 25 a call (budget 50): a lever, a family, a general branch, or unmapped with a reason, plus up to three further levers or families the strategy clearly also serves (`also_*` columns; most have none). Writes `mapping.csv`; `--added` re-maps the plan folders under `added/` in place. |
| 4 | `inst_run.py` | gpt-5.4 | Names the policy instrument (plain words, class Money/Authority/Information/Organisation, list entry where one fits) for strategies the mapping left without one. Writes `instrument.csv`. |
| 5 | `reshape.py --mapping= --instrument=`, `sources.py --mapping=run` | none | Steps 1 and 2 again, placed by the mapping instead of the crosswalk. |
| 5b | `budget_links.py` | none | Ties a national or sector plan response to a budget line only on a clear match: same country, the budget line's main lever is the response's main lever or one of its further placements, fiscal year inside the plan period, and a shared two-word phrase ("green building", "water supply"). Writes `budget_links.csv`; the lever panel shows the ties when budgets and plans are switched on. |
| 5c | `regional.py` | none | The Regional messages tab: each country's latest national plan as shares, averaged by region and by group (Asia-Pacific, comparators), the four graded scales (urgency, orientation, status, basis), and the key-message chains (risks, levers, objective, instrument, target) per region and per country. The headline texts are written by hand in `regional_messages.json`; re-read them after the data changes. |
| 5d | `tree_index.py` | none | The tree read as an index with three components (people, economy, governance), per country (`tree_index.csv`, latest national plan) and per plan edition (`tree_index_by_plan.csv`): every evidence-backed lever of a pillar is tested (used, specific, forward-looking, funded), a pillar's score is the mean over its levers, and the index is the geometric mean of the three pillars. It also writes an equal-length form (plans compared at 30 responses), `tree_index.json` (summary, and how the ranking moves under other choices) and `four_indices.csv` (the concept note's four indices per country, from `regional.json`). The page does not read these files. |
| 6 | `platform_page.py` | none | The page (`index.html`): three tabs, Methodology, Regional overview and Country explorer, with an RHDR / SDG switch. It is `platform_template.html` with `platform.js` (data, measures, shared visuals), `platform_charts.js` (headlines, history chart, gap branch, dot cloud, storm names, the oak against its peers), `platform_tabs.js` (the tabs) and `oak.js` (the oak and its sky). It runs `viewer.py` first, which writes the team's five-tab page as `workbench.html` (`viewer_template.html`, `forest.js`, `world_map.json`). |

`reshape_common.py` holds what steps 1 and 2 share (regions, country names, the tree, the columns). `country_groups.json` holds each country's World Bank income group (FY27) and UNDP human development value (2025 report) for the page's filters; add a line there for a new country.

## Add a country run through the current workflow

The live workflow (`../workflow/`, steps C, E, F and M on tree v4) runs one plan edition at a time.
To put a country it has run on this page:

1. Set the country up as in [workflow/RUNBOOK.md](../workflow/RUNBOOK.md): a config in
   `workflow/configs/<country>.json` listing its documents, the PDFs under `data/sources/<country>/`, and
   the Azure keys in `workflow/.env` (shared privately, never committed).
2. Run each plan, dry run first:

       cd workflow
       python3 -m pvii.run --list <country>
       python3 -m pvii.run --plan <plan_id> --dry-run
       python3 -m pvii.run --plan <plan_id>

3. Copy each plan's `strategies.csv` and `strategy_rows.csv` from `data/plans/<plan_id>/` to
   `migration/added/<country>/<plan_id>/`. For a country not among the 45, add
   `migration/added/<country>/region.txt` with one of the page's regions (for example `Pacific`).
4. `cd migration && ./run_migration.sh`. The page now shows the country. A plan with the same plan_id as
   one from the earlier run replaces it; the earlier run's other editions stay (run
   `python3 add_country.py <out> added/<country> --replace` by hand to show only the new run). Sector
   plans go in with the sector plans. A strategy on a lever the tree has since dropped goes to its family,
   and the reason column says so.
5. Commit `migration/added/<country>/` on a branch and open a pull request, then publish the page (below).

## Corrections

- `excluded_plans.json`: plan editions taken off the page (plan id → why), for example China 2030 (a
  World Bank report), a duplicate Tuvalu plan, Serbia's SDG report. They stay in the outputs but the
  page drops them and lists them on its Audit tab.
- `excluded_documents.json`: single source files taken out of the edition they were merged into
  (`reshape.py` skips their passages).
- `PERIOD_FIX` in `reshape.py` and `sources.py`: periods the document table lacks or gets wrong.
- `TABLE_ONLY`, `DUPLICATE_LINES`, `CHINA_TRANSFER`, `CHINA_OUTSIDE`, `CHINA_PART`, `WRONG_TOTAL`, `LEFT_OUT` in `sources.py`: budget lines checked by hand against the budget books and speeches.

The document check of 23 November 2026 found these; the Audit tab shows every document by country,
source and year, and marks the periods that are guessed.

## Publishing the page

The shared copy is GitHub Pages: the `gh-pages` branch of this repo serves
https://sebpasha.github.io/PVII_Golden_Response_Tree/ (note: anyone with the link can open it). To update it, copy
`index.html`, `workbench.html`, `rows_*.js`, `detail/`, `manifest.webmanifest`, `sw.js` and the `icon*` files from
`../data/migration_out/page/` onto that branch, remove any `detail/*.js` the new build no longer writes, and push.

On a phone the page works as an app (the workbench keeps the phone layout: a tab bar at the bottom, the selection panel as a sheet, pinch-zoom). From the GitHub Pages link it can be added to the
home screen (Safari: Share, then Add to Home Screen; Chrome: Install app) and then opens full screen and keeps working
offline for whatever was already opened. The app files are in `app/`; `viewer.py` copies them beside the page, `platform_page.py` writes `sw.js`, and the cache is
named after the build, so a phone picks up a new page the next time it is opened online.

## What is in the folder

- `pv2_data/`: the earlier run's data the scripts read (see above).
- `added/`: countries run through the current workflow, one folder of plan outputs each (step above).
- `app/`: what makes the page installable on a phone (manifest, icons, `sw.js` for the offline cache).
- `run/`: the mapping and instrument answers of the paid runs (`mapping*.csv`, `instrument*.csv`,
  run reports `mapping_run*.json`).
- `plans.csv`, `placement_summary.csv`: the national-plan outputs of the last build, for reference.
  `strategies.csv` (25 MB), `passages.csv` (43 MB), the other sources and the page are not kept in the
  repo; the script rebuilds them.
