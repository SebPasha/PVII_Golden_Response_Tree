"""Steps K (key messages, one call a document) and S (peer lessons, one call an entity).

Both read the stacked tables, never the documents, and both are held to their input: every
message or card names the item ids it rests on, and after the call anything the input does
not contain is dropped. A card left with no source is marked unsourced and the page hides it.
Numbers in the text that are not in the input are listed, and facts the model believes but
cannot cite go to `to_check` as questions for a researcher.
"""
import collections
import json
import os
import re

from ptree import config, io, project, register as R, stack, tree as T

SEP = "\n\n" + "=" * 70 + "\n"
MAX_BRANCHES, MAX_ITEMS, MAX_GAPS, MAX_STRENGTHS = 16, 8, 12, 6


def _branch_level(tree):
    return tree.levels[min(1, len(tree.levels) - 1)]


def _weight(it):
    try:
        return int(it.get("n_mentions") or 1)
    except ValueError:
        return 1


def _item_ref(it):
    return {"id": it["item_id"], "name": it["name"], "quote": it.get("quote_en") or it.get("quote", "")}


def _numbers(text):
    return set(re.findall(r"\d+(?:[.,]\d+)?", text or ""))


def _check(obj, input_text, ids, nodes, peers=()):
    """Drop ids, nodes and peers the input does not hold; list numbers it does not contain."""
    have = _numbers(input_text)
    for m in obj.get("messages") or obj.get("cards") or []:
        if not isinstance(m, dict):
            continue
        for key, allowed in (("evidence", ids), ("sources", ids), ("nodes", nodes), ("peers", peers)):
            if key in m:
                vals = m[key] if isinstance(m[key], list) else []
                m[key] = [v for v in vals if v in allowed]
        src = m.get("evidence", m.get("sources"))
        m["unsourced"] = not src
        text = " ".join(str(m.get(k, "")) for k in ("title", "card", "sentence", "text", "gap"))
        m["unchecked_numbers"] = sorted(_numbers(text) - have)
    return obj


def latest_documents(items, doc_types=None):
    """Per entity, the latest document that has items (of the comparison types)."""
    types = doc_types or config.PROJECT.get("compare_doc_types") or list(project.DOCUMENT_TYPES)[:1]
    best = {}
    for it in items:
        if it["doc_type"] not in types:
            continue
        key = (int(it.get("period_end") or 0), int(it.get("period_start") or 0), it["doc_id"])
        if it["slug"] not in best or key > best[it["slug"]][0]:
            best[it["slug"]] = (key, it["doc_id"])
    return {s: v[1] for s, v in best.items()}


# ================================================================ K: key messages
def k_input(doc_id, items, tree, ctx):
    lv = _branch_level(tree)
    mine = [it for it in items if it["doc_id"] == doc_id and it.get("node_id")]
    by_branch = collections.defaultdict(list)
    for it in mine:
        by_branch[it.get(lv + "_id") or it.get(tree.levels[0] + "_id")].append(it)
    branches = []
    for bid, its in sorted(by_branch.items(), key=lambda kv: -sum(map(_weight, kv[1])))[:MAX_BRANCHES]:
        nodes = collections.Counter(it["node_id"] for it in its)
        fields = {}
        for f in project.FIELDS:
            if f.get("type", "text") in ("text", "choice"):
                c = collections.Counter(it.get(f["name"]) for it in its if it.get(f["name"]))
                if c:
                    fields[f["name"]] = [v for v, _ in c.most_common(4)]
        branches.append({
            "node_id": bid, "name": tree.name(bid), "top": tree.name(tree.top_of(bid)) if bid else "",
            "weight": sum(map(_weight, its)), "n": len(its),
            "nodes": [{"node_id": n, "name": tree.name(n), "n": c} for n, c in nodes.most_common()],
            "risks": dict(collections.Counter(r for it in its for r in io.as_list(it.get("related_risks")))),
            "fields": fields,
            "items": [_item_ref(it) for it in sorted(its, key=_weight, reverse=True)[:MAX_ITEMS]]})
    first = mine[0] if mine else {}
    return {"entity": first.get("entity", ""), "document": first.get("doc_title", ""),
            "doc_id": doc_id, "period": "%s-%s" % (first.get("period_start"), first.get("period_end")),
            "total_items": len(mine),
            "risk_coverage": {r: sum(1 for it in mine if r in io.as_list(it.get("related_risks")))
                              for r in project.RISKS},
            "strengths_in_document": [{"strength": s.get("strength"), "quote": s.get("quote")}
                                      for s in (ctx or {}).get("strengths") or []],
            "branches": branches}


def key_messages(client, doc_id, items=None, tree=None):
    tree = tree or T.load()
    items = items if items is not None else io.read_csv(os.path.join(stack.all_dir(), "items.csv"))
    out_dir = R.doc_dir(doc_id)
    ctx = io.read_json(os.path.join(out_dir, "context.json")) or {}
    inp = k_input(doc_id, items, tree, ctx)
    if not inp["branches"]:
        print("K: %s has no placed %s; skipped" % (doc_id, project.WORDS["items"]))
        return None
    text = json.dumps(inp, ensure_ascii=False, indent=1)
    res = client.call("K", "%s%sINPUT\n%s\n" % (config.load_prompt("K"), SEP, text), expect="object")
    if res is None:              # dry run
        return None
    ids = {i["id"] for b in inp["branches"] for i in b["items"]}
    nodes = {b["node_id"] for b in inp["branches"]} | {n["node_id"] for b in inp["branches"] for n in b["nodes"]}
    res = _check(res if isinstance(res, dict) else {}, text, ids, nodes)
    res.update(doc_id=doc_id, entity=inp["entity"], document=inp["document"], period=inp["period"])
    io.write_json(os.path.join(out_dir, "messages.json"), res)
    print("K: %s -> %d messages" % (doc_id, len(res.get("messages") or [])))
    return res


# ================================================================ S: peer lessons
def _profile(its, lv):
    c = collections.Counter(it.get(lv + "_id") for it in its if it.get(lv + "_id"))
    n = sum(c.values()) or 1
    return {k: round(100.0 * v / n, 1) for k, v in c.most_common()}


def peers_of(slug, ents):
    keys = config.PROJECT.get("peer_attributes") or []
    me = (ents.get(slug) or {}).get("attributes") or {}
    out = [s for s in ents if s != slug and (not keys or any(
        me.get(k) and (ents[s].get("attributes") or {}).get(k) == me.get(k) for k in keys))]
    return out or [s for s in ents if s != slug]


def s_input(slug, items, tree, ents, latest):
    lv = _branch_level(tree)
    by_doc = collections.defaultdict(list)
    for it in items:
        if it.get("node_id"):
            by_doc[it["doc_id"]].append(it)
    mine = by_doc.get(latest.get(slug), [])
    peers = [p for p in peers_of(slug, ents) if latest.get(p)]
    mine_nodes = collections.Counter(it["node_id"] for it in mine)
    peer_rows = []
    gaps = collections.defaultdict(list)
    for p in peers:
        its = by_doc[latest[p]]
        peer_rows.append({"slug": p, "name": ents[p].get("name", p), "attributes": ents[p].get("attributes") or {},
                          "doc_id": latest[p], "profile": _profile(its, lv)})
        for n, group in _group(its).items():
            if n not in mine_nodes and tree.live(n) and not tree.nodes[n]["is_general"]:
                gaps[n].append({"slug": p, "items": [_item_ref(i) for i in group[:3]]})
    gap_rows = [{"node_id": n, "name": tree.name(n), "peers_with": v}
                for n, v in sorted(gaps.items(), key=lambda kv: -len(kv[1]))[:MAX_GAPS]]
    prof = _profile(mine, lv)
    avg = {}
    for b in prof:
        avg[b] = round(sum(r["profile"].get(b, 0) for r in peer_rows) / (len(peer_rows) or 1), 1)
    strengths = sorted(((b, prof[b] - avg[b]) for b in prof), key=lambda x: -x[1])[:MAX_STRENGTHS]
    by_branch = collections.defaultdict(list)
    for it in mine:
        by_branch[it.get(lv + "_id")].append(it)
    return {"entity": ents[slug].get("name", slug), "slug": slug,
            "attributes": ents[slug].get("attributes") or {}, "doc_id": latest.get(slug),
            "profile": prof, "peers": peer_rows, "gaps": gap_rows,
            "strengths": [{"node_id": b, "name": tree.name(b), "share": prof[b], "peer_average": avg[b],
                           "items": [_item_ref(i) for i in sorted(by_branch[b], key=_weight, reverse=True)[:4]]}
                          for b, d in strengths if d > 0],
            "questions": project.QUESTIONS}


def _group(its):
    g = collections.defaultdict(list)
    for it in sorted(its, key=_weight, reverse=True):
        g[it["node_id"]].append(it)
    return g


def peer_lessons(client, slug, items=None, tree=None):
    tree = tree or T.load()
    items = items if items is not None else io.read_csv(os.path.join(stack.all_dir(), "items.csv"))
    ents = {s: R.load_entity_config(s) for s in R.entities()}
    latest = latest_documents(items)
    if not latest.get(slug):
        print("S: %s has no comparable document with placed %s; skipped" % (slug, project.WORDS["items"]))
        return None
    inp = s_input(slug, items, tree, ents, latest)
    text = json.dumps(inp, ensure_ascii=False, indent=1)
    res = client.call("S", "%s%sINPUT\n%s\n" % (config.load_prompt("S"), SEP, text), expect="object")
    if res is None:
        return None
    ids = {i["id"] for g in inp["gaps"] for p in g["peers_with"] for i in p["items"]}
    ids |= {i["id"] for s in inp["strengths"] for i in s["items"]}
    nodes = {g["node_id"] for g in inp["gaps"]} | {s["node_id"] for s in inp["strengths"]} | set(inp["profile"])
    res = _check(res if isinstance(res, dict) else {}, text, ids, nodes, {p["slug"] for p in inp["peers"]})
    qids = {q["id"] for q in project.QUESTIONS}
    for c in res.get("cards") or []:
        if isinstance(c, dict) and c.get("question") not in qids:
            c["question"] = ""
    res.update(slug=slug, entity=inp["entity"], doc_id=inp["doc_id"],
               peers=[p["slug"] for p in inp["peers"]])
    io.write_json(os.path.join(stack.entity_dir(slug), "peers.json"), res)
    print("S: %s -> %d cards" % (slug, len(res.get("cards") or [])))
    return res
