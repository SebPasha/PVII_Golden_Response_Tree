"""Settings: the project file, paths, credentials, models, prices and caps.

Everything that names a project's subject lives in project.json at the repo root (or the file
PTREE_PROJECT points to). Credentials live in .env (gitignored) or the environment. Nothing
here prints a key.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))              # ptree/
ROOT = os.path.dirname(HERE)                                   # the repo


def _load_dotenv():
    path = os.path.join(ROOT, ".env")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_dotenv()


def _env(name, default=None, required=False):
    """The environment value, treating blank as absent so the default applies."""
    v = os.environ.get(name)
    if v is None or not str(v).strip():
        v = default
    if required and not v:
        sys.exit(f"ERROR: {name} is not set. Copy .env.example to .env and fill it in.")
    return v


def _path(p):
    return p if os.path.isabs(p) else os.path.normpath(os.path.join(ROOT, p))


PROJECT_FILE = _path(_env("PTREE_PROJECT", "project.json"))
with open(PROJECT_FILE, encoding="utf-8") as _f:
    PROJECT = json.load(_f)

PROMPTS_DIR = _path(_env("PTREE_PROMPTS", PROJECT.get("prompts", "prompts")))
SOURCES_DIR = _path(_env("PTREE_SOURCES", PROJECT.get("sources", "sources")))
TAXONOMY_FILE = _path(_env("PTREE_TAXONOMY", PROJECT.get("taxonomy", "taxonomy/nodes.csv")))
# Outputs: data/documents/<doc_id>/, data/entities/<slug>/, data/all/, data/page/. Gitignored.
DATA_DIR = _path(_env("PTREE_DATA", "data"))
# Where the document files are: a source config names each file relative to this folder.
DOCS_ROOT = _path(_env("PTREE_DOCS_ROOT", PROJECT.get("documents_root", ".")))
CACHE_DIR = _env("PTREE_CACHE_DIR", os.path.join(DATA_DIR, "cache"))
RECORD_DIR = _env("PTREE_RECORD_DIR", "")


def resolve(p):
    """A document path from a source config made absolute, under DOCS_ROOT."""
    if not p:
        return None
    return p if os.path.isabs(p) else os.path.normpath(os.path.join(DOCS_ROOT, p))


def openai_config(required=True):
    """Any OpenAI-compatible endpoint: OpenAI, Azure OpenAI's /openai/v1/ URL, or a gateway."""
    return {"base_url": _env("OPENAI_BASE_URL", None),
            "api_key": _env("OPENAI_API_KEY", required=required)}


def docint_config(required=True):
    return {"endpoint": _env("AZURE_DOCUMENT_INTELLIGENCE_ENDPOINT", required=required),
            "key": _env("AZURE_DOCUMENT_INTELLIGENCE_KEY", required=required)}


_M = PROJECT.get("models") or {}
# Small model for per-passage work (E), large where the judgement spans a document or the tree.
MODEL_SMALL = _env("MODEL_SMALL", _M.get("small", "gpt-5.4-mini"))
MODEL_LARGE = _env("MODEL_LARGE", _M.get("large", "gpt-5.4"))
STAGE_MODELS = {"C": MODEL_LARGE, "C_reduce": MODEL_LARGE, "E": MODEL_SMALL,
                "F": MODEL_LARGE, "M": MODEL_LARGE, "K": MODEL_LARGE, "S": MODEL_LARGE}

# Output budget per step; a response cut off at the cap is retried larger, up to the ceiling.
STAGE_MAX_TOKENS = {"C": 8000, "C_reduce": 8000, "E": 16000, "F": 16000, "M": 16000,
                    "K": 16000, "S": 16000}
MAX_OUTPUT_CEILING = 64000

# USD per 1M tokens (input, output), from project.json. They drive estimates and the cap only.
PRICES = {k: tuple(v) for k, v in (_M.get("prices") or {}).items()}


def price_for(model):
    if model in PRICES:
        return PRICES[model]
    return max(PRICES.values(), key=sum) if PRICES else (5.0, 20.0)   # unknown: the dear one


# Caps for one invocation. Breaching either aborts the run rather than trimming it.
MAX_COST_USD = float(_env("PTREE_MAX_COST_USD", _M.get("max_cost_usd", 25.0)))
MAX_CALLS = int(_env("PTREE_MAX_CALLS", "50000"))
CONCURRENCY = int(_env("PTREE_CONCURRENCY", "0"))
STAGE_CONCURRENCY = {"E": 16, "C": 2, "C_reduce": 1, "F": 4, "M": 4, "K": 4, "S": 4}


def concurrency_for(stage):
    return CONCURRENCY or STAGE_CONCURRENCY.get(str(stage), 4)


STAGE_TIME_BUDGET_S = int(_env("PTREE_STAGE_TIME_BUDGET", "300"))
FAILURE_RATE_ABORT = 0.20        # a step whose calls fail at this rate has a broken prompt


def failure_rate_abort_for(stage):
    return FAILURE_RATE_ABORT


MAX_RETRIES = 4
# PTREE_OFFLINE=1: every call must come from the cache; a miss raises instead of spending.
OFFLINE = str(_env("PTREE_OFFLINE", "")).strip().lower() in ("1", "true", "yes")
# PTREE_FAKE_MODEL=1: answer every call with ptree/fake.py, for the example and for trying
# changes without keys. Its answers are rough by design and never cached.
FAKE_MODEL = str(_env("PTREE_FAKE_MODEL", "")).strip().lower() in ("1", "true", "yes")

# Extraction and mapping at 0, folding and writing at 0.2. Temperature is part of the cache key.
STAGE_TEMPERATURES = {"C": 0.0, "C_reduce": 0.0, "E": 0.0, "F": 0.2, "M": 0.0, "K": 0.2, "S": 0.2}
TEMPERATURE = 0.0


def temperature_for(stage):
    return STAGE_TEMPERATURES.get(str(stage), TEMPERATURE)


PROMPT_FILES = {"C": "C_context.txt", "C_reduce": "C_context_reduce.txt", "E": "E_extract.txt",
                "F": "F_fold.txt", "M": "M_map.txt", "K": "K_messages.txt", "S": "S_peers.txt"}


def load_prompt(stage):
    """A prompt with the project's words filled in (see ptree/project.py)."""
    from ptree import project
    with open(os.path.join(PROMPTS_DIR, PROMPT_FILES[stage]), encoding="utf-8") as f:
        return project.render(f.read())
