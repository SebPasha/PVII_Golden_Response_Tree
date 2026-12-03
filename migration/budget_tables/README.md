# Budget book tables

One complete table per country and fiscal year, read by hand from the official budget book, so that a year's
budget lines add up to its printed total. `sources.py` counts a year's table against `totals.csv`; the earlier
run's lines for that year stay on the page as "another cut of the same budget" and are not counted.

## Files

- `<slug>_<year>.csv`: columns `name, amount, unit, scale, table, page, book, url, level, note`.
  `amount` as printed, `scale` the multiplier to whole currency units (1e6 for millions), `level` programme,
  ministry or function. One table, or two complements (recurrent plus development, votes plus charged items);
  never two overlapping cuts. No subtotal or total rows.
- `totals.csv`: `slug, fiscal_year, total, unit, scale, book, page, basis, lines_sum, note`. `total` is the printed
  total the table adds to; `lines_sum` the sum of the file's lines (within 2% of `total`, or the note says why).
  A year with no table yet has an empty `lines_sum` and the book it needs in `note`.

## Adding a year

1. Get the official book and find its complete table by ministry (or programme, or function).
2. Write `<slug>_<year>.csv` and fill the year's row of `totals.csv` (`lines_sum` included).
3. `python3 sources.py pv2_data ../data/migration_out` and check the year in `budget_coverage.csv`.
4. Map the new lines only: `python3 map_run.py ../data/migration_out/budget --batch 50 --keep run/mapping_budget.csv`,
   then copy `mapping.csv` and `mapping_run.json` to `run/mapping_budget.csv` and `run/mapping_run_budget.json`
   (gpt-5.4, a few cents per year), and rebuild with `./run_migration.sh`.

## Books still needed (24 years, 3 Dec 2026)

| Country | Fiscal year | Book |
|---|---|---|
| Brunei | 2021 | Brunei Darussalam Budget Estimates / Anggaran Perbelanjaan (Supply Bill schedule by ministry/head) for the year, Ministry of Finance and Economy (mofe.gov.bn) |
| Brunei | 2022 | Brunei Darussalam Budget Estimates / Anggaran Perbelanjaan (Supply Bill schedule by ministry/head) for the year, Ministry of Finance and Economy (mofe.gov.bn) |
| Brunei | 2025 | Brunei Darussalam Budget Estimates / Anggaran Perbelanjaan (Supply Bill schedule by ministry/head) for the year, Ministry of Finance and Economy (mofe.gov.bn) |
| Brunei | 2026 | Brunei Darussalam Budget Estimates / Anggaran Perbelanjaan (Supply Bill schedule by ministry/head) for the year, Ministry of Finance and Economy (mofe.gov.bn) |
| China | 2022 | Report on the Execution of the Central and Local Budgets for 2021 and on the Draft Central and Local Budgets for 2022, with its national general public expenditure table by function (MOF China, mof.gov.cn / yss.mof.gov.cn) |
| China | 2023 | Report on the Execution of the Central and Local Budgets for 2022 and on the Draft Central and Local Budgets for 2023, with its national general public expenditure table by function (MOF China, mof.gov.cn / yss.mof.gov.cn) |
| China | 2024 | Report on the Execution of the Central and Local Budgets for 2023 and on the Draft Central and Local Budgets for 2024, with its national general public expenditure table by function (MOF China, mof.gov.cn / yss.mof.gov.cn) |
| China | 2025 | Report on the Execution of the Central and Local Budgets for 2024 and on the Draft Central and Local Budgets for 2025, with its national general public expenditure table by function (MOF China, mof.gov.cn / yss.mof.gov.cn) |
| China | 2026 | Report on the Execution of the Central and Local Budgets for 2025 and on the Draft Central and Local Budgets for 2026, with its national general public expenditure table by function (MOF China, mof.gov.cn / yss.mof.gov.cn) |
| Fiji | 2012 | Fiji 2012 Budget Estimates (Ministry of Finance / Ministry of Economy, Fiji, www.economy.gov.fj), Abstract of Expenditure by Functional Categories / by Head |
| Fiji | 2013 | Fiji 2013 Budget Estimates (Ministry of Finance / Ministry of Economy, Fiji, www.economy.gov.fj), Abstract of Expenditure by Functional Categories / by Head |
| Fiji | 2015 | Fiji 2015 Budget Estimates (Ministry of Finance / Ministry of Economy, Fiji, www.economy.gov.fj), Abstract of Expenditure by Functional Categories / by Head |
| Fiji | 2016 | Fiji 2016 Budget Estimates (Ministry of Finance / Ministry of Economy, Fiji, www.economy.gov.fj), Abstract of Expenditure by Functional Categories / by Head |
| India | 2022 | Budget at a Glance 2022-2023 (Expenditure of Ministries/Departments) or Expenditure Profile 2022-2023 Statement 3 (Ministry of Finance, indiabudget.gov.in) |
| Nepal | 2024 | Red Book (Estimates of Expenditure / Budget Details, Ministry of Finance, Government of Nepal, mof.gov.np) for FY2024/25, ministry-wise appropriation table |
| Nepal | 2025 | Red Book (Estimates of Expenditure / Budget Details, Ministry of Finance, Government of Nepal, mof.gov.np) for FY2025/26, ministry-wise appropriation table |
| Nepal | 2026 | Red Book (Estimates of Expenditure / Budget Details, Ministry of Finance, Government of Nepal, mof.gov.np) for FY2026/27, ministry-wise appropriation table |
| Nigeria | 2025 | 2025 Appropriation Act main text with its summary schedule (aggregate expenditure, statutory transfers, debt service, summary by MDAs), Budget Office of the Federation, budgetoffice.gov.ng |
| Philippines | 2022 | Budget of Expenditures and Sources of Financing (BESF) FY2022, Table B.8/B.9 expenditure program by department and special purpose fund, or the People's Budget FY2022, Department of Budget and Management (dbm.gov.ph) |
| Philippines | 2023 | Budget of Expenditures and Sources of Financing (BESF) FY2023, Table B.8/B.9 expenditure program by department and special purpose fund, or the People's Budget FY2023, Department of Budget and Management (dbm.gov.ph) |
| Philippines | 2024 | Budget of Expenditures and Sources of Financing (BESF) FY2024, Table B.8/B.9 expenditure program by department and special purpose fund, or the People's Budget FY2024, Department of Budget and Management (dbm.gov.ph) |
| Solomon Islands | 2023 | 2023 Approved Recurrent and Development Estimates (mof.gov.sb). FY2023 (calendar year 2023); DOUBTFUL LEVEL: only complete table in the local file is the economic fiscal table (5 lines, exact); no ministry/head or function table found locally (Budget Strategy 2023 only gives aggregate ceilings); needed for ministry level: 2023 Approved Recurrent Estimates and Development Estimates (Ministry of Finance and Treasury, Solomon Islands, mof.gov.sb); the earlier 77.5% came from a few project lines; 100.00% of total |
| Sri Lanka | 2023 | Appropriation Act for 2023 / Budget Estimates 2023 Volume I, expenditure by ministry/head (Department of National Budget, treasury.gov.lk; Parliament of Sri Lanka, parliament.lk) |
| Sri Lanka | 2024 | Appropriation Act for 2024 / Budget Estimates 2024 Volume I, expenditure by ministry/head (Department of National Budget, treasury.gov.lk; parliament.lk) |

Cambodia 2022, 2023 and 2026 have a table at 62-69% of the total (the Budget-in-Brief's ministry table leaves
out sub-national budgets and debt); the full budget law's table would complete them. Marshall Islands 2021 has
only the supplemental budget (the main FY2021 Act would replace it); Samoa 2022 is at 101% (the Approved
Estimates 2021-22 would separate grants counted twice).
