"""Country comparison over the whole database: where each country's plans are strong, how that changed from
plan to plan, which countries are its peers, and what a country strong on a problem could pass to a peer
facing the same problem. No model calls; step S (s_run.py) writes the prose from what this finds.

    cd migration && python3 compare.py <folder from reshape.py and sources.py>      # writes <folder>/compare.json

Reads strategies.csv and plans.csv (national plans and visions) and sector/ (sector plans, shown beside them),
country_groups.json (income group, RHDR value), country_context.csv (World Bank demographic and income series,
context_fetch.py) and ../tree/v4/levers_v4.csv (literature backing of each lever).

Themes. A theme is one of three demographic problems found by wording (THEMES below, the same patterns the
page uses), one of the eleven megatrend storms (the response's own risk tags), or one of the RHDR subpillars
(the response's framework family).

Strength of a country on a theme, read from its latest national plan with at least 30 responses (else the
latest plan or vision), as the mean of four percentile ranks among all countries:
  weight      share of the plan's responses on the theme;
  breadth     share of the plan's distinct levers (or families, where a response has no lever) that the
              theme's responses reach, so a long plan does not win by length;
  specificity share of the theme's responses with a quantified target or monitoring;
  continuity  share of the country's national plans and visions with at least one response on the theme.
The ranks are taken among the countries with at least one response on the theme; a country with none
scores 0. This measures what the plans say, not what happened.

Peers: the World Bank income group, the RHDR group, how exposed each country is to each theme's problem
(a published series per theme, EXPOSURE below) and "policy twins", the countries whose latest plan spreads its
responses over the 33 framework families most alike (cosine similarity), with a simple clustering of those profiles.

Lessons for a learner L from a teacher T on a theme: T faces the problem about as much as L and scores higher;
the lessons are the levers where T has responses on the theme and L has none on the theme in any of its
national plans or visions, with T's responses as evidence, whether L does it in a sector plan, and how well the
literature backs the lever.

Every theme is read the same way (9 Dec 2026, Sebastian: demography gets no special treatment; the storms and
subpillars are brought up to its standard, nothing is taken from it): one exposure series and one exposure
ranking per theme, one rule for who can teach whom, stage matching on the theme's own series, the same weak-theme
threshold and number of weak themes per area, the "stood where you stand" timing (AHEAD) for every theme with a
level series, and the page reading the same responses on a theme as the scores do.
"""
import csv
import json
import math
import os
import re
import sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
csv.field_size_limit(10 ** 9)
MIN_N = 30
INC_ORDER = ["LIC", "LMIC", "UMIC", "HIC"]

# The demographic problems. Patterns run on the response's name, objective, target group and quote, here and
# on the page (keep them plain: no look-behind, case-insensitive).
THEMES = {
    "ageing": {
        "label": "Ageing population",
        "pattern": r"\b((ageing|aging)(?! (aircraft|infrastructure|fleet|assets?|equipment|facilit|pipe|bridge|plant|vessel|network|power))|aged society|older (people|persons?|adults?|workers?|citizens?)|elderly|elders?\b|"
                   r"old[- ]age|pensions?|retire(ment|es?)?\b|long[- ]term care|nursing care|senior citizens?|seniors\b|"
                   r"longevity|silver (economy|industry|age)|dementia|later life|lifelong (working|employment)|"
                   r"all generations|across generations)",
        "exposure": "pop65", "higher_is_more": True,
        "exposure_label": "people 65 and over, % of population",
    },
    "fertility": {
        "label": "Low fertility, families and childcare",
        "pattern": r"\b(birth ?rates?|fertility (support|rate|decline|policy)|low fertility|childbirth (support|incentives?|subsid|friendly|and child)|support for (childbirth|births)|child[- ]?rearing|raising children|having children|"
                   r"declining (birth|population)|population (decline|decrease|shrink)|shrinking population|"
                   r"depopulation|marriage and (childbirth|child)|parental leave|childcare|child care|"
                   r"children[- ]centered|children's future)",
        "exposure": "tfr", "higher_is_more": False,
        "exposure_label": "births per woman (lower means more exposed)",
    },
    "youth": {
        "label": "Young population and youth jobs",
        "pattern": r"\b(youths?|young (people|persons?|men|women|workers?|graduates?|entrepreneurs?|population)|"
                   r"demographic dividend|adolescen(ts?|ce)|neets?\b|school[- ]to[- ]work|first[- ]time job|"
                   r"new (labour|labor)[- ]market entrants|unemployed graduates|graduate unemployment|"
                   r"family planning|contracepti|population (growth|control))",
        "exposure": "pop014", "higher_is_more": True,
        "exposure_label": "children under 15, % of population",
    },
}

# How much a country faces each storm and each RHDR subpillar's problem (context_fetch.py), so that every area is
# read as the demographic themes are: a teacher faces the problem about as much, a weak theme counts where the
# country is exposed, and stage matching reads the theme's own series (8 Dec 2026, Sebastian: "I want all areas
# brought up to this standard"). "src" is the publisher's prefix in source ids (WB:<country>:<year>, ...); "stage"
# is False where the series is a change, a relative index that swings from year to year (governance indicators,
# trade, savings) or too short (from 2016 or 2018), so "the year a teacher stood where the learner stands" says little. Growing Populism
# (V-Party, vote-weighted, elections to 2019) and Export-led (manufactures share of merchandise exports) got their series
# on 9 Dec 2026, so no theme is matched on strength and income alone. The four governance subpillars use World Bank
# governance indicators as stand-ins until the Future-Ready Governance Index.
def _x(col, more, short, label, src="WB", stage=True):
    return {"exposure": col, "higher_is_more": more, "short": short, "exposure_label": label, "src": src, "stage": stage}


EXPOSURE = {
    "risk:Climate Change": _x("ndgain_vul", True, "Climate vulnerability", "ND-GAIN vulnerability score, 0-1 (exposure, sensitivity and capacity to adapt)", "NDGAIN"),
    "risk:Pandemics": _x("ihr", False, "Health-emergency capacity", "International Health Regulations core capacity score (SPAR), 0-100; lower is more exposed", "WHO", False),
    "risk:Biodiversity Loss": _x("rli", False, "Red List Index", "Red List Index (SDG 15.5.1), 1 = no species threatened; lower is more exposed", "RLI"),
    "risk:Environmental Degradation and Pollution": _x("pm25", True, "PM2.5", "PM2.5 air pollution, mean annual exposure (micrograms per cubic metre)"),
    "risk:Resource and Energy Pressures": _x("energy_imp", True, "Energy imports", "net energy imports, % of energy use (negative for exporters)", "WB", False),
    "risk:Shifts in Globalisation": _x("trade", True, "Trade % GDP", "trade, % of GDP", "WB", False),
    "risk:Technological Change": _x("hitech", True, "High-tech mfg", "medium and high-tech share of manufacturing value added, % (exposure to automation)"),
    "risk:Demographic Shifts": _x("dep_total", True, "Dependency", "people under 15 and 65 and over per 100 of working age"),
    "risk:Democratic Backsliding": _x("ldi_fall", True, "Democracy fall, 10 yrs", "fall in the V-Dem Liberal Democracy Index over the last 10 years (0-1 scale; above 0 is a decline)", "VDEM", False),
    "risk:Increased Polarisation": _x("polar", True, "Polarisation", "V-Dem political polarisation (higher is more polarised)", "VDEM", False),
    "risk:Growing Populism": _x("popul", True, "Populist vote", "populism of the parties voted for at the latest national election to 2019 (V-Party v2xpa_popul weighted by vote share, 0-1; stand-in)", "VPARTY", False),
    "sp:TSE": _x("pov3", True, "Poverty $3/day", "people living on less than $3.00 a day (2021 PPP), %"),
    "sp:CAP": _x("hci", False, "Human Capital Index", "Human Capital Index, 0-1; lower is more exposed", "WB", False),
    "sp:EXP": _x("manf_exp", False, "Manufactured exports", "manufactures, % of merchandise exports (low means commodity-dependent exports; stand-in); lower is more exposed"),
    "sp:FUT": _x("adj_sav", False, "Adjusted net savings", "adjusted net savings, % of GNI (wealth passed on after resource depletion and pollution); lower is more exposed", "WB", False),
    "sp:DOM": _x("elec_rural", False, "Rural electricity", "rural population with electricity, %; lower is more exposed"),
    "sp:GTI": _x("vuln_emp", True, "Vulnerable employment", "own-account and contributing family workers, % of employment"),
    "sp:ANT": _x("spi", False, "Statistical performance", "Statistical Performance Indicators, overall score 0-100 (stand-in); lower is more exposed", "WB", False),
    "sp:ADA": _x("wgi_rq", False, "Regulatory quality", "Worldwide Governance Indicators, Regulatory Quality, about -2.5 to 2.5 (stand-in); lower is more exposed", "WB", False),
    "sp:AGI": _x("wgi_ge", False, "Government effectiveness", "Worldwide Governance Indicators, Government Effectiveness, about -2.5 to 2.5 (stand-in); lower is more exposed", "WB", False),
    "sp:REF": _x("wgi_va", False, "Voice and accountability", "Worldwide Governance Indicators, Voice and Accountability, about -2.5 to 2.5 (stand-in); lower is more exposed", "WB", False),
}
for _k, _t in THEMES.items():
    _t.setdefault("src", "WB")
    _t.setdefault("stage", True)
THEMES["ageing"]["short"] = "65 and over"
THEMES["fertility"]["short"] = "Births per woman"
THEMES["youth"]["short"] = "Under 15"

# The theme a dated reform (reform_milestones.csv "kind") is about, so a milestone carries the value of that theme's
# series in its year, as the pension milestones carry the share of people 65 and over.
KIND_THEME = {"pension": "t:ageing", "ltc": "t:ageing", "health": "sp:CAP", "climate": "risk:Climate Change",
              "social_protection": "sp:TSE", "export": "sp:EXP", "governance": "sp:AGI"}

# Word cues for the storms, as the demographic themes have: a response is on a storm when the mapping tagged it, or
# when its own wording, or two of the measures read under it, name the storm. Plain patterns, case-insensitive;
# checked by hand on samples of matches (8 Dec 2026). Subpillars need none: a response sits on one through its
# framework family, placed by meaning.
RISK_CUES = {
    "Climate Change": r"\b(climate[- ]change|climate[- ](resilien|adapt|risk|action|finance|proof|smart|neutral)|global warming|greenhouse gas|ghg emission|carbon[- ](neutral|emission|pricing|price|tax|market|capture|sink)|net[- ]zero|decarboni[sz]|low[- ]carbon|sea[- ]level rise|extreme weather|cyclones?|typhoons?|droughts?|heat ?waves?|nationally determined contribution|paris agreement)",
    "Pandemics": r"\b(pandemics?|epidemics?|covid|coronavirus|disease outbreaks?|infectious diseases?|(?<!non-)(?<!non )communicable diseases?|zoono|one health|health emergenc|health security|disease surveillance|international health regulations)",
    "Biodiversity Loss": r"\b(biodiversity|biological diversity|wildlife|endangered species|habitat (loss|conservation|protection|restoration)|protected areas?|deforestation|reforestation|mangroves?|coral reefs?|marine protected|nature[- ]based solutions?|ecosystem (services|restoration|conservation))",
    "Environmental Degradation and Pollution": r"\b(pollution|pollutants?|air quality|water quality|pm ?2\.?5|solid waste|waste management|wastewater|plastic waste|single[- ]use plastics?|hazardous (waste|chemical)|contaminat|land degradation|soil (degradation|erosion)|desertification|environmental degradation)",
    "Resource and Energy Pressures": r"\b(energy security|energy (supply|imports?|efficiency|transition|mix|independence)|renewable energy|fossil fuels?|oil (prices?|imports?|dependen)|fuel (imports?|subsid)|critical minerals|rare earths?|water scarcity|water security|resource (efficiency|scarcity|depletion)|circular economy)",
    "Shifts in Globalisation": r"\b(globali[sz]ation|global value chains?|supply[- ]chain (resilien|disrupt|diversif|security)|trade (wars?|tensions?|protectionism|disruption|diversification)|free trade agreements?|import tariffs?|tariff (barriers|walls|wars?|escalation)|protectionism|reshoring|nearshoring|friend[- ]?shoring|decoupling|geopolitic|geo-economic)",
    "Technological Change": r"\b(artificial intelligence|automation|robotics?|digital (transformation|economy|skills|divide|platforms?)|digiti[sz]ation|digitali[sz]ation|industry 4\.0|fourth industrial revolution|4ir\b|e-commerce|fintech|big data|cloud computing|blockchain|cyber ?security|5g\b|semiconductors?)",
    "Democratic Backsliding": r"\b(democratic (consolidation|institutions|governance|values|backsliding|space)|rule of law|separation of powers|judicial independence|independence of the judiciary|free and fair elections|electoral (integrity|reform)|civic space|freedom of (expression|assembly|association|the press|speech)|press freedom|checks and balances)",
    "Demographic Shifts": r"\b(demographic (change|shifts?|transition|structure|dividend)|population (ageing|aging|structure|dynamics))",
    "Growing Populism": r"\b(populis[mt])",
    "Increased Polarisation": r"\b(polari[sz]ation|social cohesion|national unity|national reconciliation|truth and reconciliation|reconciliation and (peace|unity|healing)|social harmony|hate speech|misinformation|disinformation|violent extremis[mt]|radicali[sz]ation|intercommunal|sectarian)",
}

def expo(t):
    """The exposure series of a theme (demographic theme, storm or subpillar), or None."""
    return THEMES.get(t[2:]) if t.startswith("t:") else EXPOSURE.get(t)


def load(path):
    return list(csv.DictReader(open(path, encoding="utf-8"))) if os.path.exists(path) else []


def pct_rank(vals):
    """Percentile rank (0-100) of each value among all, ties sharing the mean rank."""
    if len(vals) == 1:
        return {k: 50.0 for k in vals}
    xs = sorted(vals.values())
    out = {}
    for k, v in vals.items():
        lo = sum(1 for x in xs if x < v)
        eq = sum(1 for x in xs if x == v)
        out[k] = 100.0 * (lo + (eq - 1) / 2) / max(1, len(xs) - 1)
    return out


def latest_value(ctx, slug, col):
    """The latest year with a value, and the value."""
    for y in sorted(ctx.get(slug, {}), reverse=True):
        v = ctx[slug][y].get(col)
        if v not in (None, ""):
            return y, float(v)
    return None, None


def band(pct):
    """Exposure band from the percentile among the countries (100 = the most exposed), for every theme."""
    if pct is None:
        return ""
    return "low" if pct < 25 else "moderate" if pct < 50 else "high" if pct < 75 else "very high"


def stage65(v):
    if v is None:
        return ""
    return "young (under 7%)" if v < 7 else "ageing (7-14%)" if v < 14 else "aged (14-21%)" if v < 21 else "super-aged (21%+)"


def rhdr_group(v):
    if v is None:
        return ""
    return "very high" if v >= 0.8 else "high" if v >= 0.7 else "medium" if v >= 0.55 else "low"


def cosine(a, b):
    num = sum(a[k] * b.get(k, 0) for k in a)
    da = math.sqrt(sum(x * x for x in a.values()))
    db = math.sqrt(sum(x * x for x in b.values()))
    return num / (da * db) if da and db else 0.0


def clusters(names, sim, k):
    """Average-linkage clustering on similarity, stopped at k clusters."""
    cl = [[n] for n in names]

    def link(a, b):
        return sum(sim[x][y] for x in a for y in b) / (len(a) * len(b))
    while len(cl) > k:
        best = max(((i, j) for i in range(len(cl)) for j in range(i + 1, len(cl))), key=lambda ij: link(cl[ij[0]], cl[ij[1]]))
        i, j = best
        cl[i] = cl[i] + cl[j]
        del cl[j]
    return sorted(cl, key=len, reverse=True)


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "data", "migration_out")
    excl = json.load(open(os.path.join(HERE, "excluded_plans.json"), encoding="utf-8"))
    # countries taken off the platform (excluded_countries.json, slug -> why; 9 Dec 2026: Taiwan): not scored, and
    # never a peer, teacher or learner
    _xc = os.path.join(HERE, "excluded_countries.json")
    xc = {k for k in (json.load(open(_xc, encoding="utf-8")) if os.path.exists(_xc) else {}) if not k.startswith("_")}

    def keep(r):
        return r["plan_id"] not in excl and r["slug"] not in xc
    plans = [p for p in load(os.path.join(src, "plans.csv")) if keep(p)]
    rows = [r for r in load(os.path.join(src, "strategies.csv")) if keep(r)]
    srows = [r for r in load(os.path.join(src, "sector", "strategies.csv")) if keep(r)]
    # UNGA statements and budget lines are not scored, but the page shows them on a theme: tag them the same way
    orows = [r for d in ("unga", "budget") for r in load(os.path.join(src, d, "strategies.csv")) if keep(r)]
    groups = json.load(open(os.path.join(HERE, "country_groups.json"), encoding="utf-8"))
    ctx = defaultdict(dict)
    for r in load(os.path.join(HERE, "country_context.csv")):
        ctx[r["slug"]][int(r["year"])] = r
    # derived series: total dependency (Demographic Shifts) and the ten-year fall in liberal democracy (backsliding)
    for c, ys in ctx.items():
        for y, r in ys.items():
            if r.get("dep_old") and r.get("dep_young"):
                r["dep_total"] = round(float(r["dep_old"]) + float(r["dep_young"]), 3)
            if r.get("ldi") and (ys.get(y - 10) or {}).get("ldi"):
                r["ldi_fall"] = round(float(ys[y - 10]["ldi"]) - float(r["ldi"]), 4)
    tree = json.load(open(os.path.join(HERE, "..", "tree", "v4", "tree_v4.json"), encoding="utf-8"))
    FAM = {f["family_id"]: f for f in tree["families"]}
    GRP = {g["group_id"]: g for g in tree["groups"]}
    LEV = {r["lever_id"]: r for r in load(os.path.join(HERE, "..", "tree", "v4", "levers_v4.csv"))}
    SPN = {s["code"]: s["name"] for s in tree["subpillars"]} if isinstance(tree["subpillars"], list) else {}

    pats = {k: re.compile(t["pattern"], re.I) for k, t in THEMES.items()}
    rpats = {k: re.compile(p, re.I) for k, p in RISK_CUES.items() if k in tree["risks"]}

    # the interventions read under each response (passages.csv), for the demographic themes
    psg = defaultdict(list)
    for d in (src, os.path.join(src, "sector"), os.path.join(src, "unga"), os.path.join(src, "budget")):
        for p in load(os.path.join(d, "passages.csv")):
            psg[p["strategy_id"]].append((p["intervention"] or "") + " " + (p["evidence"] or ""))

    def text(r):
        return " ".join(r.get(k) or "" for k in ("name", "objective", "target_label", "target_group", "quote"))

    def tags(r):
        """The themes a response is on: a demographic theme or a storm when its own wording names it, or when at
        least two of the interventions under it do (a storm also when the mapping tagged it); a subpillar when the
        response is placed on one of its families, as its main or as an extra lever (9 Dec 2026: as a response can
        sit on several demographic themes and storms, it can sit on several subpillars)."""
        t = text(r)
        ps = psg.get(r["strategy_id"], [])
        out = {"t:" + k for k, p in pats.items() if p.search(t) or sum(1 for x in ps if p.search(x)) >= 2}
        out |= {"risk:" + x for x in json.loads(r.get("related_risks") or "[]")}
        out |= {"risk:" + k for k, p in rpats.items() if p.search(t) or sum(1 for x in ps if p.search(x)) >= 2}
        for fid in [r.get("family_id")] + [x for x in (r.get("also_family_ids") or "").split(";") if x]:
            f = FAM.get(fid)
            if f:
                out.add("sp:" + f["subpillar_code"])
        return out

    for r in rows + srows + orows:
        r["_tags"] = tags(r)
        r["_node"] = r["lever_id"] or (r["family_id"] and "f:" + r["family_id"]) or ""
        r["_spec"] = r.get("has_quantified_target") == "Y" or r.get("has_monitoring") == "Y"

    theme_ids = ["t:" + k for k in THEMES] + ["risk:" + x for x in tree["risks"]] + \
                sorted({"sp:" + f["subpillar_code"] for f in tree["families"]})

    def theme_label(t):
        if t.startswith("t:"):
            return THEMES[t[2:]]["label"]
        if t.startswith("risk:"):
            return "Storm: " + t[5:]
        return "RHDR subpillar: " + SPN.get(t[3:], t[3:])

    # the national plans and visions of each country, oldest first, and the one each country is read through
    by_c = defaultdict(list)
    for p in plans:
        p["n"] = int(p["n_strategies"] or 0)
        p["start"], p["end"] = int(p["period_start"]), int(p["period_end"])
        by_c[p["slug"]].append(p)
    rows_by_plan = defaultdict(list)
    for r in rows:
        rows_by_plan[r["plan_id"]].append(r)
    sector_by_c = defaultdict(list)
    for r in srows:
        sector_by_c[r["slug"]].append(r)
    countries = {}
    for c, ps in by_c.items():
        ps.sort(key=lambda p: (p["start"], p["end"]))
        ndp = [p for p in ps if p["doc_type"] == "ndp" and p["n"] >= MIN_N]
        latest = max(ndp or ps, key=lambda p: (p["doc_type"] == "ndp", p["start"], p["end"]))
        g = groups.get(c, ["", None])
        y65, v65 = latest_value(ctx, c, "pop65")
        _, v014 = latest_value(ctx, c, "pop014")
        _, vtfr = latest_value(ctx, c, "tfr")
        _, vgdp = latest_value(ctx, c, "gdp_ppp")
        ex = {}
        for th in list(EXPOSURE.values()) + list(THEMES.values()):
            col = th["exposure"]
            ex[col + "_year"], ex[col] = latest_value(ctx, c, col)
        countries[c] = {"name": ps[0]["country"], "region": ps[0]["region"], "inc": g[0], "rhdr": g[1],
                        "rhdr_group": rhdr_group(g[1]), "latest": latest["plan_id"],
                        "latest_title": latest["plan_title"], "latest_period": "%d-%d" % (latest["start"], latest["end"]),
                        "latest_n": latest["n"], "editions": [p["plan_id"] for p in ps],
                        "year": y65, "gdp_ppp": vgdp, "stage65": stage65(v65), **ex}

    # strength on every theme, read from the latest national plan ("plans", comparable for every country) and
    # from that plan with the sector plans in force beside it ("with sector plans", Asia-Pacific only)
    def sector_beside(c):
        p = next(x for x in by_c[c] if x["plan_id"] == countries[c]["latest"])
        return [r for r in sector_by_c[c] if int(r["period_end"]) >= p["start"] and int(r["period_start"]) <= p["end"]]

    def strength(basis):
        comp = {t: {k: {} for k in ("weight", "breadth", "spec", "cont")} for t in theme_ids}
        raw = defaultdict(dict)
        for c, info in countries.items():
            lat = basis(c)
            for t in theme_ids:
                on = [r for r in lat if t in r["_tags"]]
                ed = [p for p in by_c[c] if any(t in r["_tags"] for r in rows_by_plan[p["plan_id"]])]
                nodes = Counter(r["_node"] for r in on if r["_node"])
                comp[t]["weight"][c] = len(on) / (len(lat) or 1)
                comp[t]["breadth"][c] = len(nodes) / (len({r["_node"] for r in lat if r["_node"]}) or 1)
                comp[t]["spec"][c] = sum(r["_spec"] for r in on) / len(on) if on else 0.0
                comp[t]["cont"][c] = len(ed) / len(by_c[c])
                raw[c][t] = {"n": len(on), "of": len(lat), "nodes": len(nodes), "spec": sum(r["_spec"] for r in on),
                             "editions_on": len(ed), "editions": len(by_c[c]),
                             "transformative": sum(r["response_orientation"] == "transformative" for r in on),
                             "high_urgency": sum(r["stated_urgency"] == "high" for r in on),
                             "sector": sum(1 for r in sector_by_c[c] if t in r["_tags"]),
                             # the measures read under the plan's responses that name the problem: a plan that bundles
                             # many measures into a few broad responses shows here what the response count hides
                             # (demographic themes and storms by their word cues; a subpillar counts the measures
                             # under the responses placed on it)
                             "measures": sum(1 for r in lat for x in psg.get(r["strategy_id"], []) if pats[t[2:]].search(x))
                             if t.startswith("t:") else
                             sum(1 for r in lat for x in psg.get(r["strategy_id"], []) if rpats[t[5:]].search(x))
                             if t.startswith("risk:") and t[5:] in rpats else
                             sum(len(psg.get(r["strategy_id"], [])) for r in on) if t.startswith("sp:") else None,
                             "measures_of": sum(len(psg.get(r["strategy_id"], [])) for r in lat)}
        score = defaultdict(dict)
        for t in theme_ids:
            # ranked among the countries with at least one response on the theme (the rest score 0)
            has = [c for c in countries if raw[c][t]["n"]]
            ranks = {k: pct_rank({c: v[c] for c in has}) for k, v in comp[t].items()}
            for c in countries:
                score[c][t] = 0.0 if raw[c][t]["n"] == 0 else round(sum(ranks[k][c] for k in ranks) / 4, 1)
        return score, raw
    score, raw = strength(lambda c: rows_by_plan[countries[c]["latest"]])
    score_s, raw_s = strength(lambda c: rows_by_plan[countries[c]["latest"]] + sector_beside(c))
    for c in countries:
        countries[c]["sector_beside"] = len(sector_beside(c))

    # change over time: each national plan and vision, oldest first, on each theme
    def edition_view(p, t):
        rs = rows_by_plan[p["plan_id"]]
        on = [r for r in rs if t in r["_tags"]]
        return {"plan": p["plan_id"], "type": p["doc_type"], "period": "%d-%d" % (p["start"], p["end"]),
                "n": len(rs), "on": len(on), "share": round(len(on) / (len(rs) or 1), 4),
                "nodes": sorted({r["_node"] for r in on if r["_node"]})}

    # peers: policy twins over the 33 framework families of the latest plan
    prof = {}
    for c, info in countries.items():
        cnt = Counter(r["group_id"] for r in rows_by_plan[info["latest"]] if r["group_id"])
        tot = sum(cnt.values()) or 1
        prof[c] = {g: n / tot for g, n in cnt.items()}
    # centred on the average profile, so twins share what sets them apart, not what every plan has
    allg = sorted({g for v in prof.values() for g in v})
    mean = {g: sum(prof[c].get(g, 0) for c in prof) / len(prof) for g in allg}
    prof = {c: {g: prof[c].get(g, 0) - mean[g] for g in allg} for c in prof}
    names = sorted(countries)
    sim = {a: {b: cosine(prof[a], prof[b]) for b in names} for a in names}
    cl = clusters(names, sim, 6)
    cluster_of = {c: i for i, grp in enumerate(cl) for c in grp}

    def lessons(T, L, t, top=25):
        """Levers where T has responses on the theme and L has none on the theme in any national plan or vision."""
        l_rows = [r for p in by_c[L] for r in rows_by_plan[p["plan_id"]]]
        l_on = {r["_node"] for r in l_rows if t in r["_tags"]}
        l_any = Counter(r["_node"] for r in l_rows)
        l_sec = Counter(r["_node"] for r in sector_by_c[L] if t in r["_tags"])
        t_rows = [r for p in by_c[T] for r in rows_by_plan[p["plan_id"]] if t in r["_tags"] and r["_node"]]
        items = defaultdict(list)
        for r in t_rows:
            items[r["_node"]].append(r)
        out = []
        for node, rs in items.items():
            lv = LEV.get(node)
            fam = FAM.get(node[2:]) if node.startswith("f:") else FAM.get(lv["family_id"]) if lv else None
            seen = {}
            for r in sorted(rs, key=lambda r: (-int(r["period_start"]), r["name"])):
                seen.setdefault(r["source_strategy_key"] or r["name"], r)
            ev = list(seen.values())
            out.append({"node": node, "name": lv["lever"] if lv else (fam["family"] + " (family, no lever)" if fam else node),
                        "family": fam["family"] if fam else "", "group": GRP[fam["group_id"]]["group"] if fam else "",
                        "backing": lv["backing_grade"] if lv else "", "gap": node not in l_on,
                        "learner_other": l_any.get(node, 0), "learner_sector": l_sec.get(node, 0),
                        "teacher_n": len(ev), "teacher_spec": sum(r["_spec"] for r in ev),
                        "evidence": [{"id": r["strategy_id"], "name": r["name"], "plan": r["plan_id"], "period": "%s-%s" % (r["period_start"], r["period_end"]),
                                      "orientation": r["response_orientation"], "target": r["has_quantified_target"] == "Y",
                                      "objective": r["objective"], "quote": (r["quote"] or "")[:300]} for r in ev[:6]]})
        out.sort(key=lambda x: (not x["gap"], -x["teacher_n"], -x["teacher_spec"]))
        return out[:top]

    _ranks = {}

    def exp_rank(t, c):
        """Percentile rank of a country's exposure to a theme's problem among the countries that have the series
        (100 = the most exposed); None where the country has no value."""
        if t not in _ranks:
            th = expo(t)
            sign = 1 if th["higher_is_more"] else -1
            _ranks[t] = pct_rank({x: countries[x][th["exposure"]] * sign for x in countries
                                  if countries[x].get(th["exposure"]) is not None})
        return _ranks[t].get(c)

    def faces(c, t):
        """The country faces the theme's problem: more exposed than half the countries, or no value to tell."""
        r = exp_rank(t, c) if expo(t) else None
        return r is None or r >= 50

    def teachers(L, t, k=5):
        """Countries that face the problem about as much as L or more and score higher; same or next income group
        first. One rule for every theme: where L has a value on the theme's series, a teacher needs a value too, and
        at most 10 percentile points less exposed than L."""
        li = countries[L]
        out = []
        lr = exp_rank(t, L) if expo(t) else None
        for T, ti in countries.items():
            if T == L or score[T][t] <= score[L][t]:
                continue
            if lr is not None:
                tr = exp_rank(t, T)
                if tr is None or tr < lr - 10:
                    continue
            inc_gap = (INC_ORDER.index(ti["inc"]) - INC_ORDER.index(li["inc"])) if ti["inc"] in INC_ORDER and li["inc"] in INC_ORDER else 9
            out.append({"c": T, "score": score[T][t], "inc_gap": inc_gap, "sim": round(sim[L][T], 3)})
        near = [x for x in out if 0 <= x["inc_gap"] <= 1]
        far = [x for x in out if not 0 <= x["inc_gap"] <= 1]
        near.sort(key=lambda x: -x["score"])
        far.sort(key=lambda x: -x["score"])
        return {"peers": near[:k], "others": far[:k]}

    def learners(T, t, k=5):
        """Countries T could pass something to on the theme: weaker on it but with some response on it, facing the
        problem (more exposed than half the countries, where there is a value), in T's income group or one below."""
        ti = countries[T]
        out = []
        for L, li in countries.items():
            if L == T or score[L][t] >= score[T][t] or score[L][t] == 0:   # a zero is as likely a gap in tagging
                continue
            if not faces(L, t):
                continue
            gap = (INC_ORDER.index(ti["inc"]) - INC_ORDER.index(li["inc"])) if ti["inc"] in INC_ORDER and li["inc"] in INC_ORDER else 9
            if 0 <= gap <= 1:
                out.append({"c": L, "score": score[L][t], "inc_gap": gap, "sim": round(sim[L][T], 3)})
        out.sort(key=lambda x: -x["sim"])          # the most alike first: what works there is likelier to fit
        return out[:k]

    def stage_on(T, L, t):
        """Stage matching on the theme's own series, the same for every theme (9 Dec 2026; ageing's share of people
        65 and over is one such series): the first year the teacher's value reached the learner's value today, from
        either side, and its income that year. None where the theme has no level series, or the teacher's series
        never meets the learner's value (or starts already past it, which gives no year to read timing from)."""
        th = expo(t)
        if not th or not th.get("stage"):
            return None
        col, v = th["exposure"], countries[L].get(th["exposure"])
        ser = [(y, float(ctx[T][y][col])) for y in sorted(ctx.get(T, {})) if ctx[T][y].get(col) not in (None, "")]
        if v is None or len(ser) < 2:
            return None
        sgn = lambda x: (x > v) - (x < v)  # noqa: E731
        s0 = sgn(ser[0][1])
        hit = next(((y, x) for y, x in ser[1:] if sgn(x) != s0), None) if s0 else None
        if not hit:
            return None
        y, x = hit
        g, u = ctx[T][y].get("gdp_ppp"), ctx[T][y].get("gdp_usd")
        return {"year": y, "measure": col, "label": th["exposure_label"], "value": x, "learner_value": v,
                "direction": "rising" if s0 < 0 else "falling",
                "gdp_ppp": float(g) if g else None, "gdp_usd": float(u) if u else None,
                "learner_gdp_usd": latest_value(ctx, L, "gdp_usd")[1],
                "source": "%s:%s:%d" % (th["src"], T, y), "gdp_source": "WB:%s:%d" % (T, y)}

    members_by_plan = defaultdict(list)
    for r in rows + srows + orows:
        members_by_plan[r["plan_id"]].append(r)

    def unseen(r, t):
        """On the theme, and the page could not tell from the response's own fields."""
        if t not in r["_tags"]:
            return False
        if t.startswith("risk:"):
            return t[5:] not in json.loads(r.get("related_risks") or "[]")
        if t.startswith("sp:"):
            f = FAM.get(r["family_id"])
            return not f or "sp:" + f["subpillar_code"] != t
        return True

    def members(t):
        return {pid: ns for pid, rs in members_by_plan.items()
                for ns in [sorted(int(r["strategy_id"].split("#s")[1]) for r in rs if unseen(r, t))] if ns}

    # the four case studies Sebastian asked for (3 Dec 2026), each on the problem that links the pair
    CASES = [
        {"id": "thailand-japan", "learner": "thailand", "teacher": "japan", "theme": "t:ageing",
         "why": "Thailand is ageing before it has grown rich; Japan is old and rich. What could Thailand take from Japan?"},
        {"id": "bangladesh-japan", "learner": "bangladesh", "teacher": "japan", "theme": "t:youth",
         "why": "Opposite ends of the demographic transition: Bangladesh's youth bulge against Japan's ageing and shrinking population."},
        {"id": "thailand-bangladesh", "learner": "bangladesh", "teacher": "thailand", "theme": "t:youth",
         "why": "Closer in income: Thailand went through its demographic dividend a generation before Bangladesh."},
        {"id": "china-japan", "learner": "china", "teacher": "japan", "theme": "t:ageing",
         "why": "The classic pair: China is ageing fast at an income far below Japan's when Japan reached the same stage."},
        # one case beyond demography for each kind of area (8 Dec 2026, his "all areas brought up to this standard"),
        # picked from the data: the learner is exposed and weak, the teacher scores higher and faces the problem too
        {"id": "thailand-bangladesh-climate", "learner": "thailand", "teacher": "bangladesh", "theme": "risk:Climate Change",
         "why": "The usual direction turned round: Bangladesh, poorer and more exposed to climate change, has the stronger climate response."},
        {"id": "indonesia-brazil", "learner": "indonesia", "teacher": "brazil", "theme": "sp:TSE",
         "why": "Same income group, similar poverty: Brazil's plan names the groups left out and how to reach them; Indonesia's barely does."},
        {"id": "cambodia-india", "learner": "cambodia", "teacher": "india", "theme": "sp:EXP",
         "why": "Same income group: India's plans are the strongest in the database on export-led growth and innovation; Cambodia's are among the weakest."},
        {"id": "china-indonesia", "learner": "china", "teacher": "indonesia", "theme": "sp:AGI",
         "why": "Same income group: Indonesia's plans spell out how the state delivers (budgets, local government, digital services); China's say little about it."},
    ]
    PIL = {"sp:" + s["code"]: s["pillar"] for s in tree["subpillars"]}

    def area(t):
        return "demo" if t.startswith("t:") or t == "risk:Demographic Shifts" else "risk" if t.startswith("risk:") else PIL.get(t, "sp")
    cases = []
    for cs in CASES:
        L, T = cs["learner"], cs["teacher"]
        # every case the same (9 Dec 2026): scores, counts and editions on every theme; the lessons each could take
        # from the other on the case's theme and the other themes of its area (a demographic case: the three
        # demographic problems and the Demographic Shifts storm; a storm case: the storms; a subpillar: its pillar)
        own = [cs["theme"]] + [t for t in theme_ids if area(t) == area(cs["theme"]) and t != cs["theme"]]
        cases.append({**cs,
                      "scores": {t: {L: score[L][t], T: score[T][t]} for t in theme_ids},
                      "scores_sector": {t: {L: score_s[L][t], T: score_s[T][t]} for t in theme_ids},
                      "raw": {t: {L: raw[L][t], T: raw[T][t]} for t in theme_ids},
                      "time": {t: {c: [edition_view(p, t) for p in by_c[c]] for c in (L, T)} for t in own},
                      "at_stage": stage_on(T, L, cs["theme"]),
                      "lessons": {t: lessons(T, L, t) for t in own},
                      "reverse": {t: lessons(L, T, t, top=15) for t in own},
                      "sim": round(sim[L][T], 3)})

    def exposure_rank(c, t):
        """How exposed a country is to a theme's problem, as a percentile among the countries (None: no series)."""
        return exp_rank(t, c) if expo(t) else None
    for c in countries:
        pc = {t: exposure_rank(c, t) for t in theme_ids}
        countries[c]["exposure_pct"] = {t: round(v) for t, v in pc.items() if v is not None}
        countries[c]["exposure_band"] = {t: band(v) for t, v in pc.items() if v is not None}

    out = {
        "themes": [{"id": t, "label": theme_label(t), "area": area(t),
                    **({k: expo(t)[k] for k in ("pattern", "exposure", "higher_is_more", "exposure_label", "src", "stage", "short")
                        if k in expo(t)} if expo(t) else {}),
                    **({"pattern": RISK_CUES[t[5:]]} if t.startswith("risk:") and t[5:] in RISK_CUES else {})} for t in theme_ids],
        "countries": {c: {**info, "twins": [[b, round(sim[c][b], 3)] for b in sorted(names, key=lambda b: -sim[c][b]) if b != c][:5],
                          "cluster": cluster_of[c],
                          "strong": [t for t in sorted(theme_ids, key=lambda t: -score[c][t]) if score[c][t] >= 75][:8],
                          "weak": [t for t in theme_ids if score[c][t] < 40 and (exposure_rank(c, t) or 0) >= 60]}
                      for c, info in countries.items()},
        "score": score, "raw": raw, "score_sector": score_s,
        "teachers": {c: {t: teachers(c, t) for t in theme_ids} for c in countries},
        "clusters": cl, "cases": cases,
        # the responses on each theme that the page cannot see from a response's own fields, plan id -> numbers in
        # the plan, so the page reads every theme as the scores do (9 Dec 2026; until then only the demographic
        # themes): a demographic theme, every response on it; a storm, those found by wording or by the measures
        # under them rather than by the mapping's tags; a subpillar, those on it through an extra lever
        "members": {t: m for t in theme_ids for m in [members(t)] if m},
        "context_source": "World Bank, World Development Indicators (api.worldbank.org), fetched by context_fetch.py",
    }
    # what step S (s_run.py) reads for each country: its strong and weak themes, who it could learn from on the
    # weak ones and who could learn from it on the strong ones, each with the levers in question
    def slim(ls, n=6):
        # each response keeps its id and a short quote, so step S can cite it and the page can open it
        return [{k: x[k] for k in ("node", "name", "backing", "gap", "learner_sector", "teacher_n", "teacher_spec")} |
                {"evidence": [{"id": e["id"], "name": e["name"], "period": e["period"], "quote": e["quote"][:160]}
                              for e in x["evidence"][:3]]} for x in ls if x["gap"]][:n]

    # dated reforms with a published source (reform_milestones.csv, hand-kept): the only history step S may cite,
    # each with its income in that year and, for each theme the reform is about, the value of that theme's series
    # then (a pension reform: the share of people 65 and over; a climate law: the climate vulnerability score; ...)
    ms_by_c = defaultdict(list)
    for m in load(os.path.join(HERE, "reform_milestones.csv")):
        y = int(m["year"])
        row = ctx.get(m["slug"], {}).get(y, {})
        at = {}
        for k in m["kind"].split(";"):
            t = KIND_THEME.get(k.strip())
            th = t and expo(t)
            if th and t not in at:
                yv, v = next(((yy, ctx[m["slug"]][yy][th["exposure"]]) for yy in (y, y - 1, y - 2)
                              if ctx.get(m["slug"], {}).get(yy, {}).get(th["exposure"]) not in (None, "")), (None, None))
                at[t] = {"label": th["exposure_label"], "value": float(v) if v is not None else None,
                         "year": yv, "source": "%s:%s:%s" % (th["src"], m["slug"], yv) if yv else None}
        ms_by_c[m["slug"]].append({"id": "MS:" + m["id"], "year": y, "reform": m["reform"], "source": m["source_title"],
                                   "url": m["source_url"], "themes": sorted(at), "at": at,
                                   "gdp_usd": float(row["gdp_usd"]) if row.get("gdp_usd") else None})

    def ahead_on(c, t, k=3):
        """Countries that stood where this country stands on the theme's series at least ten years ago and are strong
        on it now, with the dated reforms they had and the levers they use: Q8 ("build before it arrives"). Read for
        timing, not for copying today's plan. One rule for every theme with a level series (9 Dec 2026; until then
        ageing had its own, read for every country, and the other themes only where weak)."""
        out = []
        for T in countries:
            if T == c or score[T][t] < 60:
                continue
            st = stage_on(T, c, t)
            if st and st["year"] <= (latest_value(ctx, c, expo(t)["exposure"])[0] or 0) - 10:
                out.append({"c": T, "score": score[T][t], "at_stage": st, "milestones": ms_by_c.get(T, []),
                            "lessons": slim(lessons(T, c, t), 4)})
        return sorted(out, key=lambda x: -x["score"])[:k]

    def together(c, k=3):
        """Neighbours in the same region answering the same storms: where acting together may beat copying."""
        region = countries[c]["region"]
        storms = sorted((t for t in theme_ids if t.startswith("risk:") and raw[c][t]["n"]), key=lambda t: -raw[c][t]["n"])[:3]
        out = []
        for t in storms:
            nb = sorted((x for x in countries if x != c and countries[x]["region"] == region and raw[x][t]["n"]),
                        key=lambda x: -score[x][t])[:k]
            if nb:
                out.append({"theme": t, "own_n": raw[c][t]["n"],
                            "neighbours": [{"c": x, "score": score[x][t], "n": raw[x][t]["n"]} for x in nb]})
        return out
    # storms so rarely named in plans that a low score says little: no "learn from" headline on them
    QUIET = {"risk:Growing Populism", "risk:Increased Polarisation", "risk:Democratic Backsliding"}

    def exposure_of(c, t):
        th = expo(t)
        if not th or countries[c].get(th["exposure"]) is None:
            return None
        col = th["exposure"]
        return {"label": th["exposure_label"], "value": countries[c][col], "percentile": round(exposure_rank(c, t)),
                "band": band(exposure_rank(c, t)),
                "source": "%s:%s:%s" % (th.get("src", "WB"), c, countries[c].get(col + "_year") or countries[c]["year"])}
    s_input = {}
    for c in countries:
        ranked = sorted(theme_ids, key=lambda t: -score[c][t])
        strong = [t for i, t in enumerate(ranked) if score[c][t] >= 60 or (i < 2 and score[c][t] > 0)][:5]
        # weak themes, the same rule in every area (9 Dec 2026, Sebastian: demography gets no special treatment;
        # the others are brought up to its standard): up to two themes in each of the five areas (demography, the
        # storms, and the three RHDR pillars) scoring under 60, the weakest first, each only where the country faces
        # the problem (its exposure series, where there is one). Until then demography counted as weak under 60,
        # the storms under 30 and the subpillars under 50, one per pillar.
        by_score = [t for t in sorted(theme_ids, key=lambda t: score[c][t]) if faces(c, t)]
        weak = [t for a in ("demo", "risk", "SMG", "PFA", "MCH")
                for t in [t for t in by_score if area(t) == a and t not in QUIET and score[c][t] < 60][:2]]
        s_input[c] = {
            "country": countries[c] | {"twins": out["countries"][c]["twins"]},
            "scores": {t: score[c][t] for t in theme_ids}, "raw": {t: raw[c][t] for t in theme_ids},
            "exposure": {t: e for t in theme_ids for e in [exposure_of(c, t)] if e},
            "time": {t: [edition_view(p, t) | {"nodes": None} for p in by_c[c]] for t in theme_ids},
            "milestones": ms_by_c.get(c, []),
            "strong": [{"theme": t, "learners": [{**L, "lessons": slim(lessons(c, L["c"], t)), "at_stage": stage_on(c, L["c"], t),
                                                   "same_region": countries[L["c"]]["region"] == countries[c]["region"]}
                                                  for L in learners(c, t)[:2]]}
                       for t in strong],
            "weak": [{"theme": t, "exposure": exposure_of(c, t), "teachers": [{**T, "lessons": slim(lessons(T["c"], c, t)), "at_stage": stage_on(T["c"], c, t),
                                                "exposure": exposure_of(T["c"], t),
                                                "milestones": ms_by_c.get(T["c"], []),
                                                "same_region": countries[T["c"]]["region"] == countries[c]["region"]}
                                               for T in (teachers(c, t)["peers"] + teachers(c, t)["others"])[:2]]}
                     for t in weak],
            "together": together(c),
            # the timing reading for every theme with a level series
            "ahead_on": {t: a for t in theme_ids if expo(t) and expo(t).get("stage")
                         for a in [ahead_on(c, t)] if a}}
    json.dump(s_input, open(os.path.join(src, "s_input.json"), "w", encoding="utf-8"), ensure_ascii=False)

    # "lessons from peers" for the top of each country's explorer page (7 Dec 2026; spread across the whole tree on
    # 8 Dec at Sebastian's comment "should cover broad spectrum"): one lesson per area, the same rule in each.
    # Areas: demography (its weakest exposed demographic theme), the storms, then
    # the three RHDR pillars (Smarter Growth, People-first, Making Change Happen); last, one strength it could pass on.
    # For each, the country's weakest theme in the area that has a stronger peer whose plans use levers the country's
    # plans lack. Each names the levers, so the page can light them on the tree. All read from the plans. The four
    # case studies are not among them: the page lists them under the tree for every country (8 Dec 2026).
    def slim_node(x):
        return {"node": x["node"], "name": x["name"], "backing": x["backing"], "n": x["teacher_n"],
                "sector": x["learner_sector"], "ev": x["evidence"][:2]}

    AREAS = ["demo", "risk", "SMG", "PFA", "MCH"]
    peer = {}
    for c in countries:
        items, used_t, used_w = [], set(), Counter()
        for a in AREAS:
            # a theme counts where the country faces the problem, in every area (until 9 Dec 2026 only demography)
            cand = [t for t in theme_ids if area(t) == a and t not in QUIET and t not in used_t and score[c][t] < 50
                    and faces(c, t)]
            got = None
            for t in sorted(cand, key=lambda t: score[c][t]):
                tt = teachers(c, t)
                # a peer not yet named on this page first, so the strip does not point at one country throughout
                for T in sorted(tt["peers"] + tt["others"], key=lambda T: used_w[T["c"]] > 0):
                    ls = slim(lessons(T["c"], c, t), 4)
                    if ls:
                        got = {"kind": "learn", "theme": t, "with": T["c"], "score": score[c][t],
                               "with_score": T["score"], "nodes": [slim_node(x) for x in ls]}
                        break
                if got:
                    break
            if got:
                items.append(got)
                used_t.add(got["theme"])
                used_w[got["with"]] += 1
        areas_in = {area(x["theme"]) for x in items}
        for st in s_input[c]["strong"]:
            t = st["theme"]
            # one item per area here too (until 9 Dec 2026 the rule was "at most one demographic")
            if t in QUIET or t in used_t or area(t) in areas_in:
                continue
            Ls = [L for L in st["learners"] if L["lessons"]]
            if Ls:
                items.append({"kind": "teach", "theme": t, "with": Ls[0]["c"], "score": score[c][t],
                              "with_score": Ls[0]["score"], "nodes": [slim_node(x) for x in Ls[0]["lessons"][:4]]})
                break
        AREA_NAME = {"demo": "Demography", "risk": "Storms", "SMG": "Smarter Growth", "PFA": "People-first",
                     "MCH": "Making Change Happen"}
        for x in items:
            x["area"] = AREA_NAME.get(area(x["theme"]), "")
        peer[c] = items[:6]
    out["peer_lessons"] = peer

    # the levers each country's latest national plan pulls on each storm, most responses first (8 Dec 2026): the
    # Regional tab names the leading country on each storm under the map, and these say what it does
    def node_name(node):
        lv = LEV.get(node)
        fam = FAM.get(node[2:]) if node.startswith("f:") else None
        return lv["lever"] if lv else fam["family"] if fam else node
    out["storm_levers"] = {}
    for c in countries:
        lat = rows_by_plan[countries[c]["latest"]]
        d = {}
        for t in theme_ids:
            if t.startswith("risk:"):
                n = Counter(r["_node"] for r in lat if t in r["_tags"] and r["_node"])
                if n:
                    d[t] = [[k, node_name(k), v] for k, v in n.most_common(3)]
        out["storm_levers"][c] = d
    path = os.path.join(src, "compare.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=None, separators=(",", ":"))
    print("wrote %s: %d countries, %d themes, %d case studies, %.0f KB" % (path, len(countries), len(theme_ids), len(cases),
                                                                          os.path.getsize(path) / 1024))


if __name__ == "__main__":
    main()
