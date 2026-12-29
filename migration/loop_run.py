"""The fix loop: a reading prompt checked by critics and improved until it settles, then run over everything.

    cd migration && python3 loop_run.py <migration out folder> --task risk --dry-run
    cd migration && python3 loop_run.py <migration out folder> --task risk [--sample 400] [--audit 300] [--cycles 4]
        [--max-cost 15] [--countries "Japan,Thailand"]
    cd migration && python3 loop_run.py <migration out folder> --task risk --full [--max-cost 60]
    cd migration && python3 loop_run.py <migration out folder> --task risk --apply

Each cycle has five steps. A runner model answers a sample with the task's prompt (loop/<task>.txt) and the rules
learned so far. Code checks every answer: allowed values only, and every phrase found word for word in the words
shown. Two critic models, different from the runner, list only what is wrong, and only what both list goes on. A
decision owner accepts or rejects each point and rejects in doubt. An editor turns accepted points into general rules, which are appended to the
prompt; the prompt file itself is never edited.

The next cycle reads the responses that were corrected (the test: does the prompt now get them right by itself) and
a fresh sample nothing has decided (the audit). The loop stops when the owner accepts nothing; or from the third
cycle, when the test passes for 80%, corrections touch at most 5% of the audit and at most one rule changed; or at
the cycle or dollar cap. A decided answer is settled: it is not raised again.

Tasks (TASKS below): risk (which of the eleven risks a response is tied to, as a threat or an opportunity, and
over what horizon) and variables (target group and instrument, stated or not).

The models are the UNDP platform's deployments, named in LOOP_RUNNER, LOOP_CRITICS and LOOP_OWNER (defaults below);
keys as for every run, in workflow/.env. Answers are cached, so a stopped run picks up where it left off.

Writes run/loop/<task>/: state.json, cNN_answers.csv, cNN_points.csv, report.md, and people_sheet.csv with
people_key.csv (a blind sample for a person to code; the key holds the loop's answers). --full writes full.csv
with the final rules; --apply writes full.csv into <out>/strategies.csv and its sector/ and unga/ folders, with
no model calls.
"""
import argparse
import collections
import csv
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "workflow"))
from pvii import config, llm, quotes, steps  # noqa: E402
from rescore_run import EXCL, clean, paragraphs, pick, window  # noqa: E402
from storm_check_run import STORMS  # noqa: E402

BATCH, POINTS_PER_CALL, MAX_RULES, RULE_WORDS, TEST_CAP, PEOPLE_N = 12, 20, 20, 45, 300, 60
ROLES = {"runner": os.environ.get("LOOP_RUNNER") or "gpt-5.6-terra",
         "critics": [m.strip() for m in (os.environ.get("LOOP_CRITICS") or "grok-4.6,Mistral-Large-3").split(",") if m.strip()],
         "owner": os.environ.get("LOOP_OWNER") or "DeepSeek-V4-Pro"}
# USD per 1M tokens, in and out: the platform's list prices, for the estimate and the spend cap only
PRICES = {"gpt-5.6-terra": (2.0, 12.0), "gpt-5.6-luna": (2.0, 12.0), "DeepSeek-V4-Pro": (2.0, 8.0),
          "grok-4.6": (2.0, 6.0), "Mistral-Large-3": (0.5, 1.5)}
config.PRICES.update(PRICES)


def text(name):
    with open(os.path.join(HERE, "loop", name), encoding="utf-8") as f:
        return f.read().strip()


def found(phrase, shown):
    """The phrase stands in the words shown, word for word (the quote check's three verbatim tiers)."""
    p = str(phrase or "").strip()
    return len(p) >= 4 and quotes.match_quote(p, shown)[1] <= 3


def tokens(s):
    return {w for w in "".join(c.lower() if c.isalnum() else " " for c in str(s or "")).split() if len(w) > 2}


# ---------- task: risk ----------
# words that state a time: "plan" and "beyond" need one, a future tense alone is not one
TIMED = re.compile(r"\d|year|decade|century|generation|period|term\b|month|coming|next|horizon", re.I)
LINKS, HORIZONS = ("answers", "uses", "both"), ("here", "plan", "beyond", "open", "none")


def risk_check(item, unit, v):
    """One risk of one answer, cleaned; or None and why it is dropped."""
    if unit not in STORMS:
        return None, "not one of the eleven risks"
    if v.get("link") not in LINKS:
        return None, "link is not answers, uses or both"
    if not found(v.get("phrase"), item["shown"]):
        return None, "phrase not found in the words shown"
    hz, hp, yr, why = v.get("horizon"), str(v.get("horizon_phrase") or ""), v.get("horizon_year"), ""
    if hz not in HORIZONS or (hz != "none" and not found(hp, item["shown"])):
        hz, hp, yr, why = "none", "", None, "timing phrase not found, horizon set to none"
    if hz in ("plan", "beyond") and not TIMED.search(hp):
        hz, hp, yr, why = "none", "", None, "plan or beyond with no time in its phrase, horizon set to none"
    try:
        yr = int(yr) if yr not in (None, "") else None
    except (TypeError, ValueError):
        yr = None
    if yr is not None and (str(yr) not in hp or not 1990 <= yr <= 2150):
        yr = None
    if yr is not None and item["end"]:   # a stated year decides the class, not the reader
        hz = "beyond" if yr > item["end"] else "plan" if yr >= item["start"] else "here"
    return {"link": v["link"], "phrase": clean(v["phrase"]), "horizon": hz, "horizon_phrase": clean(hp), "horizon_year": yr}, why


def risk_apply(row, units):
    """strategies.csv after the loop: related_risks is what the words carry; the first tags stay in related_risks_model."""
    row["related_risks_model"] = row.get("related_risks_model") or row["related_risks"]
    row["related_risks"] = json.dumps(list(units))
    row["risk_links"] = json.dumps(units, ensure_ascii=False) if units else ""


# ---------- task: variables ----------
VARS, BLANK = ("target_group", "instrument"), {"value": "", "phrase": ""}
NOT_A_GROUP = {"the people", "people", "citizens", "all citizens", "society", "the country", "the nation", "all",
               "the public", "the population", "everyone", "the whole population"}


def var_check(item, unit, v):
    if unit not in VARS:
        return None, "unit is not target_group or instrument"
    val = clean(v.get("value"))
    if not val:
        return dict(BLANK), ""
    if unit == "target_group" and val.lower() in NOT_A_GROUP:
        return dict(BLANK), "the people is not a group"
    if val.lower() in ("money", "authority", "information", "organisation", "organization"):
        return dict(BLANK), "a type of tool, not a tool, left blank"
    if len(val.split()) > 12 or not found(v.get("phrase"), item["shown"]):
        return dict(BLANK), "value too long or its phrase not found, left blank"
    return {"value": val, "phrase": clean(v["phrase"])}, ""


def var_same(a, b):
    a, b = tokens((a or BLANK)["value"]), tokens((b or BLANK)["value"])
    return (not a and not b) or (bool(a and b) and len(a & b) >= 0.5 * len(a | b))


def var_apply(row, units):
    """Only blanks are filled: a value the earlier run wrote is left as it is."""
    for u in VARS:
        if not row.get(u) and (units.get(u) or BLANK)["value"]:
            row[u] = units[u]["value"]


TASKS = {
    "risk": dict(
        prompt=lambda: text("risk.txt") % {"risks": "\n".join("  %s: %s." % kv for kv in STORMS.items())},
        sources=("", "sector", "unga"), select=lambda r: True, out_tokens=40,
        head=lambda r: " | plan period: %s-%s" % (r["period_start"], r["period_end"]),
        units=lambda o: {str(x.get("risk", "")): x for x in (o.get("risks") or [])[:3] if isinstance(x, dict)},
        check=risk_check, blank=None, apply=risk_apply,
        same=lambda a, b: (a is None and b is None) or (bool(a and b) and (a["link"], a["horizon"]) == (b["link"], b["horizon"])),
        core=lambda v: [v["link"], v["horizon"]],
        show=lambda u: [dict(risk=k, **v) for k, v in u.items()],
        critic_units='In "unit" give the risk\'s name, exactly as in the list. A "set" value has the keys link, phrase, '
                     'horizon, horizon_phrase and horizon_year. Use "set" for a risk the words tie to the response and '
                     'the answer lacks, and for a wrong link or horizon.',
        people=["risk 1", "link 1 (answers/uses/both)", "horizon 1 (here/plan/beyond/open/none)", "risk 2", "link 2",
                "horizon 2", "risk 3", "link 3", "horizon 3"]),
    "variables": dict(
        prompt=lambda: text("variables.txt"), sources=("",), out_tokens=45,
        select=lambda r: r["doc_type"] in ("ndp", "vision") and not (r["target_group"] and r["instrument"]),
        head=lambda r: "",
        units=lambda o: {u: o[u] for u in VARS if isinstance(o.get(u), dict)},
        check=var_check, blank=BLANK, apply=var_apply, same=var_same, core=lambda v: sorted(tokens(v["value"])),
        show=lambda u: u,
        critic_units='In "unit" give target_group or instrument. A "set" value has the keys value and phrase. Use '
                     '"remove" for a value the words do not state or that is not the kind of thing asked for. A value that is '
                     'right is not wrong because another one would also do.',
        people=["target group (blank if not stated)", "instrument (blank if not stated)"]),
}


# ---------- the responses, as the models see them ----------
def read(folder, f):
    with open(os.path.join(folder, f), encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def build_items(folder, task, only=(), para_roots=()):
    """Every response the task reads: its id, the block shown to the models, and the words phrases are checked in."""
    items = []
    for sub in task["sources"]:
        d = os.path.join(folder, sub)
        if not os.path.exists(os.path.join(d, "strategies.csv")):
            continue
        rows = [r for r in read(d, "strategies.csv")
                if r["plan_id"] not in EXCL and task["select"](r) and (not only or r["country"] in only)]
        ids = {r["strategy_id"] for r in rows}
        passages = collections.defaultdict(list)
        for p in read(d, "passages.csv"):
            if p["strategy_id"] in ids:
                passages[p["strategy_id"]].append(p)
        # the paragraphs behind the passages, where the passage-level workbooks hold them (national plans)
        paras = {s: paragraphs(s, list(para_roots)) for s in sorted({r["slug"] for r in rows})} if not sub and para_roots else {}
        for r in sorted(rows, key=lambda r: (r["plan_id"], int(r["strategy_id"].split("#s")[1]))):
            shown, lines = [r["name"], r["objective"]], []
            for i, p in enumerate(pick(passages[r["strategy_id"]])):
                ev = clean(p["evidence"])
                para = paras.get(r["slug"], {}).get("%s · p.%s · §%s" % (p["document"], p["page"], p["paragraph"]), "")
                body = window(para, ev) if para else ev
                lines.append("  [%s] %s :: %s" % ("abc"[i], clean(p["intervention"]), clean(body)))
                shown += [p["intervention"], body, ev]
            if not lines:
                lines.append("  [a] %s" % clean(r["quote"] or r["name"]))
                shown.append(r["quote"] or "")
            head = clean(r["name"]) + (" | aim: " + clean(r["objective"]) if r["objective"] else "") + task["head"](r)
            items.append(dict(id="%s:%s" % (sub or "plans", r["strategy_id"]), src=sub or "plans", slug=r["slug"],
                              country=r["country"], start=int(r["period_start"] or 0), end=int(r["period_end"] or 0),
                              shown=" ".join(shown), block=head + "\n" + "\n".join(lines), row=r))
    return items


def spread(items, n, seed, skip=()):
    """n responses nothing has read yet, spread over sources and countries; the same ones for the same seed."""
    h = lambda s: hashlib.sha1((seed + s).encode()).hexdigest()
    groups = collections.defaultdict(list)
    for it in sorted(items, key=lambda it: h(it["id"])):
        if it["id"] not in skip:
            groups[(it["src"], it["slug"])].append(it)
    out, keys = [], sorted(groups, key=lambda k: h("|".join(k)))
    while len(out) < n and any(groups[k] for k in keys):
        for k in keys:
            if groups[k] and len(out) < n:
                out.append(groups[k].pop())
    return out


def batches_of(xs, n):
    return [xs[i:i + n] for i in range(0, len(xs), n)]


def rules_block(rules):
    if not rules:
        return ""
    return "\n\nLEARNED RULES (they make the rules above clearer; where the two differ, the rules above stand)\n\n" + "\n".join(
        "%d. %s" % (i + 1, r) for i, r in enumerate(rules))


def by_number(res, key="id"):
    out = {}
    for x in res if isinstance(res, list) else []:
        try:
            out[int(x.get(key))] = x
        except (AttributeError, TypeError, ValueError):
            pass
    return out


def runner_prompt(task, rules, batch):
    return "%s%s%sRESPONSES\n\n%s\n" % (task["prompt"](), rules_block(rules), steps.SEP,
                                        "\n\n".join("RESPONSE %d | %s" % (i + 1, it["block"]) for i, it in enumerate(batch)))


# ---------- the five steps ----------
def run_answers(client, task, items, rules):
    """The runner's checked answers, {id: {unit: value}}, and what the code checks dropped or changed."""
    bs = batches_of(items, BATCH)
    results, _ = client.map("L-runner", bs, lambda b: runner_prompt(task, rules, b), model=ROLES["runner"],
                            label="batch", expect="array", max_tokens=6000)
    out, notes = {}, collections.Counter()
    for b, res in zip(bs, results):
        got = by_number(res)
        for i, it in enumerate(b):
            if i + 1 not in got:
                notes["no answer"] += 1
                continue
            units = {u: dict(task["blank"]) for u in VARS} if task["blank"] else {}
            for u, v in task["units"](got[i + 1]).items():
                val, why = task["check"](it, u, v if isinstance(v, dict) else {})
                if why:
                    notes[why] += 1
                if val is not None:
                    units[u] = val
            out[it["id"]] = units
    return out, notes


def critic_block(task, answers, batch):
    return "\n\n".join("RESPONSE %d | %s\n  ANSWER: %s" % (i + 1, it["block"], json.dumps(task["show"](answers[it["id"]]), ensure_ascii=False))
                       for i, it in enumerate(batch))


def run_critics(client, task, items, answers, rules, settled):
    """Every valid point the critics raise; the same point from both is one point that names both."""
    head = text("_critic.txt") % {"max_points": POINTS_PER_CALL, "units": task["critic_units"],
                                  "rules": task["prompt"]() + rules_block(rules)}
    bs = batches_of([it for it in items if it["id"] in answers], BATCH)
    points = collections.OrderedDict()
    for n, model in enumerate(ROLES["critics"]):
        results, _ = client.map("L-critic-%d" % (n + 1), bs, lambda b: "%s%sRESPONSES\n\n%s\n" % (head, steps.SEP, critic_block(task, answers, b)),
                                model=model, label="batch", expect="array", max_tokens=6000)
        for b, res in zip(bs, results):
            for x in res if isinstance(res, list) else []:
                try:
                    it = b[int(x.get("id")) - 1] if int(x.get("id")) >= 1 else None
                except (AttributeError, IndexError, TypeError, ValueError):
                    it = None
                if it is None or (it["id"], str(x.get("unit"))) in settled:
                    continue
                unit, cur = str(x.get("unit")), answers[it["id"]].get(str(x.get("unit")))
                if x.get("do") == "remove":
                    if cur is None or cur == task["blank"]:
                        continue   # nothing there to remove
                    val = dict(task["blank"]) if task["blank"] else None
                elif x.get("do") == "set":
                    val, _ = task["check"](it, unit, x["value"] if isinstance(x.get("value"), dict) else {})
                    if val is None or val == task["blank"] or task["same"](cur, val):
                        continue   # not a valid value, or no change
                else:
                    continue
                k = (it["id"], unit, x["do"], json.dumps(task["core"](val) if val and val != task["blank"] else None))
                p = points.setdefault(k, dict(item=it, unit=unit, do=x["do"], value=val, why=clean(x.get("why"))[:200], by=[]))
                if model not in p["by"]:
                    p["by"].append(model)
    return list(points.values())


def point_line(n, p):
    return "  POINT %d (%s): %s %s%s. Why: %s" % (
        n, "both critics" if len(p["by"]) > 1 else "one critic", p["do"], p["unit"],
        " to " + json.dumps(p["value"], ensure_ascii=False) if p["do"] == "set" else "", p["why"])


def run_owner(client, task, points, answers, rules):
    """accept on every point; a point the owner does not decide is rejected."""
    head = text("_owner.txt") % {"rules": task["prompt"]() + rules_block(rules)}
    calls = batches_of(sorted(points, key=lambda p: (p["item"]["id"], p["unit"])), POINTS_PER_CALL)

    def build(chunk):
        out, last = [], None
        for n, p in enumerate(chunk, 1):
            it = p["item"]
            if it["id"] != last:
                out.append("\nRESPONSE | %s\n  ANSWER: %s" % (it["block"], json.dumps(task["show"](answers[it["id"]]), ensure_ascii=False)))
                last = it["id"]
            out.append(point_line(n, p))
        return "%s%sPOINTS\n%s\n" % (head, steps.SEP, "\n".join(out))

    results, _ = client.map("L-owner", calls, build, model=ROLES["owner"], label="call", expect="array", max_tokens=4000)
    for chunk, res in zip(calls, results):
        dec = by_number(res, "n")
        for n, p in enumerate(chunk, 1):
            p["accept"] = dec.get(n, {}).get("accept") is True
            p["owner_why"] = clean(dec.get(n, {}).get("why"))[:160]


def run_editor(client, task, accepted, answers, rules, names):
    """The rules for the next cycle. A new rule must rest on two accepted points, be short and name no country."""
    if not accepted:
        return rules
    pts = "\n".join("POINT %d | %s\n  first answer: %s\n%s" % (
        n, p["item"]["block"][:900], json.dumps(task["show"](answers[p["item"]["id"]]), ensure_ascii=False), point_line(n, p))
        for n, p in enumerate(accepted[:60], 1))
    prompt = "%s%sTASK\n%s%sRULES IN FORCE\n%s\n\nACCEPTED POINTS\n%s\n" % (
        text("_editor.txt"), steps.SEP, task["prompt"](), steps.SEP,
        "\n".join("%d. %s" % (i, r) for i, r in enumerate(rules, 1)) or "(none)", pts)
    res = client.call("L-editor", prompt, model=ROLES["owner"], expect="array", max_tokens=3000)
    if not isinstance(res, list):
        return rules
    new, gone = [], set()   # a rule in force stays unless an accepted new rule names it as replaced
    for x in res:
        r = clean(x.get("rule")) if isinstance(x, dict) else ""
        if r and r not in rules + new and len(set(x.get("from") or [])) >= 2 and len(r.split()) <= RULE_WORDS \
                and not any(nm in r.lower() for nm in names) and "ministry of" not in r.lower() \
                and not re.search(r"\b(accepted|correction|critic)", r.lower()):   # a rule speaks to the reader
            new.append(r)
            gone |= {str(n) for n in x.get("replaces") or []}
    return ([r for i, r in enumerate(rules, 1) if str(i) not in gone] + new)[:MAX_RULES]


# ---------- the loop ----------
def write_csv(path, head, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)


def loop(client, task_name, items, out_dir, sample=400, audit=300, cycles=4, seed="pvii"):
    """Run cycles until a stop rule holds. Returns the state (also saved as state.json after every cycle)."""
    task = TASKS[task_name]
    os.makedirs(out_dir, exist_ok=True)
    sp = os.path.join(out_dir, "state.json")
    state = json.load(open(sp, encoding="utf-8")) if os.path.exists(sp) else {
        "task": task_name, "cycle": 0, "rules": [[]], "seen": [], "decided": {}, "stats": [], "stopped": ""}
    byid = {it["id"]: it for it in items}
    names = {it["country"].lower() for it in items}
    while state["cycle"] < cycles and not state["stopped"]:
        c, rules = state["cycle"] + 1, state["rules"][-1]
        test = [byid[i] for i in reversed(list(state["decided"])) if i in byid][:TEST_CAP]   # newest corrections first
        fresh = spread(items, sample if c == 1 else audit, seed, skip=set(state["seen"]) | set(state["decided"]))
        answers, notes = run_answers(client, task, test + fresh, rules)
        t_n = t_ok = t_there = 0   # the test: the prompt and its rules against what the owner decided
        for it in test:
            for u, want in state["decided"][it["id"]].items():
                t_n += 1
                got = answers.get(it["id"], {}).get(u)
                t_ok += bool(task["same"](got, want))
                t_there += (got in (None, task["blank"])) == (want in (None, task["blank"]))   # there or not, whatever its value
        settled = {(i, u) for i, d in state["decided"].items() for u in d}
        points = run_critics(client, task, fresh, answers, rules, settled)
        # a correction needs every critic: one critic alone, with the owner, was wrong too often to learn from
        raised, ask = len(points), collections.defaultdict(set)
        for p in points:
            ask[(p["item"]["id"], p["unit"], p["do"])] |= set(p["by"])
        points = [p for p in points if len(ask[(p["item"]["id"], p["unit"], p["do"])]) == len(ROLES["critics"])]
        run_owner(client, task, points, answers, rules)
        accepted, taken = [], set()
        for p in sorted(points, key=lambda p: -len(p["by"])):   # where two points change one answer, both critics' first
            k = (p["item"]["id"], p["unit"])
            if p["accept"] and k not in taken:
                taken.add(k)
                accepted.append(p)
                state["decided"].setdefault(k[0], {})[k[1]] = p["value"]
        new_rules = run_editor(client, task, accepted, answers, rules, names)
        read_n = sum(1 for it in fresh if it["id"] in answers)
        stat = dict(cycle=c, test_responses=len(test), audit_responses=len(fresh), answered=read_n, raised=raised, points=len(points),
                    accepted=len(accepted), audit_rate=round(len({p["item"]["id"] for p in accepted}) / read_n, 4) if read_n else None,
                    test_units=t_n, test_pass=round(t_ok / t_n, 4) if t_n else None,
                    test_there=round(t_there / t_n, 4) if t_n else None, rules=len(new_rules),
                    rules_changed=len(set(new_rules) ^ set(rules)), code_checks=dict(notes), cost_usd=round(client.ledger.cost, 2))
        test_ids = {it["id"] for it in test}
        tag = lambda it: "test" if it["id"] in test_ids else "audit"
        write_csv(os.path.join(out_dir, "c%02d_answers.csv" % c), ["id", "read_as", "country", "name", "answer"],
                  [[it["id"], tag(it), it["country"], it["row"]["name"], json.dumps(task["show"](answers[it["id"]]), ensure_ascii=False)]
                   for it in test + fresh if it["id"] in answers])
        write_csv(os.path.join(out_dir, "c%02d_points.csv" % c), ["id", "unit", "do", "value", "why", "raised_by", "accepted", "owner_why"],
                  [[p["item"]["id"], p["unit"], p["do"], json.dumps(p["value"], ensure_ascii=False), p["why"], " + ".join(p["by"]),
                    int(p["accept"]), p["owner_why"]] for p in points])
        state["cycle"], state["seen"] = c, state["seen"] + [it["id"] for it in fresh]
        state["rules"].append(new_rules)
        state["stats"].append(stat)
        if not accepted:
            state["stopped"] = "the owner accepted nothing in cycle %d" % c
        elif c >= 3 and stat["test_pass"] is not None and stat["test_pass"] >= 0.8 and (stat["audit_rate"] or 0) <= 0.05 and stat["rules_changed"] <= 1:
            state["stopped"] = "settled in cycle %d: test %.0f%%, audit %.1f%%" % (c, 100 * stat["test_pass"], 100 * stat["audit_rate"])
        json.dump(state, open(sp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
        people_sheet(task, fresh, answers, state, out_dir)
        report(task_name, state, out_dir)
    return state


def final_answer(task, state, it, units):
    """The runner's answer with the owner's decisions laid over it."""
    units = dict(units)
    for u, v in state["decided"].get(it["id"], {}).items():
        if v is None:
            units.pop(u, None)
        else:
            units[u] = v
    return units


def people_sheet(task, fresh, answers, state, out_dir):
    """A blind sample of the latest audit for a person to code, and the loop's answers in a separate key."""
    pick_ = [it for it in fresh if it["id"] in answers][:PEOPLE_N]
    write_csv(os.path.join(out_dir, "people_sheet.csv"), ["n", "country", "response and the words it was read from"] + task["people"],
              [[n, it["country"], it["block"]] + [""] * len(task["people"]) for n, it in enumerate(pick_, 1)])
    write_csv(os.path.join(out_dir, "people_key.csv"), ["n", "id", "loop_answer"],
              [[n, it["id"], json.dumps(task["show"](final_answer(task, state, it, answers[it["id"]])), ensure_ascii=False)]
               for n, it in enumerate(pick_, 1)])


def report(task_name, state, out_dir):
    pc = lambda x: "" if x is None else "%.1f%%" % (100 * x)
    lines = ["# Fix loop: %s" % task_name, "",
             "Runner %s, critics %s, owner and editor %s." % (ROLES["runner"], " and ".join(ROLES["critics"]), ROLES["owner"]), "",
             "| cycle | audit responses | points raised | raised by both critics | accepted | audit responses corrected | test passed | right on there or not | rules | rules changed | spent so far |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in state["stats"]:
        lines.append("| %d | %d | %d | %d | %d | %s | %s | %s | %d | %d | $%.2f |" % (
            s["cycle"], s["answered"], s.get("raised", s["points"]), s["points"], s["accepted"], pc(s["audit_rate"]),
            pc(s["test_pass"]) + (" of %d" % s["test_units"] if s["test_units"] else ""), pc(s.get("test_there")), s["rules"], s["rules_changed"], s["cost_usd"]))
    lines += ["", "Stopped: %s." % (state["stopped"] or "not yet (cycle cap or a stopped run)"), "", "## Rules in force", ""]
    lines += ["%d. %s" % (i + 1, r) for i, r in enumerate(state["rules"][-1])] or ["None yet."]
    if state["stats"]:
        lines += ["", "## What the code checks dropped or changed in the last cycle", ""]
        lines += ["- %s: %d" % kv for kv in sorted(state["stats"][-1]["code_checks"].items())] or ["Nothing."]
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def estimate(task_name, items, sample, audit, cycles):
    """What a loop and a full run would cost at the platform's list prices: tokens counted, answers assumed."""
    task = TASKS[task_name]
    cost = lambda model, i, o: (i * PRICES.get(model, (2.0, 12.0))[0] + o * PRICES.get(model, (2.0, 12.0))[1]) / 1e6
    fresh = spread(items, sample, "pvii")
    t_in = sum(llm.count_tokens(runner_prompt(task, [], b)) for b in batches_of(fresh, BATCH))
    per = t_in / max(1, len(fresh))                      # tokens in, per response, with its share of the prompt
    out = task["out_tokens"]                              # tokens out per response (assumed)
    run_c = lambda n, model=ROLES["runner"]: cost(model, n * per, n * out)
    crit = lambda n: sum(cost(m, n * (per * 2 + out), n * 12) for m in ROLES["critics"])   # prompt twice (rules repeated), few points
    owner = lambda n: cost(ROLES["owner"], n * 0.2 * (per + 120), n * 0.2 * 25) + cost(ROLES["owner"], 9000, 900)
    first = run_c(len(fresh)) + crit(len(fresh)) + owner(len(fresh))
    later = run_c(audit + min(TEST_CAP, int(0.15 * sample))) + crit(audit) + owner(audit)
    full = run_c(len(items))
    print("%s: %d responses to read in all; %.0f tokens in per response, %d out assumed" % (task_name, len(items), per, out))
    print("  first cycle (%d responses): $%.2f; each later cycle (%d audit and the corrected ones): $%.2f" % (len(fresh), first, audit, later))
    print("  loop of %d cycles: about $%.2f; full run with the final rules: about $%.2f" % (cycles, first + (cycles - 1) * later, full))
    print("  assumed: one response in five draws a point from the critics; prices are the platform's list prices")
    return dict(per_response_in=per, first=first, later=later, loop=first + (cycles - 1) * later, full=full, n=len(items))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    ap.add_argument("--task", required=True, choices=sorted(TASKS))
    ap.add_argument("--dry-run", action="store_true", help="count tokens and print what the loop and the full run would cost")
    ap.add_argument("--full", action="store_true", help="read every response with the final rules; writes full.csv")
    ap.add_argument("--apply", action="store_true", help="write full.csv into the strategies tables; no model calls")
    ap.add_argument("--sample", type=int, default=400)
    ap.add_argument("--audit", type=int, default=300)
    ap.add_argument("--cycles", type=int, default=4)
    ap.add_argument("--max-cost", type=float, default=15.0)
    ap.add_argument("--countries", default="", help="comma-separated country names, for a first look")
    ap.add_argument("--paragraphs", default="", help="another data folder to look for llm/<slug>/ workbooks in")
    a = ap.parse_args()
    csv.field_size_limit(10 ** 9)
    task, out_dir = TASKS[a.task], os.path.join(HERE, "run", "loop", a.task)
    full_csv = os.path.join(out_dir, "full.csv")
    if a.apply:
        if not os.path.exists(full_csv):
            print("no run/loop/%s/full.csv: nothing to apply" % a.task)
            return 0
        got = {(r["id"], r["name"]): json.loads(r["answer"]) for r in csv.DictReader(open(full_csv, encoding="utf-8"))}
        for sub in task["sources"]:
            path = os.path.join(a.folder, sub, "strategies.csv")
            if not os.path.exists(path):
                continue
            rows, n = read(os.path.join(a.folder, sub), "strategies.csv"), 0
            for r in rows:
                units = got.get(("%s:%s" % (sub or "plans", r["strategy_id"]), r["name"]))   # the name guards against a renumbered plan
                if units is not None:
                    task["apply"](r, units)
                    n += 1
            head = list(collections.OrderedDict((k, 1) for r in rows for k in r))
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, head, restval="")
                w.writeheader()
                w.writerows(rows)
            print("%s: %d of %d responses written from the loop's answers" % (sub or "plans", n, len(rows)))
        return 0

    only = {x.strip() for x in a.countries.split(",") if x.strip()}
    items = build_items(a.folder, task, only, [os.path.join(HERE, "pv2_data")] + ([a.paragraphs] if a.paragraphs else []))
    print("%d responses for the %s task, from %d countries" % (len(items), a.task, len({it["slug"] for it in items})), flush=True)
    if a.dry_run:
        estimate(a.task, items, a.sample, a.audit, a.cycles)
        return 0
    ledger = llm.Ledger(a.max_cost, config.MAX_CALLS)
    client = llm.LLMClient(ledger)
    try:
        if a.full:
            state = json.load(open(os.path.join(out_dir, "state.json"), encoding="utf-8"))
            answers, notes = run_answers(client, task, items, state["rules"][-1])
            write_csv(full_csv, ["id", "country", "name", "answer"],
                      [[it["id"], it["country"], it["row"]["name"], json.dumps(final_answer(task, state, it, answers[it["id"]]), ensure_ascii=False)]
                       for it in items if it["id"] in answers])
            print("full run: %d of %d responses answered; code checks: %s" % (len(answers), len(items), dict(notes)))
        else:
            state = loop(client, a.task, items, out_dir, a.sample, a.audit, a.cycles)
            print(open(os.path.join(out_dir, "report.md"), encoding="utf-8").read())
    except (llm.BudgetExceeded, llm.StageAborted) as e:
        print(ledger.report())
        print("STOPPED: %s (answers so far are cached; run again to finish)" % e)
        return 1
    print(ledger.report(), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
