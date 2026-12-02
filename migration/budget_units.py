"""One unit for every budget amount (the earlier run's budget rows mix scales within a year). No model calls.

Each row of union/budget_rows.csv states an amount, a scale word (unit, thousand, million, crore ...), the unit the
source used (currency_unit_source) and the unit its year is kept in (currency_unit). Most amounts are in the scale
word's scale, but the earlier run converted some into the year's unit and not others, so one year can hold
17,067.7 (million) beside 720,336,200 (units). resolve() reads every amount in plain currency units (see there).
"""
import collections
import math
import re

SCALE = {"thousand": 1e3, "million": 1e6, "billion": 1e9, "trillion": 1e12, "crore": 1e7, "lakh": 1e5,
         "bn": 1e9, "mn": 1e6, "m": 1e6, "k": 1e3}
WORD = re.compile(r"\b(thousand|million|billion|trillion|crore|lakh|bn|mn|m|k)s?\b")


def scale_of(unit):
    """The multiplier a unit names: "INR lakh crore" -> 1e12, "MVR" -> 1, "" -> None."""
    u = (unit or "").lower()
    if not u.strip():
        return None
    m = 1.0
    for w in WORD.findall(u):
        m *= SCALE[w]
    return m


def num(x):
    try:
        return float(str(x).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _in_text(a, text):
    """The amount as written appears in the text (2.02, 2,020, 35,000, 1.25)."""
    if a is None or not text:
        return False
    nums = {num(x) for x in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}
    return any(n is not None and abs(n - a) <= 1e-9 * max(1.0, abs(a)) for n in nums)


def candidates(r):
    """The scales an amount may be in: the row's scale word first, then the source's unit, then the year's unit."""
    out = []
    for c in (SCALE.get(r.get("scale_word", ""), 1.0 if r.get("scale_word") == "unit" else None),
              scale_of(r.get("currency_unit_source")), scale_of(r.get("currency_unit"))):
        if c is not None and c not in out:
            out.append(c)
    return out or [1.0]


def resolve(rows):
    """rows: the budget rows of one country and year (dicts). Sets r["_base"] (plain currency units, or None)
    and r["_unit_rule"]. Rows that state their units alike (same year unit, source unit and scale word) are read
    alike; among the readings their units allow, the year takes the one whose programme lines come closest to its
    stated total without a single line exceeding it, preferring the scale word on a tie."""
    import itertools
    sig = collections.OrderedDict()
    for r in rows:
        if num(r.get("amount")) is None:
            r["_base"], r["_unit_rule"] = None, "no amount"
            continue
        sig.setdefault((r.get("currency_unit"), r.get("currency_unit_source"), r.get("scale_word")), []).append(r)
    keys = list(sig)
    opts = [candidates(sig[k][0]) for k in keys]
    combos = itertools.product(*[range(len(o)) for o in opts]) if len(keys) <= 8 else [tuple(0 for _ in keys)]
    best, best_score = None, None
    for c in combos:
        scale = {k: opts[i][c[i]] for i, k in enumerate(keys)}
        grand = [num(r["amount"]) * scale[kk] for kk in keys for r in sig[kk] if r["line_type"] == "grand_total"]
        lines = [num(r["amount"]) * scale[kk] for kk in keys for r in sig[kk] if r["line_type"] == "program"]
        if grand and grand[0] > 0 and lines and sum(lines) > 0:
            over = any(x > 1.001 * grand[0] for x in lines)
            score = (over, round(abs(math.log10(sum(lines) / grand[0])), 2), sum(c))
        else:
            score = (False, 0, sum(c))
        if best_score is None or score < best_score:
            best, best_score = scale, score
    for k in keys:
        moved = best[k] != opts[keys.index(k)][0]
        for r in sig[k]:
            r["_base"] = num(r["amount"]) * best[k]
            r["_unit_rule"] = "scale word" if not moved else "unit chosen to reconcile the year (x%g)" % best[k]
    return rows


def by_year(rows):
    g = collections.defaultdict(list)
    for r in rows:
        g[(r["slug"], r["fiscal_year"])].append(r)
    for k in g:
        resolve(g[k])
    return g
