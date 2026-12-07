"""The four document steps, each run on ONE document: C context, E extract, F fold, M map.

Every row a step writes carries the document's columns (doc_id, period, doc_type), so the
entity and overall tables are these files stacked and nothing has to be joined back later.
"""
import collections
import hashlib
import json
import os
import re

from ptree import config, io, project, quotes
from ptree.parse import clean_markdown, markdown_page_chunks

SEP = "\n\n" + "=" * 70 + "\n"
CONTEXT_PART_TOKENS = 90000
FOLD_SHARD_MAX = 60
MAP_BATCH = 25
ALSO_MAX = 2                  # further placements an item may hold beside its main node
MIN_EVIDENCE_CHARS = 8        # a shorter "quote" is not evidence

BASE = ["doc_id", "entity", "slug", "doc_type", "edition", "doc_title", "period_start",
        "period_end", "published", "language"]
RISK_COLUMNS = ["risk_id"] + BASE + ["ref", "page", "heading", "section_type", "risk",
                                     "other_risk", "framing", "quote", "quote_en", "quote_check"]


def row_columns():
    return (["row_id"] + BASE + ["ref", "page", "heading", "section_type", "statement_type", "name",
                                 "objective", "related_risks", "risk_evidence", "quote", "quote_en",
                                 "quote_check"] + project.field_columns())


def item_columns(tree):
    return (["item_id"] + BASE + ["name", "objective", "statement_type", "related_risks",
                                  "risk_evidence", "n_mentions", "members", "refs", "quote",
                                  "quote_en", "quote_check"] + project.field_columns()
            + ["taxonomy_version", "relation", "node_id", "node", "level"] + tree.columns()
            + ["confidence", "reason", "proposal", "map_note", "also_node_ids", "also_nodes",
               "also_reasons"])


PROPOSAL_COLUMNS = ["doc_id", "item_id", "name", "objective", "proposal", "quote_en", "quote"]


def _log(msg):
    print(msg, flush=True)


def sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _str(v):
    return re.sub(r"\s+", " ", str(v if v is not None else "")).strip()


def _list(v):
    if v is None or v == "":
        return []
    if isinstance(v, list):
        return [_str(x) for x in v if _str(x)]
    return [_str(v)]


def _year(v):
    try:
        y = int(str(v).strip()[:4])
    except (TypeError, ValueError):
        return None
    return y if 1900 <= y <= 2150 else None


def _found(quote, text):
    q = _str(quote)
    return len(quotes.normalise(q)) >= MIN_EVIDENCE_CHARS and \
        quotes.check(q, text) in (quotes.VERBATIM, quotes.EDITED)


# ================================================================ C: the context file
def context(client, doc, parsed, out_dir, force=False):
    """The document's context file, read once over the whole text. Never overwritten.

    A file that exists is not re-read, because the person reviewing it may have corrected it;
    `force` asks again. Long documents are read in parts and the parts merged.
    """
    path = os.path.join(out_dir, "context.json")
    if os.path.exists(path) and not force:
        _log("C: using existing %s (edit it by hand; --force-context asks again)" % path)
        return io.read_json(path)
    raw = parsed.markdown or "\n\n".join(p["content"] for p in parsed.paragraphs)
    pieces = [clean_markdown(p) for p in markdown_page_chunks(raw, max_tokens=CONTEXT_PART_TOKENS)]
    pieces = [p for p in pieces if p.strip()] or [clean_markdown(raw)]
    head = ("DOCUMENT: %s\n%s: %s\nPERIOD IN THE REGISTER: %s-%s\nTYPE: %s"
            % (doc.title, project.WORDS["entity"].upper(), doc.entity_name, doc.start, doc.end,
               project.DOCUMENT_TYPES.get(doc.doc_type, doc.doc_type)))
    prompt = config.load_prompt("C")
    _log("C: %d part(s) of up to %d tokens" % (len(pieces), CONTEXT_PART_TOKENS))

    def build(i):
        return "%s%s%s\nPART %d OF %d%s%s\n" % (prompt, SEP, head, i + 1, len(pieces), SEP, pieces[i])

    parts, errors = client.map("C", list(range(len(pieces))), build, label="part", expect="object")
    if getattr(client, "dry_run", False):
        if len(pieces) > 1:
            client.call("C_reduce", "%s%s%s%s%s" % (config.load_prompt("C_reduce"), SEP, head, SEP,
                                                     "x" * 20000), expect="object")
        return {}
    parts = [p for p in parts if isinstance(p, dict)]
    if not parts:
        raise RuntimeError("C: no part of %s returned a context (%s)" % (doc.doc_id, errors[:1]))
    if len(parts) == 1:
        ctx = parts[0]
    else:
        ctx = client.call("C_reduce", "%s%s%s%sPARTS\n%s\n" % (
            config.load_prompt("C_reduce"), SEP, head, SEP,
            json.dumps(parts, ensure_ascii=False)), expect="object") or {}
    ctx = _clean_context(ctx, doc, clean_markdown(raw))
    io.write_json(path, ctx)
    with open(os.path.join(out_dir, "context.md"), "w", encoding="utf-8") as f:
        f.write(context_markdown(ctx, doc))
    return ctx


def _clean_context(ctx, doc, text):
    """Shape the context, check its quotes against the document, and compare its period."""
    out = {"doc_id": doc.doc_id, "title": doc.title,
           "publication": _publication(ctx.get("publication")),
           "period": ctx.get("period") or {}, "period_note": _str(ctx.get("period_note")),
           "structure": [s for s in ctx.get("structure") or [] if isinstance(s, dict)],
           "headline_targets": [t for t in ctx.get("headline_targets") or [] if isinstance(t, dict)],
           "risk_framing": ctx.get("risk_framing") or {},
           "strengths": [s for s in ctx.get("strengths") or [] if isinstance(s, dict)],
           "vocabulary": [v for v in ctx.get("vocabulary") or [] if isinstance(v, dict)]}
    st, en = _year((out["period"] or {}).get("start")), _year((out["period"] or {}).get("end"))
    if (st, en) != (doc.start, doc.end) and (st or en):
        out["period_note"] = (out["period_note"] + " " if out["period_note"] else "") + (
            "The document reads %s-%s; the register says %s-%s." % (st, en, doc.start, doc.end))
    checks = {}
    for q in ([out["publication"]["quote"], (out["period"] or {}).get("quote")]
              + [s.get("parent_quote") for s in out["structure"]]
              + [t.get("quote") for t in out["headline_targets"]]
              + [s.get("quote") for s in out["strengths"]]
              + list((out["risk_framing"] or {}).get("quotes") or [])):
        if _str(q):
            v = quotes.check(q, text)
            checks[v] = checks.get(v, 0) + 1
    out["quote_checks"] = checks
    # A strength with no quote found in the document is the model's belief, not the document's.
    out["strengths"] = [s for s in out["strengths"] if _found(s.get("quote"), text)]
    # A link between levels with no quoted sentence is the model grouping by subject.
    for s in out["structure"]:
        if s.get("parent") and not _str(s.get("parent_quote")):
            s["parent"] = ""
    return out


def _publication(p):
    p = p if isinstance(p, dict) else {}
    date = _str(p.get("date"))
    if not re.fullmatch(r"(19|20|21)\d\d(-[01]\d(-[0-3]\d)?)?", date):
        date = ""
    return {"date": date, "event": _str(p.get("event")) if date else "",
            "quote": _str(p.get("quote")) if date else ""}


def published(ctx):
    return ((ctx or {}).get("publication") or {}).get("date", "")


def context_markdown(ctx, doc):
    lines = ["# Context: %s" % doc.title, "",
             "doc_id `%s`, %s, %s to %s. The extract and map steps read this file; edit it "
             "freely, a re-run never overwrites it." % (doc.doc_id, doc.entity_name, doc.start, doc.end), ""]
    pub = ctx.get("publication") or {}
    lines += ["**Published:** %s" % ("%s (%s)" % (pub["date"], pub.get("event") or "date")
                                     if pub.get("date") else "not stated"), ""]
    if ctx.get("period_note"):
        lines += ["**Period note:** " + ctx["period_note"], ""]
    lines += ["## Structure", ""]
    for s in ctx.get("structure") or []:
        lines.append("- %s %s %s%s" % (s.get("level", ""), s.get("number", ""), s.get("name", ""),
                                       (" (under %s)" % s["parent"]) if s.get("parent") else ""))
    lines += ["", "## Headline targets", ""]
    for t in ctx.get("headline_targets") or []:
        lines.append("- %s (%s)" % (t.get("target", ""), t.get("year") or "no year"))
    rf = ctx.get("risk_framing") or {}
    lines += ["", "## %s framing" % project.WORDS["risk"].capitalize(), "", _str(rf.get("summary")), ""]
    lines += ["## Strengths the document claims", ""]
    for s in ctx.get("strengths") or []:
        lines.append("- %s: \"%s\"" % (s.get("strength", ""), s.get("quote", "")))
    lines += ["", "## Vocabulary", ""]
    for v in ctx.get("vocabulary") or []:
        lines.append("- **%s**: %s" % (v.get("term", ""), v.get("gloss", "")))
    lines += ["", "Quote checks against the document: %s" % json.dumps(ctx.get("quote_checks") or {})]
    return "\n".join(lines) + "\n"


def context_text(ctx, doc, max_chars=9000):
    """The compact context E and M carry with every call."""
    lines = ["Document: %s (%s), %s, period %s-%s" % (
        doc.title, project.DOCUMENT_TYPES.get(doc.doc_type, doc.doc_type), doc.entity_name,
        doc.start, doc.end)]
    if ctx.get("structure"):
        lines.append("Structure:")
        for s in ctx["structure"]:
            lines.append("  %s %s %s%s" % (s.get("level", ""), s.get("number", ""), s.get("name", ""),
                                           (" [under %s]" % s["parent"]) if s.get("parent") else ""))
    rf = ctx.get("risk_framing") or {}
    if rf.get("summary"):
        lines.append("%s framing: %s" % (project.WORDS["risk"].capitalize(), _str(rf["summary"])))
    if ctx.get("vocabulary"):
        lines.append("Terms: " + "; ".join("%s = %s" % (v.get("term", ""), v.get("gloss", ""))
                                           for v in ctx["vocabulary"]))
    text = "\n".join(lines)
    return text if len(text) <= max_chars else text[:max_chars] + "\n[context truncated]"


# ================================================================ E: extract
def extract(client, doc, parsed, ctx, out_dir):
    """One call per paragraph: risks and items, quoted and checked against the paragraph."""
    prompt = config.load_prompt("E")
    ctx_block = context_text(ctx, doc)
    chunks = list(parsed.paragraphs)
    _log("E: %d passages" % len(chunks))

    def build(p):
        return "%s%sCONTEXT\n%s%sPASSAGE\nRef: %s\nHeading: %s\n\n%s\n" % (
            prompt, SEP, ctx_block, SEP, p["ref"], p.get("section", ""), p["content"])

    results, errors = client.map("E", chunks, build, label="passage", expect="object")
    risks, rows, dropped, invalid = [], [], [], []
    guards = collections.Counter()
    base = doc.row()
    for p, res in zip(chunks, results):
        if res is None:
            continue
        if not isinstance(res, dict):
            invalid.append((p["ref"], "not an object"))
            continue
        loc = {"ref": p["ref"], "page": p.get("page"), "heading": p.get("section", ""),
               "section_type": _str(res.get("section_type"))}
        for k, r in enumerate(res.get("risks") or []):
            if not isinstance(r, dict):
                continue
            risk = _str(r.get("risk"))
            if risk not in project.RISKS and risk != "other":
                invalid.append((p["ref"], "%s %r is not on the list" % (project.WORDS["risk"], risk)))
                continue
            qc = quotes.check(r.get("quote"), p["content"])
            if qc == quotes.NOT_FOUND:            # no quote, no risk
                guards["%s dropped: no quote found" % project.WORDS["risk"]] += 1
                continue
            framing = _str(r.get("framing"))
            row = dict(base, **loc)
            row.update(risk_id="%s#k%d.%d" % (doc.doc_id, p["index"], k + 1), risk=risk,
                       other_risk=_str(r.get("other_risk")) if risk == "other" else "",
                       framing=framing if framing in project.RISK_FRAMINGS else "",
                       quote=_str(r.get("quote")), quote_en=_str(r.get("quote_en")), quote_check=qc)
            risks.append(row)
        for k, s in enumerate(res.get("items") or []):
            if not isinstance(s, dict) or not _str(s.get("name")):
                continue
            row = dict(base, **loc, **classify(s, p["content"], guards))
            row.update(row_id="%s#r%d.%d" % (doc.doc_id, p["index"], k + 1),
                       statement_type=_str(s.get("statement_type")).lower(),
                       name=_str(s.get("name")), objective=_str(s.get("objective")),
                       quote=_str(s.get("quote")), quote_en=_str(s.get("quote_en")),
                       quote_check=quotes.check(s.get("quote"), p["content"]))
            # An unknown statement_type is kept and blanked: only a clear drop label drops a row.
            if row["statement_type"] not in project.STATEMENT_TYPES:
                row["statement_type"] = ""
            (rows if row["statement_type"] in project.KEEP_STATEMENTS + ("",) else dropped).append(row)
    if getattr(client, "dry_run", False):
        return {"risks": [], "rows": [], "dropped": [], "errors": [], "invalid": [], "guards": {}}
    cols = row_columns()
    io.write_csv(os.path.join(out_dir, "risks.csv"), risks, RISK_COLUMNS)
    io.write_csv(os.path.join(out_dir, "item_rows.csv"), rows, cols)
    io.write_csv(os.path.join(out_dir, "item_rows_dropped.csv"), dropped, cols)
    _log("E -> %d %s records, %d rows kept, %d dropped by the statement test, %d call errors, "
         "%d invalid; guards %s" % (len(risks), project.WORDS["risk"], len(rows), len(dropped),
                                    len(errors), len(invalid), json.dumps(dict(guards))))
    return {"risks": risks, "rows": rows, "dropped": dropped,
            "errors": [(chunks[i]["ref"], e) for i, e in errors], "invalid": invalid,
            "guards": dict(guards)}


def classify(s, paragraph, guards):
    """The project's fields for one item, clamped to their types, with the quote guards:
    a related risk whose evidence is not found in the paragraph is dropped (no quote, no
    risk), and a field marked needs_quote falls back to its default without a found quote."""
    out = {}
    rr, ev = [], []
    for i, r in enumerate(_list_positional(s.get("related_risks"))):
        e = (_list_positional(s.get("risk_evidence")) + [""] * 99)[i]
        if r not in project.RISKS:
            continue
        if not _found(e, paragraph):
            guards["related %s dropped: no quote found" % project.WORDS["risk"]] += 1
            continue
        if r not in rr:
            rr.append(r)
            ev.append(e)
    out["related_risks"], out["risk_evidence"] = rr, ev
    for f in project.FIELDS:
        name, t = f["name"], f.get("type", "text")
        v = s.get(name)
        if t == "choice":
            v = _str(v).lower()
            choices = [c.lower() for c in f.get("choices") or []]
            v = (f.get("choices") or [])[choices.index(v)] if v in choices else (f.get("default") or "")
        elif t == "yesno":
            v = "Y" if _str(v).upper().startswith("Y") else "N"
        elif t == "year":
            v = _year(v)
        elif t == "list":
            v = _list(v)
        else:
            v = _str(v)
        if f.get("needs_quote"):
            q = _str(s.get(name + "_quote"))
            if v not in ("", None, [], f.get("default")) and not _found(q, paragraph):
                guards["%s set to %s: no quote found" % (name, f.get("default") or "blank")] += 1
                v, q = f.get("default") or ("" if t != "list" else []), ""
            out[name + "_quote"] = q if v != f.get("default") else ""
        out[name] = v
    return out


def _list_positional(v):
    if v is None or v == "":
        return []
    return [_str(x) for x in v] if isinstance(v, list) else [_str(v)]


# ================================================================ F: fold
_STOP = frozenset("and of the to for in on a an with by develop strengthen promote improve "
                  "enhance support expand increase build national programme program".split())


def _tokens(s):
    return {t for t in re.findall(r"[a-z]{3,}", str(s).lower()) if t not in _STOP}


def shards(rows, shard_max=FOLD_SHARD_MAX):
    """Rows grouped by the document heading they sit under, each group split so no call sees
    more than shard_max rows. A duplicate that falls across two shards is missed; leaving two
    rows apart is the cheap error."""
    groups = {}
    for r in rows:
        toks = sorted(_tokens(r.get("objective") or r.get("name")))
        key = r.get("heading") or "~" + (toks[0] if toks else "")
        groups.setdefault(key, []).append(r)
    # small groups are read together, so a repeat under a sibling heading is still seen
    out, cur = [], []
    for key in sorted(groups, key=lambda k: -len(groups[k])):
        g = sorted(groups[key], key=lambda r: (r.get("objective") or "", r.get("name") or ""))
        for i in range(0, len(g), shard_max):
            part = g[i:i + shard_max]
            if len(cur) + len(part) > shard_max:
                out.append(cur)
                cur = []
            cur = cur + part
    if cur:
        out.append(cur)
    return out


def fold(client, doc, rows, out_dir):
    """The same item stated twice in one document becomes one item. Never across documents."""
    prompt = config.load_prompt("F")
    todo = [s for s in shards(rows) if len(s) > 1]
    _log("F: %d rows in %d shard(s) to read" % (len(rows), len(todo)))

    def build(shard):
        lines = ["%d | %s | %s | %s" % (i + 1, r["name"], r["objective"], r["ref"])
                 for i, r in enumerate(shard)]
        return "%s%sROWS FROM %s\n%s\n" % (prompt, SEP, doc.title, "\n".join(lines))

    results, errors = client.map("F", todo, build, label="shard", expect="array")
    group_of = {}
    for shard, res in zip(todo, results):
        if not isinstance(res, list):
            continue
        used = set()
        for g in res:
            if not isinstance(g, dict):
                continue
            ids = []
            for x in g.get("merge_ids") or []:
                try:
                    i = int(x)
                except (TypeError, ValueError):
                    continue
                if 1 <= i <= len(shard) and i not in used and i not in ids:
                    ids.append(i)
            if len(ids) < 2:
                continue
            used.update(ids)
            grp = {"name": _str(g.get("name")), "objective": _str(g.get("objective")),
                   "members": [shard[i - 1]["row_id"] for i in ids]}
            for i in ids:
                group_of[shard[i - 1]["row_id"]] = grp
    items, seen = [], set()
    by_id = {r["row_id"]: r for r in rows}
    for r in rows:
        if r["row_id"] in seen:
            continue
        grp = group_of.get(r["row_id"])
        members = [by_id[m] for m in grp["members"]] if grp else [r]
        seen.update(m["row_id"] for m in members)
        items.append(_merge(doc, members, grp, len(items) + 1))
    _log("F -> %d %s from %d rows (%d shard errors)" % (len(items), project.WORDS["items"],
                                                        len(rows), len(errors)))
    return items, [e[1] for e in errors]


def _common(values):
    vals = [v for v in values if v not in ("", None)]
    if not vals:
        return ""
    counts = collections.Counter(vals)
    return next(v for v in vals if counts[v] == max(counts.values()))


def _merge(doc, members, grp, n):
    """Fields merged by type: text from the group or the first member, a choice by its merge
    rule (strongest = earliest in its choices list; common = most frequent), yes if any member
    says yes, the earliest year, lists unioned. Risks: those at least half the members name,
    at most three (a union gives one item ten risks)."""
    first = members[0]
    counts = collections.Counter(x for m in members for x in (m.get("related_risks") or []))
    risks = [x for x, c in counts.most_common() if c * 2 >= len(members)][:3]
    ev_of = {}
    for m in members:
        for r, q in zip(m.get("related_risks") or [], m.get("risk_evidence") or []):
            ev_of.setdefault(r, q)
    best = next((m for m in members if m.get("quote_check") == quotes.VERBATIM), first)
    keep = project.KEEP_STATEMENTS
    s = dict(doc.row())
    s.update(item_id="%s#i%d" % (doc.doc_id, n),
             name=(grp or {}).get("name") or first["name"],
             objective=(grp or {}).get("objective") or first["objective"],
             statement_type=next((t for t in keep if any(m["statement_type"] == t for m in members)), ""),
             related_risks=risks, risk_evidence=[ev_of.get(r, "") for r in risks],
             n_mentions=len(members), members=[m["row_id"] for m in members],
             refs=[m["ref"] for m in members], quote=best["quote"], quote_en=best["quote_en"],
             quote_check=best["quote_check"])
    for f in project.FIELDS:
        name, t = f["name"], f.get("type", "text")
        vals = [m.get(name) for m in members]
        if t == "choice":
            order = f.get("choices") or []
            if f.get("merge") == "strongest":
                v = next((c for c in order if c in vals), f.get("default") or "")
            else:
                v = _common(vals) or f.get("default") or ""
        elif t == "yesno":
            v = "Y" if "Y" in vals else "N"
        elif t == "year":
            ys = [y for y in vals if y]
            v = min(ys) if ys else None
        elif t == "list":
            v = []
            for xs in vals:
                for x in xs or []:
                    if x not in v:
                        v.append(x)
        else:
            v = next((x for x in vals if x), "")
        s[name] = v
        if f.get("needs_quote"):
            s[name + "_quote"] = next((m.get(name + "_quote") for m in members
                                       if m.get(name) == v and m.get(name + "_quote")), "")
    return s


# ================================================================ M: map onto the tree
def map_to_tree(client, doc, items, ctx, tree, out_dir):
    """Each item placed on a live node of the tree, its branch's general node, or unmapped."""
    prompt = config.load_prompt("M")
    menu = tree.menu()
    doc_block = context_text(ctx, doc, max_chars=4000)
    batches = [items[i:i + MAP_BATCH] for i in range(0, len(items), MAP_BATCH)]
    _log("M: %d %s in %d batch(es)" % (len(items), project.WORDS["items"], len(batches)))

    def build(batch):
        lines = ["%d | %s | %s | %s" % (i + 1, s["name"], s["objective"], s["quote_en"] or s["quote"])
                 for i, s in enumerate(batch)]
        # The tree comes first and is the same in every call, so the endpoint's prompt cache
        # serves it after the first batch.
        return "%s%sTHE TREE\n%s%sTHE DOCUMENT\n%s%s%s\n%s\n" % (
            prompt, SEP, menu, SEP, doc_block, SEP, project.WORDS["items"].upper(), "\n".join(lines))

    results, errors = client.map("M", batches, build, label="batch", expect="array")
    proposals = []
    for batch, res in zip(batches, results):
        answers = {}
        for a in res if isinstance(res, list) else []:
            if isinstance(a, dict):
                try:
                    answers[int(a.get("id"))] = a
                except (TypeError, ValueError):
                    continue
        for i, s in enumerate(batch):
            resolve(s, answers.get(i + 1), tree)
            if s["relation"] == "unmapped" and s.get("proposal"):
                proposals.append({k: s.get(k, "") for k in PROPOSAL_COLUMNS})
    if not getattr(client, "dry_run", False):
        io.write_csv(os.path.join(out_dir, "items.csv"), items, item_columns(tree))
        io.write_csv(os.path.join(out_dir, "proposals.csv"), proposals, PROPOSAL_COLUMNS)
    counts = collections.Counter(s["relation"] for s in items)
    _log("M -> %s; %d proposals for the tree" % (json.dumps(counts), len(proposals)))
    return items, proposals, [e[1] for e in errors]


def _norm_words(t):
    return " ".join(re.findall(r"[a-z0-9]+", (t or "").lower()))


def resolve(s, a, tree):
    """Apply one model answer to one item under the tree's rules, in place.

    A node that is not in the tree is refused. A node that takes no items (an area, or a
    theme with levers under it) moves to its branch's general node, if it has one. Further
    placements must be live, differ from the main node, and quote at least two words of the
    item's own name or objective, so a second job is shown, not asserted."""
    s.update({c: "" for c in tree.columns()})
    s.update(taxonomy_version=tree.version, relation="unmapped", node_id="", node="", level="",
             confidence="", reason="", proposal="", map_note="", also_node_ids="", also_nodes="",
             also_reasons="")
    if not a:
        s["map_note"] = "no answer for this %s" % project.WORDS["item"]
        return s
    notes = []
    node = _str(a.get("node_id"))
    if node and node not in tree.nodes:
        notes.append("node %s is not in the tree" % node)
        node = ""
    if node and not tree.live(node):
        gen = tree.general_of(node)
        notes.append("%s takes no %s; %s" % (node, project.WORDS["items"],
                                             "moved to %s" % gen if gen else "left unmapped"))
        node = gen
    s["reason"] = _str(a.get("reason"))
    conf = _str(a.get("confidence")).lower()
    s["confidence"] = conf if conf in ("high", "medium", "low") else ""
    if node:
        s.update(tree.describe(node))
        s.update(node_id=node, node=tree.name(node), level=tree.nodes[node]["level"],
                 relation="general" if tree.nodes[node]["is_general"] else "placed")
    else:
        s["proposal"] = _str(a.get("proposal")) or "no node fits: %s" % s["objective"]
    own = " %s " % _norm_words(" ".join([s.get("name", ""), s.get("objective", "")]))
    kept = []
    for x in (a.get("also") if node and isinstance(a.get("also"), list) else []):
        if not isinstance(x, dict):
            continue
        n, part = _str(x.get("node_id")), _norm_words(x.get("part"))
        if not tree.live(n) or n == node or tree.nodes[n]["is_general"] or n in [k for k, _ in kept]:
            continue
        if len(part.split()) < 2 or " %s " % part not in own:
            notes.append("further placement %s not kept: its words are not in the %s"
                         % (n, project.WORDS["item"]))
            continue
        kept.append((n, "%s: %s" % (_str(x.get("part")), _str(x.get("reason")))))
    kept = kept[:ALSO_MAX]
    if kept:
        s.update(also_node_ids=";".join(n for n, _ in kept),
                 also_nodes=";".join(tree.name(n) for n, _ in kept),
                 also_reasons=" | ".join(r.replace("|", "/") for _, r in kept))
    s["map_note"] = "; ".join(notes)
    return s
