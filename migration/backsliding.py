#!/usr/bin/env python3
"""Democratic Backsliding: reforms of the safeguards keep the tag, each with its framing (his rule, 29 December 2026).

The fix loop kept this risk only where the words name a weakening. Anti-corruption and court reforms belong to the
category too: a reform that strengthens a safeguard is framed as an opportunity (link "uses"), one that names a
weakening, or that itself narrows a safeguard, as a risk (link "answers"). run/backsliding_frames.csv lists each
response with its framing and the reason, read by Claude from the response's name, aim and quote, not by a person.

    python3 backsliding.py <migration out folder>       # after loop_run.py --task risk --apply; no model calls
"""
import csv
import json
import os
import sys

from storm_check_run import read

RISK, LINK = "Democratic Backsliding", {"opportunity": "uses", "risk": "answers"}
HERE = os.path.dirname(os.path.abspath(__file__))

if __name__ == "__main__":
    csv.field_size_limit(10 ** 9)
    out = sys.argv[1]
    want = {(r["source"], r["strategy_id"], r["name"]): r
            for r in csv.DictReader(open(os.path.join(HERE, "run", "backsliding_frames.csv"), encoding="utf-8"))}
    for source, sub in (("plans", ""), ("sector", "sector"), ("unga", "unga")):
        rows, n = read(os.path.join(out, sub), "strategies.csv"), 0
        for r in rows:
            x = want.get((source, r["strategy_id"], r["name"]))   # the name guards against a renumbered plan
            tags = json.loads(r["related_risks"] or "[]")
            if not x or RISK in tags:
                continue
            links = json.loads(r.get("risk_links") or "{}")
            links[RISK] = {"link": LINK[x["framing"]], "phrase": "", "horizon": "none", "horizon_phrase": "", "horizon_year": None}
            r["related_risks"], r["risk_links"] = json.dumps(tags + [RISK]), json.dumps(links, ensure_ascii=False)
            n += 1
        with open(os.path.join(out, sub, "strategies.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print("%s: %d reforms tagged %s (%d listed)" % (source, n, RISK, sum(k[0] == source for k in want)))
