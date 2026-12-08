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

Peers: the World Bank income group, the RHDR group, the demographic stage (share of people 65 and over) and
"policy twins", the countries whose latest plan spreads its responses over the 33 framework families most
alike (cosine similarity), with a simple clustering of those profiles.

Lessons for a learner L from a teacher T on a theme: T faces the problem at least as much as L (for the
demographic themes) and scores higher; the lessons are the levers where T has responses on the theme and L
has none on the theme in any of its national plans or visions, with T's responses as evidence, whether L
does it in a sector plan, and how well the literature backs the lever.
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

# How much a country faces each megatrend storm (World Bank series, context_fetch.py), so that storms are read as
# the demographic themes are: a teacher faces the storm at least as much, a weak theme counts where the country is
# exposed (8 Dec 2026, his "all areas brought up to this standard"). Pandemics and the three governance storms have
# no clean series; they are matched on strength and income alone. A country without the series is not filtered.
RISK_EXPOSURE = {
    "risk:Climate Change": {"exposure": "climate_hit", "higher_is_more": True, "short": "Hit by climate extremes",
                            "exposure_label": "people hit by droughts, floods and extreme temperatures, % of population (1990-2009 average)"},
    "risk:Environmental Degradation and Pollution": {"exposure": "pm25", "higher_is_more": True, "short": "PM2.5",
                            "exposure_label": "PM2.5 air pollution, mean annual exposure (micrograms per cubic metre)"},
    "risk:Resource and Energy Pressures": {"exposure": "energy_imp", "higher_is_more": True, "short": "Energy imports",
                            "exposure_label": "net energy imports, % of energy use (negative for exporters)"},
    "risk:Shifts in Globalisation": {"exposure": "trade", "higher_is_more": True, "short": "Trade % GDP",
                            "exposure_label": "trade, % of GDP"},
    "risk:Technological Change": {"exposure": "hitech", "higher_is_more": True, "short": "High-tech mfg",
                            "exposure_label": "medium and high-tech share of manufacturing value added, %"},
    "risk:Biodiversity Loss": {"exposure": "mammals_thr", "higher_is_more": True, "short": "Threatened mammals",
                            "exposure_label": "threatened mammal species, number"},
    "risk:Demographic Shifts": {"exposure": "dep_total", "higher_is_more": True, "short": "Dependency",
                            "exposure_label": "people under 15 and 65 and over per 100 of working age"},
}
SHORT = {"pop65": "65 and over", "pop014": "Under 15", "tfr": "Births per woman"}


def expo(t):
    """The exposure series of a theme (demographic theme or storm), or None."""
    return THEMES.get(t[2:]) if t.startswith("t:") else RISK_EXPOSURE.get(t)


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
    plans = [p for p in load(os.path.join(src, "plans.csv")) if p["plan_id"] not in excl]
    rows = [r for r in load(os.path.join(src, "strategies.csv")) if r["plan_id"] not in excl]
    srows = [r for r in load(os.path.join(src, "sector", "strategies.csv")) if r["plan_id"] not in excl]
    groups = json.load(open(os.path.join(HERE, "country_groups.json"), encoding="utf-8"))
    ctx = defaultdict(dict)
    for r in load(os.path.join(HERE, "country_context.csv")):
        ctx[r["slug"]][int(r["year"])] = r
    tree = json.load(open(os.path.join(HERE, "..", "tree", "v4", "tree_v4.json"), encoding="utf-8"))
    FAM = {f["family_id"]: f for f in tree["families"]}
    GRP = {g["group_id"]: g for g in tree["groups"]}
    LEV = {r["lever_id"]: r for r in load(os.path.join(HERE, "..", "tree", "v4", "levers_v4.csv"))}
    SPN = {s["code"]: s["name"] for s in tree["subpillars"]} if isinstance(tree["subpillars"], list) else {}

    pats = {k: re.compile(t["pattern"], re.I) for k, t in THEMES.items()}

    # the interventions read under each response (passages.csv), for the demographic themes
    psg = defaultdict(list)
    for d in (src, os.path.join(src, "sector")):
        for p in load(os.path.join(d, "passages.csv")):
            psg[p["strategy_id"]].append((p["intervention"] or "") + " " + (p["evidence"] or ""))

    def text(r):
        return " ".join(r.get(k) or "" for k in ("name", "objective", "target_label", "target_group", "quote"))

    def tags(r):
        """The themes a response is on: a demographic theme when its own wording names it, or when at least two
        of the interventions under it do."""
        t = text(r)
        ps = psg.get(r["strategy_id"], [])
        out = {"t:" + k for k, p in pats.items() if p.search(t) or sum(1 for x in ps if p.search(x)) >= 2}
        out |= {"risk:" + x for x in json.loads(r["related_risks"] or "[]")}
        f = FAM.get(r["family_id"])
        if f:
            out.add("sp:" + f["subpillar_code"])
        return out

    for r in rows + srows:
        r["_tags"] = tags(r)
        r["_node"] = r["lever_id"] or (r["family_id"] and "f:" + r["family_id"]) or ""
        r["_spec"] = r["has_quantified_target"] == "Y" or r["has_monitoring"] == "Y"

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
        for th in RISK_EXPOSURE.values():
            col = th["exposure"]
            if col == "dep_total":
                _, a = latest_value(ctx, c, "dep_old")
                _, b = latest_value(ctx, c, "dep_young")
                ex[col] = round(a + b, 1) if a is not None and b is not None else None
                ex[col + "_year"] = latest_value(ctx, c, "dep_old")[0]
            else:
                ex[col + "_year"], ex[col] = latest_value(ctx, c, col)
        countries[c] = {"name": ps[0]["country"], "region": ps[0]["region"], "inc": g[0], "rhdr": g[1],
                        "rhdr_group": rhdr_group(g[1]), "latest": latest["plan_id"],
                        "latest_title": latest["plan_title"], "latest_period": "%d-%d" % (latest["start"], latest["end"]),
                        "latest_n": latest["n"], "editions": [p["plan_id"] for p in ps],
                        "year": y65, "pop65": v65, "pop014": v014, "tfr": vtfr, "gdp_ppp": vgdp,
                        "stage65": stage65(v65), **ex}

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
                             "measures": sum(1 for r in lat for x in psg.get(r["strategy_id"], []) if pats[t[2:]].search(x))
                             if t.startswith("t:") else None,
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

    def exp_rank(t, c):
        """Percentile rank of a country's exposure to a storm among the countries that have the series."""
        th = RISK_EXPOSURE[t]
        sign = 1 if th["higher_is_more"] else -1
        vals = {x: countries[x][th["exposure"]] * sign for x in countries if countries[x].get(th["exposure"]) is not None}
        return pct_rank(vals).get(c, 50.0)

    def teachers(L, t, k=5):
        """Countries that face the problem at least as much as L and score higher; same or next income group first."""
        th = expo(t)
        li = countries[L]
        out = []
        for T, ti in countries.items():
            if T == L or score[T][t] <= score[L][t]:
                continue
            ahead = None
            if th:
                a, b = ti.get(th["exposure"]), li.get(th["exposure"])
                if a is None or b is None:
                    if t.startswith("t:"):
                        continue
                else:
                    ahead = a >= b - 1 if th["higher_is_more"] else a <= b + 0.1
                    if t.startswith("t:"):
                        if not ahead:
                            continue
                    elif not (a >= 0.8 * b if th["higher_is_more"] else a <= 1.25 * b):   # storms: about as exposed or more
                        continue
            inc_gap = (INC_ORDER.index(ti["inc"]) - INC_ORDER.index(li["inc"])) if ti["inc"] in INC_ORDER and li["inc"] in INC_ORDER else 9
            out.append({"c": T, "score": score[T][t], "inc_gap": inc_gap, "sim": round(sim[L][T], 3)})
        near = [x for x in out if 0 <= x["inc_gap"] <= 1]
        far = [x for x in out if not 0 <= x["inc_gap"] <= 1]
        near.sort(key=lambda x: -x["score"])
        far.sort(key=lambda x: -x["score"])
        return {"peers": near[:k], "others": far[:k]}

    def learners(T, t, k=5):
        """Countries T could pass something to on the theme: weaker on it but with some response on it, facing the problem (for the
        demographic themes, more exposed than half the countries), in T's income group or one below."""
        th = expo(t)
        ti = countries[T]
        out = []
        for L, li in countries.items():
            if L == T or score[L][t] >= score[T][t] or score[L][t] == 0:   # a zero is as likely a gap in tagging
                continue
            if th:
                a, b = ti.get(th["exposure"]), li.get(th["exposure"])
                sign = 1 if th["higher_is_more"] else -1
                if not t.startswith("t:"):
                    if b is not None and exp_rank(t, L) < 50:
                        continue
                elif a is None or b is None or pct_rank({x: (countries[x].get(th["exposure"]) or 0) * sign for x in countries})[L] < 50:
                    continue
            gap = (INC_ORDER.index(ti["inc"]) - INC_ORDER.index(li["inc"])) if ti["inc"] in INC_ORDER and li["inc"] in INC_ORDER else 9
            if 0 <= gap <= 1:
                out.append({"c": L, "score": score[L][t], "inc_gap": gap, "sim": round(sim[L][T], 3)})
        out.sort(key=lambda x: -x["sim"])          # the most alike first: what works there is likelier to fit
        return out[:k]

    def at_stage(T, L):
        """When the teacher had the learner's share of people 65 and over, and its income then."""
        v = countries[L]["pop65"]
        if v is None or T not in ctx:
            return None
        for y in sorted(ctx[T]):
            x = ctx[T][y].get("pop65")
            if x not in (None, "") and float(x) >= v:
                g, u = ctx[T][y].get("gdp_ppp"), ctx[T][y].get("gdp_usd")
                _, lu = latest_value(ctx, L, "gdp_usd")
                return {"year": y, "pop65": float(x), "gdp_ppp": float(g) if g else None,
                        "gdp_usd": float(u) if u else None, "learner_gdp_usd": lu}
        return None

    members_by_plan = defaultdict(list)
    for r in rows + srows:
        members_by_plan[r["plan_id"]].append(r)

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
    ]
    cases = []
    pair_themes = ["t:ageing", "t:fertility", "t:youth"]
    for cs in CASES:
        L, T = cs["learner"], cs["teacher"]
        cases.append({**cs,
                      "scores": {t: {L: score[L][t], T: score[T][t]} for t in pair_themes},
                      "scores_sector": {t: {L: score_s[L][t], T: score_s[T][t]} for t in pair_themes},
                      "raw": {t: {L: raw[L][t], T: raw[T][t]} for t in pair_themes},
                      "time": {t: {c: [edition_view(p, t) for p in by_c[c]] for c in (L, T)} for t in pair_themes},
                      "at_stage": at_stage(T, L),
                      # what each could take from the other, on each demographic theme
                      "lessons": {t: lessons(T, L, t) for t in pair_themes},
                      "reverse": {t: lessons(L, T, t, top=15) for t in pair_themes},
                      "sim": round(sim[L][T], 3)})

    def exposure_rank(c, t):
        """How exposed a country is to a theme's problem, as a percentile among the countries (None: no series)."""
        th = expo(t)
        if not th or countries[c].get(th["exposure"]) is None:
            return None
        if t.startswith("t:"):
            sign = 1 if th["higher_is_more"] else -1
            return pct_rank({x: (countries[x].get(th["exposure"]) or 0) * sign for x in countries})[c]
        return exp_rank(t, c)

    out = {
        "themes": [{"id": t, "label": theme_label(t), **({k: expo(t)[k] for k in ("pattern", "exposure", "higher_is_more", "exposure_label")
                                                          if k in expo(t)} | {"short": expo(t).get("short") or SHORT.get(expo(t)["exposure"], "")}
                                                        if expo(t) else {})} for t in theme_ids],
        "countries": {c: {**info, "twins": [[b, round(sim[c][b], 3)] for b in sorted(names, key=lambda b: -sim[c][b]) if b != c][:5],
                          "cluster": cluster_of[c],
                          "strong": [t for t in sorted(theme_ids, key=lambda t: -score[c][t]) if score[c][t] >= 75][:8],
                          "weak": [t for t in theme_ids if score[c][t] < 40 and (exposure_rank(c, t) or 0) >= 60]}
                      for c, info in countries.items()},
        "score": score, "raw": raw, "score_sector": score_s,
        "teachers": {c: {t: teachers(c, t) for t in theme_ids} for c in countries},
        "clusters": cl, "cases": cases,
        # the responses on each demographic theme (national and sector plans), plan id -> numbers in the plan,
        # so the page uses the same reading as the scores
        "members": {"t:" + k: {pid: sorted(int(r["strategy_id"].split("#s")[1]) for r in rs if "t:" + k in r["_tags"])
                               for pid, rs in members_by_plan.items()
                               if any("t:" + k in r["_tags"] for r in rs)} for k in THEMES},
        "context_source": "World Bank, World Development Indicators (api.worldbank.org), fetched by context_fetch.py",
    }
    # what step S (s_run.py) reads for each country: its strong and weak themes, who it could learn from on the
    # weak ones and who could learn from it on the strong ones, each with the levers in question
    demo = ["t:" + k for k in THEMES]

    def exposed(c, t):
        th = THEMES[t[2:]]
        v = countries[c].get(th["exposure"])
        if v is None:
            return False
        sign = 1 if th["higher_is_more"] else -1
        return pct_rank({x: (countries[x].get(th["exposure"]) or 0) * sign for x in countries})[c] >= 50

    def slim(ls, n=6):
        # each response keeps its id and a short quote, so step S can cite it and the page can open it
        return [{k: x[k] for k in ("node", "name", "backing", "gap", "learner_sector", "teacher_n", "teacher_spec")} |
                {"evidence": [{"id": e["id"], "name": e["name"], "period": e["period"], "quote": e["quote"][:160]}
                              for e in x["evidence"][:3]]} for x in ls if x["gap"]][:n]

    # dated reforms with a published source (reform_milestones.csv, hand-kept): the only history step S may cite,
    # each with the country's share of people 65 and over and its income in that year
    ms_by_c = defaultdict(list)
    for m in load(os.path.join(HERE, "reform_milestones.csv")):
        y = int(m["year"])
        row = ctx.get(m["slug"], {}).get(y, {})
        ms_by_c[m["slug"]].append({"id": "MS:" + m["id"], "year": y, "reform": m["reform"], "source": m["source_title"],
                                   "url": m["source_url"], "pop65": float(row["pop65"]) if row.get("pop65") else None,
                                   "gdp_usd": float(row["gdp_usd"]) if row.get("gdp_usd") else None})

    def stage(T, L):
        a = at_stage(T, L)
        return a and {**a, "source": "WB:%s:%d" % (T, a["year"])}

    def ahead(c, k=3):
        """Countries already well past this country's ageing stage and strong on ageing now: when they stood where it
        stands, and what they had put in place by then (milestones). Read for timing, not for copying today's plan."""
        v = countries[c]["pop65"]
        if v is None:
            return []
        out = []
        for T, ti in countries.items():
            if T == c or ti["pop65"] is None or ti["pop65"] < v + 5 or score[T]["t:ageing"] < 60:
                continue
            st = stage(T, c)
            first = min((y for y in ctx[T] if ctx[T][y].get("pop65") not in (None, "")), default=None)
            # a teacher already past the stage when the series starts (1960) gives no year to read timing from
            if st and st["year"] != first and st["year"] <= (countries[c]["year"] or 9999) - 10:
                out.append({"c": T, "score": score[T]["t:ageing"], "at_stage": st, "milestones": ms_by_c.get(T, []),
                            "lessons": slim(lessons(T, c, "t:ageing"), 4)})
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
    PIL = {"sp:" + s["code"]: s["pillar"] for s in tree["subpillars"]}

    def exposure_of(c, t):
        th = expo(t)
        if not th or countries[c].get(th["exposure"]) is None:
            return None
        col = th["exposure"]
        return {"label": th["exposure_label"], "value": countries[c][col], "percentile": round(exposure_rank(c, t)),
                "source": "WB:%s:%s" % (c, countries[c].get(col + "_year") or countries[c]["year"])}

    def faces(c, t):
        """The country faces the theme's problem: more exposed than half the countries, or no series to tell."""
        r = exposure_rank(c, t) if expo(t) else None
        return r is None or r >= 50
    s_input = {}
    for c in countries:
        ranked = sorted(theme_ids, key=lambda t: -score[c][t])
        strong = [t for i, t in enumerate(ranked) if score[c][t] >= 60 or (i < 2 and score[c][t] > 0)][:5]
        # weak themes from every area, not demography alone (8 Dec 2026, Sebastian: "all areas brought up to this
        # standard"): up to two demographic themes, the two weakest storms and the weakest subpillar of each pillar,
        # each only where the country faces the problem (its exposure series, where there is one)
        by_score = [t for t in sorted(theme_ids, key=lambda t: score[c][t]) if faces(c, t)]
        is_demo = lambda t: t.startswith("t:") or t == "risk:Demographic Shifts"  # noqa: E731
        weak = [t for t in by_score if is_demo(t) and score[c][t] < 60][:2] + \
               [t for t in by_score if t.startswith("risk:") and not is_demo(t) and t not in QUIET and score[c][t] < 30][:2]
        for pil in ("SMG", "PFA", "MCH"):
            t = next((t for t in by_score if PIL.get(t) == pil), None)
            if t and score[c][t] < 50:
                weak.append(t)
        s_input[c] = {
            "country": countries[c] | {"twins": out["countries"][c]["twins"]},
            "scores": {t: score[c][t] for t in theme_ids}, "raw": {t: raw[c][t] for t in theme_ids},
            "time": {t: [edition_view(p, t) | {"nodes": None} for p in by_c[c]] for t in set(strong + weak + demo)},
            "milestones": ms_by_c.get(c, []),
            "strong": [{"theme": t, "learners": [{**L, "lessons": slim(lessons(c, L["c"], t)), "at_stage": stage(c, L["c"]),
                                                   "same_region": countries[L["c"]]["region"] == countries[c]["region"]}
                                                  for L in learners(c, t)[:2]]}
                       for t in strong],
            "weak": [{"theme": t, "exposure": exposure_of(c, t), "teachers": [{**T, "lessons": slim(lessons(T["c"], c, t)), "at_stage": stage(T["c"], c),
                                                "exposure": exposure_of(T["c"], t),
                                                "milestones": ms_by_c.get(T["c"], []),
                                                "same_region": countries[T["c"]]["region"] == countries[c]["region"]}
                                               for T in (teachers(c, t)["peers"] + teachers(c, t)["others"])[:2]]}
                     for t in weak],
            "together": together(c),
            "ahead": ahead(c)}
    json.dump(s_input, open(os.path.join(src, "s_input.json"), "w", encoding="utf-8"), ensure_ascii=False)

    # "lessons from peers" for the top of each country's explorer page (7 Dec 2026; spread across the whole tree on
    # 8 Dec at Sebastian's comment "should cover broad spectrum"): one lesson per area, at most one of them demographic.
    # Areas: demography (a case study the country is in, else its weakest exposed demographic theme), the storms, then
    # the three RHDR pillars (Smarter Growth, People-first, Making Change Happen); last, one strength it could pass on.
    # For each, the country's weakest theme in the area that has a stronger peer whose plans use levers the country's
    # plans lack. Each names the levers, so the page can light them on the tree. All read from the plans.
    def slim_node(x):
        return {"node": x["node"], "name": x["name"], "backing": x["backing"], "n": x["teacher_n"],
                "sector": x["learner_sector"], "ev": x["evidence"][:2]}

    def area(t):
        return "demo" if t.startswith("t:") or t == "risk:Demographic Shifts" else "risk" if t.startswith("risk:") else PIL.get(t, "sp")
    AREAS = ["demo", "risk", "SMG", "PFA", "MCH"]
    peer = {}
    for c in countries:
        items, used_t, used_w = [], set(), Counter()
        cs = next((cs for cs in cases if c in (cs["learner"], cs["teacher"])), None)
        if cs:
            other = cs["teacher"] if c == cs["learner"] else cs["learner"]
            ls = cs["lessons" if c == cs["learner"] else "reverse"][cs["theme"]]
            items.append({"kind": "case", "case": cs["id"], "theme": cs["theme"], "with": other,
                          "nodes": [slim_node(x) for x in slim(ls, 4)]})
            used_t.add(cs["theme"])
            used_w[other] += 1
        for a in AREAS:
            if a == "demo" and items:
                continue
            cand = [t for t in theme_ids if area(t) == a and t not in QUIET and t not in used_t and score[c][t] < 50
                    and (not t.startswith("t:") or exposed(c, t))]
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
        demo_in = any(area(x["theme"]) == "demo" for x in items)
        for st in s_input[c]["strong"]:
            t = st["theme"]
            if t in QUIET or t in used_t or (demo_in and area(t) == "demo"):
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
