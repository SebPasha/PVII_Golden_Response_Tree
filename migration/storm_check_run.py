"""Check each storm tag of the national plans against the plan's own words (gpt-5.4, 12 responses a call).

    cd migration && python3 storm_check_run.py <migration out folder> [--dry-run] [--max-cost 10] [--countries "Japan"]
    cd migration && python3 storm_check_run.py <migration out folder> --apply

The storms a response carries (related_risks) were written by the extraction model, which often tagged a response
with the storm its chapter is about: Japan's 2026 plan files disaster reconstruction under a chapter on shrinking
regions, so it came out as Demographic Shifts though no passage names population. Word cues back only 16-61% of the
tags per storm (15 Dec 2026), too few to filter on, so this pass reads every tagged response of every national plan
and vision with up to three of its passages (the paragraphs where we have them, as rescore_run.py) and keeps a storm
only when the words shown tie the response to it, with a phrase copied from them. It never adds a storm.

Writes run/storm_check.csv (one line a response and storm: keep 1/0 and the phrase) and run/storm_check_run.json.
--apply rewrites <out>/strategies.csv: related_risks keeps only the storms that passed, and the model's first
tags stay in related_risks_model. run_migration.sh runs --apply after the countries in added/ are in, so regional.py,
compare.py and the page all read the checked tags. Answers are cached.
"""
import argparse
import collections
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "workflow"))
from rescore_run import EXCL, clean, paragraphs, pick, window  # noqa: E402

BATCH = 12
OUT_CSV = os.path.join(HERE, "run", "storm_check.csv")

STORMS = {
    "Climate Change": "global warming and its effects: extreme weather, floods, droughts, cyclones, heat, sea-level "
                      "rise; cutting emissions or adapting to them",
    "Pandemics": "epidemics and outbreaks of infectious disease; health emergencies and preparedness for them",
    "Biodiversity Loss": "loss of species, habitats, forests, reefs, wetlands and ecosystems",
    "Environmental Degradation and Pollution": "polluted air, water or soil, waste, degraded land",
    "Resource and Energy Pressures": "energy security and the energy transition, dependence on fossil fuels or "
                                     "imports, scarce water, minerals or other resources",
    "Shifts in Globalisation": "changes in trade, supply chains, tariffs, foreign investment or geopolitics that "
                               "the country is exposed to",
    "Technological Change": "digitalisation, automation, AI and other new technology reshaping work, the economy, "
                            "government or society",
    "Democratic Backsliding": "weakening of democratic institutions, rule of law, elections, civic freedoms or "
                              "checks and balances",
    "Demographic Shifts": "population ageing, low or high fertility, a large youth cohort, population decline or "
                          "growth, and migration or urbanisation driven by population change",
    "Growing Populism": "populist politics and its pressure on policy",
    "Increased Polarisation": "division between groups, social cohesion under strain, conflict, misinformation, "
                              "extremism",
}

PROMPT = """Role

Public policy analyst reading national development plans.

Task

Each RESPONSE below is one thing a government's plan commits to, with up to three PASSAGES of the plan it was read
from, and the STORMS it was tagged with. Storms are long-run global pressures:

%s

For each storm a response is tagged with, decide from the words shown and nothing else whether they tie this
response to that storm: the name, aim or passages mention the storm, a clear part of it or its direct effects, as a
problem the response answers or a change it makes use of. Keep the storm only when they do.

Do not keep a storm because the response's sector, the plan's chapter or the country is usually linked to it. A
disaster response is Climate Change only when the hazard is a climate or weather one (floods, storms, drought, heat,
sea level), not an earthquake. Health services are Pandemics only when the words concern infectious disease or
health emergencies. Help for a region or a group is Demographic Shifts only when the words concern population
ageing, births, youth numbers, depopulation, population growth or migration.

evidence: for each storm kept, one short phrase copied word for word from the name, aim or passages that ties the
response to it. A storm kept with no such phrase is not accepted. Never name a storm the response was not tagged
with.

Output

A valid JSON array only, one object per response in the order given, no markdown and no commentary:

[{"id": 1, "keep": {"Climate Change": "phrase copied from the text"}}]
"""


def read(folder, f):
    return list(csv.DictReader(open(os.path.join(folder, f), encoding="utf-8")))


def apply(folder):
    """Rewrite <folder>/strategies.csv with the checked tags; the model's first tags go to related_risks_model."""
    if not os.path.exists(OUT_CSV):
        print("no run/storm_check.csv: storm tags left as extracted")
        return 0
    drop = collections.defaultdict(set)
    for r in csv.DictReader(open(OUT_CSV, encoding="utf-8")):
        if r["keep"] == "0":
            drop[(r["plan_id"], r["source_strategy_key"])].add(r["storm"])
    path = os.path.join(folder, "strategies.csv")
    rows = read(folder, "strategies.csv")
    head = list(rows[0].keys()) if rows else []
    if "related_risks_model" not in head:
        head.insert(head.index("related_risks") + 1, "related_risks_model")
    n0 = n1 = 0
    for r in rows:
        first = r.get("related_risks_model") or r["related_risks"]   # running --apply twice starts from the first tags
        r["related_risks_model"] = first
        tags = json.loads(first or "[]")
        d = drop.get((r["plan_id"], r["source_strategy_key"]), set())
        kept = [t for t in tags if t not in d]
        n0 += len(tags)
        n1 += len(kept)
        r["related_risks"] = json.dumps(kept)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, head)
        w.writeheader()
        w.writerows(rows)
    print("storm tags checked against the text: %d of %d kept (%d responses had one or more dropped)"
          % (n1, n0, sum(1 for v in drop.values() if v)))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--apply", action="store_true", help="write the checked tags into strategies.csv; no model calls")
    ap.add_argument("--max-cost", type=float, default=10.0)
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--countries", default="", help="comma-separated country names, for a first look")
    ap.add_argument("--retry", action="store_true",
                    help="ask again only for responses with no answer in run/storm_check.csv, 6 a call; keeps the rest")
    ap.add_argument("--paragraphs", default="", help="another data folder to look for llm/<slug>/ workbooks in")
    a = ap.parse_args()
    csv.field_size_limit(10 ** 9)
    if a.apply:
        return apply(a.folder)
    from pvii import config, llm, quotes, steps  # noqa: E402  (only the run needs the model client)

    only = {x.strip() for x in a.countries.split(",") if x.strip()}
    rows = [r for r in read(a.folder, "strategies.csv")
            if r["doc_type"] in ("ndp", "vision") and r["plan_id"] not in EXCL and (not only or r["country"] in only)
            and json.loads(r.get("related_risks_model") or r["related_risks"] or "[]")]
    ids = {r["strategy_id"] for r in rows}
    passages = collections.defaultdict(list)
    for p in read(a.folder, "passages.csv"):
        if p["strategy_id"] in ids:
            passages[p["strategy_id"]].append(p)
    roots = [os.path.join(HERE, "pv2_data")] + ([a.paragraphs] if a.paragraphs else [])
    paras = {slug: paragraphs(slug, roots) for slug in sorted({r["slug"] for r in rows})}

    items = []   # (row, tags, text shown, block for the prompt)
    for r in sorted(rows, key=lambda r: (r["plan_id"], int(r["strategy_id"].split("#s")[1]))):
        tags = [t for t in json.loads(r.get("related_risks_model") or r["related_risks"]) if t in STORMS]
        if not tags:
            continue
        shown, lines = [r["name"], r["objective"]], []
        for i, p in enumerate(pick(passages[r["strategy_id"]])):
            ref = "%s · p.%s · §%s" % (p["document"], p["page"], p["paragraph"])
            para = paras[r["slug"]].get(ref, "")
            ev = clean(p["evidence"])
            body = window(para, ev) if para else ev
            lines.append("  [%s] %s :: %s" % ("abc"[i], clean(p["intervention"]), clean(body)))
            shown += [p["intervention"], body, ev]
        if not lines:
            lines.append("  [a] %s" % clean(r["quote"] or r["name"]))
            shown.append(r["quote"] or "")
        head = "%s%s | storms tagged: %s" % (clean(r["name"]), " | aim: " + clean(r["objective"]) if r["objective"] else "",
                                             ", ".join(tags))
        items.append((r, tags, " ".join(shown), head + "\n" + "\n".join(lines)))
    have = []
    if a.retry and os.path.exists(OUT_CSV):
        have = list(csv.DictReader(open(OUT_CSV, encoding="utf-8")))
        done = {(r["plan_id"], r["source_strategy_key"]) for r in have}
        items = [x for x in items if (x[0]["plan_id"], x[0]["source_strategy_key"]) not in done]
    size = 6 if a.retry else BATCH   # smaller calls, which also miss the cache of the first run's batches
    batches = [items[i:i + size] for i in range(0, len(items), size)]
    print("%d tagged responses (%d tags) in %d national plans and visions, %d calls" % (
        len(items), sum(len(x[1]) for x in items), len({x[0]["plan_id"] for x in items}), len(batches)), flush=True)

    prompt = PROMPT % "\n".join("  %s: %s." % kv for kv in STORMS.items())
    ledger = llm.Ledger(a.max_cost, config.MAX_CALLS, dry_run=a.dry_run)
    client = llm.LLMClient(ledger, dry_run=a.dry_run)
    build = lambda batch: "%s%sRESPONSES\n\n%s\n" % (
        prompt, steps.SEP, "\n\n".join("RESPONSE %d | %s" % (i + 1, x[3]) for i, x in enumerate(batch)))
    try:
        results, errors = client.map("T", batches, build, model=config.MODEL_LARGE, label="batch", expect="array",
                                     concurrency=a.concurrency, max_tokens=4000)
    except (llm.BudgetExceeded, llm.StageAborted) as e:
        print(ledger.report())
        print("STOPPED: %s (answers so far are cached; run again to finish)" % e)
        return 1
    print(ledger.report(), flush=True)
    if a.dry_run:
        return 0

    out, guards, answered = [], collections.Counter(), 0
    for batch, res in zip(batches, results):
        ans = {}
        for x in res if isinstance(res, list) else []:
            try:
                ans[int(x.get("id"))] = x
            except (AttributeError, TypeError, ValueError):
                continue
        for i, (r, tags, shown, _) in enumerate(batch):
            x = ans.get(i + 1)
            keep = x.get("keep") if isinstance(x, dict) else None
            if not isinstance(keep, dict):
                guards["no answer: tags left as they were"] += 1
                continue
            answered += 1
            for t in tags:
                ev = str(keep.get(t) or "").strip()
                ok = t in keep and len(quotes.normalise(ev)) >= steps.MIN_EVIDENCE_CHARS \
                    and quotes.check(ev, shown) in (quotes.VERBATIM, quotes.EDITED)
                if t in keep and not ok:
                    guards["dropped: kept with no phrase found in the text"] += 1
                out.append(dict(plan_id=r["plan_id"], source_strategy_key=r["source_strategy_key"], country=r["country"],
                                storm=t, keep=int(ok), evidence=ev if ok else ""))
            guards["storms named that were not tagged (ignored)"] += len(set(keep) - set(tags))
    new = len(out)
    if a.retry:   # the first run's answers stay; the retried responses are added
        out = have + out
    elif only and os.path.exists(OUT_CSV):   # a partial run keeps the other countries' answers already saved
        done = {r["plan_id"] for r in out}
        out = [r for r in csv.DictReader(open(OUT_CSV, encoding="utf-8")) if r["plan_id"] not in done] + out
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["plan_id", "source_strategy_key", "country", "storm", "keep", "evidence"])
        w.writeheader()
        w.writerows(out)
    by = collections.defaultdict(lambda: [0, 0])
    for r in out:
        by[r["storm"]][0] += 1
        by[r["storm"]][1] += int(r["keep"])
    summary = {"responses": len(items), "answered": answered, "tags_checked": new, "saved": len(out),
               "kept_share": round(sum(int(r["keep"]) for r in out) / max(1, len(out)), 3),
               "by_storm": {k: {"tags": v[0], "kept": v[1]} for k, v in sorted(by.items())},
               "errors": len(errors), "guards": dict(guards), "model": config.MODEL_LARGE, "ledger": ledger.as_dict()}
    sp = os.path.join(HERE, "run", "storm_check_run.json")
    if a.retry and os.path.exists(sp):   # the retry is added to the full run's record
        full = json.load(open(sp, encoding="utf-8"))
        full.setdefault("later_runs", []).append(dict(summary, what="retry of responses with no answer"))
        summary = full
    with open(sp, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "ledger"}, indent=1))
    if answered < 0.9 * len(items):
        print("CHECK: fewer than 90% of responses answered")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
