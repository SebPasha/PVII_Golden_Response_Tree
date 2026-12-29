"""Write the platform page: three tabs (Methodology, Regional overview, Country explorer) with an RHDR | SDG switch.

    cd migration && python3 platform_page.py <folder with the migration outputs> <out folder>/index.html

It runs viewer.py first, on the same data, and keeps that five-tab page beside this one as workbench.html (the team's
working page: Comparator, Timeline, country plants, the lever fan). Both pages read the same rows_*.js and detail/.
The page is platform_template.html with platform.js, platform_charts.js, platform_tabs.js and oak.js (the oak and its sky) put in.
No model calls. Plan: https://claude.ai/artifact/5w6wuDeW1UrivfCEHGTmho (14 December 2026).
"""
import csv
import datetime
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")
OUT = os.path.abspath(sys.argv[2] if len(sys.argv) > 2 else os.path.join(SRC, "page", "index.html"))
PAGE = os.path.dirname(OUT)

# the five-tab page, and the data it is built from
sys.argv = [os.path.join(HERE, "viewer.py"), SRC, os.path.join(PAGE, "workbench.html")]
sys.path.insert(0, HERE)
import viewer as V   # noqa: E402  (a script: importing it writes workbench.html, rows_*.js, detail/ and the app files)

data = {k: V.data[k] for k in ("built", "pillars", "subpillars", "holding", "risks", "groups", "families", "levers", "set", "wmap", "kmsg")}
rg = V.data["regional"] or {}
plans = data["set"]["plans"]
slug_of = {c["name"]: c["slug"] for c in data["set"]["countries"]}

# each response of a latest plan as the re-score read it (rescore_run.py, 9 December 2026): the concept note's four
# orientation levels (1 inactive ... 4 transformative) and how urgently the risk is described (-2 absent ... 2 crisis).
# A response read from its name alone (no paragraph, no quote) is left out, as in regional.py.
ORI = {"inactive": 1, "reactive": 2, "proactive": 3, "transformative": 4}
RES = {}
_rp = os.path.join(HERE, "run", "rescore.csv")
if os.path.exists(_rp):
    for r in csv.DictReader(open(_rp, encoding="utf-8")):
        RES[(r["plan_id"], r["source_strategy_key"])] = r
sids = data["set"]["sids"]
quote_only = {}
# responses that answer Democratic Backsliding as an opportunity: reforms that strengthen a safeguard (backsliding.py)
csv.field_size_limit(10 ** 9)
OPP = {(r["plan_id"], int(r["strategy_id"].split("#s")[1])) for r in csv.DictReader(open(os.path.join(SRC, "strategies.csv"), encoding="utf-8"))
       if json.loads(r.get("risk_links") or "{}").get("Democratic Backsliding", {}).get("link") == "uses"}
for row in data["set"]["rows"]:
    x = RES.get((plans[row[0]]["id"], sids[row[14]]))
    ok = x and (x["basis"] == "paragraph" or row[15][1])
    row.extend([ORI.get(x["orientation"], 0), int(x["risk_urgency"])] if ok else [0, None])
    row.append(int((plans[row[0]]["id"], row[15][0]) in OPP))
    if ok:
        q = quote_only.setdefault(plans[row[0]]["c"], [0, 0])
        q[0] += x["basis"] == "quote"
        q[1] += 1

# country context: income per person over time (for peers and for plans written at the same income level) and the
# latest value of each storm's exposure series (compare.py; the sources are named on the page)
cmp_ = json.load(open(os.path.join(SRC, "compare.json"), encoding="utf-8")) if os.path.exists(os.path.join(SRC, "compare.json")) else {}
themes = [{k: t.get(k) for k in ("id", "label", "exposure", "exposure_label", "higher_is_more", "short", "src")}
          for t in cmp_.get("themes", []) if t["id"].startswith("risk:")]
ctx = {}
for slug, c in cmp_.get("countries", {}).items():
    ctx[slug] = {t["exposure"]: [c.get(t["exposure"]), c.get(t["exposure"] + "_year")] for t in themes if c.get(t["exposure"]) is not None}
gdp = {}
_cc = os.path.join(HERE, "country_context.csv")
if os.path.exists(_cc):
    for r in csv.DictReader(open(_cc, encoding="utf-8")):
        if r["gdp_ppp"] and int(r["year"]) >= 2000:
            gdp.setdefault(r["slug"], {})[r["year"]] = round(float(r["gdp_ppp"]))

ind = {}
for name, v in (rg.get("indices", {}).get("countries") or {}).items():
    if name in slug_of and v.get("aln"):
        ind[slug_of[name]] = {"aln": v["aln"], "pri": v["pri"], "years": v.get("aln_years", []),
                              "sub": {k: x[1] for k, x in (v.get("aln_sub") or {}).items()}}

# budget money by SDG goal. Budget lines carry no SDG tags, so a line placed on a framework family takes the goal mix of
# all national responses on that family (a response naming several goals gives each an equal part); lines on no family
# (general branches) are left out, and the page says what share of the money that reading covers.
csv.field_size_limit(10 ** 9)
fam_goal = {}
for r in csv.DictReader(open(os.path.join(SRC, "strategies.csv"), encoding="utf-8")):
    gs = {int(t.split(".")[0]) for t in json.loads(r["sdg_targets"] or "[]") if t.split(".")[0].isdigit()} & set(range(1, 18))
    if r["family_id"] and gs:
        m = fam_goal.setdefault(r["family_id"], {})
        for g in gs:
            m[g] = m.get(g, 0) + 1 / len(gs)
_bp = os.path.join(SRC, "budget", "strategies.csv")
if os.path.exists(_bp):
    bmoney = {}
    for r in csv.DictReader(open(_bp, encoding="utf-8")):
        s = r["slug"]
        if s not in ind or r.get("comparable") != "Y" or r.get("statement_type") == "overhead" or not r.get("amount_base"):
            continue
        try:
            yr, a = int(r["period_start"]), float(r["amount_base"])
        except ValueError:
            continue
        if yr not in ind[s]["years"]:
            continue
        b = bmoney.setdefault(s, [0.0, {}])
        b[0] += a
        m = fam_goal.get(r["family_id"])   # main placement only, as on the RHDR side
        if m:
            t = sum(m.values())
            for g, w in m.items():
                b[1][g] = b[1].get(g, 0) + a * w / t
    for s, (tot, gm) in bmoney.items():
        on = sum(gm.values())
        if tot and on:
            ind[s]["sdg"] = {"g%d" % g: round(v / on, 4) for g, v in gm.items()}
            ind[s]["sdg_cov"] = round(on / tot, 3)

# budget money by country, year and place on the tree (main placement only, programme lines of comparable years), so
# the plans-and-budgets band can follow the page's country, plan-year, framework and branch filters. key: "leaf|family"
# where leaf is the RHDR subpillar or standard (general) branch, "" when the line sits on no branch
bm = {}
if os.path.exists(_bp):
    _fam_sp = {f["family_id"]: f.get("subpillar_code") for f in data["families"]}
    _lev_fam = {l["lever_id"]: l.get("family_id") for l in data["levers"]}
    _grp_sp = {g["group_id"]: g.get("subpillar_code") for g in data["groups"]}
    _hold = {h["id"] for h in data["holding"]} - {"H-GOAL"}
    for r in csv.DictReader(open(_bp, encoding="utf-8")):
        if r.get("comparable") != "Y" or r.get("statement_type") == "overhead" or not r.get("amount_base"):
            continue
        try:
            yr, a = int(r["period_start"]), float(r["amount_base"])
        except ValueError:
            continue
        fam = r["family_id"] or _lev_fam.get(r["lever_id"]) or ""
        leaf = _fam_sp.get(fam) or (r["node_id"] if r["node_id"] in _hold else _grp_sp.get(r.get("group_id") or "")) or ""
        k = leaf + "|" + (fam if fam in fam_goal else "")
        d = bm.setdefault(r["slug"], {}).setdefault(str(yr), {})
        d[k] = d.get(k, 0) + a
    for s_ in bm.values():
        for y, d in s_.items():
            t = sum(d.values()) or 1
            s_[y] = {k: round(v / t, 5) for k, v in d.items() if v / t >= 1e-5}

data["plat"] = {
    "bm": bm, "famgoal": {f: {str(g): round(w / sum(m.values()), 4) for g, w in m.items()} for f, m in fam_goal.items() if m},
    # the plan each country is read from (regional.py: its latest national edition with at least 30 responses)
    "latest": {v["slug"]: v["plan_id"] for v in (rg.get("countries") or {}).values()},
    "min_n": (rg.get("checks") or {}).get("min_n_rule", 30),
    # the day the page was built (the footer shows it beside the tree's own date); PVII_BUILD_DATE pins it
    "built": os.environ.get("PVII_BUILD_DATE") or datetime.date.today().isoformat(),
    "regions": rg.get("regions", []), "subs": rg.get("subs", {}),
    "messages": {k: v for k, v in (rg.get("messages") or {}).items() if not k.startswith("_")},
    "budget": ind, "sub_pillar": rg.get("sub_pillar", {}),
    "quote_only": [data["set"]["countries"][c]["slug"] for c, q in quote_only.items() if q[0] > 0.5 * q[1]],
    "themes": themes, "ctx": ctx, "gdp": gdp, "context_source": cmp_.get("context_source", ""),
    "sdg_goals": json.load(open(os.path.join(HERE, "..", "workflow", "vocab", "lists.json"), encoding="utf-8"))["sdg_goals"],
}

html = open(os.path.join(HERE, "platform_template.html"), encoding="utf-8").read()
blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
for mark, fn in (("/*OAK*/", "oak.js"), ("/*FOREST*/", "forest.js"), ("/*PLATFORM_JS*/", "platform.js"), ("/*PLATFORM_CHARTS*/", "platform_charts.js"), ("/*PLATFORM_TABS*/", "platform_tabs.js")):
    html = html.replace(mark, open(os.path.join(HERE, fn), encoding="utf-8").read())
html = html.replace("/*PLATFORM_DATA*/null", blob)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
# the offline cache is named after this page, so a phone drops the old copy when a new one is published
sw = open(os.path.join(HERE, "app", "sw.js"), encoding="utf-8").read()
open(os.path.join(PAGE, "sw.js"), "w", encoding="utf-8").write(sw.replace("__VERSION__", hashlib.sha1(html.encode("utf-8")).hexdigest()[:10]))
print("wrote %s: the platform page, %.0f KB (the five-tab page is workbench.html beside it)" % (os.path.basename(OUT), len(html) / 1024))
