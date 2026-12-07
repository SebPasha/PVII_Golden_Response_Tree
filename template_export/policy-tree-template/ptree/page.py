"""The explorer page: page/template.html with the stacked tables written into it. No model calls.

    python -m ptree --page        ->  data/page/index.html (one file, open it in a browser)

The page reads only what is embedded: the project's words and settings, the tree, the
documents, the items, risk counts, and the K and S answers where they exist.
"""
import json
import os

from ptree import config, io, project, register as R, stack, tree as T

ITEM_KEEP = ["item_id", "doc_id", "slug", "entity", "doc_type", "doc_title", "period_start",
             "period_end", "name", "objective", "statement_type", "node_id", "relation",
             "also_node_ids", "related_risks", "quote", "quote_en", "quote_check", "n_mentions",
             "confidence", "reason", "map_note"]


def _data():
    tree = T.load()
    items = io.read_csv(os.path.join(stack.all_dir(), "items.csv"))
    docs = io.read_csv(os.path.join(stack.all_dir(), "documents.csv"))
    risks = io.read_csv(os.path.join(stack.all_dir(), "risks.csv"))
    keep = ITEM_KEEP + project.field_columns()
    slim = []
    for it in items:
        row = {k: it.get(k, "") for k in keep}
        row["related_risks"] = io.as_list(row["related_risks"])
        row["also_node_ids"] = [x for x in (row["also_node_ids"] or "").split(";") if x]
        slim.append(row)
    risk_counts = {}
    for r in risks:
        d = risk_counts.setdefault(r["doc_id"], {})
        d[r["risk"]] = d.get(r["risk"], 0) + 1
    messages, peers, ents = {}, {}, {}
    for d in docs:
        m = io.read_json(os.path.join(R.doc_dir(d["doc_id"]), "messages.json")) if d.get("doc_id") else None
        if m:
            messages[d["doc_id"]] = m
    for slug in R.entities():
        cfg = R.load_entity_config(slug)
        ents[slug] = {"name": cfg.get("name", slug), "attributes": cfg.get("attributes") or {}}
        p = io.read_json(os.path.join(stack.entity_dir(slug), "peers.json"))
        if p:
            peers[slug] = p
    pg = config.PROJECT.get("page") or {}
    return {"project": {"title": pg.get("title") or config.PROJECT.get("name", ""),
                        "subtitle": pg.get("subtitle", ""), "accent": pg.get("accent", "#a8741a"),
                        "tabs": pg.get("tabs") or ["tree", "explorer", "comparator", "timeline", "messages"],
                        "words": project.WORDS, "levels": project.LEVELS, "risks": project.RISKS,
                        "document_types": project.DOCUMENT_TYPES,
                        "fields": [{"name": f["name"], "type": f.get("type", "text")} for f in project.FIELDS],
                        "questions": project.QUESTIONS},
            "tree": tree.as_json(), "entities": ents, "documents": docs, "items": slim,
            "risk_counts": risk_counts, "messages": messages, "peers": peers}


def build(out_dir=None):
    out_dir = out_dir or os.path.join(config.DATA_DIR, "page")
    with open(os.path.join(config.ROOT, "page", "template.html"), encoding="utf-8") as f:
        html = f.read()
    data = json.dumps(_data(), ensure_ascii=False).replace("</", "<\\/")
    html = html.replace("/*__DATA__*/null", data)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "index.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path
