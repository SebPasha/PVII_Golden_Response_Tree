"""The earlier run's other sources, reshaped into the current strategy format like the national plans
(reshape.py): sector plans, UNGA general-debate statements and budget programme lines. No model calls.

    cd migration && python3 sources.py <earlier run's data folder> <reshape.py's out folder> [--mapping=<run folder>]

Writes, for each source, <out>/<source>/strategies.csv, plans.csv and passages.csv in the columns
reshape.py writes, so map_run.py and viewer.py take them as they take the national plans:
  sector   one row per intervention of a sector plan or policy (llm/<c>/sector/<c>_sector_responses.xlsx);
           a plan edition per document, its period from the document table or the title
  unga     one row per theme a statement advances, with the speaker's words (llm/<c>/unga/<c>_unga_statements.xlsx,
           sheet hdi, present = Y); a plan edition per statement year
  budget   one row per programme line (union/budget_rows.csv, line_type = program); a plan edition per
           fiscal year. Overhead lines (administration, personnel) go to General Governance without a call.
           Each amount is also read in plain currency units (amount_base, budget_units.py); per country-year the
           rules in prep_budget() drop unreadable names, repeated lines and heading totals; where one table alone
           gives 90-102% of the stated total, it is the counted table and the other tables' lines stay as
           "another cut of the same budget: other table", not counted; each line gets its kind (budget_kind), heading
           total, national total and, in comparable years (90-102%), its share. Thailand's function, agency and
           Central Fund items read by hand (thai_budget_extra_items.csv) are added as lines of their own kind,
           never counted. A year with a complete table read by hand from its budget book (budget_tables/) counts
           that table, against the book's printed total, and keeps the earlier lines as another cut.
           <out>/budget_coverage.csv gives each country-year's coverage before and after.
With --mapping=<run folder>, each source is placed by <run folder>/mapping_<source>.csv (map_run.py), and
the instrument by <run folder>/instrument_<source>.csv (inst_run.py) where the mapping names none.
"""
import collections
import csv
import glob
import json
import os
import re
import sys

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
ARGS = [x for x in sys.argv[1:] if not x.startswith("--")]
RUN = next((x.split("=", 1)[1] for x in sys.argv[1:] if x.startswith("--mapping=")), "")
SRC, OUT = ARGS[0], ARGS[1]
csv.field_size_limit(10 ** 9)
sys.argv = [sys.argv[0]]
from reshape_common import REGION, NAMES, COLS, place, norm, jl, sheet_rows, also  # noqa: E402
from budget_units import resolve  # noqa: E402

COLS = COLS + ["amount", "currency", "amount_base", "unit_rule", "budget_kind", "heading_total", "national_total",
               "comparable", "share"]
docs = collections.defaultdict(dict)
for d in csv.DictReader(open(os.path.join(SRC, "union", "documents.csv"), encoding="utf-8")):
    docs[d["slug"]][norm(d["file"])] = d
nat = collections.defaultdict(list)   # the national plan periods, for an undated sector document
pp = os.path.join(OUT, "plans.csv")   # the national plans, when <out> is reshape.py's out folder
for p in csv.DictReader(open(pp, encoding="utf-8")) if os.path.exists(pp) else []:
    nat[p["slug"]].append((int(p["period_start"]), int(p["period_end"])))


def load(name):
    p = os.path.join(RUN, name)
    return {r["source_strategy_key"]: r for r in csv.DictReader(open(p, encoding="utf-8"))} if RUN and os.path.exists(p) else {}


# Sector periods the rules below get wrong, checked by hand (23 Nov 2026): (slug, document) -> (start, end, source)
PERIOD_FIX = {
    ("china", "CN Made in China 2025"): (2015, 2025, "known plan period (issued 2015, horizon 2025)"),
    ("vanuatu", "VU National Employment Policy 2025 to 2030"): (2025, 2030, "title"),
    ("nepal", "NEP LTS for Net Zero Emissions 2021"): (2021, 2050, "title year and the strategy's 2050 net-zero horizon"),
    ("thailand", "20 Year Thailand Digital Economy and Society Development Plan 2016"): (2016, 2035, "title: 20 years from 2016"),
    ("brunei", "Digital Economy Masterplan 2025"): (2020, 2025, "known plan period (launched 2020, horizon 2025)"),
}


def period(slug, doc):
    """(start, end, source) of a sector document: a hand fix, else a year range in its title, else the
    document table, else the one year in its title."""
    if (slug, doc) in PERIOD_FIX:
        return PERIOD_FIX[(slug, doc)]
    m = docs[slug].get(norm(doc))
    ys = re.findall(r"(?<!\d)((?:19|20)\d\d)(?:\s+(\d{2,4}))?(?!\d)", doc)
    for a, b in ys:
        if b:
            a, b = int(a), int(b) if len(b) == 4 else int(a[:2] + b)
            if b >= a:
                return a, b, "title"
    if m and m["plan_period_start"] and m["plan_period_end"]:
        return int(m["plan_period_start"]), int(m["plan_period_end"]), m["plan_period_source"] or "document"
    if ys:
        a = int(ys[0][0])
        if a >= 2030:   # a horizon year: the start is not in the title
            return min(2020, a), a, "title gives the horizon only; start set to 2020"
        return a, a + 4, "title gives one year; read as the first of five"
    a, b = max(nat.get(slug) or [(2020, 2025)])
    return a, b, "undated; shown with the latest national plan"


def row(**k):
    r = {c: "" for c in COLS}
    r.update(tree_version="v4", statement_type="commitment", quote_check="from the earlier run", n_editions=1)
    r.update(k)
    return r


def apply(r, mp, ins):
    """The placement and instrument: the mapping where it has run, else nothing (unmapped)."""
    node = (mp or {}).get("node_id", "")
    r.update(place(node))
    if mp:
        r.update(relation=mp["relation"], depth_basis="mapping prompt M_map_v4", confidence=mp["confidence"],
                 reason="; ".join(x for x in (mp["reason"], mp["map_note"], mp["proposal"]) if x),
                 tree_objective=mp.get("new_objective", ""), **(also(mp) if node else {}))
        for k in ("target", "instrument"):
            if mp[k + "_id"]:
                r.update({k + "_id": mp[k + "_id"], k + "_label": mp[k + "_label"]})
    else:
        r.update(relation="unmapped")
    if not r["instrument_label"] and ins and ins.get("instrument"):
        r.update(instrument_label=ins["instrument"] + (" (%s)" % ins["instrument_class"] if ins.get("instrument_class") else ""))


def write(kind, rows, plans, passages):
    d = os.path.join(OUT, kind)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "strategies.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        w.writeheader()
        for r in rows:
            w.writerow({k: json.dumps(v, ensure_ascii=False) if isinstance(v, list) else v for k, v in r.items()})
    with open(os.path.join(d, "passages.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["strategy_id", "country", "plan_id", "document", "page", "paragraph", "intervention",
                               "evidence", "agencies", "primary_risk"])
        w.writeheader()
        w.writerows(passages)
    pl = sorted(plans.values(), key=lambda p: (p["country"], p["period_start"], p["plan_id"]))
    for p in pl:
        p["n_strategies"] = sum(1 for r in rows if r["plan_id"] == p["plan_id"])
        p["n_on_lever"] = sum(1 for r in rows if r["plan_id"] == p["plan_id"] and r["lever_id"])
    with open(os.path.join(d, "plans.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(pl[0].keys()))
        w.writeheader()
        w.writerows(pl)
    lv = sum(1 for r in rows if r["lever_id"])
    print("%s: %d rows, %d distinct, %d editions, %d countries; on a lever %d (%.0f%%), unmapped %d" % (
        kind, len(rows), len({r["source_strategy_key"] for r in rows}), len(plans), len({r["slug"] for r in rows}),
        lv, 100 * lv / max(1, len(rows)), sum(1 for r in rows if not r["node_id"])))


def plan(plans, pid, slug, typ, label, title, a, b, src, status):
    return plans.setdefault(pid, dict(plan_id=pid, country=NAMES.get(slug, slug.replace("_", " ").title()), slug=slug,
                                      region=REGION[slug], doc_type=typ, edition=label, plan_title=title,
                                      period_start=a, period_end=b, published="", language="", status=status,
                                      period_source=src, source_documents=title, n_strategies=0, n_on_lever=0,
                                      tree_version="v4"))


def sector():
    MAP, INS = load("mapping_sector.csv"), load("instrument_sector.csv")
    rows, plans, ps, seq = [], {}, [], collections.Counter()
    for f in sorted(glob.glob(os.path.join(SRC, "llm", "*", "sector", "*_sector_responses.xlsx"))):
        slug = f.split(os.sep)[-3]
        if slug not in REGION:
            continue
        for _, r in sheet_rows(f):
            doc, nm = str(r.get("sector_document") or "").strip(), str(r.get("intervention_name") or "").strip()
            if not (doc and nm):
                continue
            a, b, src = period(slug, doc)
            pid = "%s_sector_%s" % (slug, norm(doc).replace(" ", "-")[:70])
            pl = plan(plans, pid, slug, "sector", doc, doc, a, b, src, "sector plan of the earlier run")
            seq[pid] += 1
            key = "%s|sector|%s" % (slug, nm.lower())
            rel, match = r.get("ndp_relation") or "", r.get("ndp_match") or ""
            basis = {"carried": "carried in the national plan as “%s”" % match if match else "carried in the national plan",
                     "broader_only": "the national plan covers it only broadly", "silent": "not in the national plan"}.get(rel, rel)
            refs = jl(r.get("source_refs"))
            x = row(strategy_id="%s#s%d" % (pid, seq[pid]), plan_id=pid, country=pl["country"], slug=slug,
                    region=REGION[slug], doc_type="sector", edition=doc, plan_title=doc, period_start=a, period_end=b,
                    name=nm, pillar=r.get("HDICategory") or "", related_risks=jl(r.get("related_risks")),
                    sdg_targets=jl(r.get("sdg_targets")), n_mentions=len(refs) or 1, refs=refs[:5],
                    quote=str(r.get("evidence") or ""), legal_or_plan_basis=basis, source_strategy_key=key,
                    first_edition=pid)
            apply(x, MAP.get(key), INS.get(key))
            rows.append(x)
            # the earlier run kept one evidence quote and the list of places it read the intervention at
            at = [(str(ref).split(" · ") + ["", ""])[:3] for ref in refs or [doc]]
            more = "; ".join("p.%s §%s" % (p.replace("p.", ""), q.replace("§", "")) for _, p, q in at[1:])
            ps.append(dict(strategy_id=x["strategy_id"], country=x["country"], plan_id=pid, document=at[0][0],
                           page=at[0][1].replace("p.", ""), paragraph=at[0][2].replace("§", ""),
                           intervention=nm + (" (also read at %s)" % more if more else ""),
                           evidence=x["quote"], agencies="", primary_risk=""))
    write("sector", rows, plans, ps)


def unga():
    MAP, INS = load("mapping_unga.csv"), load("instrument_unga.csv")
    rows, plans, ps, seq = [], {}, [], collections.Counter()
    for f in sorted(glob.glob(os.path.join(SRC, "llm", "*", "unga", "*_unga_statements.xlsx"))):
        slug = f.split(os.sep)[-3]
        if slug not in REGION:
            continue
        wb = openpyxl.load_workbook(f, read_only=True)
        spk = {}
        for _, s in sheet_rows(f):
            spk[str(s.get("statement_year"))] = "%s, %s" % (s.get("speaker_name") or "", s.get("speaker_role") or "")
        it = wb["hdi"].iter_rows(values_only=True)
        head = list(next(it))
        for v in it:
            r = dict(zip(head, v))
            if r.get("present") != "Y" or not r.get("evidence"):
                continue
            y = int(str(r["statement_year"])[:4])
            pid = "%s_unga_%d" % (slug, y)
            title = "Statement to the UN General Assembly general debate, %d" % y
            pl = plan(plans, pid, slug, "unga", "UNGA %d" % y, title, y, y, "statement year", spk.get(str(y), "").strip(", "))
            seq[pid] += 1
            ev = " ".join(str(r["evidence"]).split())
            key = "%s|unga|%d|%s" % (slug, y, r.get("category") or "")
            x = row(strategy_id="%s#s%d" % (pid, seq[pid]), plan_id=pid, country=pl["country"], slug=slug,
                    region=REGION[slug], doc_type="unga", edition="UNGA %d" % y, plan_title=title, period_start=y,
                    period_end=y, name=ev if len(ev) <= 180 else ev[:177].rsplit(" ", 1)[0] + "…",
                    objective=str(r.get("rationale") or ""), pillar=r.get("category") or "", statement_type="statement",
                    stated_urgency=r.get("salience") or "", n_mentions=1, quote=ev, institutional_lead=pl["status"],
                    source_strategy_key=key, first_edition=pid)
            apply(x, MAP.get(key), INS.get(key))
            rows.append(x)
            ps.append(dict(strategy_id=x["strategy_id"], country=x["country"], plan_id=pid, document=r.get("doc_name") or "",
                           page=str(r.get("evidence_page") or ""), paragraph="", intervention=r.get("category") or "",
                           evidence=ev, agencies="", primary_risk=""))
    write("unga", rows, plans, ps)


CLASS = {"development": "development programme", "standing_function": "standing function", "overhead": "overhead",
         "mixed": "mixed", "": "not classed"}


# Budget data errors found against hand-checked budget grids (2 Dec 2026).
# Thailand FY2024: the earlier run also took 12 "Central Fund" lines from Table III-19 (expenditures by receiving
# agency, 614,943.4 m baht), which Table I-4 already holds, so the lines summed to 118% of the total: Table I-4 only.
TABLE_ONLY = {("thailand", 2024): "Table I-4"}
# Lines that repeat another line of the same speech under another name: dropped (China, read by hand).
DUPLICATE_LINES = {
    ("china", 2026, "coordinated fiscal and financial policies to boost domestic demand"),  # the 100 bn fund, twice
    ("china", 2024, "education expenditure"),               # 164.9 bn = "Education" 164.936 bn of the main expenditures
    ("china", 2024, "science and technology allocation"),   # 370.8 bn = "Science and technology" 370.828 bn
}

# The kinds of budget line. Only programme lines (and China's transfers) count towards a year's coverage.
PROGRAMME, TRANSFER = "programme", "transfer to local governments"
OUTSIDE = "outside the general public budget"
PART = "part of another line"
OTHER_TABLE = "another cut of the same budget: other table"
COUNTED = {PROGRAMME, TRANSFER}
NOT_ADDED = "another cut of the same budget, not added to programme totals or coverage"
# China (budget speeches 2022-2026, read by hand 2 Dec 2026). The speech lists the central government's own main
# expenditures (defence, diplomacy, debt interest ...) and then names funds "the central government will allocate"
# that are paid to local governments as transfers; the lines under "Transfer payments to local governments" are
# transfers anyway. Special treasury bonds and the government-managed funds are outside the general public budget
# whose total the coverage divides by.
CHINA_TRANSFER = {  # name starts with, years
    "transfer payments for basic pension schemes": (2026,),
    "regular assistance funds for rural revitalization": (2026,),
    "follow-up rural revitalization assistance fund": (2022, 2024, 2025),
    "industries that help rural households increase their incomes": (2023,),   # the 175 bn assistance fund
    "award fund for granting": (2022, 2024, 2025, 2026),
    "subsidies for revitalization and development in old revolutionary base": (2026,),
    "prevention and control of air pollution": (2022, 2023, 2024, 2025, 2026),
    "prevention and control of water pollution": (2022, 2024, 2025, 2026),
    "prevention and control of soil pollution": (2024, 2025, 2026),
}
CHINA_OUTSIDE = {  # ultra-long special treasury bonds
    "consumer goods trade-in programs": (2025, 2026),
    "major national strategies and security capacity-building": (2026,),
    "large-scale equipment upgrades": (2026,),
}
CHINA_PART = {("china", 2024, "basic research"): "inside Science and technology (370.828 bn yuan)"}
# Items of a hand-checked grid that stay out, with the reason (budget_coverage.csv)
LEFT_OUT = {("china", 2026): "Central Budget Stabilization Fund (100.3 bn yuan) left out: the speech gives it as the "
                             "2025 outturn drawn into the 2026 budget, a financing item, not an expenditure line"}
# Stated totals the earlier run read wrongly (checked against the lines, 2 Dec 2026); left as read, noted here
WRONG_TOTAL = {
    ("india", 2022): "the stated total was read as 0.3945 lakh crore; the Union budget is about 39.45 lakh crore",
    ("india", 2023): "the stated total was read as 0.45 lakh crore; the Union budget is about 45 lakh crore",
    ("maldives", 2015): "the stated total (25 million) comes from another table, not the budget's total",
    ("nigeria", 2025): "the stated total is the Ministry of Defence's (3.1 trillion naira), not the national budget's",
}
# Stated totals that are not the national budget's, found against IMF general government spending (23 Dec 2026):
# the year stays on the page, but is not counted as comparable until the full budget book is read
PARTIAL = {
    ("india", 2021): "the stated total (2.24 lakh crore rupees) is the Health and Wellbeing annexure of the budget "
                     "speech, about 6% of the Union budget",
    ("marshall_islands", 2021): "the stated total (16.4 million US dollars) is a supplemental appropriation, about "
                                "9% of government spending",
    ("maldives", 2007): "the stated total (1.2 million) comes from the functional classification table in other "
                        "units; the ministry lines are in rufiyaa",
}
# Years whose amounts were all read in the wrong unit: (multiplier, why). The digits are the document's own; the
# unit is the one the document's table states, and the corrected total is set against IMF general government
# spending for the year (ratio in brackets; before the fix every one of these was off by 100,000 times or more).
UNIT_FIX = {
    ("rwanda", 2017): (1e-12, "amounts were read a thousand times too large and then as billions; the total is "
                              "1,949.4 billion francs (IMF ratio 1.01)"),
    ("rwanda", 2020): (1e6, "the table is in million francs; the total is 2,876.9 billion francs (0.90)"),
    ("rwanda", 2025): (1e6, "the table is in million francs; the total is 5,690.1 billion francs (1.05)"),
    ("afghanistan", 2022): (1e-6, "amounts are in afghanis, not millions; the total is 473.0 billion afghanis (2.29, "
                                  "still outside the 0.5 to 2 band: the year the book covers needs checking)"),
    ("nepal", 2022): (1e5, "the tables are in lakh rupees (Rs. in '00000); the total is 1,793.8 billion rupees "
                           "(1.38)"),
}
UNREADABLE = re.compile(r"[\u0E00-\u0E7F]")   # Thai script: Khmer text the earlier run read in the wrong script
EXTRA = os.path.join(HERE, "thai_budget_extra_items.csv")
# One complete table per country-year, read by hand from an official budget book (Dec 2026), with the printed total it
# adds to: budget_tables/<slug>_<year>.csv (name, amount, unit, scale, table, page, book, url, level, note) and
# budget_tables/totals.csv (slug, fiscal_year, total, unit, scale, book, page, basis, lines_sum, note). Where a year has
# a table, its lines are the counted lines and the earlier run's lines stay as another cut of the same budget.
TABLES_DIR = os.path.join(HERE, "budget_tables")


def num0(x):
    try:
        return float(str(x).replace(",", "").strip())
    except ValueError:
        return None


def book_tables():
    tables, totals = {}, {}
    p = os.path.join(TABLES_DIR, "totals.csv")
    for r in csv.DictReader(open(p, encoding="utf-8")) if os.path.exists(p) else []:
        t, sc = num0(r["total"]), num0(r["scale"] or "1")
        totals[(r["slug"], int(r["fiscal_year"]))] = dict(r, _total=t * sc if t is not None and sc else None)
    for f in sorted(glob.glob(os.path.join(TABLES_DIR, "*_[12][0-9][0-9][0-9].csv"))):
        slug, y = os.path.basename(f)[:-4].rsplit("_", 1)
        rs = []
        for r in csv.DictReader(open(f, encoding="utf-8")):
            a, sc = num0(r["amount"]), num0(r.get("scale") or "1")
            if not " ".join((r["name"] or "").split()) or a is None or sc is None:
                continue
            rs.append(dict(slug=slug, fiscal_year=y, program_name=" ".join(r["name"].split()), program_code="",
                           program_description=" ".join((r.get("note") or "").split()),
                           strategy_name=r.get("table", ""), strategy_code="", line_type="program",
                           amount=r["amount"], currency_unit=r.get("unit", ""), programme_class="",
                           scale_word="", source_location="%s, %s, p%s" % (r.get("book", ""), r.get("table", ""),
                                                                           r.get("page", "")),
                           _base=a * sc, _unit_rule="budget book table (scale %g)" % sc, _kind=PROGRAMME,
                           _url=r.get("url", ""), _level=r.get("level", "")))
        tables[(slug, int(y))] = rs
    return tables, totals


def same_programme(MAP):
    """One placement for a budget programme whose name differs between years only in spelling
    ("Program" and "programme", punctuation). Where its spellings got a family and levers of that
    family, the family: the lines agree on the purpose, not on one action. Otherwise the surer
    placement, then the more specific (lever, family, General branch), then the first by name."""
    rank, sure = {"L3": 0, "L2": 1, "STD": 2}, {"high": 0, "medium": 1, "low": 2}
    groups = collections.defaultdict(list)
    for k in MAP:
        slug, _, nm = k.split("|", 2)
        groups[(slug, " ".join(re.sub(r"[\W_]+", " ", nm.replace("programme", "program")).split()))].append(k)
    out = dict(MAP)
    for (_, nm), ks in groups.items():
        if not nm or len({MAP[k]["node_id"] for k in ks}) < 2:
            continue
        fams = {MAP[k]["family_id"] for k in ks}
        at_family = [k for k in ks if MAP[k]["level"] == "L2"]
        if len(fams) == 1 and "" not in fams and at_family:
            win = min(at_family)
        else:
            win = min(ks, key=lambda k: (sure.get(MAP[k]["confidence"], 3), rank.get(MAP[k]["level"], 3), k))
        note = "; ".join(x for x in (MAP[win]["map_note"], "placed with the same programme of another year") if x)
        for k in ks:
            if MAP[k]["node_id"] != MAP[win]["node_id"]:
                out[k] = dict(MAP[win], source_strategy_key=k, map_note=note)
    return out


def kind_of(slug, y, r):
    nm = " ".join((r["program_name"] or "").split()).lower()
    if slug == "china":
        if (slug, y, nm) in CHINA_PART:
            return PART
        if r["strategy_name"].startswith("Government-managed funds") or any(
                nm.startswith(k) and y in ys for k, ys in CHINA_OUTSIDE.items()):
            return OUTSIDE
        if r["strategy_name"].startswith("Transfer payments to local") or any(
                nm.startswith(k) and y in ys for k, ys in CHINA_TRANSFER.items()):
            return TRANSFER
    return PROGRAMME


def heading_totals(code, rows):
    """A parent code whose child codes sum to it within 2% is a heading total, not a programme. Codes are compared
    within one table (source location). Returns the parents found."""
    out = []
    by = collections.defaultdict(list)
    for r in rows:
        if r["program_code"].strip() and r["_base"]:
            by[r["source_location"]].append(r)
    for rs in by.values():
        cs = [(r["program_code"].strip(), r) for r in rs]
        for c, r in cs:
            ch = [x for cx, x in cs if x is not r and cx.startswith(c) and len(cx) > len(c)]
            if len(ch) < 2:
                continue
            cc = {x["program_code"].strip() for x in ch}
            direct = [x for x in ch if not any(x["program_code"].strip() != o and x["program_code"].strip().startswith(o)
                                               for o in cc)]
            if abs(sum(x["_base"] for x in direct) - r["_base"]) <= 0.02 * r["_base"]:
                out.append(r)
    return out


def pct(x):
    return "" if x is None else "%.1f" % (100 * x)


def prep_budget():
    """The earlier run's budget rows, cleaned by the rules above. Returns the kept lines (with _base, _kind,
    _heading, _national, _comparable) and one coverage row per country-year (budget_coverage.csv)."""
    years = collections.defaultdict(list)
    for r in csv.DictReader(open(os.path.join(SRC, "union", "budget_rows.csv"), encoding="utf-8")):
        if r["slug"] in REGION and r["fiscal_year"]:
            years[(r["slug"], int(r["fiscal_year"]))].append(r)
    keep, cov = [], []
    TABLES, TOTALS = book_tables()
    for k in list(TABLES) + list(TOTALS):
        years.setdefault(k, [])
    for (slug, y), rows in sorted(years.items()):
        resolve(rows)
        if (slug, y) in UNIT_FIX:
            for r in rows:
                if r.get("_base") is not None:
                    r["_base"] *= UNIT_FIX[(slug, y)][0]
                    r["_unit_rule"] = "unit corrected for the year"
        grand = next((r["_base"] for r in rows if r["line_type"] == "grand_total" and r["_base"]), None)
        tot = TOTALS.get((slug, y))
        book_total = ""
        if tot and tot["_total"]:
            if grand and abs(grand - tot["_total"]) > 0.005 * tot["_total"]:
                book_total = "stated total corrected from %.0f to %.0f (%s, p%s)" % (grand, tot["_total"], tot["book"], tot["page"])
            grand = tot["_total"]
        heads = {}
        for r in rows:
            if r["line_type"] == "strategy_total" and r["_base"]:
                for k in (r["strategy_code"].strip(), r["strategy_name"].strip().lower()):
                    if k:
                        heads.setdefault(k, r["_base"])
        lines = [r for r in rows if r["line_type"] == "program" and " ".join((r["program_name"] or "").split())]
        removed = collections.Counter()
        def drop(rs, why):
            for r in rs:
                if r in lines:
                    lines.remove(r)
                    removed[why] += 1
        for r in lines:
            r["_kind"] = kind_of(slug, y, r)
        cnt = lambda: sum(r["_base"] or 0 for r in lines if r["_kind"] in COUNTED)
        before = cnt() / grand if grand else None
        drop([r for r in lines if slug == "cambodia" and UNREADABLE.search(r["program_name"])],
             "name unreadable (Khmer read as Thai script)")
        if (slug, y) in TABLE_ONLY:
            drop([r for r in lines if not r["source_location"].startswith(TABLE_ONLY[(slug, y)])],
                 "outside %s (hand rule)" % TABLE_ONLY[(slug, y)])
        drop([r for r in lines if (slug, y, " ".join(r["program_name"].split()).lower()) in DUPLICATE_LINES],
             "repeats another line under another name (hand list)")
        seen = set()
        dup = []
        for r in lines:
            k = (" ".join(r["program_name"].split()).lower(), r["amount"], r["program_code"].strip())
            if k in seen:
                dup.append(r)
            seen.add(k)
        drop(dup, "exact duplicate (same name, code and amount)")
        drop(heading_totals(slug, lines), "heading total (child codes sum to it within 2%)")
        flag = ""
        book = TABLES.get((slug, y))
        if book:
            for r in lines:   # kept and shown, not counted: the book's table is the counted cut
                if r["_kind"] in COUNTED:
                    r["_kind"] = OTHER_TABLE
            same = {(r["program_name"].lower(), round(r["_base"], -3)) for r in book}
            drop([r for r in lines if r["_base"] and (" ".join(r["program_name"].split()).lower(), round(r["_base"], -3)) in same],
                 "same line as in the budget book table")
            lines += [dict(r) for r in book]
            b = book[0]
            flag = "counted table: %s (%s, %d lines by %s)" % (b["strategy_name"][:60], b["source_location"].split(",")[0],
                                                              len(book), b["_level"] or "line")
        tables = collections.defaultdict(float)
        for r in lines:
            if r["_kind"] in COUNTED:
                tables[r["source_location"]] += r["_base"] or 0
        wrong = (slug, y) in PARTIAL or ((slug, y) in WRONG_TOTAL and not (tot and tot["_total"]))
        if not book and grand and cnt() > 1.02 * grand and len(tables) > 1 and not wrong:
            fit = sorted((abs(1 - v / grand), t) for t, v in tables.items() if 0.90 <= v / grand <= 1.02)
            if fit:
                t = fit[0][1]
                for r in lines:   # kept and shown, not counted in coverage or shares
                    if r["source_location"] != t and r["_kind"] in COUNTED:
                        r["_kind"] = OTHER_TABLE
                flag = "counted table: %s (%s%% of the total alone)" % (t[:60], pct(tables[t] / grand))
            else:
                flag = "lines from %d tables; none alone gives 90-102%% of the total, so nothing dropped" % len(tables)
        after = cnt() / grand if grand else None
        comparable = after is not None and 0.90 <= after <= 1.02 and not wrong
        units = collections.Counter(r.get("_unit_rule", "") for r in lines)
        if not grand:
            cause = "no stated total for the year"
        elif not lines:
            cause = "no programme lines for the year"
        elif comparable:
            cause = flag if flag.startswith("counted table") else ""
        elif after > 1.02:
            cause = flag or "lines sum to more than the stated total (overlapping lines or a wrong total)"
        else:
            cause = "lines cover part of the stated total (the source names only some programmes)" if after > 0.05 else \
                "lines cover almost none of the stated total (the total or the units are likely wrong)"
        if removed["name unreadable (Khmer read as Thai script)"] and not cnt():
            cause = "every line with an amount has an unreadable name"
        if (slug, y) in PARTIAL:   # the lines may add up to the stated total; it is the total that is not the budget's
            cause = PARTIAL[(slug, y)]
        elif wrong:
            cause = "; ".join(x for x in (cause, WRONG_TOTAL[(slug, y)]) if x)
        if (slug, y) in UNIT_FIX:
            cause = "; ".join(x for x in (cause, "unit corrected: " + UNIT_FIX[(slug, y)][1]) if x)
        if book and not comparable:
            cause = "; ".join(x for x in (cause, flag) if x)
        if tot and not book:
            cause = "; ".join(x for x in (cause, tot["note"]) if x)
        if book_total:
            cause = "; ".join(x for x in (cause, book_total) if x)
        if LEFT_OUT.get((slug, y)):
            cause = "; ".join(x for x in (cause, LEFT_OUT[(slug, y)]) if x)
        for r in lines:
            hk = r["strategy_code"].strip() or r["strategy_name"].strip().lower()
            if r["_kind"] == TRANSFER and slug == "china":
                hk = next((k for k in heads if k.startswith("transfer payments to local")), hk)
            r["_heading"] = heads.get(hk) or heads.get(r["strategy_name"].strip().lower())
            r["_national"], r["_comparable"] = grand, comparable and r["_kind"] in COUNTED
        keep += lines
        cov.append(dict(country=NAMES.get(slug, slug), slug=slug, fiscal_year=y,
                        currency=next((r["currency_unit"] for r in rows if r["currency_unit"]), ""),
                        stated_total=("%.0f" % grand) if grand else "", lines_kept=len(lines),
                        lines_counted=sum(1 for r in lines if r["_kind"] in COUNTED),
                        coverage_before_pct=pct(before), coverage_after_pct=pct(after),
                        comparable="Y" if comparable else "", gap_cause=cause,
                        removed="; ".join("%s: %d" % kv for kv in sorted(removed.items())),
                        not_counted="; ".join("%s: %d" % kv for kv in sorted(collections.Counter(
                            r["_kind"] for r in lines if r["_kind"] not in COUNTED).items())),
                        units="; ".join("%s: %d" % kv for kv in sorted(units.items()) if kv[0])))
    for r in csv.DictReader(open(EXTRA, encoding="utf-8")):
        y = int(r["fiscal_year"])
        keep.append(dict(slug="thailand", fiscal_year=str(y), program_name=r["name"], program_code="",
                         program_description="", strategy_name=r["table"], strategy_code="", line_type="program",
                         amount=r["amount"], currency_unit=r["unit"], programme_class="", scale_word="million",
                         source_location="%s, %s, p%s" % (r["book"], r["table"], r["page"]), _base=float(r["amount"]) * 1e6,
                         _unit_rule="scale word", _kind=r["budget_kind"], _heading=None, _national=None,
                         _comparable=False, _note=r["note"]))
    th = collections.Counter((int(r["fiscal_year"]), r["budget_kind"]) for r in csv.DictReader(open(EXTRA, encoding="utf-8")))
    for x in cov:
        add = ["%s: %d (hand file)" % (k, v) for (yy, k), v in sorted(th.items()) if x["slug"] == "thailand" and yy == x["fiscal_year"]]
        if add:
            x["not_counted"] = "; ".join(s for s in [x["not_counted"]] + add if s)
    with open(os.path.join(OUT, "budget_coverage.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, list(cov[0].keys()))
        w.writeheader()
        w.writerows(cov)
    return keep, cov


def share_text(x):
    """A line's share, in comparable years only: of its heading where the heading has a total, else of the budget."""
    if not x["_comparable"] or not x["_base"]:
        return ""
    if x["_heading"]:
        return "%s%% of its heading" % pct(x["_base"] / x["_heading"])
    return "%s%% of the national budget" % pct(x["_base"] / x["_national"])


def one_placement(rows):
    """One placement for a programme across years. same_programme() aligns the model's answers; this also covers a
    programme that the earlier run classed as overhead in one year (General Governance by rule) and mapped in
    another, or that the model left unmapped in one year: the model's placement on the tree wins, the surer first;
    where the model placed none, the overhead rule's."""
    from reshape_common import ALSO
    sure = {"high": 0, "medium": 1, "low": 2}
    groups = collections.defaultdict(list)
    for x in rows:
        groups[(x["slug"], " ".join(re.sub(r"[\W_]+", " ", x["name"].lower().replace("programme", "program")).split()))].append(x)
    n = 0
    for xs in groups.values():
        if len({x["node_id"] for x in xs}) < 2:
            continue
        mapped = [x for x in xs if x["node_id"] and x["confidence"] != "rule"] or [x for x in xs if x["node_id"]]
        win = min(mapped, key=lambda x: (sure.get(x["confidence"], 3), str(x["period_start"])))
        for x in xs:
            if x["node_id"] != win["node_id"]:
                x.update(place(win["node_id"]))
                x.update({k: win[k] for k in ["relation", "depth_basis", "confidence", "tree_objective"] + list(ALSO)})
                x["reason"] = "; ".join(y for y in (win["reason"], "placed with the same programme of another year") if y)
                n += 1
    print("budget: %d lines given the placement of the same programme in another year" % n)


def budget():
    MAP, INS = same_programme(load("mapping_budget.csv")), load("instrument_budget.csv")
    rows, plans, ps, seq = [], {}, [], collections.Counter()
    lines, cov = prep_budget()
    for r in lines:
        slug, nm = r["slug"], " ".join((r["program_name"] or "").split())
        y = int(r["fiscal_year"])
        pid = "%s_budget_%d" % (slug, y)
        title = "National budget, fiscal year %d" % y
        pl = plan(plans, pid, slug, "budget", "Budget %d" % y, title, y, y, "fiscal year", "budget of the earlier run")
        seq[pid] += 1
        key = "%s|budget|%s" % (slug, nm.lower())
        kind = r["_kind"]
        x = row(strategy_id="%s#s%d" % (pid, seq[pid]), plan_id=pid, country=pl["country"], slug=slug,
                region=REGION[slug], doc_type="budget", edition="Budget %d" % y, plan_title=title, period_start=y,
                period_end=y, name=nm, objective=" ".join((r["program_description"] or "").split()),
                pillar=r["strategy_name"] or "",
                statement_type=kind if kind not in (PROGRAMME,) else CLASS.get(r["programme_class"], r["programme_class"]),
                n_mentions=1, quote="", source_strategy_key=key, first_edition=pid, amount=r["amount"],
                currency=r["currency_unit"], amount_base=("%.0f" % r["_base"]) if r["_base"] is not None else "",
                unit_rule=r.get("_unit_rule", ""), budget_kind=kind,
                heading_total=("%.0f" % r["_heading"]) if r["_heading"] else "",
                national_total=("%.0f" % r["_national"]) if r["_national"] else "",
                comparable="Y" if r["_comparable"] else "", share=share_text(r))
        if r["programme_class"] == "overhead":
            x.update(place("H-SGO"))
            x.update(relation="placed", depth_basis="overhead line: General Governance by rule, no call",
                     confidence="rule", reason="administration or personnel line of the budget")
            ins = INS.get(key)
            if ins and ins.get("instrument"):
                x.update(instrument_label=ins["instrument"])
        else:
            apply(x, MAP.get(key), INS.get(key))
        rows.append(x)
        ps.append(dict(strategy_id=x["strategy_id"], country=x["country"], plan_id=pid,
                       document=r["source_location"] + (" (%s)" % r["_url"] if r.get("_url") else ""),
                       page="", paragraph=r["program_code"],
                       intervention=nm, evidence="%s %s %s" % (r["amount"], r["currency_unit"], "· " + r["program_description"] if r["program_description"] else ""),
                       agencies="", primary_risk=""))
    one_placement(rows)
    write("budget", rows, plans, ps)
    ok = sum(1 for c in cov if c["comparable"])
    print("budget coverage: %d of %d country-years comparable (90-102%%); budget_coverage.csv written" % (ok, len(cov)))


if __name__ == "__main__":
    sector()
    unga()
    budget()
