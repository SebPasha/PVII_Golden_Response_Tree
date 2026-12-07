"""Stack documents into entities, and entities into the overall tables. No model calls.

    data/documents/<doc_id>/  items.csv, risks.csv, item_rows_dropped.csv, context.json, messages.json
    data/entities/<slug>/     items.csv, risks.csv, documents.csv, peers.json
    data/all/                 items.csv, risks.csv, documents.csv

The same columns at every level, so a reader of one level can read them all.
"""
import os

from ptree import config, io, register as R, steps, tree as T


def entity_dir(slug):
    return os.path.join(config.DATA_DIR, "entities", slug)


def all_dir():
    return os.path.join(config.DATA_DIR, "all")


def stack_entity(slug):
    tree = T.load()
    items, risks, docs, done = [], [], [], set()
    for d in R.load_entity(slug):
        why = d.why_not_runnable()
        if not why and d.doc_id in done:      # a skipped copy shares its edition's doc_id
            continue
        out = R.doc_dir(d.doc_id) if d.doc_id else ""
        ran = bool(out) and os.path.exists(os.path.join(out, "items.csv"))
        if ran:
            done.add(d.doc_id)
            d.published = steps.published(io.read_json(os.path.join(out, "context.json")))
            items += io.read_csv(os.path.join(out, "items.csv"))
            risks += io.read_csv(os.path.join(out, "risks.csv"))
        docs.append(dict(d.row(), status="run" if ran else (why or "not run"), file=d.file))
    out = entity_dir(slug)
    io.write_csv(os.path.join(out, "items.csv"), items, steps.item_columns(tree))
    io.write_csv(os.path.join(out, "risks.csv"), risks, steps.RISK_COLUMNS)
    io.write_csv(os.path.join(out, "documents.csv"), docs, R.DOC_COLUMNS)
    return {"items": items, "risks": risks, "documents": docs}


def stack_all():
    tree = T.load()
    items, risks, docs = [], [], []
    for slug in R.entities():
        c = stack_entity(slug)
        items += c["items"]
        risks += c["risks"]
        docs += c["documents"]
    out = all_dir()
    io.write_csv(os.path.join(out, "items.csv"), items, steps.item_columns(tree))
    io.write_csv(os.path.join(out, "risks.csv"), risks, steps.RISK_COLUMNS)
    io.write_csv(os.path.join(out, "documents.csv"), docs, R.DOC_COLUMNS)
    return {"items": items, "risks": risks, "documents": docs}
