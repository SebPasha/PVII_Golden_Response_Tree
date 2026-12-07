"""Mother tree v4: levers in place of pathways at the bottom level.

Reads ../v3/tree_v3.json (the reviewer's groups and families, the 263 live pathways with their
bridge face from ../v3/bridge.py) and writes groups_v4.csv, families_v4.csv, levers_v4.csv,
pathways_v4.csv and tree_v4.json.

Levels under the RHDR subpillars:
  group (L1, 33) and family (L2, 60): the reviewer's, unchanged from v3
  lever (L3): what a government does, the level every strategy that names an action reaches.
              Built from the bridge face of v3's pathways: one lever per pathway, except where
              LEVER_MERGES says several pathways are one action, in which case the lever carries
              them all as its literature.
  pathway (L4, literature): v3's 263 pathways, each under its lever, with the causal chain,
              conditions, distinction and evidence. An optional depth: recorded on a strategy
              only when the lever has one pathway or the strategy's wording names the channel.

The join is made on the lever by meaning, with its joins_when and joins_not tests; the text cues
of its pathways are kept as an advisory flag, never a veto. Decided 3 November 2026 (Sebastian:
"build the tree with levers instead of pathways, and replace that part of the tree").

Run: python3 build.py
"""
import collections
import csv
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
V3 = os.path.join(os.path.dirname(HERE), "v3", "tree_v3.json")
BUILT = "2026-12-07"
# Framework anchors the readers flagged as weak on 3 November 2026 (discussed, but thinly).
WEAK_ANCHORS = {"LV-005", "LV-007", "LV-013", "LV-017", "LV-019", "LV-022", "LV-026", "LV-040", "LV-049", "LV-050",
                "LV-064", "LV-078", "LV-079", "LV-081", "LV-082", "LV-085", "LV-094", "LV-097", "LV-104", "LV-111",
                "LV-123", "LV-127", "LV-131", "LV-132", "LV-133", "LV-141", "LV-162", "LV-164", "LV-216", "LV-220",
                "LV-224", "LV-227", "LV-229"}

# ---------------------------------------------------------------- the decisions
# Pathways that are one action for a government, merged into one lever. Key: the pathway whose
# bridge face leads; "also": the pathways that join it as literature; "lever": the lever's name;
# "joins_when": the test for the merged lever (the pathways' joins_not lines are kept on the
# pathway rows, since the siblings they point to may now be one lever).
LEVER_MERGES = {
    "L3-021": {"also": ["L3-022", "L3-023"], "lever": "Insurance and income replacement in shocks",
               "joins_when": "it pays out, insures or transfers when income falls, whether to hold consumption, stop distress sales or let households take productive risks"},
    "L3-053": {"also": ["L3-055"], "lever": "Food access and food price measures",
               "joins_when": "it secures households' access to food through income support, consumer prices, distribution or price stabilisation"},
    "L3-069": {"also": ["L3-070"], "lever": "Clean technology support and deployment",
               "joins_when": "it supports developing, adopting or deploying clean and low-carbon technology, from research incentives to building capacity at scale"},
    "L3-080": {"also": ["L3-084"], "lever": "Pollution standards, permits, levies and toxic substance control",
               "joins_when": "it regulates or prices pollution or controls hazardous substances: standards, permits, levies, chemical and pesticide rules"},
    "L3-091": {"also": ["L3-094"], "lever": "Resource revenue funds and stabilisation rules",
               "joins_when": "it saves, invests or smooths resource revenues: sovereign or stabilisation funds, counter-cyclical rules for commodity income"},
    "L3-095": {"also": ["L3-096"], "lever": "Debt management and fiscal sustainability",
               "joins_when": "it manages public debt or the fiscal balance to keep debt sustainable or to lift its drag on investment"},
    "L3-100": {"also": ["L3-101"], "lever": "Family planning, reproductive health and fertility policy",
               "joins_when": "it provides family planning or reproductive health, or aims to change fertility or investment per child"},
    "L3-118": {"also": ["L3-119"], "lever": "Trade agreements, blocs and preferences",
               "joins_when": "it negotiates, joins, uses or defends trade agreements, regional integration or tariff preferences"},
    "L3-110": {"also": ["L3-111"], "lever": "Diversification into higher-value products and sectors",
               "joins_when": "it moves the economy into new, related or higher-productivity products and sectors"},
    "L3-128": {"also": ["L3-133"], "lever": "R&D funding, public and private",
               "joins_when": "it raises R&D investment or funds research in public institutions"},
    "L3-129": {"also": ["L3-130"], "lever": "Technology adoption and absorptive capacity of firms",
               "joins_when": "it helps firms adopt existing technology or builds their capability to use it"},
    "L3-121": {"also": ["L3-123"], "lever": "Investment attraction, promotion and facilitation",
               "joins_when": "it attracts, promotes, facilitates or deregulates foreign and private investment"},
    "L3-135": {"also": ["L3-137"], "lever": "National road, rail and inland transport networks",
               "joins_when": "it builds or upgrades transport between domestic markets and regions, including links from peripheral regions to centres"},
    "L3-147": {"also": ["L3-148"], "lever": "Utility tariffs, subsidies and cost recovery",
               "joins_when": "it reforms utility tariffs, fee collection, subsidies or price structures for energy, water or waste services"},
    "L3-151": {"also": ["L3-154"], "lever": "Supply-chain linkages, local processing and local content",
               "joins_when": "it builds links between stages of a chain: processing, supplier development, local procurement, local content around primary industries"},
    "L3-145": {"also": ["L3-142"], "lever": "Urban planning and serviced expansion",
               "joins_when": "it plans and services urban land, whole city plans, or acts to make cities more productive through density and scale"},
    "L3-185": {"also": ["L3-186"], "lever": "Place-based support for lagging regions",
               "joins_when": "it directs investment, incentives or zones to a lagging region or province, or acts on the conditions that keep it poor"},
    "L3-176": {"also": ["L3-177"], "lever": "Employment services and active labour-market programmes",
               "joins_when": "it matches workers to jobs or runs programmes for job seekers: employment services, job portals, job-search assistance, wage subsidies, training for the unemployed"},
    "L3-190": {"also": ["L3-191"], "lever": "Skilled emigration, return and retention",
               "joins_when": "it addresses emigration of skilled people, their retention, or their return and reintegration"},
    "L3-169": {"also": ["L3-166"], "lever": "Competition law and removal of firm-specific distortions",
               "joins_when": "it strengthens competition or removes rules and subsidies that favour some firms over more productive ones"},
    "L3-194": {"also": ["L3-195"], "lever": "Tenure security and land titling",
               "joins_when": "it secures rights to land or issues and registers titles: community titles, tenure recognition, titling programmes"},
    "L3-202": {"also": ["L3-199", "L3-203"], "lever": "Reducing concentration and dependence in trade and supply",
               "joins_when": "it reduces dependence on few suppliers, commodities, markets or chokepoints: energy security, supply-chain resilience, export diversification"},
    "L3-198": {"also": ["L3-200", "L3-201"], "lever": "Macro-financial buffers: reserves, debt composition, bank supervision",
               "joins_when": "it builds reserves, manages the exchange rate, limits foreign-currency or short-term debt, or supervises banks for stability"},
    "L3-204": {"also": ["L3-205"], "lever": "Strategic capacity and stocks of critical goods",
               "joins_when": "it builds domestic production or physical reserves of critical goods: food, fuel, medicines, vaccines"},
    "L3-218": {"also": ["L3-228"], "lever": "Iterative, problem-driven reform methods",
               "joins_when": "it adopts an iterative or experimental way of working inside government, or sequences reform to what the administration can do"},
    "L3-229": {"also": ["L3-230"], "lever": "Decentralisation and local accountability",
               "joins_when": "it devolves functions, decisions or revenue powers to local government, or guards local spending against capture"},
    "L3-240": {"also": ["L3-241"], "lever": "Regulatory and enforcement capacity",
               "joins_when": "it builds or empowers a regulator, or monitors and enforces compliance with existing rules"},
    "L3-233": {"also": ["L3-234"], "lever": "Tax reform: rates, bases, equity and the fiscal contract",
               "joins_when": "it reforms the tax system's rates, bases or fairness, or links taxes visibly to services"},
    "L3-253": {"also": ["L3-254"], "lever": "Electoral competition and integrity",
               "joins_when": "it strengthens electoral competition, voters' information, or the running and safeguarding of elections"},
    "L3-213": {"also": ["L3-216"], "lever": "Judicial independence and safeguards of checks and balances",
               "joins_when": "it strengthens courts' independence or review of government, or protects checks and balances from executive capture"},
    "L3-012": {"also": ["L3-017"], "lever": "Reducing polarisation between groups and parties",
               "joins_when": "it names polarisation between social groups or political sides and acts to lower it"},
}


def short_name(lever_text):
    """A lever's short name from its bridge text: the first clause, at most 72 characters."""
    s = re.split(r"[;:]", lever_text, maxsplit=1)[0].strip()
    if len(s) > 72:
        head = s[:72]
        cuts = [head.rfind(sep) for sep in (" in ", " for ", " that ", " so ", " to ", " with ", " across ",
                                             " on ", " from ", " at ", " of ", ", ")]
        at = max(c for c in cuts if c > 30) if any(c > 30 for c in cuts) else head.rfind(" ")
        s = head[:at].rstrip(",")
    return s[:1].upper() + s[1:]



# Literature-driven check of the levers (inputs/lever_check.json, 4 November 2026): each lever's name
# and tests read against the literature attached to it. A "fix" replaces the name or a test, the
# draft wording is kept in *_draft columns; a "flag" is left for the economists to decide.
CHECK_FILE = os.path.join(HERE, "inputs", "lever_check.json")
CHECK_KEYS = ("check_verdict", "check_name_ok", "check_tests_ok", "check_literature_ok", "check_source", "check_note")


def load_lever_check():
    if not os.path.exists(CHECK_FILE):
        return {}
    data = json.load(open(CHECK_FILE, encoding="utf-8"))
    return {r["lever_id"]: r for r in data}


def apply_check(lever, chk):
    lever["lever_draft"], lever["joins_when_draft"], lever["joins_not_draft"] = lever["lever"], lever["joins_when"], lever["joins_not"]
    if not chk:
        lever.update({k: "" for k in CHECK_KEYS})
        return
    if chk.get("verdict") == "fix":
        if chk.get("new_lever"):
            lever["lever"] = chk["new_lever"].strip()
        if chk.get("new_joins_when"):
            lever["joins_when"] = chk["new_joins_when"].strip().rstrip(".")
        if chk.get("new_joins_not"):
            lever["joins_not"] = chk["new_joins_not"].strip().rstrip(".")
    lever["check_verdict"] = chk.get("verdict", "")
    lever["check_name_ok"] = chk.get("name_ok", "")
    lever["check_tests_ok"] = chk.get("tests_ok", "")
    lever["check_literature_ok"] = chk.get("literature_ok", "")
    lever["check_source"] = chk.get("source", "")
    lever["check_note"] = chk.get("note", "")


# Intervention-level evidence per lever (inputs/lever_evidence.json, scan of 3 November 2026): a
# systematic review or flagship evaluation of the action itself, beside the mechanism citations.
EVIDENCE_FILE = os.path.join(HERE, "inputs", "lever_evidence.json")
EVIDENCE_KEYS = ("intervention_evidence", "evidence_finding", "evidence_strength", "evidence_design", "evidence_fit",
                 "evidence_basis", "evidence_checked", "evidence_verified", "evidence_url")
EMPTY_EVIDENCE = {k: "" for k in EVIDENCE_KEYS}


# Jude's framework documents (the basis of the groups) read against each lever: what the document says
# about the action and the references it cites for it (inputs/framework_refs.json, 3 November 2026).
FRAMEWORK_FILE = os.path.join(HERE, "inputs", "framework_refs.json")
FRAMEWORK_KEYS = ("framework_source", "framework_where", "framework_says", "framework_refs")

# Theory anchors and backing grade (4 November 2026). An independent reviewer reviewed an older 18-lever
# table and supplied 27 references and 72 reference-to-lever links; inputs/reviewer_crosswalk.json maps
# their levers onto our families. Each family carries the references linked to it as theory anchors
# (core, complementary, or secondary when the family is only a secondary match), and its levers inherit
# them. Each lever then gets a backing grade from four sources: the framework document (framework_status),
# the intervention evidence (strength, less a penalty for a partial or loose fit), the thesis literature,
# and, for information only, the number of Thai strategies placed on it.
CROSSWALK_FILE = os.path.join(HERE, "inputs", "reviewer_crosswalk.json")
STRATEGIES_FILE = os.path.join(HERE, "thailand", "strategies.csv")
NOT_DISCUSSED = re.compile(
    r"not (discussed|covered|mentioned|addressed|treated|taken up|raised)|does not (discuss|cover|mention|address|treat"
    r"|take up|deal|engage|consider|name|examine|touch)|do not (discuss|cover|mention|address)|no (discussion|mention"
    r"|treatment|coverage) of|is silent|says nothing|nothing on|absent from|not in the (report|document|chapter)"
    r"|not part of|outside the report", re.I)
ROLE_RANK = {"core": 0, "complementary": 1, "secondary": 2}


def short_cite(ref):
    """'World Bank 2017', 'Rodrik 2010', 'Ansell and Gash 2008' from a reference's author and year."""
    names = [a.replace("(eds.)", "").strip() for a in ref.get("author", "").split(";") if a.strip()]
    names = [a.split(",")[0].strip() if "," in a else a for a in names]
    who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1] if names else ""
    return ("%s %s" % (who, ref.get("year", ""))).strip()


def load_theory_anchors():
    """family_id -> list of anchors {ref_id, citation, title, role, via, url}, core first."""
    if not os.path.exists(CROSSWALK_FILE):
        return {}
    cw = json.load(open(CROSSWALK_FILE, encoding="utf-8"))
    refs = {r["ref_id"]: r for r in cw["references"]}
    rlev = {r["code"]: r for r in cw["reviewer_levers"]}
    out = {}
    for ln in cw["links"]:
        ref = refs[ln["ref_id"]]
        via = "%s %s" % (ln["reviewer_lever"], rlev[ln["reviewer_lever"]]["name"])
        for fids, role in ((ln.get("our_families") or [], ln["role"]), (ln.get("our_secondary_families") or [], "secondary")):
            for fid in fids:
                fam = out.setdefault(fid, {})
                a = fam.get(ln["ref_id"])
                if a is None:
                    fam[ln["ref_id"]] = {"ref_id": ln["ref_id"], "citation": short_cite(ref), "title": ref.get("title", ""),
                                         "role": role, "via": via, "url": ref.get("url", "")}
                    continue
                if ROLE_RANK[role] < ROLE_RANK[a["role"]]:
                    a["role"] = role
                if via not in a["via"].split("; "):
                    a["via"] += "; " + via
    return {fid: sorted(fam.values(), key=lambda a: (ROLE_RANK[a["role"]], a["ref_id"])) for fid, fam in out.items()}


def load_thai_counts():
    if not os.path.exists(STRATEGIES_FILE):
        return {}
    csv.field_size_limit(10 ** 9)
    return collections.Counter((r.get("lever_id") or "").strip() for r in csv.DictReader(open(STRATEGIES_FILE, encoding="utf-8")))


def framework_status(lv):
    if not lv.get("framework_source"):
        return "none"
    if NOT_DISCUSSED.search(lv.get("framework_says") or ""):
        return "not discussed"
    return "weak" if lv["lever_id"] in WEAK_ANCHORS else "discussed"


def backing(lv):
    """(score, grade): framework 2/1/0, evidence strength 3/2/1/0, fit -0.5/-1, a thesis paper +1."""
    score = {"discussed": 2, "weak": 1}.get(lv["framework_status"], 0)
    score += {"strong": 3, "mixed": 2, "thin": 1}.get(lv.get("evidence_strength") or "", 0)
    score += {"partial": -0.5, "loose": -1}.get(lv.get("evidence_fit") or "", 0)
    score += 1 if (lv.get("thesis_n") or 0) >= 1 else 0
    grade = "well backed" if score >= 4.5 else "backed" if score >= 3 else "thin" if score >= 1.5 else "unbacked"
    return round(score, 1), grade


def load_framework_refs():
    if not os.path.exists(FRAMEWORK_FILE):
        return {}
    out = {}
    for e in json.load(open(FRAMEWORK_FILE, encoding="utf-8")):
        out[e["lever_id"]] = {"framework_source": e.get("framework_source", ""), "framework_where": e.get("framework_where", ""),
                              "framework_says": e.get("framework_says", ""), "framework_refs": list(e.get("framework_refs") or [])}
    return out


# Thesis literature (inputs/thesis_refs.json, 3 November 2026): papers from the thesis library whose
# intervention or setting matches the lever, with the catalogue's identification tag and a one-line finding.
THESIS_FILE = os.path.join(HERE, "inputs", "thesis_refs.json")
THESIS_KEYS = ("thesis_refs", "thesis_n", "thesis_citations")
EMPTY_THESIS = {"thesis_refs": [], "thesis_n": 0, "thesis_citations": ""}


def _thesis_ref(r):
    if isinstance(r, str):
        return {"citation": r, "ident": "", "setting": "", "finding": "", "fit": "", "key": ""}
    cit = r.get("citation") or r.get("cite") or r.get("ref") or ""
    if not cit:
        head = ", ".join(x for x in (r.get("authors") or r.get("author") or "", str(r.get("year") or "")) if x)
        cit = ". ".join(x for x in (head, r.get("title") or "", r.get("outlet") or r.get("journal") or "") if x)
    out = {"citation": cit, "ident": r.get("ident") or r.get("design") or "", "setting": r.get("setting") or "",
           "finding": r.get("finding") or "", "fit": r.get("fit") or "", "key": r.get("key") or r.get("paper") or ""}
    for k, v in r.items():
        out.setdefault(k, v)
    return out


def load_thesis_refs():
    if not os.path.exists(THESIS_FILE):
        return {}
    data = json.load(open(THESIS_FILE, encoding="utf-8"))
    entries = data if isinstance(data, list) else [dict(v, lever_id=k) if isinstance(v, dict) else {"lever_id": k, "refs": v}
                                                   for k, v in data.items()]
    out = {}
    for e in entries:
        refs = e.get("thesis_refs") or e.get("refs") or e.get("papers") or []
        refs = [_thesis_ref(r) for r in refs]
        if not refs:
            continue
        out[e["lever_id"]] = {"thesis_refs": refs, "thesis_n": len(refs),
                              "thesis_citations": "; ".join(r["citation"] + (" [%s]" % r["ident"] if r["ident"] else "")
                                                            for r in refs)}
    return out


def load_lever_evidence():
    if not os.path.exists(EVIDENCE_FILE):
        return {}
    out = {}
    for e in json.load(open(EVIDENCE_FILE, encoding="utf-8")):
        out[e["lever_id"]] = {"intervention_evidence": e.get("intervention_evidence", ""),
                              "evidence_finding": e.get("finding", ""), "evidence_strength": e.get("strength", ""),
                              "evidence_design": e.get("design", ""), "evidence_fit": e.get("fit", ""),
                              "evidence_basis": e.get("basis", ""), "evidence_checked": e.get("checked", ""),
                              "evidence_verified": e.get("verified", ""), "evidence_url": e.get("url", "")}
    return out


DROPS_FILE = os.path.join(HERE, "inputs", "lever_drops.json")


def load_lever_drops():
    """Levers the literature review of 10 November 2026 grades unbacked: left out of the tree, ids not reused."""
    if not os.path.exists(DROPS_FILE):
        return {}
    return {d["lever_id"]: d for d in json.load(open(DROPS_FILE, encoding="utf-8"))["dropped"]}


UNDP_FILE = os.path.join(HERE, "inputs", "undp_levers.json")


def load_undp():
    """The UNDP platform's levers (decision of 7 December 2026): its joins_not in lever ids, and its new levers."""
    if not os.path.exists(UNDP_FILE):
        return {"joins_not": {}, "new_levers": []}
    return json.load(open(UNDP_FILE, encoding="utf-8"))


def new_lever(x, fam):
    """A lever added on the UNDP platform (LV-N..): no pathway, no graded evidence yet."""
    lv = {"lever_id": x["id"], "level": "L3", "lever": x["label"], "lever_full": x["full"],
          "family_id": fam["family_id"], "family": fam["family"], "group_id": fam["group_id"], "group": fam["group"],
          "subpillar": fam["subpillar"], "subpillar_code": fam["subpillar_code"], "pillar": fam["pillar"],
          "joins_when": x["joins_when"], "joins_not": x["joins_not"], "joins_not_pathways": "",
          "pathway_ids": [], "n_pathways": 0, "pathways": "", "text_cues": "", "risks": [], "entry_points": [],
          "evidence": "", "source": "UNDP platform, new lever (planner terra, decision owner deepseek), from: "
          + "; ".join(x.get("proposedFrom") or []), "added_why": x.get("added", "")}
    lv.update(EMPTY_EVIDENCE)
    lv.update({k: ([] if k == "framework_refs" else "") for k in FRAMEWORK_KEYS})
    lv.update(dict(EMPTY_THESIS))
    lv["framework_status"] = "none"
    lv["theory_anchor_ids"], lv["theory_n"] = fam["theory_anchor_ids"], fam["theory_n"]
    lv["thai_strategies"] = 0
    lv["backing_score"], lv["backing_grade"] = "", "not graded"
    return lv


def main():
    drops = load_lever_drops()
    undp = load_undp()
    new_by_family = collections.defaultdict(list)
    for x in undp["new_levers"]:
        new_by_family[x["family"]].append(x)
    dropped = []
    lever_evidence = load_lever_evidence()
    framework_refs = load_framework_refs()
    thesis_refs = load_thesis_refs()
    anchors = load_theory_anchors()
    thai = load_thai_counts()
    checks = load_lever_check()
    v3 = json.load(open(V3, encoding="utf-8"))
    groups = {g["group_id"]: dict(g) for g in v3["groups"]}
    families = {f["family_id"]: dict(f) for f in v3["families"]}
    paths = {p["pathway_id"]: dict(p) for p in v3["pathways"] if not p.get("merged_into")}
    merged_away = {p["pathway_id"]: p["merged_into"] for p in v3["pathways"] if p.get("merged_into")}

    # every merged-in pathway must exist and sit in the lead's family
    lead_of = {}
    for lead, spec in LEVER_MERGES.items():
        assert lead in paths, lead
        for pid in spec["also"]:
            assert pid in paths, pid
            assert paths[pid]["family_id"] == paths[lead]["family_id"], (lead, pid)
            lead_of[pid] = lead

    levers = {}
    n = 0
    for fid, fam in families.items():
        fam["lever_ids"] = []
        fam["theory_anchors"] = anchors.get(fid, [])
        fam["theory_anchor_ids"] = "; ".join("%s (%s)" % (a["ref_id"], a["role"]) for a in fam["theory_anchors"])
        fam["theory_n"] = len(fam["theory_anchors"])
        for pid in fam["pathway_ids"]:
            if pid not in paths or pid in lead_of:
                continue
            p = paths[pid]
            n += 1
            lid = "LV-%03d" % n
            spec = LEVER_MERGES.get(pid, {})
            members = [pid] + list(spec.get("also", []))
            cues = [paths[m].get("text_cues", "") for m in members if paths[m].get("text_cues")]
            risks = []
            for m in members:
                for r in paths[m].get("risks") or []:
                    if r not in risks:
                        risks.append(r)
            entry = []
            for m in members:
                for e in paths[m].get("entry_points") or []:
                    if e not in entry:
                        entry.append(e)
            lever = {"lever_id": lid, "level": "L3",
                     "lever": spec.get("lever") or short_name(p["lever"]),
                     "lever_full": p["lever"] if not spec else "; ".join(paths[m]["lever"] for m in members),
                     "family_id": fid, "family": fam["family"], "group_id": fam["group_id"], "group": fam["group"],
                     "subpillar": fam["subpillar"], "subpillar_code": fam["subpillar_code"], "pillar": fam["pillar"],
                     "joins_when": spec.get("joins_when") or p["joins_when"],
                     "joins_not": p["joins_not"] if not spec else "; ".join(
                         "%s (%s)" % (paths[m]["joins_not"], m) for m in members),
                     "pathway_ids": members, "n_pathways": len(members),
                     "pathways": "; ".join("%s %s" % (m, paths[m]["pathway"]) for m in members),
                     "text_cues": "|".join(cues), "risks": risks, "entry_points": entry[:8],
                     "evidence": "; ".join("%s: %s" % (paths[m]["pathway"], paths[m].get("evidence", "")) for m in members)}
            lever.update(lever_evidence.get(lid, EMPTY_EVIDENCE))
            lever.update(framework_refs.get(lid, {k: ([] if k == "framework_refs" else "") for k in FRAMEWORK_KEYS}))
            lever.update(thesis_refs.get(lid, dict(EMPTY_THESIS)))
            lever["framework_status"] = framework_status(lever)
            lever["theory_anchor_ids"], lever["theory_n"] = fam["theory_anchor_ids"], fam["theory_n"]
            lever["thai_strategies"] = thai.get(lid, 0)
            lever["backing_score"], lever["backing_grade"] = backing(lever)
            apply_check(lever, checks.get(lid))
            lever["source"] = "tree v4"
            lever["joins_not_pathways"] = lever["joins_not"]
            if lid in undp["joins_not"]:
                # the UNDP platform's wording: sibling levers by id, no reference to the lever's own pathways
                lever["joins_not"] = undp["joins_not"][lid]
            if lid in drops:
                # the pathways stay as literature under the family, with no lever above them
                for m in members:
                    paths[m]["lever_id"], paths[m]["lever"] = "", ""
                    paths[m]["dropped_lever"] = lid
                dropped.append({k: lever[k] for k in ("lever_id", "lever", "family_id", "family", "subpillar",
                                                      "pathway_ids", "backing_grade", "thai_strategies")}
                               | {"backing_grade_review": drops[lid]["backing_grade_review"]})
                continue
            levers[lid] = lever
            fam["lever_ids"].append(lid)
            for m in members:
                paths[m]["lever_id"] = lid
                paths[m]["lever"] = lever["lever"]
        for x in new_by_family.pop(fid, []):
            levers[x["id"]] = new_lever(x, fam)
            fam["lever_ids"].append(x["id"])
        fam["n_levers"] = len(fam["lever_ids"])
    assert not new_by_family, "new levers in unknown families: %s" % dict(new_by_family)
    for g in groups.values():
        g["n_levers"] = sum(families[f]["n_levers"] for f in g["family_ids"])

    # ---- write
    def write_csv(path, rows, columns):
        with open(path, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=columns, extrasaction="ignore")
            w.writeheader()
            for r in rows:
                w.writerow({k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v)
                            for k, v in r.items()})
    write_csv(os.path.join(HERE, "groups_v4.csv"), groups.values(),
              ["group_id", "group", "level", "pillar", "subpillar", "subpillar_code", "basis", "definition",
               "n_families", "n_levers", "family_ids", "sdg_targets", "risks"])
    write_csv(os.path.join(HERE, "families_v4.csv"), families.values(),
              ["family_id", "family", "level", "group_id", "group", "pillar", "subpillar", "subpillar_code",
               "definition", "examples", "plan_words", "n_levers", "lever_ids", "n_pathways", "pathway_ids",
               "sdg_targets", "risks", "theory_anchors", "theory_anchor_ids", "theory_n"])
    write_csv(os.path.join(HERE, "levers_v4.csv"), levers.values(),
              ["lever_id", "lever", "level", "family_id", "family", "group_id", "group", "subpillar", "pillar",
               "lever_full", "joins_when", "joins_not", "joins_not_pathways", "source", "added_why", "n_pathways", "pathway_ids", "pathways", "evidence",
               "intervention_evidence", "evidence_finding", "evidence_strength", "evidence_design", "evidence_fit",
               "evidence_basis", "evidence_checked", "evidence_verified", "evidence_url",
               "framework_source", "framework_where", "framework_says", "framework_refs",
               "thesis_n", "thesis_citations", "thesis_refs",
               "framework_status", "theory_anchor_ids", "theory_n", "thai_strategies", "backing_score", "backing_grade",
               "lever_draft", "joins_when_draft", "joins_not_draft", "check_verdict", "check_name_ok", "check_tests_ok",
               "check_literature_ok", "check_source", "check_note", "risks", "entry_points", "text_cues"])
    write_csv(os.path.join(HERE, "pathways_v4.csv"), paths.values(),
              ["pathway_id", "pathway", "lever_id", "lever", "family_id", "family", "group_id", "group",
               "subpillar", "pillar", "causal_input", "transmission", "outcome", "conditions", "distinction",
               "evidence", "evidence_status", "risks", "conditional_risks", "text_cues", "joins_when",
               "joins_not", "v2_mechanism_id", "v2_mechanism", "added_in", "revised", "dropped_lever"])
    tree = {"meta": {"version": "v4", "built": BUILT,
                     "levels": ["pillar", "subpillar", "L1 group", "L2 family", "L3 lever",
                                "L4 pathway (literature; optional depth)", "objective", "strategy"],
                     "required_level": "L2", "placement_level": "L3",
                     "depth_rule": "Every strategy that names an action is placed on a lever (L3), judged by meaning "
                                   "with the lever's joins_when and joins_not tests; a summary line with no action "
                                   "stays on its family (L2); a group alone is not a placement. A pathway (L4) is "
                                   "recorded only when the lever has one pathway or the strategy's wording names the "
                                   "channel. The pathways' text cues are an advisory flag, never a veto.",
                     "source": "tree v3 (the reviewer's framework over v2's pathways, deep check of 30 October) with "
                               "the bridge face of 3 November; LEVER_MERGES in build.py", "merged_pathways": merged_away,
                     "dropped_levers": dropped,
                     "undp_alignment": {k: undp.get(k) for k in ("source", "applied", "decision")} | {
                         "new_levers": [x["id"] for x in undp["new_levers"]],
                         "removed_new_levers": [x["id"] for x in (undp.get("removed_new_levers") or {}).get("removed", [])],
                         "review": "tree/v4/undp_merge_review.md"}},
            "pillars": v3["pillars"], "subpillars": v3["subpillars"], "holding": v3["holding"],
            "groups": list(groups.values()), "families": list(families.values()),
            "levers": list(levers.values()), "pathways": list(paths.values()),
            "assets": v3["assets"], "risks": v3["risks"], "sdg_goals": v3["sdg_goals"], "sdg_dim": v3["sdg_dim"],
            "target_classes": v3["target_classes"], "instrument_classes": v3["instrument_classes"]}
    with open(os.path.join(HERE, "tree_v4.json"), "w", encoding="utf-8") as fh:
        json.dump(tree, fh, ensure_ascii=False, indent=1)
    per_fam = collections.Counter(len(f["lever_ids"]) for f in families.values())
    print("v4: %d groups, %d families, %d levers over %d pathways (%d levers carry more than one); levers per family %s" % (
        len(groups), len(families), len(levers), len(paths), sum(1 for l in levers.values() if l["n_pathways"] > 1),
        dict(sorted(per_fam.items()))))
    if dropped:
        print("dropped as unbacked by the review: %d levers (%s), %d Thai strategies on them" % (
            len(dropped), ", ".join(d["lever_id"] for d in dropped), sum(d["thai_strategies"] for d in dropped)))
        empty = [f["family_id"] for f in families.values() if not f["lever_ids"]]
        if empty:
            print("families left with no lever: %s" % ", ".join(empty))
    if checks:
        print("literature check: %s" % dict(collections.Counter(l.get("check_verdict", "not checked") for l in levers.values())))
    print("backing: %s; families with no theory anchor: %d" % (
        dict(collections.Counter(l["backing_grade"] for l in levers.values())),
        sum(1 for f in families.values() if not f["theory_n"])))


if __name__ == "__main__":
    main()
