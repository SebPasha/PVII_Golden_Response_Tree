"""Step S: each country's strengths and weaknesses, and what it could take from or offer its peers
(gpt-5.4, one call a country). Runs at the end of the workflow, on the whole database, after compare.py.

    cd migration
    python3 compare.py ../data/migration_out                       # no model calls: writes s_input.json
    python3 s_run.py ../data/migration_out --dry-run               # prices the run, no calls
    python3 s_run.py ../data/migration_out [--only thailand,japan] [--max-cost 10]

Step K (k_run.py) writes each country's key messages from its own plan; step S sets the country beside the
others. Its input is what compare.py found: the country's income and its exposure to every theme's problem, its
peers (income group, RHDR group, exposure to each problem, policy twins), its strength on each theme and how that
moved from plan to plan, the countries it could learn from on its weak themes and the ones it could help on its
strong themes, with the levers in question and the responses behind them, the countries that stood where it stands
on a theme's series years ago with their dated reforms (reform_milestones.csv), and the neighbours answering the
same storms. Every theme is presented the same way (9 Dec 2026): demography has no section of its own.
The model writes short lesson cards, each tagged with the policymaker question it answers (QUESTIONS below,
peer_questions.md) and the source ids it rests on, and judges whether a lesson fits the learner's income and
institutions; it may not add levers, countries, dates or numbers. clean() drops any source the input lacks.
Writes <folder>/s_out/<country>.json and <folder>/strengths.json (all, also copied to run/strengths.json), which
the page's Comparator tab reads.
Answers are cached like the mapping's, so a run that stops can be started again and pays only for the rest.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "workflow"))
from pvii import config, llm, steps  # noqa: E402

# The questions a policymaker asks when setting their country beside others (peer_questions.md has the reasoning).
# Every card names the question it answers, so the page can group and filter by question.
QUESTIONS = {
    "Q1": "Where are our plans ahead of, or behind, countries like us?",
    "Q2": "What are we exposed to that our plans under-answer?",
    "Q3": "Are our plans moving the right way, plan to plan?",
    "Q4": "Who has already faced our problem, and at what income and stage?",
    "Q5": "What exactly do they do that we do not?",
    "Q6": "How sure can we be that it works?",
    "Q7": "Would it fit here, and what would have to change first?",
    "Q8": "What should we build now, before the problem arrives?",
    "Q9": "What can we offer others, and to whom?",
    "Q10": "Where should we act with our neighbours rather than copy them?",
    "Q11": "What can the plans not tell us?",
}

PROMPT = """Role

Development economist writing the peer-learning page of a regional human development report (RHDR) for
ministers and planning officials. They have two minutes. They want to know where their country stands
against countries like it, who has already solved the problem in front of them, what exactly to take, and
whether it would work at home. You compare what national development plans commit to, not what they achieved.

The questions you answer

Q1 Where are our plans ahead of, or behind, countries like us (same income group, as exposed to the same
   problem, policy twins)?
Q2 What are we exposed to that our plans under-answer?
Q3 Are our plans moving the right way, plan to plan?
Q4 Who has already faced our problem, and at what income and at what stage of it?
Q5 What exactly do they do that we do not (lever, the response behind it, its target group, its target)?
Q6 How sure can we be that it works (how well the literature backs the lever; plans are promises, not results)?
Q7 Would it fit here: income, fiscal room, informal work, institutions? What would have to change first?
Q8 What should we build now, before the problem grows (a country that stood where this one stands on the
   problem years ago and put a system in place, read from AHEAD)?
Q9 What can we offer others, and to whom?
Q10 Where should we act with our neighbours rather than copy them (TOGETHER)?
Q11 What can the plans not tell us (missing documents, thin or bundled plans)?

Input

One country, read through its latest national development plan and its earlier editions, beside the other
countries in the database. Every fact carries a source id in square brackets; those ids are the only sources
you may cite.
- CONTEXT: income group, RHDR value and group, GDP per person [WB:<country>:<year>, World Bank], the latest
  plan, the policy twins (countries whose plans spread their responses most alike, similarity from -1 to 1), and
  how exposed the country is to each theme's problem: the value of one published series per theme, where it
  stands among the countries (percentile, 100 = the most exposed) and a band (low, moderate, high, very high)
  [WB:...], [NDGAIN:...], [WHO:...], [RLI:...], [VDEM:...] or [VPARTY:...].
- MILESTONES: dated reforms with a published source [MS:...], for this country and for the countries it is
  compared with, with GDP per person in that year and the value then of the series of the theme the reform is
  about (a pension reform: the share of people 65 and over; a climate law: climate vulnerability; ...).
- THEMES: for each theme (three demographic problems, the eleven megatrend storms, the RHDR subpillars) a
  strength score from 0 to 100 (the mean of four percentile ranks among the countries with any response on the
  theme: share of the plan's responses, share of the plan's levers reached, share with a quantified target or
  monitoring, share of the country's plans that cover it), the counts behind it, and the plan-by-plan counts.
- STRONG: the themes where the country scores highest, each with up to two peers that face the same problem,
  score lower and are in the same income group or one below, and the levers the country uses there that the
  peer's plans do not, with the country's responses on them [response ids] and how well the literature backs
  each lever.
- WEAK: the themes the country faces where it scores low, across demography, the storms and the RHDR subpillars,
  with how exposed the country is, read from a published series [WB:...], [NDGAIN:...], [WHO:...], [RLI:...],
  [VDEM:...] or [VPARTY:...], each with up to two countries that face it about as much or more and score higher (same or next
  income group first), their exposure, the year they stood where this country stands on that series and their
  income then, their milestones, and the levers they use that this country's plans do not [response ids].
  The four governance subpillars, Export-led and Growing Populism are measured by stand-in indicators
  (statistics, regulatory quality, government effectiveness, voice and accountability, manufactures' share of
  exports, populism of the parties voted for at elections to 2019); say "on a stand-in measure" when you cite them.
  "learner_sector" counts the learner's sector-plan responses on that lever: above 0, the country already does
  it outside its national plan.
- AHEAD: for every theme with a series that can be read back in time (the three demographic problems, several
  storms and subpillars), up to three countries that stood where this one stands on that series at least ten
  years ago and are strong on the theme now: the year, their income then, the milestones they had in place by
  then, and their levers on the theme that this country's plans lack. Read for timing, not for copying.
- TOGETHER: the storms this country answers most, with the neighbours in its region that answer them too.

Task

Write cards. A card is one lesson a minister could act on. It has a short title anyone can read in three
seconds, one plain sentence, and a detail paragraph for those who click.

1. headline: one sentence of at most 25 words: where this country stands against its peers (Q1).
2. standing: two or three cards (Q1, Q2 or Q3) on where the plans are strong, where they are thin against the
   country's exposure, and how they moved across editions. Say where too few editions make a trend unreadable.
3. learn: two to four cards (Q4 to Q8), from WEAK and AHEAD. Each names one teacher, one or two levers, the
   teacher's responses as evidence, the timing where AHEAD or a milestone gives one ("Japan made pensions and
   health insurance universal in 1961, when 5.8% of its people were 65 or over; [country] is at X% now"), the
   literature backing, and the fit. Cover the whole tree, every area alike: at most one learn card per
   area (demography: ageing, fertility, youth, demographic shifts; the other storms; Smarter Growth; People-first;
   Making Change Happen) unless WEAK holds nothing else. Where the country already does it in sector plans, say so instead of
   recommending it. A lever with "unbacked" literature may be named, never recommended; "family, no lever"
   means the evidence is thin: say "worth testing", not "adopt".
4. offer: one to three cards (Q9), from STRONG: what a named peer could take from this country, and the fit.
5. together: at most one card (Q10), only where TOGETHER shows neighbours answering the same storm and the
   problem crosses borders (a shared river, sea, market, labour corridor or disease). Otherwise [].
6. caveats: one or two sentences (Q11) on what limits the reading.
7. to_check: background facts you believe matter but that no source id in the input supports (a law, a date,
   a programme). Write each as a question for a researcher. Never put them in a card.

Card fields:
- question: the question id it answers (Q1 to Q10);
- title: at most 9 words, plain, with the countries in it (e.g. "Build pensions while young: Japan, 1961");
- card: one sentence of at most 30 words;
- detail: two to four sentences: what the teacher does (its responses), why it fits or what must change first,
  how well the lever is backed;
- teacher / learner: country names, where the card has one;
- theme: as given; levers: lever ids from the input (LV-... or f:F-...);
- sources: every source id the card rests on: response ids, [WB:...] and the other series ids, [MS:...];
- confidence: high (well backed or backed lever, three or more responses, same or next income group), low
  (family with no lever, or one response, or a teacher two or more income groups apart), medium otherwise.

Rules

- Use only the input. Every number, year, law, programme and country in a card must appear in the input, and
  the card must list the source id it came from. If you cannot cite it, it goes in to_check or nowhere.
- A plan commits; it does not prove. Write "plans to", "commits to", not "has achieved".
- Plain English for a minister, no jargon, no scores in titles. Say RHDR, never HDI.
- Do not repeat the same lesson in two cards.

Output

A valid JSON object only, no markdown and no commentary:

{"headline": "",
 "standing": [CARD], "learn": [CARD], "offer": [CARD], "together": [CARD],
 "caveats": "", "to_check": [""]}

where CARD is {"question": "", "title": "", "card": "", "detail": "", "teacher": "", "learner": "", "theme": "",
"levers": [""], "sources": [""], "confidence": ""}
"""


def label(t, themes):
    return themes.get(t, t)


def wb(c, year):
    return "[WB:%s:%s]" % (c, year)


def country_text(c, x, themes, names):
    info = x["country"]
    nm = lambda k: names.get(k, k)  # noqa: E731
    L = ["Country: %s (%s)" % (info["name"], info["region"]), "", "CONTEXT",
         "- income group %s; RHDR %s (%s)" % (info["inc"] or "n/a", info["rhdr"], info["rhdr_group"] or "n/a"),
         "- GDP per person PPP: %s %s" % (round(info["gdp_ppp"]) if info["gdp_ppp"] else "n/a", wb(c, info["year"])),
         "- latest plan read: %s (%s), %d responses; editions in the database: %d" % (
             info["latest_title"], info["latest_period"], info["latest_n"], len(info["editions"])),
         "- policy twins: " + ", ".join("%s (%.2f)" % (nm(b), s) for b, s in info["twins"]),
         "- exposure to each theme's problem (percentile among the countries, 100 = the most exposed):"]
    for t in x["scores"]:
        e = (x.get("exposure") or {}).get(t)
        L.append("  %s: %s" % (label(t, themes), "%s %s, percentile %d, %s [%s]" % (
            e["label"], round(e["value"], 3), e["percentile"], e.get("band") or "", e["source"]) if e else "no series"))

    shown = set()

    def milestones(ms, who):
        ms = [m for m in ms if m["id"] not in shown]       # each once: the first mention carries it
        shown.update(m["id"] for m in ms)
        def at(m):
            return "".join("%s: %s%s; " % (a["label"], round(a["value"], 3), " [%s]" % a["source"] if a.get("source") else "")
                           for a in (m.get("at") or {}).values() if a.get("value") is not None)
        return ["  milestone %s [%s] %d: %s (source: %s); that year %sGDP per person %s constant 2015 US$ %s" % (
            nm(who), m["id"], m["year"], m["reform"], m["source"], at(m),
            round(m["gdp_usd"]) if m["gdp_usd"] else "n/a", wb(who, m["year"])) for m in ms]

    def stage(T, st):
        if not st:
            return []
        return ["  %s stood where this country stands on %s (%s there, %s here now) in %d, at GDP per person %s constant 2015 US$ (now here: %s) %s" % (
                nm(T), st["label"], round(st["value"], 3), round(st["learner_value"], 3), st["year"],
                round(st["gdp_usd"]) if st.get("gdp_usd") else "n/a",
                round(st["learner_gdp_usd"]) if st.get("learner_gdp_usd") else "n/a",
                " ".join("[%s]" % x for x in dict.fromkeys([st["source"], st["gdp_source"]])))]
    L += ["", "MILESTONES (own)"] + (milestones(x.get("milestones", []), c) or ["  none recorded"])
    L += ["", "THEMES"]
    for t, s in sorted(x["scores"].items(), key=lambda kv: -kv[1]):
        r = x["raw"][t]
        L.append("- %s: score %s | %d of %d responses, %d levers, %d with target or monitoring, in %d of %d plans, %d in sector plans%s" % (
            label(t, themes), s, r["n"], r["of"], r["nodes"], r["spec"], r["editions_on"], r["editions"], r["sector"],
            "; measures naming it: %d of %d" % (r["measures"], r["measures_of"]) if r.get("measures") is not None else ""))
        if t in x["time"]:
            L.append("  by plan: " + "; ".join("%s %s: %d of %d" % (e["type"], e["period"], e["on"], e["n"]) for e in x["time"][t]))

    def lessons(ls):
        out = []
        for l in ls:
            out.append("      * %s [%s] (literature: %s; %d responses, %d with target or monitoring; learner_sector %d)" % (
                l["name"], l["node"], l["backing"] or "family, no lever", l["teacher_n"], l["teacher_spec"], l["learner_sector"]))
            for e in l["evidence"]:
                out.append("          - %s (%s) \"%s\" [%s]" % (e["name"], e["period"], e["quote"], e["id"]))
        return out
    L += ["", "STRONG"]
    for s in x["strong"]:
        L.append("- %s (score %s)" % (label(s["theme"], themes), x["scores"][s["theme"]]))
        for p in s["learners"]:
            L.append("  peer %s (score %s, income groups below: %d, twin similarity %.2f%s)" % (
                nm(p["c"]), p["score"], p["inc_gap"], p["sim"], ", same region" if p.get("same_region") else ""))
            L += lessons(p["lessons"])
    L += ["", "WEAK"]
    ex = lambda e: "%s %s [%s]" % (e["label"], e["value"], e["source"]) if e else "no series"  # noqa: E731
    for w in x["weak"]:
        L.append("- %s (score %s)" % (label(w["theme"], themes), x["scores"][w["theme"]]))
        if w.get("exposure"):
            L.append("  exposure here: %s, more than %d%% of the countries" % (ex(w["exposure"]), w["exposure"]["percentile"]))
        for p in w["teachers"]:
            L.append("  teacher %s (score %s, income groups above: %d, twin similarity %.2f%s%s)" % (
                nm(p["c"]), p["score"], p["inc_gap"], p["sim"], ", same region" if p.get("same_region") else "",
                "; exposure there: " + ex(p["exposure"]) if p.get("exposure") else ""))
            L += stage(p["c"], p.get("at_stage"))
            L += milestones(p.get("milestones", []), p["c"])
            L += lessons(p["lessons"])
    for t, rows in (x.get("ahead_on") or {}).items():
        L += ["", "AHEAD (%s)" % label(t, themes)]
        for a in rows:
            L.append("- %s (score %s)" % (nm(a["c"]), a["score"]))
            L += stage(a["c"], a["at_stage"]) + milestones(a["milestones"], a["c"]) + lessons(a["lessons"])
    L += ["", "TOGETHER"]
    for g in x.get("together", []):
        L.append("- %s: %d responses here; neighbours: %s" % (label(g["theme"], themes), g["own_n"], ", ".join(
            "%s (%d responses, score %s)" % (nm(n["c"]), n["n"], n["score"]) for n in g["neighbours"])))
    return "\n".join(L)


NUM = re.compile(r"\d+(?:\.\d+)?")


def clean(ans, text):
    """Keep what the input supports. Source ids and lever ids not in the input are dropped; a card left with no
    source is marked unsourced; numbers in a card that are not in the input are listed, so a reviewer sees them
    (the page hides unsourced cards)."""
    ans = ans if isinstance(ans, dict) else {}
    ids = set(re.findall(r"\[([^\]\s]+)\]", text))
    nums = set(NUM.findall(text))
    for part in ("standing", "learn", "offer", "together"):
        cards = []
        for cd in ans.get(part) or []:
            if not isinstance(cd, dict):
                continue
            cd["sources"] = [x.strip("[]") for x in cd.get("sources") or [] if x.strip("[]") in ids]
            cd["levers"] = [x for x in cd.get("levers") or [] if x in ids]
            if cd.get("question") not in QUESTIONS:
                cd["question"] = ""
            words = " ".join(str(cd.get(k, "")) for k in ("title", "card", "detail"))
            cd["unmatched_numbers"] = sorted({n for n in NUM.findall(words) if n not in nums and not re.fullmatch(r"Q?\d", n)})
            cd["unsourced"] = not cd["sources"]
            cards.append(cd)
        ans[part] = cards
    return ans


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
                                     concurrency=a.concurrency, max_tokens=8000)
    except (llm.BudgetExceeded, llm.StageAborted) as e:
        print(ledger.report())
        print("STOPPED: %s (answers so far are cached; run again to finish)" % e)
        return 1
    print(ledger.report(), flush=True)
    if a.dry_run:
        return 0
    allp = os.path.join(a.out_dir, "strengths.json")
    allout = json.load(open(allp, encoding="utf-8")) if os.path.exists(allp) else {}
    # a country no longer compared (taken off the platform, excluded_countries.json) leaves the page's cards too
    allout = {c: v for c, v in allout.items() if c in sin}
    for c, ans in zip(items, results):
        if not isinstance(ans, dict):
            continue
        ans = clean(ans, country_text(c, sin[c], themes, names))
        json.dump(ans, open(os.path.join(dest, c + ".json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        allout[c] = ans
    json.dump(allout, open(allp, "w", encoding="utf-8"), ensure_ascii=False)
    # kept in run/ beside the mapping answers, so the page can be rebuilt without paying again
    json.dump(allout, open(os.path.join(HERE, "run", "strengths.json"), "w", encoding="utf-8"), ensure_ascii=False)
    print("wrote %d countries to %s and run/strengths.json (%d errors)" % (len(allout), allp, len(errors)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
