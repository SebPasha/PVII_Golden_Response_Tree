"""A stand-in model, for the example and for trying changes without keys (PTREE_FAKE_MODEL=1).

It answers every step with simple rules over the prompt's own input: sentences with "will"
become items, risk names are matched by their first word, items go to the node sharing most
words with them. The answers are rough on purpose; they exercise the plumbing (quote checks,
fold, placement rules, K and S checks, the page), not the judgement. Nothing is cached.
"""
import json
import re

from ptree import project
from ptree.steps import SEP

_W = re.compile(r"[a-z]{4,}")
_STOP = set("will with that this from their they have been into also more such which these those "
            "shall years year plan plans government national public through across under over "
            "make made build develop support improve strengthen promote ensure provide".split())


def _words(s):
    return {w[:6] for w in _W.findall((s or "").lower()) if w not in _STOP}


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.;!?])\s+", text) if s.strip()]


def _clip(sentence, n=24):
    return " ".join(sentence.split()[:n])


class FakeClient:
    def __init__(self, ledger):
        self.ledger, self.dry_run = ledger, False

    def map(self, stage, items, build_prompt, label="item", expect="object", **_):
        return [self.call(stage, build_prompt(it), expect=expect) for it in items], []

    def call(self, stage, prompt, expect="object", **_):
        self.ledger.record(stage, "fake", 0, 0)
        parts = prompt.split(SEP)
        return getattr(self, "_" + stage.split("_")[0])(parts, prompt)

    # ---------------------------------------------------------------- C
    def _C(self, parts, prompt):
        text = parts[-1]
        heads = [ln.lstrip("#").strip() for ln in text.splitlines() if ln.startswith("#")]
        strengths = [{"strength": _clip(s, 8), "quote": _clip(s)} for s in _sentences(text)
                     if re.search(r"\b(strength|advantage|endowed|leader)\b", s, re.I)][:6]
        years = re.findall(r"\b(20\d\d)\b", parts[-2])
        return {"publication": {}, "period": {"start": years[0] if years else None,
                                              "end": years[1] if len(years) > 1 else None},
                "structure": [{"level": "heading", "number": str(i + 1), "name": h} for i, h in enumerate(heads)],
                "headline_targets": [], "risk_framing": {"summary": "", "quotes": []},
                "strengths": strengths, "vocabulary": []}

    # ---------------------------------------------------------------- E
    def _E(self, parts, prompt):
        passage = parts[-1].split("\n\n", 1)[-1].strip()
        risks, items = [], []
        for s in _sentences(passage):
            low = s.lower()
            named = []
            for r in project.RISKS:
                key = r.lower().split()[0][:6]
                m = re.search(r"\b\w*%s\w*\b" % re.escape(key), low)
                if m:
                    words = s.split()
                    idx = len(s[:m.start()].split())
                    named.append((r, " ".join(words[max(0, idx - 1):idx + 3])))
            for r, ev in named:
                risks.append({"risk": r, "framing": "threat", "quote": ev, "quote_en": ev})
            m = re.search(r"\b(will|shall|commits to|has been|was completed)\b\s+(.*)", s, re.I)
            if not m:
                continue
            rest = re.sub(r"[.;]$", "", m.group(2))
            name = " ".join(rest.split()[:10])
            item = {"name": name[:1].upper() + name[1:], "objective": rest,
                    "statement_type": "completed" if m.group(1).lower() in ("has been", "was completed")
                    else "commitment", "quote": _clip(s), "quote_en": _clip(s),
                    "related_risks": [r for r, _ in named], "risk_evidence": [e for _, e in named]}
            for f in project.FIELDS:
                t, n = f.get("type", "text"), f["name"]
                if t == "choice":
                    hit = next((c for c in f.get("choices") or [] if re.search(r"\b%s" % re.escape(c.lower()[:7]), low)), "")
                    item[n] = hit or f.get("default") or ""
                    if f.get("needs_quote") and hit:
                        item[n + "_quote"] = _clip(s)
                elif t == "year":
                    y = re.findall(r"\b(20\d\d)\b", s)
                    item[n] = int(y[-1]) if y else None
                elif t == "yesno":
                    item[n] = "Y" if re.search(r"\d+\s*(%|per cent|percent)", low) else "N"
                elif t == "list":
                    item[n] = []
                else:
                    g = re.search(r"\bfor ((?:[a-z]+ ){0,3}[a-z]+)", low)
                    item[n] = g.group(1) if g else ""
            items.append(item)
        return {"section_type": "action" if items else "diagnosis", "risks": risks, "items": items}

    # ---------------------------------------------------------------- F
    def _F(self, parts, prompt):
        groups = {}
        for ln in parts[-1].splitlines()[1:]:
            bits = [b.strip() for b in ln.split("|")]
            if len(bits) >= 2 and bits[0].isdigit():
                groups.setdefault(" ".join(sorted(_words(bits[1]))), []).append(int(bits[0]))
        return [{"merge_ids": ids} for ids in groups.values() if len(ids) > 1]

    # ---------------------------------------------------------------- M
    def _M(self, parts, prompt):
        menu = parts[1].split("\n", 1)[1]
        nodes = []
        for ln in menu.splitlines():
            m = re.match(r"\s*([* ])\s*(\S+) (.*?) \[([^\]]*)\](.*)", ln)
            if m:
                nodes.append({"live": m.group(1) == "*", "id": m.group(2), "general": "general" in m.group(4),
                              "words": _words(m.group(3) + " " + m.group(5)), "top": not ln.startswith("  ")})
        answers = []
        for ln in parts[-1].splitlines()[1:]:
            bits = [b.strip() for b in ln.split("|")]
            if len(bits) < 3 or not bits[0].isdigit():
                continue
            w = _words(bits[1] + " " + bits[2])
            scored = sorted(((len(w & n["words"]), n["id"]) for n in nodes if n["live"] and not n["general"]),
                            reverse=True)
            if scored and scored[0][0] >= 1:
                answers.append({"id": int(bits[0]), "node_id": scored[0][1], "confidence": "low",
                                "reason": "shares words with the node (fake model)"})
            else:
                answers.append({"id": int(bits[0]), "node_id": "", "confidence": "low",
                                "reason": "no node shares its words (fake model)",
                                "proposal": "a node for: %s" % bits[1]})
        return answers

    # ---------------------------------------------------------------- K
    def _K(self, parts, prompt):
        inp = json.loads(parts[-1].split("\n", 1)[1])
        msgs = []
        for b in inp["branches"][:5]:
            risks = sorted(b["risks"], key=lambda r: -b["risks"][r])[:2]
            msgs.append({"title": b["name"], "card": "The %s commits to %d %s on %s."
                         % (project.WORDS["document"], b["n"], project.WORDS["items" if b["n"] != 1 else "item"],
                            b["name"].lower()),
                         "sentence": "%s works through %s%s." % (inp["entity"], b["name"].lower(),
                                                                 (", facing " + " and ".join(r.lower() for r in risks)) if risks else ""),
                         "risks": risks, "nodes": [b["node_id"]],
                         "gap": "" if risks else "No %s is named for this branch." % project.WORDS["risk"],
                         "evidence": [i["id"] for i in b["items"][:3]]})
        return {"summary": "%s's %s spreads its %d %s over %d branches of the tree."
                % (inp["entity"], project.WORDS["document"], inp["total_items"], project.WORDS["items"],
                   len(inp["branches"])),
                "strengths": [{"strength": s["strength"], "evidence": []} for s in inp["strengths_in_document"]],
                "messages": msgs, "to_check": []}

    # ---------------------------------------------------------------- S
    def _S(self, parts, prompt):
        inp = json.loads(parts[-1].split("\n", 1)[1])
        qs = [q["id"] for q in inp["questions"]] or [""]
        cards = []
        for g in inp["gaps"][:3]:
            p = g["peers_with"][0]
            cards.append({"question": qs[0], "title": "Look at %s" % g["name"],
                          "text": "%s has %s on %s; %s has none in its latest %s."
                          % (p["slug"].title(), project.WORDS["items"], g["name"].lower(), inp["entity"],
                             project.WORDS["document"]),
                          "sources": [i["id"] for i in p["items"]], "peers": [p["slug"]], "nodes": [g["node_id"]]})
        for s in inp["strengths"][:2]:
            cards.append({"question": qs[-1], "title": "Share what works on %s" % s["name"],
                          "text": "%s puts %s%% of its %s on %s, against a peer average of %s%%."
                          % (inp["entity"], s["share"], project.WORDS["items"], s["name"].lower(), s["peer_average"]),
                          "sources": [i["id"] for i in s["items"]], "peers": [], "nodes": [s["node_id"]]})
        return {"cards": cards, "to_check": []}
