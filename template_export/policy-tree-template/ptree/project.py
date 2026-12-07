"""The project's own words and lists, read from project.json, and the prompt filler.

Prompts carry placeholders such as {{item}} or {{fields_block}}; render() fills them from the
project file, so the same prompts serve a policy review, a company-report review or anything
else that reads documents into a tree. Placeholders are double braces so the JSON examples in
the prompts stay as they are.
"""
import json
import re

from ptree import config

P = config.PROJECT
WORDS = dict({"entity": "country", "entities": "countries", "document": "plan",
              "documents": "plans", "item": "response", "items": "responses",
              "risk": "risk", "risks": "risks"}, **(P.get("words") or {}))
RISKS = list(P.get("risks") or [])
RISK_FRAMINGS = ("threat", "vulnerability", "constraint", "opportunity")
STATEMENTS = P.get("statements") or {
    "keep": {"commitment": "the document commits to do it", "ongoing": "it continues"},
    "drop": {"completed": "already done", "background": "context, not an action"}}
KEEP_STATEMENTS = tuple(STATEMENTS.get("keep") or {})
STATEMENT_TYPES = KEEP_STATEMENTS + tuple(STATEMENTS.get("drop") or {})
DOCUMENT_TYPES = P.get("document_types") or {"plan": "development plan"}
LEVELS = list(P.get("levels") or ["area", "theme", "lever"])
QUESTIONS = list(P.get("questions") or [])

# The item fields beyond the core ones (name, objective, quote). Each:
#   {"name", "ask", "type": text|choice|yesno|year|list, "choices", "default",
#    "merge": strongest|common (choice), "needs_quote": true}
FIELDS = [f for f in P.get("fields") or [] if f.get("name")]
CORE = ("name", "objective", "statement_type", "quote", "quote_en", "related_risks", "risk_evidence")


def field_columns():
    out = []
    for f in FIELDS:
        out.append(f["name"])
        if f.get("needs_quote"):
            out.append(f["name"] + "_quote")
    return out


def _fields_block():
    lines = []
    for f in FIELDS:
        t = f.get("type", "text")
        line = "   - %s: %s" % (f["name"], f.get("ask", f["name"].replace("_", " ")))
        if t == "choice":
            line += ". One of: %s" % ", ".join(f.get("choices") or [])
            if f.get("default"):
                line += " (%s when the passage does not say)" % f["default"]
        elif t == "yesno":
            line += ". Y or N"
        elif t == "year":
            line += ". A four-digit year, only where the passage states one; else null"
        elif t == "list":
            line += ". A list of short strings; [] when none"
        else:
            line += ". Plain words; \"\" when the passage does not say"
        lines.append(line)
        if f.get("needs_quote"):
            lines.append("   - %s_quote: the exact phrase from the passage that shows the %s. Without "
                         "such a phrase, give %s as %s and leave this \"\""
                         % (f["name"], f["name"].replace("_", " "), f["name"], f.get("default") or "\"\""))
    return "\n".join(lines)


def _fields_json():
    ex = {"name": "", "objective": "", "statement_type": "", "quote": "", "quote_en": "",
          "related_risks": [], "risk_evidence": []}
    for f in FIELDS:
        t = f.get("type", "text")
        ex[f["name"]] = [] if t == "list" else None if t == "year" else ""
        if f.get("needs_quote"):
            ex[f["name"] + "_quote"] = ""
    return json.dumps(ex, ensure_ascii=False)


def _statement_block():
    lines = []
    for k, v in (STATEMENTS.get("keep") or {}).items():
        lines.append("     - %s: %s" % (k, v))
    for k, v in (STATEMENTS.get("drop") or {}).items():
        lines.append("     - %s: %s (recorded, then left out)" % (k, v))
    return "\n".join(lines)


def _risk_block():
    if not RISKS:
        return ("This project tracks no %s list: return \"risks\": [] and leave related_risks "
                "and risk_evidence empty." % WORDS["risk"])
    return ("Record a %s only when the passage frames it as one (a threat, a vulnerability, a "
            "constraint, or an opportunity that carries a %s). Use one of these names exactly: %s. "
            "Anything else is \"other\", with other_risk naming it in a few words. Give framing: one "
            "of %s; quote: the exact phrase from the passage that names it; and quote_en in %s."
            % (WORDS["risk"], WORDS["risk"], "; ".join(RISKS), ", ".join(RISK_FRAMINGS), output_language()))


def output_language():
    return P.get("output_language") or "English"


def values():
    v = {k: w for k, w in WORDS.items()}
    v.update({k + "_cap": w[:1].upper() + w[1:] for k, w in WORDS.items()})   # {{item_cap}} = Response
    v.update(project=P.get("name", ""), purpose=P.get("purpose", ""), reader=P.get("reader", ""),
             output_language=output_language(), risk_list="; ".join(RISKS) or "(none)",
             risk_block=_risk_block(), fields_block=_fields_block(), fields_json=_fields_json(),
             statement_block=_statement_block(), statement_types=", ".join(STATEMENT_TYPES),
             levels=" > ".join(LEVELS), level_top=LEVELS[0],
             questions_block="\n".join("%s. %s" % (q["id"], q["question"]) for q in QUESTIONS))
    return v


_PH = re.compile(r"\{\{\s*([a-z_]+)\s*\}\}")


def render(text, extra=None):
    """Fill {{placeholders}}; an unknown one is left as it is, so a typo shows in the prompt."""
    v = values()
    v.update(extra or {})
    return _PH.sub(lambda m: str(v[m.group(1)]) if m.group(1) in v else m.group(0), text)
