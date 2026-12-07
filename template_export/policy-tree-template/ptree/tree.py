"""The tree items are placed on, read from one CSV (taxonomy/nodes.csv).

Columns:
    id           unique, short (A, A.1, A.1.3 ...)
    parent       the parent's id; blank for a top-level node
    name         what the page shows
    description  what the node is for, in one or two sentences
    joins_when   optional: the test an item must pass to sit here
    not_when     optional: what belongs elsewhere, and where
    takes_items  yes or no; blank means yes for a node with no children, no otherwise
    general      yes on the one catch-all node of a top-level branch, for items that fit the
                 branch but none of its nodes
    references   optional: literature or sources behind the node, shown on the page

A node's level is its depth: level 0 is project.json's levels[0] ("area"), and so on.
"""
import csv

from ptree import config, project


class Tree:
    def __init__(self, rows, levels):
        self.levels = levels
        self.nodes, self.children, self.top = {}, {}, []
        for r in rows:
            nid = (r.get("id") or "").strip()
            if not nid:
                continue
            if nid in self.nodes:
                raise ValueError("taxonomy: node %s is listed twice" % nid)
            self.nodes[nid] = {k: (v or "").strip() for k, v in r.items() if k}
        for nid, n in self.nodes.items():
            p = n.get("parent", "")
            if p and p not in self.nodes:
                raise ValueError("taxonomy: %s names parent %s, which is not a node" % (nid, p))
            if p:
                self.children.setdefault(p, []).append(nid)
            else:
                self.top.append(nid)
        for nid, n in self.nodes.items():
            depth, p, seen = 0, n.get("parent"), {nid}
            while p:
                if p in seen:
                    raise ValueError("taxonomy: %s sits in a loop of parents" % nid)
                seen.add(p)
                depth += 1
                p = self.nodes[p].get("parent")
            n["depth"] = depth
            n["level"] = levels[depth] if depth < len(levels) else "level %d" % depth
            ti = n.get("takes_items", "").lower()
            n["live"] = ti in ("yes", "y", "1", "true") if ti else nid not in self.children
            n["is_general"] = n.get("general", "").lower() in ("yes", "y", "1", "true")
        self.general = {}
        for nid, n in self.nodes.items():
            if n["is_general"]:
                self.general[self.top_of(nid)] = nid
                n["live"] = True
        self.version = config.PROJECT.get("taxonomy_version") or "1"

    # ---------------------------------------------------------------- reading
    def path(self, nid):
        out = []
        while nid:
            out.append(nid)
            nid = self.nodes[nid].get("parent")
        return out[::-1]

    def top_of(self, nid):
        return self.path(nid)[0]

    def general_of(self, nid):
        return self.general.get(self.top_of(nid), "") if nid in self.nodes else ""

    def live(self, nid):
        return nid in self.nodes and self.nodes[nid]["live"]

    def name(self, nid):
        return self.nodes[nid]["name"] if nid in self.nodes else ""

    def describe(self, nid):
        """{<level>_id, <level>} for each level of the node's path, e.g. area_id, area."""
        out = {}
        for i, lv in enumerate(self.levels):
            out["%s_id" % lv], out[lv] = "", ""
        for a in self.path(nid) if nid in self.nodes else []:
            lv = self.nodes[a]["level"]
            out["%s_id" % lv], out[lv] = a, self.nodes[a]["name"]
        return out

    def columns(self):
        return [c for lv in self.levels for c in ("%s_id" % lv, lv)]

    def menu(self):
        """The tree as the mapping prompt shows it: indented, live nodes starred."""
        lines = []

        def walk(nid, depth):
            n = self.nodes[nid]
            mark = "*" if n["live"] else " "
            head = "%s%s %s %s [%s%s]" % ("  " * depth, mark, nid, n["name"], n["level"],
                                          ", general" if n["is_general"] else "")
            bits = [n.get("description")]
            if n.get("joins_when"):
                bits.append("Joins when: " + n["joins_when"])
            if n.get("not_when"):
                bits.append("Not when: " + n["not_when"])
            lines.append(head + (": " + " ".join(b for b in bits if b) if any(bits) else ""))
            for c in self.children.get(nid, []):
                walk(c, depth + 1)
        for t in self.top:
            walk(t, 0)
        return "\n".join(lines)

    def as_json(self):
        """The tree for the page: nodes in order, with their level and parent."""
        out = []

        def walk(nid):
            n = self.nodes[nid]
            out.append({"id": nid, "parent": n.get("parent", ""), "name": n["name"],
                        "level": n["level"], "depth": n["depth"], "live": n["live"],
                        "general": n["is_general"], "description": n.get("description", ""),
                        "references": n.get("references", "")})
            for c in self.children.get(nid, []):
                walk(c)
        for t in self.top:
            walk(t)
        return out


def load(path=None):
    with open(path or config.TAXONOMY_FILE, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    return Tree(rows, project.LEVELS)
