#!/usr/bin/env python3
"""The tree read as an index with three components (people, economy, governance). No model calls.

    python3 tree_index.py <migration out folder> [<folder for the csv files>]

For every evidence-backed lever of a pillar a national plan edition is put through four yes/no tests:

  used             at least one response of the plan sits on the lever (main placement)
  specific         at least one of those responses carries a quantified target
  forward-looking  at least one of them is proactive or transformative
  funded           at least one budget programme line of a fiscal year inside the plan period sits on the lever
                   (overhead lines placed by rule are left out)

A lever's score is the mean of its tests, and a lever the plan does not use scores 0. A pillar's score is the
mean over its evidence-backed levers, so it runs from 0 (no lever used) to 1 (every lever used, specific,
forward-looking and funded) with no further scaling. The index is the geometric mean of the three pillar scores.
A plan with no budget line on a lever inside its period cannot be put through the funded test: it gets the
plan-side index only (three tests). Evidence-backed = backing grade thin, backed or well backed in
tree/v4/tree_v4.json.

The index grows with the number of responses a plan holds, so a second form compares plans at equal length: the
expected value of each test in a random draw of M responses from the plan (rarefaction, worked out exactly, no
sampling), the same pillar means and geometric mean, divided by the best a plan of M responses can reach (every
response on a different evidence-backed lever, spread evenly over the pillars, every test passed).

Writes, into the out folder (or the folder given):
  tree_index.csv           one row per country: its latest national plan edition (the one regional.py uses), plans
                           under 30 responses left out. Forward-looking is read from the re-score of 9 Dec 2026
                           where it has an answer read from the plan's text, as the page's index card does.
  tree_index_by_plan.csv   one row per national plan edition. Forward-looking is the extraction's own value in
                           every edition (the re-score covers latest editions only), so a country's editions are
                           read alike; its level is lower than in tree_index.csv for that reason.
  tree_index.json          summary figures and how the ranking moves under other construction choices.
  four_indices.csv         the concept note's four indices per country, as regional.py computes them.
"""
import csv, json, math, os, statistics, sys
from collections import defaultdict

csv.field_size_limit(10 ** 9)
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]
DEST = sys.argv[2] if len(sys.argv) > 2 else OUT
PILLARS = [("People-first Approach", "people"), ("Smarter Growth", "economy"), ("Making Change Happen", "governance")]
BACKED = {"thin", "backed", "well backed"}
FORWARD = {"proactive", "transformative"}
MIN_N = 30   # as on the page: a plan needs this many responses to stand for its country
M = MIN_N    # the equal-length form draws this many responses

tree = json.load(open(os.path.join(HERE, "..", "tree", "v4", "tree_v4.json"), encoding="utf-8"))
levers = tree["levers"]
regional = json.load(open(os.path.join(OUT, "regional.json"), encoding="utf-8"))
reg = regional["countries"]
EXCL = set(json.load(open(os.path.join(HERE, "excluded_plans.json"), encoding="utf-8")))
plans = {p["plan_id"]: p for p in csv.DictReader(open(os.path.join(OUT, "plans.csv"), encoding="utf-8"))
         if p["plan_id"] not in EXCL}
resp = defaultdict(list)   # plan id -> its responses
for r in csv.DictReader(open(os.path.join(OUT, "strategies.csv"), encoding="utf-8")):
    if r["plan_id"] in plans:
        resp[r["plan_id"]].append(r)
rescore = {(r["plan_id"], r["source_strategy_key"]): r
           for r in csv.DictReader(open(os.path.join(HERE, "run", "rescore.csv"), encoding="utf-8"))}
budget = defaultdict(set)   # country -> (fiscal year, lever) of its budget programme lines
for b in csv.DictReader(open(os.path.join(OUT, "budget", "strategies.csv"), encoding="utf-8")):
    if b["lever_id"] and b["amount"] and b["statement_type"] != "overhead":
        budget[b["country"]].add((int(b["period_start"]), b["lever_id"]))


def funded(pid):
    p = plans[pid]
    return {l for y, l in budget.get(p["country"], ()) if int(p["period_start"]) <= y <= int(p["period_end"])}


def orientation(r, rescored):
    x = rescore.get((r["plan_id"], r["source_strategy_key"])) if rescored else None
    # as in regional.py: a re-score read from the name alone (no paragraph, no quote) is not used
    return x["orientation"] if x and (x["basis"] == "paragraph" or r["quote"]) else r["response_orientation"]


def counts(pid, rescored):
    """lever id -> responses on it: all, with a quantified target, forward-looking."""
    c = {}
    for r in resp[pid]:
        if r["lever_id"]:
            x = c.setdefault(r["lever_id"], [0, 0, 0])
            x[0] += 1
            x[1] += r["has_quantified_target"] == "Y"
            x[2] += orientation(r, rescored) in FORWARD
    return c


def geo(xs):
    p = 1.0
    for x in xs:
        p *= x
    return p ** (1 / len(xs))


def in_pillar(pil, lever_set):
    return [l for l in levers if l["pillar"] == pil and l["lever_id"] in lever_set]


def index(pid, lever_set, n_tests=3, rescored=False, by_family=False):
    """Pillar scores and their geometric mean. n_tests 3 = plan-side, 4 = with the funded test."""
    c, f, out = counts(pid, rescored), funded(pid), {}
    for pil, short in PILLARS:
        ls = in_pillar(pil, lever_set)
        t = {l["lever_id"]: [1, int(c[l["lever_id"]][1] > 0), int(c[l["lever_id"]][2] > 0), int(l["lever_id"] in f)]
             for l in ls if l["lever_id"] in c}
        score = lambda l: sum(t.get(l["lever_id"], [0, 0, 0, 0])[:n_tests]) / n_tests
        if by_family:   # every family weighs the same, whatever its number of levers
            fam = defaultdict(list)
            for l in ls:
                fam[l["family_id"]].append(score(l))
            out[short] = statistics.mean(statistics.mean(v) for v in fam.values())
        else:
            out[short] = statistics.mean(score(l) for l in ls)
        out[short + "_levers"], out[short + "_used"] = len(ls), len(t)
        for k, name in ((1, "specific"), (2, "forward"), (3, "funded")):
            out[f"{short}_{name}"] = sum(x[k] for x in t.values())
    s = [out[short] for _, short in PILLARS]
    out["index"], out["arithmetic"] = geo(s), statistics.mean(s)
    return out


def frontier(lever_set, m=M):
    """The best geometric mean a plan of m responses can reach: m/3 different levers in each pillar, every test passed."""
    return geo([min(1, m / 3 / len(in_pillar(pil, lever_set))) for pil, _ in PILLARS])


def equal_length(pid, lever_set, n_tests=3, rescored=False, m=M):
    """The index a random draw of m of the plan's responses is expected to give, as a share of the frontier."""
    n = len(resp[pid])
    m = min(m, n)
    c, f = counts(pid, rescored), funded(pid)
    drawn = lambda k: 1 - math.comb(n - k, m) / math.comb(n, m)   # chance at least one of k responses is in the draw
    s = []
    for pil, _ in PILLARS:
        sc = []
        for l in (l["lever_id"] for l in in_pillar(pil, lever_set)):
            x = c.get(l, [0, 0, 0])
            t = [drawn(x[0]), drawn(x[1]), drawn(x[2]), drawn(x[0]) * (l in f)]
            sc.append(sum(t[:n_tests]) / n_tests)
        s.append(statistics.mean(sc))
    return geo(s) / frontier(lever_set, M)


def spearman(a, b):
    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i]); r = [0.0] * len(v); i = 0
        while i < len(o):   # ties share their mean rank
            j = i
            while j + 1 < len(o) and v[o[j + 1]] == v[o[i]]:
                j += 1
            for k in range(i, j + 1):
                r[o[k]] = (i + j) / 2
            i = j + 1
        return r
    ra, rb = rank(a), rank(b)
    ma, mb = statistics.mean(ra), statistics.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    return num / (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5


S_BACKED = {l["lever_id"] for l in levers if l["backing_grade"] in BACKED}
S_ALL = {l["lever_id"] for l in levers}
S_STRICT = {l["lever_id"] for l in levers if l["backing_grade"] in ("backed", "well backed")}


def row(pid, rescored):
    p, n = plans[pid], len(resp[pid])
    plan = index(pid, S_BACKED, 3, rescored)
    full = index(pid, S_BACKED, 4, rescored) if funded(pid) else None
    r = {"country": p["country"], "region": p["region"], "plan_id": pid, "doc_type": p["doc_type"],
         "period_start": p["period_start"], "period_end": p["period_end"], "responses": n,
         "on_a_lever": sum(bool(x["lever_id"]) for x in resp[pid]),
         "plan_side_index": round(plan["index"], 4), "full_index": round(full["index"], 4) if full else "",
         "equal_length_plan_side": round(equal_length(pid, S_BACKED, 3, rescored), 4) if n >= MIN_N else "",
         "equal_length_full": round(equal_length(pid, S_BACKED, 4, rescored), 4) if full and n >= MIN_N else ""}
    for _, short in PILLARS:
        r[short + "_plan_side"] = round(plan[short], 4)
        r[short + "_full"] = round(full[short], 4) if full else ""
        for k in ("levers", "used", "specific", "forward"):
            r[f"{short}_{k}"] = plan[f"{short}_{k}"]
        r[short + "_funded"] = full[short + "_funded"] if full else ""
    r["arithmetic_plan_side"] = round(plan["arithmetic"], 4)
    r["forward_looking_read_from"] = "re-score of the plan's text" if rescored else "extraction"
    r["under_30_responses"] = "Y" if n < MIN_N else ""
    return r


def write(name, rows):
    with open(os.path.join(DEST, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)


os.makedirs(DEST, exist_ok=True)
latest = {c: v["plan_id"] for c, v in reg.items() if not v["thin"]}
countries = sorted(latest)
write("tree_index.csv", sorted((row(latest[c], True) for c in countries), key=lambda r: -r["plan_side_index"]))
write("tree_index_by_plan.csv", sorted((row(pid, False) for pid in plans if resp[pid]),
                                       key=lambda r: (r["country"], int(r["period_start"]), r["plan_id"])))

ind = regional["indices"]["countries"]
write("four_indices.csv", [{
    "country": c, "region": reg[c]["region"], "plan_id": reg[c]["plan_id"], "responses": reg[c]["n"],
    "under_30_responses": "Y" if reg[c]["thin"] else "",
    "future_oriented_thinking_1_to_4": round(v["fot4"], 3) if "fot4" in v else "",
    "share_inactive": round(v["lv"]["inactive"], 3) if "lv" in v else "",
    "share_reactive": round(v["lv"]["reactive"], 3) if "lv" in v else "",
    "share_proactive": round(v["lv"]["proactive"], 3) if "lv" in v else "",
    "share_transformative": round(v["lv"]["transformative"], 3) if "lv" in v else "",
    "urgency_minus1_to_1": round(v["urg5"], 3) if "urg5" in v else "",
    "share_pressing_or_crisis": round(v["pressing"], 3) if "pressing" in v else "",
    "read_from_quotes_only": "Y" if v.get("quote_only", 0) >= 0.5 else "",
    "sharpest_rise_in_a_risk_share": round(v["rise"], 3) if v.get("rise") is not None else "",
    "risk_that_rose": v.get("rise_risk", ""),
    **{f"prioritisation_{short}": round(v["pri"].get(pil, 0), 3) for pil, short in PILLARS},
    **{f"alignment_{short}": round(v["aln"][pil], 3) if pil in v["aln"] else "" for pil, short in PILLARS},
    "alignment_budget_years": " ".join(map(str, v["aln_years"])) if len(v["aln"]) == 3 else "",
} for c, v in sorted(ind.items())])

L = [latest[c] for c in countries]
base = [index(p, S_BACKED, 3, True) for p in L]
bi = [x["index"] for x in base]
nresp = [len(resp[p]) for p in L]
el = [equal_length(p, S_BACKED, 3, True) for p in L]
VARIANTS = {
    "arithmetic mean of the pillars": [x["arithmetic"] for x in base],
    "all 239 levers": [index(p, S_ALL, 3, True)["index"] for p in L],
    "backed and well backed levers only": [index(p, S_STRICT, 3, True)["index"] for p in L],
    "every family weighs the same": [index(p, S_BACKED, 3, True, by_family=True)["index"] for p in L],
    "used only (one test)": [index(p, S_BACKED, 1, True)["index"] for p in L],
}
B = [p for p in L if funded(p)]
fb, ff = [index(p, S_BACKED, 3, True)["index"] for p in B], [index(p, S_BACKED, 4, True)["index"] for p in B]
summary = {
    "basis": "latest national plan edition per country, main lever placements, evidence-backed levers (grade thin or better)",
    "levers": {short: len(in_pillar(pil, S_BACKED)) for pil, short in PILLARS},
    "levers_all": {short: len(in_pillar(pil, S_ALL)) for pil, short in PILLARS},
    "countries": len(L), "countries_with_funded_test": len(B),
    "plan_editions": sum(1 for p in plans if resp[p]),
    "plan_side": {"mean": statistics.mean(bi), "min": min(bi), "max": max(bi),
                  "pillar_means": {short: statistics.mean(x[short] for x in base) for _, short in PILLARS},
                  "mean_loss_vs_arithmetic": statistics.mean(1 - x["index"] / x["arithmetic"] for x in base)},
    "full": {"mean": statistics.mean(ff), "min": min(ff), "max": max(ff),
             "rank_correlation_with_plan_side": round(spearman(fb, ff), 3)},
    "rank_correlation_with_headline": {k: round(spearman(bi, v), 3) for k, v in VARIANTS.items()},
    "rank_correlation_with_number_of_responses": round(spearman(bi, nresp), 3),
    "equal_length": {"responses_drawn": M, "frontier": round(frontier(S_BACKED), 4),
                     "mean": statistics.mean(el), "min": min(el), "max": max(el),
                     "rank_correlation_with_number_of_responses": round(spearman(el, nresp), 3),
                     "rank_correlation_with_headline": round(spearman(el, bi), 3)},
}
json.dump(summary, open(os.path.join(DEST, "tree_index.json"), "w", encoding="utf-8"), indent=1)
print("wrote tree_index.csv (%d countries, %d with the funded test), tree_index_by_plan.csv (%d editions), "
      "four_indices.csv and tree_index.json in %s" % (len(L), len(B), summary["plan_editions"], DEST))
