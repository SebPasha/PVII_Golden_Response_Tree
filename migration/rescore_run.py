"""Re-score orientation and urgency for each country's latest national plan (gpt-5.4, 12 responses a call).

    cd migration && python3 rescore_run.py <migration out folder> [--dry-run] [--max-cost 15]
        [--countries "Thailand,Japan"] [--paragraphs <another folder holding llm/<slug>/<slug>_strategy_rows.xlsx>]
        [--quote-check 400]

The page's two concept-note indices need what the plans as extracted do not hold: orientation on four levels
(inactive, reactive, proactive, transformative) and urgency read from how the risk is described. This pass reads
each response of a country's latest national plan (the edition regional.py uses) with up to three of the passages
it was read from, and scores both. The orientation definitions are the ones in workflow/prompts/E_extract.txt,
so the two cannot drift apart.

Reads <out>/strategies.csv, passages.csv and plans.csv, and the passages' paragraphs from
pv2_data/llm/<slug>/<slug>_strategy_rows.xlsx (a country with no such file is scored from the quotes alone,
basis "quote"). Writes run/rescore.csv and run/rescore_run.json here, which regional.py reads. Answers are cached.

--quote-check N answers whether a country scored from quotes alone can sit beside the others: it reads N responses
that do have paragraphs again from their quotes only and writes run/rescore_quote_check.csv, to set against
their paragraph-based answers in run/rescore.csv. It changes nothing else.
"""
import argparse
import collections
import csv
import json
import os
import sys

import openpyxl

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "workflow"))
from pvii import config, llm, quotes, steps  # noqa: E402

BATCH, MAX_PASSAGES, PARA_CHARS, MIN_N = 12, 3, 700, 30
LEVELS = ("inactive", "reactive", "proactive", "transformative")
with open(os.path.join(HERE, "excluded_plans.json"), encoding="utf-8") as _f:
    EXCL = set(json.load(_f))   # editions the page leaves out; regional.py never picks one as a country's latest
SCORED = ("proactive", "transformative")


def orientation_rules():
    """The four categories and the decision procedure, as prompt E states them."""
    with open(os.path.join(HERE, "..", "workflow", "prompts", "E_extract.txt"), encoding="utf-8") as f:
        s = f.read()
    return s[s.index("THE FOUR CATEGORIES"):s.index("response_evidence - THE PLAN'S WORDS")].strip()


PROMPT = """Role

Public policy analyst reading national development plans.

Task

Each RESPONSE below is one thing a government's plan commits to, with up to three PASSAGES of the plan it was
read from. For each response give two judgments, from the words shown and nothing else.

A. orientation: how the response deals with the risk or problem it addresses. Exactly one of
inactive / reactive / proactive / transformative.

%s

orientation_evidence: for proactive or transformative, one short phrase copied word for word from the passages
that names what makes it so (the future risk it acts ahead of, the place or group it newly reaches, or what in the
system changes). "" for inactive or reactive. A proactive or transformative answer with no such phrase is not
accepted.

B. risk_urgency: how urgently the text treats the risk or problem the response addresses. Read how the passages
DESCRIBE the risk or problem (tone and intensity) and the pressure in the action wording. One integer:
   2  crisis    the risk or problem is described as a crisis, an emergency, critical, severe, alarming or rapidly
                worsening; or action is demanded immediately or urgently because of it.
   1  pressing  described as serious, major, growing or a priority concern; action is to be accelerated or stepped
                up, or "must" be taken.
   0  noted     the risk or problem is named or clearly implied, with no intensity; ordinary programme wording.
  -1  distant   treated as long-term, minor, manageable or uncertain; action is tentative ("explore", "consider",
                "where feasible", "over the long term").
  -2  absent    no risk or problem is described or implied; the passages state an activity or an aim only.
Do not infer urgency from the subject: a climate or health response is not urgent unless the text says so. A
target year or a number is not urgency.

Output

A valid JSON array only, one object per response in the order given, no markdown and no commentary:

[{"id": 1, "orientation": "", "orientation_evidence": "", "risk_urgency": 0}]
"""


def latest_plans(strategies, plans):
    """Each country's latest national edition with at least MIN_N responses: regional.py's rule."""
    n = collections.Counter(r["plan_id"] for r in strategies)
    by = collections.defaultdict(list)
    for p in plans:
        if p["plan_id"] not in EXCL:
            by[p["country"]].append(p)
    out = {}
    for c, ps in by.items():
        ps.sort(key=lambda p: (int(p["period_start"]), p["doc_type"] == "ndp", int(p["period_end"])))
        ok = [p for p in ps if n[p["plan_id"]] >= MIN_N]
        out[c] = (ok[-1] if ok else max(ps, key=lambda p: n[p["plan_id"]]))["plan_id"]
    return out


def paragraphs(slug, roots):
    """Ref -> the paragraph it points at, from the passage-level workbook of a country, {} where there is none."""
    for root in roots:
        p = os.path.join(root, "llm", slug, slug + "_strategy_rows.xlsx")
        if not os.path.exists(p):
            continue
        out = {}
        wb = openpyxl.load_workbook(p, read_only=True)
        for ws in wb.worksheets:
            it = ws.iter_rows(values_only=True)
            head = list(next(it))
            if "Ref" not in head or head.index("Ref") == 0:
                continue
            i = head.index("Ref")
            j = i - 1   # the paragraph sits in the column before Ref, headed "NDP" or by the document's name
            for r in it:
                if r[i] and r[j]:
                    out.setdefault(str(r[i]), " ".join(str(r[j]).split()))
        return out
    return {}


def window(para, quote):
    """About PARA_CHARS of the paragraph, around the quote where it is found."""
    if len(para) <= PARA_CHARS:
        return para
    at = para.find(quote[:60]) if quote else -1
    a = max(0, min(len(para) - PARA_CHARS, (at if at >= 0 else 0) - PARA_CHARS // 3))
    return ("... " if a else "") + para[a:a + PARA_CHARS] + (" ..." if a + PARA_CHARS < len(para) else "")


def pick(ps):
    """Up to MAX_PASSAGES passages from distinct paragraphs, spread evenly over those the response was read from."""
    seen, uniq = set(), []
    for p in ps:
        k = (p["document"], p["page"], p["paragraph"])
        if k not in seen:
            seen.add(k)
            uniq.append(p)
    if len(uniq) <= MAX_PASSAGES:
        return uniq
    step = (len(uniq) - 1) / (MAX_PASSAGES - 1)
    return [uniq[round(i * step)] for i in range(MAX_PASSAGES)]


def clean(s):
    return " ".join(str(s or "").split()).replace("|", "/")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-cost", type=float, default=15.0)
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--countries", default="", help="comma-separated country names, for a first look")
    ap.add_argument("--paragraphs", default="", help="another data folder to look for llm/<slug>/ workbooks in")
    ap.add_argument("--quote-check", type=int, default=0, help="read this many paragraph-based responses from quotes alone")
    a = ap.parse_args()
    csv.field_size_limit(10 ** 9)
    read = lambda f: list(csv.DictReader(open(os.path.join(a.folder, f), encoding="utf-8")))
    strategies, plans = read("strategies.csv"), read("plans.csv")
    latest = latest_plans(strategies, plans)
    only = {x.strip() for x in a.countries.split(",") if x.strip()}
    want = {pid for c, pid in latest.items() if not only or c in only}
    rows = [r for r in strategies if r["plan_id"] in want]
    ids = {r["strategy_id"] for r in rows}
    passages = collections.defaultdict(list)
    for p in read("passages.csv"):
        if p["strategy_id"] in ids:
            passages[p["strategy_id"]].append(p)
    roots = [os.path.join(HERE, "pv2_data")] + ([a.paragraphs] if a.paragraphs else [])
    paras = {slug: paragraphs(slug, roots) for slug in sorted({r["slug"] for r in rows})}

    items = []   # (row, basis, text shown to the model, block for the prompt)
    for r in sorted(rows, key=lambda r: (r["country"], int(r["strategy_id"].split("#s")[1]))):
        shown, lines, basis = [], [], "quote"
        for i, p in enumerate(pick(passages[r["strategy_id"]])):
            ref = "%s · p.%s · §%s" % (p["document"], p["page"], p["paragraph"])
            para = paras[r["slug"]].get(ref, "")
            ev = clean(p["evidence"])
            body = window(para, ev) if para and not a.quote_check else ev
            if para:
                basis = "paragraph"
            lines.append("  [%s] %s :: %s" % ("abc"[i], clean(p["intervention"]), clean(body)))
            shown.append(body + " " + ev)
        if not lines:   # no passage kept for this edition: the response's own quote
            lines.append("  [a] %s" % clean(r["quote"] or r["name"]))
            shown.append(r["quote"] or r["name"])
        risks = ", ".join(json.loads(r["related_risks"] or "[]"))
        head = "%s%s%s" % (clean(r["name"]), " | aim: " + clean(r["objective"]) if r["objective"] else "",
                           " | risks tied to it: " + risks if risks else "")
        items.append((r, basis, " ".join(shown) + " " + r["name"], head + "\n" + "\n".join(lines)))
    if a.quote_check:   # an even spread over the responses that have paragraphs, shown here without them
        pool = [x for x in items if x[1] == "paragraph"]
        k = min(a.quote_check, len(pool))
        items = [(x[0], "quote", x[2], x[3]) for x in (pool[int(i * len(pool) / k)] for i in range(k))]
    batches = [items[i:i + BATCH] for i in range(0, len(items), BATCH)]
    nb = collections.Counter(x[1] for x in items)
    print("%d responses in %d latest plans (%d with paragraphs, %d from quotes alone), %d calls" % (
        len(items), len(want), nb["paragraph"], nb["quote"], len(batches)), flush=True)

    prompt = PROMPT % orientation_rules()
    ledger = llm.Ledger(a.max_cost, config.MAX_CALLS, dry_run=a.dry_run)
    client = llm.LLMClient(ledger, dry_run=a.dry_run)
    build = lambda batch: "%s%sRESPONSES\n\n%s\n" % (
        prompt, steps.SEP, "\n\n".join("RESPONSE %d | %s" % (i + 1, x[3]) for i, x in enumerate(batch)))
    try:
        results, errors = client.map("R", batches, build, model=config.MODEL_LARGE, label="batch", expect="array",
                                     concurrency=a.concurrency, max_tokens=6000)
    except (llm.BudgetExceeded, llm.StageAborted) as e:
        print(ledger.report())
        print("STOPPED: %s (answers so far are cached; run again to finish)" % e)
        return 1
    print(ledger.report(), flush=True)
    if a.dry_run:
        return 0

    out, guards = [], collections.Counter()
    for batch, res in zip(batches, results):
        ans = {}
        for x in res if isinstance(res, list) else []:
            try:
                ans[int(x.get("id"))] = x
            except (AttributeError, TypeError, ValueError):
                continue
        for i, (r, basis, shown, _) in enumerate(batch):
            x = ans.get(i + 1)
            if not x:
                guards["no answer"] += 1
                continue
            ori = str(x.get("orientation") or "").strip().lower()
            ev = str(x.get("orientation_evidence") or "").strip()
            if ori not in LEVELS:
                guards["orientation not one of the four"] += 1
                continue
            if ori in SCORED and not (len(quotes.normalise(ev)) >= steps.MIN_EVIDENCE_CHARS
                                      and quotes.check(ev, shown) in (quotes.VERBATIM, quotes.EDITED)):
                guards["set to reactive: no phrase found"] += 1   # it claimed more than an act, so at least an act
                ori, ev = "reactive", ""
            try:
                urg = max(-2, min(2, int(x.get("risk_urgency"))))
            except (TypeError, ValueError):
                guards["urgency not a number"] += 1
                continue
            out.append(dict(plan_id=r["plan_id"], source_strategy_key=r["source_strategy_key"], country=r["country"],
                            orientation=ori, orientation_evidence=ev if ori in SCORED else "", risk_urgency=urg,
                            basis=basis))
    # a partial run (--countries) keeps the other countries' answers already saved
    dest = os.path.join(HERE, "run", "rescore_quote_check.csv" if a.quote_check else "rescore.csv")
    new = len(out)
    if only and not a.quote_check and os.path.exists(dest):
        done = {r["plan_id"] for r in out} | EXCL
        out = [r for r in csv.DictReader(open(dest, encoding="utf-8")) if r["plan_id"] not in done] + out
    with open(dest, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, ["plan_id", "source_strategy_key", "country", "orientation", "orientation_evidence",
                               "risk_urgency", "basis"])
        w.writeheader()
        w.writerows(out)
    summary = {"responses": len(items), "scored": new, "saved": len(out), "errors": len(errors), "guards": dict(guards),
               "orientation": dict(collections.Counter(r["orientation"] for r in out)),
               "risk_urgency": dict(collections.Counter(str(r["risk_urgency"]) for r in out)),
               "basis": dict(collections.Counter(r["basis"] for r in out)), "model": config.MODEL_LARGE,
               "ledger": ledger.as_dict()}
    sp = os.path.join(HERE, "run", "rescore_run.json")
    if (only or a.quote_check) and os.path.exists(sp):   # a later, smaller run is added to the full run's record
        full = json.load(open(sp, encoding="utf-8"))
        full.setdefault("later_runs", []).append(dict(summary, what="quote check" if a.quote_check else a.countries))
        summary = full
    with open(sp, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)
    print(json.dumps({k: v for k, v in summary.items() if k != "ledger"}, indent=1))
    n = max(1, len(out))
    top = max(collections.Counter(r["orientation"] for r in out).values(), default=0) / n
    if new < 0.9 * len(items) or top > 0.9:
        print("CHECK: fewer than 90%% of responses scored, or one orientation holds over 90%% (%.0f%%)" % (top * 100))
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
