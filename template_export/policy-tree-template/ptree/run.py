"""The pipeline, one document at a time, then entities, messages, peers and the page.

    python -m ptree --list northland                          # every document and whether it runs
    python -m ptree --doc northland_plan_2021-2025 --dry-run  # price it, spend nothing
    python -m ptree --doc northland_plan_2021-2025            # C, E, F, M, then stack the entity
    python -m ptree --entity northland                        # every runnable document of one entity
    python -m ptree --all                                     # every runnable document of every entity
    python -m ptree --stack                                   # stack everything, no model calls
    python -m ptree --messages                                # K: key messages, latest document per entity
    python -m ptree --peers                                   # S: peer lessons, one per entity
    python -m ptree --page                                    # build data/page/index.html

Answers are cached by prompt, so a re-run after a failure, or after editing context.json,
spends only on the calls whose prompt changed. Exit codes: 0 done, 1 a step failed, 2 could
not start.
"""
import argparse
import datetime
import os
import sys

from ptree import config, io, llm, messages, parse, register as R, stack, steps, tree as T

STEPS = ("C", "E", "F", "M")


def run_document(doc, client, steps_wanted=STEPS, force_context=False):
    why = doc.why_not_runnable()
    if why:
        raise SystemExit("%s does not run: %s" % (doc.doc_id or doc.file, why))
    missing = [p for p in doc.paths if not os.path.exists(p)] if doc.paths else ["(no file)"]
    if missing and ("C" in steps_wanted or "E" in steps_wanted or client.dry_run):
        raise SystemExit("document not found: %s (check PTREE_DOCS_ROOT)" % missing[0])
    out = R.doc_dir(doc.doc_id)
    os.makedirs(out, exist_ok=True)
    started = datetime.datetime.now().isoformat(timespec="seconds")
    print("== %s: %s (%s-%s)" % (doc.doc_id, doc.title, doc.start, doc.end), flush=True)
    parsed = None
    if "C" in steps_wanted or "E" in steps_wanted or client.dry_run:
        parsed = parse.parse_documents(doc.paths)
        print("parsed: %d pages, %d paragraphs" % (parsed.page_count, len(parsed.paragraphs)), flush=True)
    record = {"doc_id": doc.doc_id, "started": started, "file": doc.file,
              "pages": parsed.page_count if parsed else None,
              "paragraphs": len(parsed.paragraphs) if parsed else None,
              "prompts": {s: steps.sha(config.load_prompt(s)) for s in ("C", "C_reduce", "E", "F", "M")},
              "models": dict(config.STAGE_MODELS), "dry_run": bool(client.dry_run)}
    ctx = steps.context(client, doc, parsed, out, force=force_context) if "C" in steps_wanted \
        else (io.read_json(os.path.join(out, "context.json")) or {})
    doc.published = steps.published(ctx)
    result = {}
    if "E" in steps_wanted:
        result = steps.extract(client, doc, parsed, ctx, out)
        record["extract"] = {"risks": len(result["risks"]), "rows": len(result["rows"]),
                             "dropped": len(result["dropped"]), "errors": result["errors"][:20],
                             "invalid": result["invalid"][:20], "guards": result["guards"],
                             "quote_checks": _count(result["rows"] + result["risks"], "quote_check")}
    if client.dry_run:
        _dry_run_rest(client, parsed, steps_wanted)
    elif "F" in steps_wanted or "M" in steps_wanted:
        rows = result.get("rows") if result else _rows_from_disk(out)
        items, f_errors = steps.fold(client, doc, rows, out)
        record["fold"] = {"rows": len(rows), "items": len(items), "errors": f_errors[:20]}
        if "M" in steps_wanted:
            t = T.load()
            items, proposals, m_errors = steps.map_to_tree(client, doc, items, ctx, t, out)
            record["map"] = {"taxonomy_version": t.version, "items": len(items),
                             "proposals": len(proposals), "errors": m_errors[:20],
                             "relations": _count(items, "relation"), "levels": _count(items, "level")}
    record["ledger"] = client.ledger.as_dict()
    record["finished"] = datetime.datetime.now().isoformat(timespec="seconds")
    if not client.dry_run:
        io.write_json(os.path.join(out, "run.json"), record)
        with open(os.path.join(out, "cost_report.md"), "w", encoding="utf-8") as f:
            f.write(client.ledger.report())
    return record


def _rows_from_disk(out):
    rows = io.read_csv(os.path.join(out, "item_rows.csv"))
    from ptree import project
    for r in rows:
        r["related_risks"] = io.as_list(r.get("related_risks"))
        r["risk_evidence"] = io.as_list(r.get("risk_evidence"))
        for f in project.FIELDS:
            if f.get("type") == "list":
                r[f["name"]] = io.as_list(r.get(f["name"]))
            elif f.get("type") == "year":
                r[f["name"]] = steps._year(r.get(f["name"]))
    return rows


def _dry_run_rest(client, parsed, steps_wanted):
    """F and M priced on an assumed yield, since a dry run has no rows to fold or map."""
    est = max(1, len(parsed.paragraphs) // 3)
    if "F" in steps_wanted:
        for _ in range(max(1, est // steps.FOLD_SHARD_MAX + 1)):
            client.call("F", config.load_prompt("F") + "x" * 4 * 60 * 40, expect="array")
    if "M" in steps_wanted:
        menu = T.load().menu()
        for _ in range(max(1, est // steps.MAP_BATCH + 1)):
            client.call("M", config.load_prompt("M") + menu + "x" * 4 * 25 * 60, expect="array")
    print("dry run: F and M priced on about %d items (one per three paragraphs)" % est, flush=True)


def _count(rows, key):
    out = {}
    for r in rows:
        out[r.get(key) or ""] = out.get(r.get(key) or "", 0) + 1
    return out


def make_client(max_cost, max_calls, dry_run=False):
    ledger = llm.Ledger(max_cost, max_calls, dry_run=dry_run)
    if config.FAKE_MODEL:
        from ptree import fake
        print("PTREE_FAKE_MODEL is set: answers come from ptree/fake.py, not a model", flush=True)
        return fake.FakeClient(ledger)
    return llm.LLMClient(ledger, dry_run=dry_run)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--doc", help="one doc_id, e.g. northland_plan_2021-2025")
    g.add_argument("--entity", help="every runnable document of one entity")
    g.add_argument("--all", action="store_true", help="every runnable document of every entity")
    g.add_argument("--stack", action="store_true", help="stack only, no model calls")
    g.add_argument("--list", metavar="SLUG", help="list an entity's documents and doc_ids")
    g.add_argument("--messages", action="store_true", help="step K for the latest document of each entity")
    g.add_argument("--peers", action="store_true", help="step S for each entity")
    g.add_argument("--page", action="store_true", help="build the page from the stacked tables")
    ap.add_argument("--only", default="", help="with --messages or --peers: entity slugs, comma-separated")
    ap.add_argument("--doc-types", default="", help="with --entity or --all: e.g. plan or plan,sector")
    ap.add_argument("--steps", default="C,E,F,M", help="a subset of C,E,F,M")
    ap.add_argument("--dry-run", action="store_true", help="price the run, spend nothing")
    ap.add_argument("--max-cost", type=float, default=config.MAX_COST_USD)
    ap.add_argument("--max-calls", type=int, default=config.MAX_CALLS)
    ap.add_argument("--force-context", action="store_true", help="re-read C over an existing file")
    a = ap.parse_args(argv)

    if a.list:
        for d in R.load_entity(a.list):
            why = d.why_not_runnable()
            print("%-50s %s" % (d.doc_id or "(no doc_id)", "RUNS" if not why else why))
            print("    %s" % d.file)
        return 0
    if a.stack:
        g = stack.stack_all()
        print("stacked: %d documents run, %d items, %d risk records -> %s"
              % (sum(1 for d in g["documents"] if d.get("status") == "run"), len(g["items"]),
                 len(g["risks"]), stack.all_dir()))
        return 0
    if a.page:
        from ptree import page
        print("page -> %s" % page.build())
        return 0

    client = make_client(a.max_cost, a.max_calls, a.dry_run)
    if a.messages or a.peers:
        only = [s.strip() for s in a.only.split(",") if s.strip()]
        items = io.read_csv(os.path.join(stack.all_dir(), "items.csv"))
        if not items:
            print("no stacked items: run documents (or --stack) first")
            return 2
        t = T.load()
        if a.messages:
            for slug, doc_id in sorted(messages.latest_documents(items).items()):
                if not only or slug in only:
                    messages.key_messages(client, doc_id, items, t)
        else:
            for slug in R.entities():
                if not only or slug in only:
                    messages.peer_lessons(client, slug, items, t)
        print(client.ledger.report(), flush=True)
        return 0

    wanted = tuple(s.strip().upper() for s in a.steps.split(",") if s.strip())
    types = tuple(t.strip() for t in a.doc_types.split(",") if t.strip()) or None
    if a.doc:
        todo = [R.find(a.doc)]
    elif a.entity:
        todo = R.runnable(a.entity, types)
    else:
        todo = [d for s in R.entities() for d in R.runnable(s, types)]
    if not todo:
        print("nothing to run")
        return 2
    parse.DRY_RUN = a.dry_run
    failed = 0
    for d in todo:
        try:
            run_document(d, client, wanted, force_context=a.force_context)
        except (llm.BudgetExceeded, llm.StageAborted) as e:
            print("STOPPED %s: %s" % (d.doc_id, e), flush=True)
            failed += 1
            break
        except Exception as e:                       # one document's failure does not stop the rest
            print("FAILED %s: %s: %s" % (d.doc_id, type(e).__name__, e), flush=True)
            failed += 1
    print(client.ledger.report(), flush=True)
    if not a.dry_run:
        g = stack.stack_all()
        print("stacked: %d items, %d risk records -> %s" % (len(g["items"]), len(g["risks"]), stack.all_dir()))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
