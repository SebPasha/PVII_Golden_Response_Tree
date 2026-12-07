"""Step 0: the register. One source file per entity, one entry per document, each with its period.

The unit of work is one document edition. Its doc_id carries the period into every row:

    doc_id = <slug>_<doc_type>_<start>-<end>          e.g. northland_plan_2021-2025

A second document of the same entity, type and period adds a slug of its title. A document
runs only when it has both years and no `skip`; one that lacks a year says so in `needs` and
is listed by --list rather than guessed.

sources/<slug>.json:
    {"slug": "northland", "name": "Northland", "attributes": {"region": "North", "income": "High"},
     "documents": [{"file": "example/documents/northland/plan_2021.md", "doc_type": "plan",
                    "start": 2021, "end": 2025, "language": "en", "title": "Second National Plan"}]}
"""
import json
import os
import re

from ptree import config, project


class Document:
    def __init__(self, entity, entry):
        self.entity, self.entry = entity, entry
        self.slug, self.entity_name = entity["slug"], entity.get("name") or entity["slug"]
        # A document published as several files lists them under `files`, read as one.
        self.files = list(entry.get("files") or ([entry["file"]] if entry.get("file") else []))
        self.file = " + ".join(self.files)
        self.doc_type = entry.get("doc_type") or ""
        self.start, self.end = entry.get("start"), entry.get("end")
        self.language = entry.get("language") or ""
        self.title = entry.get("title") or os.path.basename(self.file)
        self.edition = entry.get("edition") or ""
        self.published = ""   # set from the context file (step C)
        self.tag = ""         # set by load_entity where two documents would share an id

    @property
    def doc_id(self):
        if self.start is None or self.end is None:
            return ""
        return "%s_%s_%d-%d%s" % (self.slug, self.doc_type, int(self.start), int(self.end), self.tag)

    @property
    def paths(self):
        return [config.resolve(f) for f in self.files]

    def why_not_runnable(self):
        if self.entry.get("skip"):
            return "skip: " + self.entry["skip"]
        if self.doc_type not in project.DOCUMENT_TYPES:
            return "doc_type %r is not listed in project.json document_types" % self.doc_type
        if self.start is None or self.end is None:
            return "needs " + (self.entry.get("needs") or "a start and end year")
        if int(self.start) > int(self.end):
            return "start %s is after end %s" % (self.start, self.end)
        return ""

    def row(self):
        """The columns every output row of this document carries."""
        return {"doc_id": self.doc_id, "entity": self.entity_name, "slug": self.slug,
                "doc_type": self.doc_type, "edition": self.edition, "doc_title": self.title,
                "period_start": self.start, "period_end": self.end, "published": self.published,
                "language": self.language}

    def __repr__(self):
        return "<Document %s>" % (self.doc_id or self.file)


DOC_COLUMNS = ["doc_id", "entity", "slug", "doc_type", "edition", "doc_title", "period_start",
               "period_end", "published", "language", "status", "file"]


def load_entity_config(slug):
    with open(os.path.join(config.SOURCES_DIR, "%s.json" % slug), encoding="utf-8") as f:
        return json.load(f)


def load_entity(slug):
    ent = load_entity_config(slug)
    docs = [Document(ent, e) for e in ent.get("documents") or []]
    seen = {}
    for d in docs:
        if d.doc_id and not d.why_not_runnable():
            if d.doc_id in seen:
                d.tag = "_" + re.sub(r"[^a-z0-9]+", "-", d.title.lower()).strip("-")[:40]
            seen[d.doc_id] = d
    return docs


def entities():
    return sorted(f[:-5] for f in os.listdir(config.SOURCES_DIR) if f.endswith(".json"))


def find(doc_id):
    slug = doc_id.split("_", 1)[0]
    for s in [slug] + [e for e in entities() if doc_id.startswith(e + "_") and e != slug]:
        try:
            hits = [d for d in load_entity(s) if d.doc_id == doc_id]
        except FileNotFoundError:
            continue
        for d in sorted(hits, key=lambda d: bool(d.why_not_runnable())):
            return d
    raise KeyError("no document in %s has doc_id %s" % (config.SOURCES_DIR, doc_id))


def runnable(slug, doc_types=None):
    return [d for d in load_entity(slug)
            if not d.why_not_runnable() and (not doc_types or d.doc_type in doc_types)]


def doc_dir(doc_id):
    return os.path.join(config.DATA_DIR, "documents", doc_id)
