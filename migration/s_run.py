"""Step S: each country's strengths and weaknesses, and what it could take from or offer its peers
(gpt-5.4, one call a country). Runs at the end of the workflow, on the whole database, after compare.py.

    cd migration
    python3 compare.py ../data/migration_out                       # no model calls: writes s_input.json
    python3 s_run.py ../data/migration_out --dry-run               # prices the run, no calls
    python3 s_run.py ../data/migration_out [--only thailand,japan] [--max-cost 10]

Step K (k_run.py) writes each country's key messages from its own plan; step S sets the country beside the
others. Its input is what compare.py found: the country's demographic and income context, its peers (income
group, RHDR group, demographic stage, policy twins), its strength on each theme and how that moved from plan to
plan, the countries it could learn from on its weak themes and the ones it could help on its strong themes,
with the levers in question and the responses behind them. The model writes the prose and judges whether a
lesson fits the learner's income and institutions; it may not add levers, countries or numbers.
Writes <folder>/s_out/<country>.json and <folder>/strengths.json (all, also copied to run/strengths.json), which
the page's Comparator tab reads.
Answers are cached like the mapping's, so a run that stops can be started again and pays only for the rest.
"""
import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "workflow"))
from pvii import config, llm, steps  # noqa: E402

PROMPT = """Role

Development economist writing the country comparison of a regional human development report (RHDR). You
compare what national development plans commit to, not what they achieved.

Input

One country, read through its latest national development plan and its earlier editions, beside the other
countries in the database:
- CONTEXT: income group, RHDR value and group, share of people 65 and over, share of children under 15,
  births per woman, GDP per person (PPP), demographic stage; its policy twins (countries whose plans spread their
  responses most alike, similarity from -1 to 1).
- THEMES: for each theme (three demographic problems, the eleven megatrend storms, the RHDR subpillars) a
  strength score from 0 to 100 (the mean of four percentile ranks among the countries with any response on the
  theme: share of the plan's responses, share of the plan's levers reached, share with a quantified target or
  monitoring, share of the country's plans that cover it), with the counts behind it, and the plan-by-plan
  counts.
- STRONG: the themes where the country scores highest, each with up to two peers that face the same problem,
  score lower and are in the same income group or one below, and the levers the country uses there that the
  peer's plans do not, with the country's responses on them and how well the literature backs each lever.
- WEAK: the themes the country faces (for demographic themes, more exposed than half the countries) where it
  scores low, each with up to two countries that face it at least as much and score higher (same or next income
  group first), and the levers they use that this country's plans do not. "learner_sector" counts the learner's
  sector-plan responses on that lever: where it is above 0, the country does it outside its national plan.

Task

1. headline: two sentences on where this country's plans are strong and where they are thin, set against its
   peers.
2. strengths: for each STRONG theme worth keeping (drop any resting on one or two responses), one item:
   - theme (as given); why: one sentence on what makes it strong, naming responses;
   - offers: for each listed peer, what the peer could take from this country (one or two levers from the input,
     named in plain words), and fit: one sentence on whether it suits the peer's income, fiscal room and
     institutions, and what would have to change.
3. weaknesses: for each WEAK theme, one item:
   - theme; why: one sentence on the gap (the problem's size from CONTEXT and what the plans do or miss);
   - learn_from: for each listed teacher, what this country could take (one or two levers from the input), with
     the teacher's responses as evidence, and fit as above. Where the country already does it in sector plans,
     say so instead of recommending it.
4. change: two or three sentences on how the country's plans moved across editions on its main themes, from
   the plan-by-plan counts. Say where too few editions make a trend unreadable.
5. caveats: one or two sentences on what limits the reading: thin plans, few editions, sources missing.

Rules: use only the input. Use only levers, countries and responses named in it. Do not invent numbers; give
counts only as they appear. Plain English, no jargon. Say RHDR, never HDI. A lever with "unbacked" literature
backing may be named but not recommended.

Output

A valid JSON object only, no markdown and no commentary:

{"headline": "",
 "strengths": [{"theme": "", "why": "", "offers": [{"peer": "", "what": "", "levers": [""], "fit": ""}]}],
 "weaknesses": [{"theme": "", "why": "", "learn_from": [{"teacher": "", "what": "", "levers": [""], "evidence": [""], "fit": ""}]}],
 "change": "",
 "caveats": ""}
"""


def label(t, themes):
    return themes.get(t, t)


def country_text(c, x, themes, names):
    info = x["country"]
    L = ["Country: %s (%s)" % (info["name"], info["region"]), "", "CONTEXT",
         "- income group %s; RHDR %s (%s)" % (info["inc"] or "n/a", info["rhdr"], info["rhdr_group"] or "n/a"),
         "- people 65+: %s%%; children under 15: %s%%; births per woman: %s; GDP per person PPP: %s (%s); stage: %s" % (
             info["pop65"], info["pop014"], info["tfr"], round(info["gdp_ppp"]) if info["gdp_ppp"] else "n/a",
             info["year"], info["stage65"] or "n/a"),
         "- latest plan read: %s (%s), %d responses; editions in the database: %d" % (
             info["latest_title"], info["latest_period"], info["latest_n"], len(info["editions"])),
         "- policy twins: " + ", ".join("%s (%.2f)" % (names.get(b, b), s) for b, s in info["twins"]), "", "THEMES"]
    for t, s in sorted(x["scores"].items(), key=lambda kv: -kv[1]):
        r = x["raw"][t]
        L.append("- %s: score %s | %d of %d responses, %d levers, %d with target or monitoring, in %d of %d plans, %d in sector plans" % (
            label(t, themes), s, r["n"], r["of"], r["nodes"], r["spec"], r["editions_on"], r["editions"], r["sector"]))
        if t in x["time"]:
            L.append("  by plan: " + "; ".join("%s %s: %d of %d" % (e["type"], e["period"], e["on"], e["n"]) for e in x["time"][t]))

    def lessons(ls):
        out = []
        for l in ls:
            out.append("      * %s [%s] (literature: %s; %d responses, %d with target or monitoring; learner_sector %d): %s" % (
                l["name"], l["node"], l["backing"] or "family, no lever", l["teacher_n"], l["teacher_spec"],
                l["learner_sector"], "; ".join(l["evidence"])))
        return out
    L += ["", "STRONG"]
    for s in x["strong"]:
        L.append("- %s (score %s)" % (label(s["theme"], themes), x["scores"][s["theme"]]))
        for p in s["learners"]:
            L.append("  peer %s (score %s, income groups below: %d, twin similarity %.2f)" % (names.get(p["c"], p["c"]), p["score"], p["inc_gap"], p["sim"]))
            L += lessons(p["lessons"])
    L += ["", "WEAK"]
    for w in x["weak"]:
        L.append("- %s (score %s)" % (label(w["theme"], themes), x["scores"][w["theme"]]))
        for p in w["teachers"]:
            L.append("  teacher %s (score %s, income groups above: %d, twin similarity %.2f)" % (names.get(p["c"], p["c"]), p["score"], p["inc_gap"], p["sim"]))
            L += lessons(p["lessons"])
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out_dir")
    ap.add_argument("--only", default="")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--max-cost", type=float, default=10.0)
    ap.add_argument("--concurrency", type=int, default=6)
    ap.add_argument("--show", default="", help="print the input of one country and stop")
    a = ap.parse_args()
    cmp = json.load(open(os.path.join(a.out_dir, "compare.json"), encoding="utf-8"))
    sin = json.load(open(os.path.join(a.out_dir, "s_input.json"), encoding="utf-8"))
    themes = {t["id"]: t["label"] for t in cmp["themes"]}
    names = {c: v["name"] for c, v in cmp["countries"].items()}
    if a.show:
        print(PROMPT + steps.SEP + country_text(a.show, sin[a.show], themes, names))
        return 0
    items = sorted(sin)
    if a.only:
        keep = {s.strip() for s in a.only.split(",")}
        items = [c for c in items if c in keep]
    dest = os.path.join(a.out_dir, "s_out")
    os.makedirs(dest, exist_ok=True)
    print("%d countries, %d calls" % (len(items), len(items)), flush=True)
    ledger = llm.Ledger(a.max_cost, config.MAX_CALLS, dry_run=a.dry_run)
    client = llm.LLMClient(ledger, dry_run=a.dry_run)
    try:
        results, errors = client.map("S", items, lambda c: PROMPT + steps.SEP + country_text(c, sin[c], themes, names),
                                     model=config.MODEL_LARGE, label="country", expect="object",
                                     concurrency=a.concurrency, max_tokens=6000)
    except (llm.BudgetExceeded, llm.StageAborted) as e:
        print(ledger.report())
        print("STOPPED: %s (answers so far are cached; run again to finish)" % e)
        return 1
    print(ledger.report(), flush=True)
    if a.dry_run:
        return 0
    allp = os.path.join(a.out_dir, "strengths.json")
    allout = json.load(open(allp, encoding="utf-8")) if os.path.exists(allp) else {}
    for c, ans in zip(items, results):
        if not isinstance(ans, dict):
            continue
        json.dump(ans, open(os.path.join(dest, c + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        allout[c] = ans
    json.dump(allout, open(allp, "w", encoding="utf-8"), ensure_ascii=False)
    # kept in run/ beside the mapping answers, so the page can be rebuilt without paying again
    json.dump(allout, open(os.path.join(HERE, "run", "strengths.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("wrote %d countries to %s and run/strengths.json (%d errors)" % (len(allout), allp, len(errors)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
