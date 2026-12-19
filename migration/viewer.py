"""Write tree_v4_world_viewer.html: mother tree v4 with every country of the earlier run on it.

    cd migration && python3 viewer.py <folder with strategies.csv and plans.csv from reshape.py> [out.html]

The other sources (sources.py writes them to <folder>/sector, unga and budget) go beside the page as
rows_<source>.js, read when a reader switches that source on, so the page itself stays small.

Tab 1 is the mother tree for all countries or one region; tab 2 is one country, plan by plan. A details
table under the tree lists the strategies behind whatever is selected, sortable, each opening to its
underlying data. The passage text under a strategy is too large for the page, so it goes in a folder
detail/ beside the page (one file per national plan edition, and one per country for each other source, from passages.csv), which the page reads when a
strategy is opened. Reads ../tree/v4/tree_v4.json, viewer_template.html and forest.js (the country forest) here. No model calls.
The files in app/ (manifest, icons, sw.js) are copied beside the page, so it installs on a phone's home screen.
"""
import csv
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "out")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "tree_v4_world_viewer.html")
csv.field_size_limit(10 ** 9)

tree = json.load(open(os.path.join(HERE, "..", "tree", "v4", "tree_v4.json"), encoding="utf-8"))
MERGED = tree["meta"].get("merged_pathways", {})
DROPPED = {d["lever_id"]: d for d in tree["meta"].get("dropped_levers", [])}
PW_LEVER = {p["pathway_id"]: p["lever_id"] or p["pathway_id"]
            for p in tree["pathways"]}


def lever_ids(text):
    """A test that names pathways (L3-xxx) names the levers that hold them instead."""
    out = re.sub(r"\bL3-\d{3}\b", lambda m: PW_LEVER.get(MERGED.get(m.group(0), m.group(0)), m.group(0)), text or "")
    prev = None
    while prev != out:
        prev = out
        out = re.sub(r"\b(LV-(?:\d{3}|N\d{2}))((?:,\s*|\s+and\s+|\s+or\s+))\1\b", r"\1", out)
    return out


def lever_row(lv):
    row = {k: lv.get(k) for k in ("lever_id", "lever", "lever_full", "family_id", "joins_when", "joins_not", "risks",
                                  "intervention_evidence", "evidence_finding", "evidence_strength", "evidence_design",
                                  "evidence_fit", "evidence_url", "framework_source", "framework_says",
                                  "backing_score", "backing_grade", "framework_status", "theory_n")}
    own = re.escape(lv["lever_id"])
    for k in ("joins_when", "joins_not"):
        t = lever_ids(row[k])
        t = re.sub(r"\s*\(%s\)" % own, "", t)
        row[k] = re.sub(r",\s*%s\b|\b%s,\s*" % (own, own), "", t)
    return row


data = {
    "built": tree["meta"].get("built", ""),
    "pillars": tree["pillars"], "subpillars": tree["subpillars"],
    "holding": [dict(h, name=re.sub(r"^General\b", "Standard", h["name"])) for h in tree["holding"]], "risks": tree["risks"],
    "assets": {},
    "groups": [{k: g[k] for k in ("group_id", "group", "subpillar_code", "basis", "definition", "family_ids",
                                   "sdg_targets", "risks")} for g in tree["groups"]],
    "families": [{k: f.get(k) for k in ("family_id", "family", "group_id", "subpillar_code", "definition", "examples",
                                         "lever_ids", "sdg_targets", "risks")} | {
        "conditional_risks": [{k: c[k] for k in c if k != "pathway_id"} if isinstance(c, dict) else c
                              for c in f.get("conditional_risks") or []]} for f in tree["families"]],
    "levers": [lever_row(lv) for lv in tree["levers"]],
    "dropped": [],
}
FAMS = {f["family_id"]: f for f in data["families"]}
# the page draws all 33 framework families (the governance ones follow the Future-Ready Governance Index, as in the
# framework). Below them it shows the live tree: levers dropped by the literature review are not drawn, and a family
# left without a lever is drawn only where its framework family has no other family (no strategy is placed on it)
for g in data["groups"]:
    live = [x for x in g["family_ids"] if FAMS[x]["lever_ids"]]
    g["family_ids"] = live or g["family_ids"]
KEEP_F = {x for g in data["groups"] for x in g["family_ids"]}
data["families"] = [f for f in data["families"] if f["family_id"] in KEEP_F]

SOURCES = [("plans", SRC, "National plans")] + [(k, os.path.join(SRC, k), lab) for k, lab in (
    ("sector", "Sector plans"), ("unga", "UNGA statements"), ("budget", "Budgets"))
    if os.path.exists(os.path.join(SRC, k, "strategies.csv"))]
# documents taken off the page by decision (excluded_plans.json here: plan_id -> why); the Audit tab lists them
XPATH = os.path.join(HERE, "excluded_plans.json")
EXCL = json.load(open(XPATH, encoding="utf-8")) if os.path.exists(XPATH) else {}
plans = [p for _, d, _ in SOURCES for p in csv.DictReader(open(os.path.join(d, "plans.csv"), encoding="utf-8"))]
excluded = [{"country": p["country"], "title": p["plan_title"], "why": EXCL[p["plan_id"]]} for p in plans if p["plan_id"] in EXCL]
plans = [p for p in plans if p["plan_id"] not in EXCL]
# source files taken out of the edition they were merged into (reshape.py skips them): listed on the Audit tab too
XD = os.path.join(HERE, "excluded_documents.json")
NM = {p["slug"]: p["country"] for p in plans}
excluded += [{"country": NM.get(d["slug"], d["slug"]), "title": "file %s, merged into %s" % (d["file"], d["edition"]), "why": d["why"]}
             for d in (json.load(open(XD, encoding="utf-8")) if os.path.exists(XD) else [])]
REG_ORDER = ["South-East Asia", "South Asia", "East Asia", "Pacific", "Europe and Central Asia", "Arab States",
             "Africa", "Latin America and the Caribbean", "Western Europe and North America"]
# income group (World Bank) and human development value (UNDP) of each country, for the page's filters
CGRP = json.load(open(os.path.join(HERE, "country_groups.json"), encoding="utf-8"))
countries, cidx = [], {}
for p in sorted(plans, key=lambda p: (REG_ORDER.index(p["region"]), p["country"])):
    if p["slug"] not in cidx:
        cidx[p["slug"]] = len(countries)
        cg = CGRP.get(p["slug"], ["", None])
        countries.append({"name": p["country"], "slug": p["slug"], "region": p["region"], "inc": cg[0], "hd": cg[1]})
DT_ORDER = ["ndp", "vision", "sector", "unga", "budget"]
plans.sort(key=lambda p: (cidx[p["slug"]], DT_ORDER.index(p["doc_type"]), int(p["period_start"]), int(p["period_end"]), p["plan_title"]))
pidx = {p["plan_id"]: i for i, p in enumerate(plans)}


class Dict:
    """Strings stored once and referred to by position."""
    def __init__(self):
        self.items, self.pos = [""], {"": 0}

    def __call__(self, s):
        s = s or ""
        if s not in self.pos:
            self.pos[s] = len(self.items)
            self.items.append(s)
        return self.pos[s]


DICTS = ["sectors", "objs", "targets", "instruments", "sids", "chapters", "agencies", "leads", "sdgs", "urg", "status",
         "legal", "notes"]
RISK = {r: i for i, r in enumerate(tree["risks"])}
CODE = {"L3": "LV", "L2": "L2", "L1": "GRP", "STD": "STD", "GOAL": "GOAL"}


def money(r):
    try:
        return "{:,.1f} {}".format(float(r["amount"].replace(",", "")), r.get("currency") or "").strip()
    except (KeyError, ValueError, AttributeError):
        return r.get("amount") or ""


COUNTED_KINDS = {"", "programme", "transfer to local governments"}


def budget_text(r):
    """A budget line's amount as stated, its share in comparable years (sources.py) and, for a line of another
    kind, what it is: a transfer, a line outside the general public budget, another cut of the same budget."""
    k = r.get("budget_kind") or ""
    return " · ".join(x for x in (money(r), r.get("share") or "",
                                  k if k == "transfer to local governments" else
                                  "%s (not added to programme totals or coverage)" % k if k not in COUNTED_KINDS else "")
                      if x)


LIVE_NODES = {x["lever_id"] for x in data["levers"]} | {f["family_id"] for f in data["families"] if f["lever_ids"]}


def also_list(r):
    ids = [x for x in (r.get("also_node_ids") or "").split(";") if x]
    why = (r.get("also_reasons") or "").split(" | ")
    why += [""] * (len(ids) - len(why))
    return [[n, w] for n, w in zip(ids, why) if n in LIVE_NODES and n != r["node_id"]]


def encode(rows):
    """The rows of one source, with their strings stored once (each source has its own lists; the page
    joins them as it reads a source)."""
    D = {k: Dict() for k in DICTS}
    out = []
    for r in rows:
        code = CODE.get(r["level"], "NEW")
        # [plan, name, objective, level, family, lever, group, sector, orientation, risks, objective label, target,
        #  instrument, passages, source strategy]; a strategy on a general branch carries the branch id as its group
        out.append([pidx[r["plan_id"]], r["name"], r["objective"], code, r["family_id"], r["lever_id"],
                    r["node_id"] if code == "STD" else r["group_id"],
                    D["sectors"](r["sector"]), r["response_orientation"],
                    [RISK[x] for x in json.loads(r["related_risks"] or "[]") if x in RISK],
                    D["objs"](r["tree_objective"]), D["targets"](r["target_label"] or r["target_group"]),
                    D["instruments"](r["instrument_label"] or r["instrument"]), int(r["n_mentions"] or 0),
                    D["sids"](r["source_strategy_key"]),
                    # the rest of the row, shown when a strategy is opened in the details table:
                    # [number in its plan, quote, plan chapter, urgency, status, legal basis,
                    #  timeline + 2 * quantified target + 4 * monitoring, SDG targets, agencies, lead, plan editions it is in,
                    #  the mapping's reason and note, budget amount, further placements]
                    [int(r["strategy_id"].split("#s")[1]), r["quote"], D["chapters"](r["pillar"]), D["urg"](r["stated_urgency"]),
                     D["status"](r["implementation_status"] or (r["statement_type"] if r.get("doc_type") == "budget" else "")),
                     D["legal"](r["legal_or_plan_basis"]),
                     (r["has_timeline"] == "Y") + 2 * (r["has_quantified_target"] == "Y") + 4 * (r["has_monitoring"] == "Y"),
                     [D["sdgs"](x) for x in json.loads(r["sdg_targets"] or "[]")],
                     [D["agencies"](x) for x in json.loads(r["named_agencies"] or "[]")], D["leads"](r["institutional_lead"]),
                     int(r["n_editions"] or 1), D["notes"](r["reason"] if "mapping" in r["depth_basis"] or "rule" in r["depth_basis"] else ""),
                     budget_text(r) if r.get("amount") else "",
                     # the further placements beside the main node (map_run.py "also"): [[node, reason], ...]
                     also_list(r)]])
    return {"rows": out, **{k: D[k].items for k in DICTS}}


blobs, src_meta = {}, []
for k, d, lab in SOURCES:
    rs = [r for r in csv.DictReader(open(os.path.join(d, "strategies.csv"), encoding="utf-8")) if r["plan_id"] not in EXCL]
    blobs[k] = encode(rs)
    src_meta.append({"k": k, "label": lab, "n": len(rs), "lv": sum(1 for r in rs if r["lever_id"]),
                     "un": sum(1 for r in rs if not r["node_id"]), "distinct": len(blobs[k]["sids"]) - 1,
                     "mapped": any("mapping" in r["depth_basis"] for r in rs),
                     "also": sum(1 for r in rs if also_list(r))})
out = blobs["plans"]["rows"]
data["set"] = {
    "regions": [x for x in REG_ORDER if any(c["region"] == x for c in countries)],
    "countries": countries,
    "plans": [{"id": p["plan_id"], "c": cidx[p["slug"]], "doc_type": p["doc_type"], "edition": p["edition"],
               "title": p["plan_title"], "start": int(p["period_start"]), "end": int(p["period_end"]),
               "src": p["period_source"], "docs": p["source_documents"], "n": int(p["n_strategies"] or 0),
               "lv": int(p["n_on_lever"] or 0), "who": p["status"] if p["doc_type"] == "unga" else ""} for p in plans],
    **{k: v for k, v in blobs["plans"].items() if k != "rows"},
    "sources": src_meta,
    "excluded": excluded, "groups_src": CGRP["_source"],
    "mapped": src_meta[0]["mapped"],
    "rows": out, "n_source": src_meta[0]["distinct"],
}

# responses linked to the budget lines that fund them (budget_links.py; only clear matches):
# [response plan, number in its plan, budget plan, budget number, budget line, fiscal year, amount, shared phrases,
#  the lever they share]
_bl = os.path.join(SRC, "budget_links.csv")
data["set"]["blinks"] = [[pidx[x["plan_id"]], int(x["response_id"].split("#s")[1]), pidx[x["budget_plan_id"]],
                          int(x["budget_id"].split("#s")[1]), x["budget_line"], int(x["fiscal_year"]),
                          money(x) if x["amount"] else "", x["shared"], x["lever_id"]]
                         for x in (csv.DictReader(open(_bl, encoding="utf-8")) if os.path.exists(_bl) else [])
                         if x["plan_id"] in pidx and x["budget_plan_id"] in pidx]

# documents collected for the gap list (collected_documents.csv here, uploaded to pv2-sources) but not run yet: the
# Timeline tab draws them in outline beside the documents run; a country not on the tree yet gets a row of its own
_cd = os.path.join(HERE, "collected_documents.csv")
data["set"]["collected"] = [{"cn": x["country"], "reg": x["region"], "c": cidx.get(x["slug"], -1), "k": x["doc_type"],
                             "t": x["title"], "s": int(x["period_start"]), "e": int(x["period_end"]), "src": x["period_source"],
                             "part": x["completeness"] == "partial", "path": x["blob_path"]}
                            for x in (csv.DictReader(open(_cd, encoding="utf-8")) if os.path.exists(_cd) else [])
                            if x["region"] in REG_ORDER]

# the Regional messages tab (regional.py writes it; the tab says so when it is missing)
_rg = os.path.join(SRC, "regional.json")
data["regional"] = json.load(open(_rg, encoding="utf-8")) if os.path.exists(_rg) else None
# the map at the top of that tab (map/make_map.js draws it once; the file is committed)
_wm = os.path.join(HERE, "world_map.json")
data["wmap"] = json.load(open(_wm, encoding="utf-8")) if os.path.exists(_wm) else None
# countries kept off the platform by decision (excluded_countries.json: slug -> why; add_country.py leaves them out of the data)
_xc = os.path.join(HERE, "excluded_countries.json")
XC = {k for k in json.load(open(_xc, encoding="utf-8")) if not k.startswith("_")} if os.path.exists(_xc) else set()
if data["wmap"]:
    for _k in ("countries", "pts"):
        data["wmap"][_k] = {k: v for k, v in data["wmap"][_k].items() if k not in XC}

# the Comparator tab: the whole-database comparison (compare.py), the hand-written case studies and, once step S has
# run (s_run.py), each country's strengths and weaknesses; the tab works without the last two
_cp = os.path.join(SRC, "compare.json")
if os.path.exists(_cp):
    _c = json.load(open(_cp, encoding="utf-8"))
    data["compare"] = {k: _c.get(k) for k in ("themes", "countries", "score", "score_sector", "raw", "teachers", "cases", "members", "peer_lessons", "storm_levers",
                                          "context_source")}
    _cs = os.path.join(HERE, "case_studies.json")
    data["compare"]["texts"] = json.load(open(_cs, encoding="utf-8"))["cases"] if os.path.exists(_cs) else {}
    _st = [p for p in (os.path.join(SRC, "strengths.json"), os.path.join(HERE, "run", "strengths.json")) if os.path.exists(p)]
    data["compare"]["strengths"] = json.load(open(_st[0], encoding="utf-8")) if _st else None
    # a country kept off the platform (excluded_countries.json) has no entry, and a lesson card that names it is dropped
    if data["compare"]["strengths"] and XC:
        _xn = re.compile(r"\b(%s)\b" % "|".join(re.escape(k.replace("_", " ")) for k in XC), re.I)
        _S = {k: v for k, v in data["compare"]["strengths"].items() if k not in XC}
        for v in _S.values():
            for sec, xs in list(v.items()):   # cards (standing, learn, offer, together) and the questions to check
                if isinstance(xs, list):
                    v[sec] = [c for c in xs if not _xn.search(json.dumps(c, ensure_ascii=False))]
        data["compare"]["strengths"] = _S
else:
    data["compare"] = None

# step K (k_run.py): the key messages the model wrote for a plan, where it has been run; the country explorer shows
# them in place of the ones assembled from the data. Evidence ids become the responses' names.
data["kmsg"] = {}
_km = os.path.join(HERE, "key_messages", "out", "key_messages.json")
if os.path.exists(_km):
    for _pid, _x in json.load(open(_km, encoding="utf-8")).items():
        _k = _x.get("k") or {}
        if not _k.get("messages") or _x.get("slug") in XC:
            continue
        _nm = {s_["id"]: s_["name"] for c_ in _x.get("chains", []) for s_ in c_.get("strategies", [])}

        def _ev(xs):
            out = []
            for e in xs or []:
                m = re.match(r"^(.*) \[[^\]]+\]$", e)
                out.append(_nm.get(e) or (m.group(1) if m else e))
            return out
        data["kmsg"][_x["slug"]] = {
            "plan": _pid, "title": _x.get("title", ""), "period": _x.get("period", ""), "n": _x.get("strategies"),
            "summary": _k.get("summary", ""),
            "messages": [{**{f: m.get(f) for f in ("title", "objective", "sentence", "risks", "advantage", "pressures", "families", "levers",
                                                   "instruments", "targets", "gap", "card", "share")}, "evidence": _ev(m.get("evidence"))}
                         for m in _k["messages"]],
            "adv": [{"a": a.get("advantage", ""), "ev": _ev(a.get("evidence"))} for a in _k.get("comparative_advantages", [])],
            "opp": [{"m": o.get("megatrend", ""), "o": o.get("opportunity", "")} for o in _k.get("opportunities", [])],
            "check": _k.get("to_check", [])}

template = open(os.path.join(HERE, "viewer_template.html"), encoding="utf-8").read()
blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
html = template.replace("/*TREE_DATA*/null", blob)
html = html.replace("/*FOREST*/", open(os.path.join(HERE, "forest.js"), encoding="utf-8").read())
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(html)
# the files that make the page a phone app (manifest, icons, offline cache) go beside it; the cache is named after
# this build, so a phone drops the old copy when a new page is published
import hashlib, shutil
APP = os.path.join(HERE, "app")
for fn in os.listdir(APP):
    dst = os.path.join(os.path.dirname(os.path.abspath(OUT)), fn)
    if fn == "sw.js":
        open(dst, "w", encoding="utf-8").write(open(os.path.join(APP, fn), encoding="utf-8").read().replace(
            "__VERSION__", hashlib.sha1(html.encode("utf-8")).hexdigest()[:10]))
    else:
        shutil.copyfile(os.path.join(APP, fn), dst)
print("wrote %s: %d countries, %d plans, %d rows, %d on a lever, %.0f KB" % (
    os.path.basename(OUT), len(countries), len(plans), len(out), sum(1 for r in out if r[5]), len(html) / 1024))
for k in list(blobs)[1:]:
    js = "PVR(%s,%s);" % (json.dumps(k), json.dumps(blobs[k], ensure_ascii=False, separators=(",", ":")))
    with open(os.path.join(os.path.dirname(os.path.abspath(OUT)), "rows_%s.js" % k), "w", encoding="utf-8") as f:
        f.write(js)
    print("wrote rows_%s.js: %d rows, %.1f MB" % (k, len(blobs[k]["rows"]), len(js) / 1e6))

# the passages under each strategy, one file per plan edition, read by the page on demand
det = os.path.join(os.path.dirname(os.path.abspath(OUT)), "detail")
os.makedirs(det, exist_ok=True)
by = {}
for _, folder, _ in SOURCES:
    pp = os.path.join(folder, "passages.csv")
    for r in csv.DictReader(open(pp, encoding="utf-8")) if os.path.exists(pp) else []:
        if r["plan_id"] in EXCL:
            continue
        d = by.setdefault(r["plan_id"], {"docs": Dict(), "s": {}})
        x = [d["docs"](r["document"]), r["page"], r["paragraph"], r["intervention"], r["evidence"], r["agencies"]]
        lst = d["s"].setdefault(r["strategy_id"].split("#s")[1], [])
        if x not in lst:   # a passage read twice the same way is shown once
            lst.append(x)
# a national plan has a file of its own; a country's sector plans, UNGA statements or budgets share one file per
# source (detail/<country>_<source>.js), which keeps the folder to a few hundred files
pinfo = {p["plan_id"]: p for p in plans}
fileOf = lambda pid: pid if pinfo[pid]["doc_type"] in ("ndp", "vision") else "%s_%s" % (pinfo[pid]["slug"], pinfo[pid]["doc_type"])
files = {}
for pid, d in by.items():
    files.setdefault(fileOf(pid), []).append("PVD(%s,%s);" % (json.dumps(pid), json.dumps({"docs": d["docs"].items, "s": d["s"]}, ensure_ascii=False, separators=(",", ":"))))
size = 0
for fn, parts in files.items():
    js = "\n".join(parts)
    size += len(js)
    with open(os.path.join(det, fn + ".js"), "w", encoding="utf-8") as f:
        f.write(js)
print("wrote detail/: %d files for %d plan editions, %.1f MB" % (len(files), len(by), size / 1e6))
