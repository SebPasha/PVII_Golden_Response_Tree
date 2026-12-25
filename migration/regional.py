#!/usr/bin/env python3
"""Regional messages and comparability checks for the page's Regional messages tab. No model calls.

    python3 regional.py <migration out folder> [<out json>]

Comparable basis: each country's latest national plan edition (the one that starts last; a medium-term
plan wins a tie with a vision), shares of that plan's strategies rather than counts, and every country
weighted equally inside its region. Writes <out>/regional.json, which viewer.py puts on the page.
The message texts are written by hand in regional_messages.json from these numbers (25 Nov 2026 build); read them
again after a rebuild that changes the data. The page draws its charts from the numbers here, so those stay current.
"""
import csv, json, os, statistics, sys
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
DEST = sys.argv[2] if len(sys.argv) > 2 else os.path.join(OUT, "regional.json")
EXCL = set(json.load(open(os.path.join(HERE, "excluded_plans.json"), encoding="utf-8")))
GEN = {"H-SEC": ("Smarter Growth", "Standard economy"), "H-SPE": ("People-first Approach", "Standard people"),
       "H-SGO": ("Making Change Happen", "Standard governance")}
MIN_N = 30  # a plan edition needs this many strategies to stand for its country
AP = {"South-East Asia", "South Asia", "East Asia", "Pacific"}
PILLARS = ["Smarter Growth", "People-first Approach", "Making Change Happen"]


def rows(sub):
    d = os.path.join(OUT, sub) if sub else OUT
    s = [r for r in csv.DictReader(open(os.path.join(d, "strategies.csv"), encoding="utf-8")) if r["plan_id"] not in EXCL]
    p = [r for r in csv.DictReader(open(os.path.join(d, "plans.csv"), encoding="utf-8")) if r["plan_id"] not in EXCL]
    return s, p


def pillar(r):
    if r["node_id"] in GEN:
        return GEN[r["node_id"]]
    return r["pillar_rhdr"] or None, r["subpillar"] or None


def shares(rs, key):
    c = Counter(k for k in map(key, rs) if k)
    n = sum(c.values())
    return {k: v / n for k, v in c.items()} if n else {}


def mean_of(dicts, keys):
    return {k: sum(d.get(k, 0) for d in dicts) / len(dicts) for k in keys} if dicts else {}


nat, nplans = rows("")
srcs = {k: rows(k) for k in ("sector", "unga", "budget")}
by_plan = defaultdict(list)
for r in nat:
    by_plan[r["plan_id"]].append(r)

# country facts
cty = {}
for p in nplans:
    c = cty.setdefault(p["country"], {"region": p["region"], "plans": []})
    c["plans"].append(p)
docs = {}
for r in csv.DictReader(open(os.path.join(HERE, "pv2_data", "union", "documents.csv"), encoding="utf-8")):
    docs[(r["slug"], "".join(ch for ch in r["file"].rsplit(".", 1)[0].lower() if ch.isalnum()))] = r


def pages(p):
    t = 0
    for x in p["source_documents"].split("|"):
        d = docs.get((p["slug"], "".join(ch for ch in x.strip().lower() if ch.isalnum())))
        t += int(d["pages"]) if d and d["pages"] else 0
    return t


latest = {}
for c, v in cty.items():
    v["plans"].sort(key=lambda p: (int(p["period_start"]), p["doc_type"] == "ndp", int(p["period_end"])))
    # the latest edition with at least MIN_N strategies (a stub or a one-page file would stand for the country otherwise)
    ok = [p for p in v["plans"] if len(by_plan[p["plan_id"]]) >= MIN_N]
    latest[c] = ok[-1] if ok else max(v["plans"], key=lambda p: len(by_plan[p["plan_id"]]))

key_sub = lambda r: pillar(r)[1]
key_pil = lambda r: pillar(r)[0]
key_grp = lambda r: r["group"] if r["group"] else (pillar(r)[1] if r["node_id"] in GEN else None)
key_fam = lambda r: r["family"] or None
# instrument class (Money, Authority, Information, Organisation): the label carries it in brackets, except for the
# countries run through the current workflow, whose labels come bare; those take the class the same label has elsewhere
LABEL_CLASS = {}
for r in nat:
    l = r["instrument_label"]
    if l.endswith(")") and "(" in l:
        LABEL_CLASS[l.rsplit(" (", 1)[0].strip()] = l.rsplit("(", 1)[-1].rstrip(")")
inst = lambda r: (r["instrument_label"].rsplit("(", 1)[-1].rstrip(")") if r["instrument_label"].endswith(")")
                  else LABEL_CLASS.get(r["instrument_label"].strip()))
inst_name = lambda r: r["instrument_label"].rsplit(" (", 1)[0].strip() if r["instrument_label"] else ""

prof = {}
for c, p in latest.items():
    rs = by_plan[p["plan_id"]]
    risks = Counter(x for r in rs for x in json.loads(r["related_risks"] or "[]"))
    nrisk = sum(1 for r in rs if json.loads(r["related_risks"] or "[]"))
    prof[c] = {
        "sub": shares(rs, key_sub), "pil": shares(rs, key_pil), "grp": shares(rs, key_grp), "fam": shares(rs, key_fam),
        "ori": shares(rs, lambda r: r["response_orientation"] or None), "ins": shares(rs, inst),
        "urg": shares(rs, lambda r: r["stated_urgency"] or None), "st": shares(rs, lambda r: r["implementation_status"] or None),
        "basis": shares(rs, lambda r: r["legal_or_plan_basis"] or None),
        "risk": {k: v / len(rs) for k, v in risks.items()}, "risk_any": nrisk / len(rs),
        "qt": sum(r["has_quantified_target"] == "Y" for r in rs) / len(rs),
        "mon": sum(r["has_monitoring"] == "Y" for r in rs) / len(rs),
        "high": sum(r["stated_urgency"] == "high" for r in rs) / len(rs),
        "lever": sum(bool(r["lever_id"]) for r in rs) / len(rs),
        "general": sum(r["node_id"] in GEN for r in rs) / len(rs),
        "n": len(rs),
    }

REG = ["South-East Asia", "South Asia", "East Asia", "Pacific", "Europe and Central Asia", "Arab States", "Africa",
       "Latin America and the Caribbean"]
regions = [r for r in REG if any(v["region"] == r for v in cty.values())]
thin = sorted(c for c in cty if prof[c]["n"] < MIN_N)   # left out of the averages, listed on the page
members = {r: sorted(c for c, v in cty.items() if v["region"] == r and c not in thin) for r in regions}
allc = sorted(c for c in cty if c not in thin)
BASE = regions
AP_R = [r for r in BASE if r in AP]
CMP_R = [r for r in BASE if r not in AP]
members["Asia-Pacific"] = sorted(c for r in AP_R for c in members[r])
members["Comparators"] = sorted(c for r in CMP_R for c in members[r])
regions = ["Asia-Pacific"] + AP_R + ["Comparators"] + CMP_R   # what the page's dropdown offers, groups first


def agg(field, keys):
    # a country with no answer for this field at all (for example no instruments recorded) is left out of its mean
    has = lambda cs: [prof[c][field] for c in cs if prof[c][field] or field == "risk"]
    world = mean_of(has(allc), keys)
    reg = {r: mean_of(has(members[r]), keys) for r in regions}
    return world, reg


def keys(field):
    return sorted({k for c in allc for k in prof[c][field]})


out = {"basis": "Each country's latest national plan edition; shares of its responses; countries weighted equally in a region.",
       "regions": regions, "base_regions": BASE, "subs": {"Asia-Pacific": AP_R, "Comparators": CMP_R}, "pillars": PILLARS,
       "members": {r: members[r] for r in regions}}
for field in ("sub", "pil", "grp", "ori", "ins", "risk", "urg", "st", "basis"):
    w, rg = agg(field, keys(field))
    out[field] = {"keys": sorted(w, key=lambda k: -w[k]), "world": w, "reg": rg}
    # how many member countries sit above the all-country average, to show whether a regional lean is shared
    out[field]["above"] = {r: {k: sum(prof[c][field].get(k, 0) > w[k] for c in members[r]) for k in w} for r in regions}
for f in ("risk_any", "qt", "mon", "high", "lever", "general"):
    out.setdefault("scal", {})[f] = {"world": statistics.mean(prof[c][f] for c in allc),
                                     **{r: statistics.mean(prof[c][f] for c in members[r]) for r in regions}}

# Asia-Pacific (the four Asia-Pacific regions) against the comparator regions, countries weighted equally
APAC = ["South-East Asia", "South Asia", "East Asia", "Pacific"]
blocs = {"Asia-Pacific": members["Asia-Pacific"], "Comparators": members["Comparators"]}
out["blocs"] = {"apac_regions": APAC, "n": {b: len(cs) for b, cs in blocs.items()}}
for field in ("sub", "pil", "grp", "ori", "ins", "risk"):
    ks = out[field]["keys"]
    out["blocs"][field] = {b: mean_of([prof[c][field] for c in cs if prof[c][field] or field == "risk"], ks) for b, cs in blocs.items()}
out["blocs"]["scal"] = {b: {f: statistics.mean(prof[c][f] for c in cs) for f in ("risk_any", "qt", "mon", "high", "lever", "general")}
                        for b, cs in blocs.items()}

# trend: first vs latest national edition, for countries with two or more
trend = {}
for r in regions:
    d = []
    for c in members[r]:
        ps = [p for p in cty[c]["plans"] if by_plan[p["plan_id"]]]
        if len(ps) >= 2:
            a, b = shares(by_plan[ps[0]["plan_id"]], key_sub), prof[c]["sub"]
            d.append((c, ps[0]["period_start"], latest[c]["period_start"], {k: b.get(k, 0) - a.get(k, 0) for k in set(a) | set(b)}))
    # the storms too (8 Dec 2026): mean change in the share of responses tied to each, and how many countries rose
    rd = []
    for c in members[r]:
        ps = [p for p in cty[c]["plans"] if by_plan[p["plan_id"]]]
        if len(ps) >= 2:
            rs0 = by_plan[ps[0]["plan_id"]]
            a = Counter(x for q in rs0 for x in json.loads(q["related_risks"] or "[]"))
            rd.append({k: prof[c]["risk"].get(k, 0) - a.get(k, 0) / len(rs0) for k in out["risk"]["keys"]})
    trend[r] = {"countries": [x[0] for x in d],
                "delta": {k: statistics.mean(x[3].get(k, 0) for x in d) for k in out["sub"]["keys"]} if d else {},
                "risk_delta": {k: statistics.mean(x[k] for x in rd) for k in out["risk"]["keys"]} if rd else {},
                "risk_up": {k: sum(x[k] > 0 for x in rd) for k in out["risk"]["keys"]}, "risk_n": len(rd)}
out["trend"] = trend

# the concept note's four indices (PV2 Concept Note, "Project Outputs"; 9 Dec 2026), per country from its latest
# national plan, then the mean over a region's countries:
#  fot  Future-oriented thinking: inactive 1, reactive 2, proactive 3, transformative 4, averaged over the responses.
#       The runs so far fold inactive and reactive into business as usual (bau_kind is empty), so BAU counts 1.5.
#  urg  Perception of urgency, on the note's -1 to 1 range: low -1, medium 0, high 1 (stated urgency, not sentiment).
#  pri  Policy prioritisation: share of responses on each RHDR pillar.
#  aln  Alignment between plans and budgets: log(plan share / budget share) per pillar, 0 = aligned, positive = the
#       budget gives the pillar less than the plan does. Budget years in the plan's period whose lines add up to the
#       stated total (comparable), programme lines only (overhead lines placed by rule are left out).
import math
ORI = {"transformative": 4, "proactive": 3, "reactive": 2, "inactive": 1}
URG = {"high": 1, "medium": 0, "low": -1}
bud_by = defaultdict(list)
for r in srcs["budget"][0]:
    if r.get("comparable") == "Y" and r.get("statement_type") != "overhead" and r.get("amount_base"):
        try:
            # main placement only: a budget line's money is never split across its extra levers
            bud_by[r["country"]].append((int(r["period_start"]), pillar(r)[0], float(r["amount_base"]), key_sub(r), key_grp(r)))
        except ValueError:
            pass
# the re-score (rescore_run.py, 9 Dec 2026), where it was run: each response of the latest plan read again from its
# passages on the note's four orientation levels and on five levels of how urgently the risk is described
# (absent -2 ... crisis 2, halved onto the note's -1 to 1). Keyed by plan and the response's source key.
RESCORE = {}
_rp = os.path.join(HERE, "run", "rescore.csv")
if os.path.exists(_rp):
    for r in csv.DictReader(open(_rp, encoding="utf-8")):
        RESCORE[(r["plan_id"], r["source_strategy_key"])] = r
# the quote check: 400 paragraph-based responses read again from their quotes alone; the mean gap (quote minus
# paragraph) says how much lower a country scored from quotes only reads
QGAP = {}
_qp = os.path.join(HERE, "run", "rescore_quote_check.csv")
if os.path.exists(_qp):
    _q = [(r, RESCORE.get((r["plan_id"], r["source_strategy_key"]))) for r in csv.DictReader(open(_qp, encoding="utf-8"))]
    _q = [(a, b) for a, b in _q if b and b["basis"] == "paragraph"]
    if _q:
        QGAP = {"n": len(_q), "fot": round(statistics.mean(ORI[a["orientation"]] - ORI[b["orientation"]] for a, b in _q), 3),
                "urg": round(statistics.mean((int(a["risk_urgency"]) - int(b["risk_urgency"])) / 2 for a, b in _q), 3)}
ind_c = {}
for c in cty:
    rs = by_plan[latest[c]["plan_id"]]
    # a response with no paragraph and no quote was scored from its name alone: it is left out of the means
    rr = [RESCORE[k] for r in rs for k in [(r["plan_id"], r["source_strategy_key"])]
          if k in RESCORE and (RESCORE[k]["basis"] == "paragraph" or r["quote"])]
    o = [ORI.get(r["response_orientation"], ORI.get(r.get("bau_kind") or "", 1.5) if r["response_orientation"] == "BAU" else None) for r in rs]
    o = [x for x in o if x is not None]
    u = [URG[r["stated_urgency"]] for r in rs if r["stated_urgency"] in URG]
    p0, p1 = int(latest[c]["period_start"]), int(latest[c]["period_end"])
    b = [x for x in bud_by.get(c, []) if p0 <= x[0] <= p1 and x[1]]
    bt, bs, bg, ls, lg = Counter(), Counter(), Counter(), Counter(), Counter()
    for _, pl, a, sp, gp in b:
        bt[pl] += a
        if sp: bs[sp] += a; ls[sp] += 1
        if gp: bg[gp] += a; lg[gp] += 1
    tot = sum(bt.values())
    pri = prof[c]["pil"]
    aln = {k: math.log(pri[k] / (bt[k] / tot)) for k in PILLARS if tot and pri.get(k) and bt.get(k)} if tot else {}
    # two readings that separate plans on the data as extracted (9 Dec 2026): the share of responses that are
    # proactive or transformative (the 1-4 mean folds two thirds of responses into BAU's 1.5), and the note's other
    # urgency signal, a sharp rise in how often a risk is discussed: the largest rise in any risk's share of responses
    # since the country's previous national edition (None where there is only one edition)
    pt = sum(r["response_orientation"] in ("proactive", "transformative") for r in rs) / len(rs) if rs else None
    ps = sorted((q for q in cty[c]["plans"] if by_plan[q["plan_id"]] and q["plan_id"] != latest[c]["plan_id"]
                 and int(q["period_start"]) < p0), key=lambda q: int(q["period_start"]))
    rise, rise_risk = None, ""
    if ps:
        r0 = by_plan[ps[-1]["plan_id"]]
        a = Counter(x for q in r0 for x in json.loads(q["related_risks"] or "[]"))
        d = {k: prof[c]["risk"].get(k, 0) - a.get(k, 0) / len(r0) for k in set(prof[c]["risk"]) | set(a)}
        if d:
            rise_risk = max(sorted(d), key=d.get)   # sorted: a tie goes to the first name, the same in every build
            rise = d[rise_risk]
    # the same ratio one and two levels down: subpillars and framework families, where both the plan and the budget have some
    lvl = lambda ps, bb, ll: {k: [math.log(ps[k] / (bb[k] / tot)), bb[k] / tot, ll[k]] for k in bb if tot and ps.get(k) and bb[k] > 0}
    ind_c[c] = {"fot": statistics.mean(o) if o else None, "urg": statistics.mean(u) if u else None, "pri": pri,
                "aln": aln, "aln_years": sorted({x[0] for x in b}), "pt": pt, "rise": rise, "rise_risk": rise_risk,
                "aln_sub": lvl(prof[c]["sub"], bs, ls) if len(aln) == 3 else {}, "aln_grp": lvl(prof[c]["grp"], bg, lg) if len(aln) == 3 else {}}
    hit = sum((r["plan_id"], r["source_strategy_key"]) in RESCORE for r in rs)
    if hit >= 0.9 * len(rs) and rr:   # a country counts once nearly all its responses are re-scored
        lv = Counter(r["orientation"] for r in rr)
        ind_c[c].update(fot4=statistics.mean(ORI[r["orientation"]] for r in rr),
                        urg5=statistics.mean(int(r["risk_urgency"]) for r in rr) / 2,
                        lv={k: lv[k] / len(rr) for k in ORI},
                        pressing=sum(int(r["risk_urgency"]) >= 1 for r in rr) / len(rr),
                        quote_only=sum(r["basis"] == "quote" for r in rr) / len(rr))


def ind_mean(cs):
    cs = [c for c in cs if c not in thin]
    f = lambda k: [ind_c[c][k] for c in cs if ind_c[c].get(k) is not None]
    # the two re-scored indices average the countries read from paragraphs; one read from quotes alone runs lower
    # (QGAP), so it keeps its own value on the page but stays out of the region's mean
    sc = [c for c in cs if "lv" in ind_c[c] and ind_c[c]["quote_only"] < 0.5]
    f4 = lambda k: [ind_c[c][k] for c in sc]
    al = [c for c in cs if len(ind_c[c]["aln"]) == 3]
    return {"fot": statistics.mean(f("fot")) if f("fot") else None, "urg": statistics.mean(f("urg")) if f("urg") else None,
            "pt": statistics.mean(f("pt")) if f("pt") else None, "rise": statistics.mean(f("rise")) if f("rise") else None,
            "rise_n": len(f("rise")),
            "fot4": statistics.mean(f4("fot4")) if sc else None, "urg5": statistics.mean(f4("urg5")) if sc else None,
            "pressing": statistics.mean(f4("pressing")) if sc else None, "rescored_n": len(sc),
            "lv": mean_of([ind_c[c]["lv"] for c in sc], list(ORI)) if sc else {},
            "pri": mean_of([ind_c[c]["pri"] for c in cs], PILLARS),
            "aln": {k: statistics.mean(ind_c[c]["aln"][k] for c in al) for k in PILLARS} if al else {}, "aln_n": len(al), "n": len(cs),
            # drill-down: mean log ratio over the countries where both sides have the item, the mean share of the money
            # it holds across the countries with a comparable budget, how many countries and budget lines it rests on
            **{f"aln_{lv}": {k: {"v": round(statistics.mean(ind_c[c][f"aln_{lv}"][k][0] for c in al if k in ind_c[c][f"aln_{lv}"]), 3),
                                  "m": round(sum(ind_c[c][f"aln_{lv}"][k][1] for c in al if k in ind_c[c][f"aln_{lv}"]) / len(al), 4),
                                  "n": sum(1 for c in al if k in ind_c[c][f"aln_{lv}"]),
                                  "lines": sum(ind_c[c][f"aln_{lv}"][k][2] for c in al if k in ind_c[c][f"aln_{lv}"])}
                              for k in sorted({k for c in al for k in ind_c[c][f"aln_{lv}"]})} for lv in ("sub", "grp")}}


out["indices"] = {"quote_gap": QGAP, "world": ind_mean(allc), "reg": {r: ind_mean(members[r]) for r in regions},
                  # each country carries its own drill-down too (the country explorer shows the same four cards)
                  "countries": {c: {**ind_c[c], "sub": {k: round(v, 4) for k, v in prof[c]["sub"].items()},
                                    "grp": {k: round(v, 4) for k, v in prof[c]["grp"].items()},
                                    "aln_sub": {k: [round(v[0], 3), round(v[1], 4), v[2]] for k, v in ind_c[c]["aln_sub"].items()},
                                    "aln_grp": {k: [round(v[0], 3), round(v[1], 4), v[2]] for k, v in ind_c[c]["aln_grp"].items()}}
                                for c in cty}}

# coverage and comparability, per country
cov = []
for c in sorted(cty):
    v, p = cty[c], latest[c]
    src_n = {k: len({q["plan_id"] for q in srcs[k][1] if q["country"] == c}) for k in srcs}
    pg = pages(p)
    cov.append({"c": c, "region": v["region"], "editions": len(v["plans"]), "latest": p["plan_title"], "doc_type": p["doc_type"],
                "start": int(p["period_start"]), "end": int(p["period_end"]), "n": prof[c]["n"], "pages": pg,
                "per100": round(prof[c]["n"] / pg * 100) if pg > 5 else None,
                "lever": prof[c]["lever"], "general": prof[c]["general"], "thin": c in thin, **src_n})
out["coverage"] = cov
nat_all = [len(by_plan[p["plan_id"]]) for c in cty for p in cty[c]["plans"]]
pg_all = [(len(by_plan[p["plan_id"]]), pages(p)) for c in cty for p in cty[c]["plans"] if pages(p) > 5]


def spearman(xy):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0] * len(v)
        for k, i in enumerate(o): r[i] = k
        return r
    a, b = rank([x for x, _ in xy]), rank([y for _, y in xy])
    n = len(xy); return 1 - 6 * sum((i - j) ** 2 for i, j in zip(a, b)) / (n * (n * n - 1))


out["checks"] = {
    "countries": len(cty), "thin": thin, "min_n_rule": MIN_N, "editions": len(nplans),
    "all_four": sum(1 for x in cov if x["sector"] and x["unga"] and x["budget"]),
    "national_only": sum(1 for x in cov if not (x["sector"] or x["unga"] or x["budget"])),
    "one_edition": sum(1 for x in cov if x["editions"] == 1),
    "vision_latest": sum(1 for x in cov if x["doc_type"] == "vision"),
    "stale": sorted([x["c"] for x in cov if x["end"] < 2022]),
    "min_n": min(nat_all), "max_n": max(nat_all), "rho_pages": round(spearman(pg_all), 2),
    "vision_lever": statistics.mean(x["lever"] for x in cov if x["doc_type"] == "vision"),
    "ndp_lever": statistics.mean(x["lever"] for x in cov if x["doc_type"] == "ndp"),
    "lever_min": min(x["lever"] for x in cov if not x["thin"]), "lever_max": max(x["lever"] for x in cov if not x["thin"]),
    "lever_min_c": min((x for x in cov if not x["thin"]), key=lambda x: x["lever"])["c"],
    "lever_max_c": max((x for x in cov if not x["thin"]), key=lambda x: x["lever"])["c"],
    "outside_ap": sum(1 for x in cov if x["region"] not in AP),
    "outside_ap_no_sector_unga": sum(1 for x in cov if x["region"] not in AP and not x["sector"] and not x["unga"]),
    "repeat_rows": sum(1 for r in nat if int(r["n_editions"] or 1) > 1) / len(nat),
}
# which pillar and subpillar each framework family and subpillar sits under, for colours and row order on the page
out["sub_pillar"], out["grp_sub"] = {}, {}
for r in nat:
    p, sp = pillar(r)
    if sp: out["sub_pillar"][sp] = p
    g = key_grp(r)
    if g and sp: out["grp_sub"].setdefault(g, sp)
# ---- the four graded scales of the extraction, in order from strongest to weakest
out["scales"] = {"urg": {"name": "Urgency", "keys": ["high", "medium", "low"]},
                 "ori": {"name": "Orientation", "keys": ["transformative", "proactive", "BAU"]},
                 "st": {"name": "Implementation status", "keys": ["operational", "planned", "aspiration"]},
                 "basis": {"name": "Legal or plan basis", "keys": ["law", "plan", "strategy", "none"]}}

# BAU's further breakdown, reactive or inactive: only documents run on the current prompt carry it
def bau_split(cs):
    rs = [r for c in cs for r in by_plan[latest[c]["plan_id"]] if r["response_orientation"] == "BAU" and r.get("bau_kind")]
    k = Counter(r["bau_kind"] for r in rs)
    return {"n": len(rs), "countries": len({r["country"] for r in rs}),
            "reactive": round(k["reactive"] / len(rs), 3) if rs else 0, "inactive": round(k["inactive"] / len(rs), 3) if rs else 0}


out["bau_split"] = {"world": bau_split(allc), **{rg: bau_split(members[rg]) for rg in regions}}

# ---- per country, for the map and the country key messages
OBJ = {"Smarter Growth": "Growth", "People-first Approach": "Wellbeing", "Making Change Happen": "Governance"}
MEGA = ["Climate Change", "Pandemics", "Biodiversity Loss", "Environmental Degradation and Pollution",
        "Resource and Energy Pressures", "Shifts in Globalisation", "Technological Change", "Demographic Shifts",
        "Democratic Backsliding", "Growing Populism", "Increased Polarisation"]
budget_rows = defaultdict(list)
for b in srcs["budget"][0]:
    budget_rows[b["slug"]].append(b)
grp_avg = out["grp"]["world"]


def lc(x):
    return x[:1].lower() + x[1:] if x[:2] != x[:2].upper() else x


def andjoin(xs):
    xs = [x for x in xs if x]
    return " and ".join(xs) if len(xs) < 3 else ", ".join(xs[:-1]) + " and " + xs[-1]


CLASS_WORD = {"Organisation": "organisations (programmes, agencies, facilities)", "Information": "information (plans, platforms, campaigns)",
              "Authority": "authority (laws, standards, enforcement)", "Money": "money (grants, subsidies, loans, tax measures)"}


def chain(fid, rs, who, extra=None):
    """One key message: risks -> mechanism (levers) -> objective -> instrument -> target, for the responses rs on family fid."""
    n = len(rs)
    r0 = rs[0]
    risks = Counter(x for r in rs for x in json.loads(r["related_risks"] or "[]"))
    levers = Counter(r["lever"] for r in rs if r["lever_id"])
    cls = Counter(inst(r) for r in rs if inst(r))
    labels = Counter(inst_name(r) for r in rs if inst_name(r))
    tg = Counter(r["target_label"] for r in rs if r["target_label"])
    ncls = sum(cls.values()) or 1
    obj = OBJ.get(r0["pillar_rhdr"], "")
    top_r = [k for k, _ in risks.most_common(2)]
    top_l = [k for k, _ in levers.most_common(2)]
    c1 = cls.most_common(1)[0][0] if cls else ""
    l1 = next((k for k, _ in labels.most_common() if LABEL_CLASS.get(k) == c1), "")
    t1 = [k for k, _ in tg.most_common(2)]
    sent = (f"Facing {andjoin([x.lower() for x in top_r])}, " if top_r else "With no megatrend named, ") + \
        f"{who} works through {andjoin([lc(x) for x in top_l]) if top_l else lc(r0['group'])}" + \
        (f" toward {obj.lower()} ({r0['subpillar'].lower()})" if obj else "") + \
        (f", mostly through {CLASS_WORD.get(c1, c1.lower())}" + (f" such as {lc(l1)}" if l1 else "") if c1 else "") + \
        (f", for {andjoin([lc(x) for x in t1])}" if t1 else "") + "."
    gaps = []
    if not risks:
        gaps.append("None of these responses names a megatrend risk.")
    nins = sum(cls.values())
    if n >= 4 and nins < n / 2:
        gaps.append(f"No instrument is recorded for {n - nins} of the {n} responses.")
    elif n >= 5 and not cls.get("Money"):
        gaps.append("No response here uses money as its instrument.")
    nt = sum(1 for r in rs if not r["target_label"])
    if n >= 4 and nt / n > 0.5:
        gaps.append(f"No group of people is named for {nt} of the {n} responses.")
    qt = sum(r["has_quantified_target"] == "Y" for r in rs) / n
    if n >= 5 and qt < 0.15:
        gaps.append("None carries a quantified target." if not qt else f"Only {round(qt * 100)}% carry a quantified target.")
    fams = Counter(r["family"] for r in rs if r["family"])
    out_c = {"fid": fid, "fam": r0["group"], "fams": [[k, v] for k, v in fams.most_common(3)], "pil": r0["pillar_rhdr"], "sub": r0["subpillar"], "obj": obj,
             "n": n, "risks": [[k, v] for k, v in risks.most_common(3)], "levers": [[k, v] for k, v in levers.most_common(3)],
             "famonly": sum(1 for r in rs if not r["lever_id"]),
             "cls": [[k, round(v / ncls, 3)] for k, v in cls.most_common()], "labels": [[k, v] for k, v in labels.most_common(3)],
             "targets": [[k, v] for k, v in tg.most_common(3)], "qt": round(qt, 3),
             "tr": round(sum(r["response_orientation"] == "transformative" for r in rs) / n, 3),
             "hi": round(sum(r["stated_urgency"] == "high" for r in rs) / n, 3), "text": sent, "gaps": gaps}
    if extra:
        out_c.update(extra)
    return out_c


def budget_on(slug, grp):
    bs = [b for b in budget_rows.get(slug, []) if b["amount"]]
    if not bs or not any(b["group"] for b in bs):   # no budget, or none of its lines placed on a framework family
        return None
    cur = Counter(b["currency"] for b in bs).most_common(1)[0][0]
    years = sorted({b["period_start"] for b in bs})
    by = defaultdict(float)
    for b in bs:
        if b["group"] == grp and b["currency"] == cur:
            try:
                by[b["period_start"]] += float(b["amount"])
            except ValueError:
                pass
    return {"cur": cur, "years": years, "on": {y: round(v, 1) for y, v in sorted(by.items())}}


countries = {}
for c, p in latest.items():
    rs = by_plan[p["plan_id"]]
    fam = defaultdict(list)   # themes are framework families (the 33 groups), which several tree families can share
    for r in rs:
        if r["group"]:
            fam[r["group"]].append(r)
    ranked = sorted(fam.items(), key=lambda kv: -len(kv[1]))
    pick, cum = [], 0
    for fid, frs in ranked:   # the families that together hold about half the plan: four to seven of them
        if len(pick) >= 7 or (len(pick) >= 4 and cum >= len(rs) * 0.5) or len(frs) < 2:
            break
        pick.append((fid, frs)); cum += len(frs)
    chains = []
    for g, frs in pick:
        b = budget_on(p["slug"], g)
        ch = chain(g, frs, c, {"share": round(len(frs) / len(rs), 3), "avg": round(grp_avg.get(g, 0), 3), "budget": b})
        if b and b["years"] and not b["on"]:
            ch["gaps"].insert(0, f"No budget line is placed on this family in the {len(b['years'])} budget year{'s' if len(b['years']) > 1 else ''} we have.")
        chains.append(ch)
    risks = Counter(x for r in rs for x in json.loads(r["related_risks"] or "[]"))
    pr = prof[c]
    countries[c] = {"slug": p["slug"], "region": cty[c]["region"], "plan": p["plan_title"], "plan_id": p["plan_id"],
                    "start": int(p["period_start"]), "end": int(p["period_end"]), "doc_type": p["doc_type"], "n": len(rs),
                    "thin": c in thin, "cum": round(cum / len(rs), 3), "chains": chains,
                    "budget": {"lines": len(budget_rows.get(p["slug"], [])), "years": len({b["period_start"] for b in budget_rows.get(p["slug"], [])}),
                               "placed": sum(1 for b in budget_rows.get(p["slug"], []) if b["group"])},
                    "mega": [[m, risks.get(m, 0)] for m in MEGA],
                    "m": {"tr": pr["ori"].get("transformative", 0), "hi": pr["high"], "qt": pr["qt"], "mon": pr["mon"],
                          "money": pr["ins"].get("Money", 0), "risk": pr["risk_any"], "lever": pr["lever"],
                          "mch": pr["pil"].get("Making Change Happen", 0), "growth": pr["pil"].get("Smarter Growth", 0),
                          "people": pr["pil"].get("People-first Approach", 0)},
                    "sc": {k: pr[k] for k in ("urg", "ori", "st", "basis", "ins")}, "bau": bau_split([c])}
out["countries"] = countries

# ---- per region (or group), the families its plans give most to, as chains over the member countries' latest plans
rchains = {}
for rg in regions:
    ms = members[rg]
    if not ms:
        continue
    g_share = out["grp"]["reg"][rg]
    top = [k for k in sorted(g_share, key=lambda k: -g_share[k]) if k and not k.startswith("Standard")][:5]
    lst = []
    for gname in top:
        rs = [r for c in ms for r in by_plan[latest[c]["plan_id"]] if r["group"] == gname]
        if not rs:
            continue
        lst.append(chain(gname, rs, "the region" if len(ms) > 1 else ms[0],
                         {"share": round(g_share[gname], 3), "avg": round(grp_avg.get(gname, 0), 3),
                          "above": out["grp"]["above"][rg].get(gname, 0), "of": len(ms),
                          "ctry": len({r["country"] for r in rs})}))
        if lst[-1]["above"] / len(ms) < 0.4 and len(ms) >= 4:
            lst[-1]["gaps"].insert(0, f"Above the average in only {lst[-1]['above']} of {len(ms)} countries: a few plans carry this.")
    rchains[rg] = lst
out["rchains"] = rchains
out["messages"] = json.load(open(os.path.join(HERE, "regional_messages.json"), encoding="utf-8")) \
    if os.path.exists(os.path.join(HERE, "regional_messages.json")) else {}
os.makedirs(os.path.dirname(os.path.abspath(DEST)), exist_ok=True)
json.dump(out, open(DEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("wrote %s: %d regions, %d countries" % (DEST, len(regions), len(allc)))
