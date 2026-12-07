# Policy tree template

Reads a set of documents (plans, strategies, reports) and turns them into a comparable map: what each
document commits to, placed on a tree of your choosing, stacked by entity and over time, with key messages,
peer lessons and an explorer page.

```
documents ─► C context ─► E extract ─► F fold ─► M map onto the tree ─► stack ─► K key messages
                                                                                ─► S peer lessons
                                                                                ─► explorer page
```

Everything that names a subject lives in four places you edit: `project.json` (the words, lists, fields
and models), `taxonomy/nodes.csv` (the tree), `sources/` (one file per entity listing its documents) and
`prompts/` (the seven prompts, filled from `project.json`). The code in `ptree/` stays the same from one
project to the next.

## Try it (two minutes, no keys)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
./example/run_example.sh
open data/page/index.html          # or double-click it
```

The example runs two fictional countries through every step with a stand-in model (`ptree/fake.py`), so the
answers are rough on purpose. It shows the plumbing works: quote checks, folding, placement, the K and S
checks and all five tabs of the page.

## Make it yours

1. **Use this template** on GitHub (or copy the folder), then delete `example/` and the two files in
   `sources/` when you no longer need them.
2. **`project.json`**: name and purpose (one sentence the prompts carry), who reads the output, and the
   words: what an entity, a document, an item and a risk are called in your project ("company", "annual
   report", "commitment", "material risk"). Then:
   - `document_types`: the kinds of document you read; only these run.
   - `risks`: your closed list, or `[]` to skip risks.
   - `statements`: which kinds of statement are kept (commitments) and which are recorded and left out.
   - `fields`: what E records about each item beyond name, objective and quote. Types: `text`, `choice`
     (with `choices`, `default`, and `merge`: `strongest` = earliest in the list wins when F merges, or
     `common`), `yesno`, `year`, `list`. `needs_quote: true` makes the model quote the phrase that shows
     the value; without a found quote the value falls back to its default.
   - `levels`: the names of your tree's levels, top first.
   - `peer_attributes` and `questions`: how S picks peers (entities sharing any of these attributes) and
     the questions its lesson cards answer.
   - `models`: model names, their prices per million tokens (check your provider's current prices; they
     drive the estimates and the cap), and the default cost cap per run.
   - `page`: title, subtitle, accent colour, and which tabs to show.
3. **`taxonomy/nodes.csv`**: your tree, one node a row (columns below). Give each top-level branch one
   `general` node for items that fit the branch but none of its nodes.
4. **`sources/<slug>.json`**: one per entity, with its attributes and its documents: file, type, start
   and end year, language, title. A document without both years is listed but not run.
5. **Keys**: copy `.env.example` to `.env` and fill in your endpoint and key. `.env` is gitignored.
6. **Run**, dry run first:

```bash
python3 -m ptree --list <slug>                 # what will run
python3 -m ptree --doc <doc_id> --dry-run      # price one document, spend nothing
python3 -m ptree --doc <doc_id>                # C, E, F, M, then stack
python3 -m ptree --all                         # every runnable document
python3 -m ptree --messages                    # K, latest document per entity
python3 -m ptree --peers                       # S, one per entity
python3 -m ptree --page                        # data/page/index.html
```

Read `data/documents/<doc_id>/context.md` after the first run of a document. The context file is never
overwritten, so correct it by hand in `context.json` and re-run E, F and M with `--steps E,F,M`.

## The steps

| Step | Prompt | Runs | What it does | Writes, in `data/documents/<doc_id>/` |
|---|---|---|---|---|
| 0 Register | none | | Each document gets a `doc_id` = `<slug>_<type>_<start>-<end>` from its source file | (every row carries it) |
| C Context | `C_context.txt`, `C_context_reduce.txt` | once per document, in parts of 90k tokens | Publication date, period, the document's own structure, headline targets, risk framing, strengths it claims, vocabulary. Quotes are checked against the text | `context.json`, `context.md` |
| E Extract | `E_extract.txt` | once per paragraph | Risks and items, each with an exact quote, plus your fields | `risks.csv`, `item_rows.csv`, `item_rows_dropped.csv` |
| F Fold | `F_fold.txt` | per group of up to 60 rows | Merges repeat statements of one item within this document only | (feeds M) |
| M Map | `M_map.txt` | 25 items a call | Places each item on a live node, its branch's general node, or leaves it unmapped with a proposal for the tree; up to two further nodes where it plainly does a second job | `items.csv`, `proposals.csv` |
| Stack | none | | Documents into `data/entities/<slug>/`, entities into `data/all/` | `items.csv`, `risks.csv`, `documents.csv` |
| K Key messages | `K_messages.txt` | one call per document | Four to six messages, each resting on named item ids | `messages.json` |
| S Peer lessons | `S_peers.txt` | one call per entity | Lesson cards against peers: what they do that this entity does not, and what it can offer | `data/entities/<slug>/peers.json` |
| Page | none | | One HTML file with the tree, entity explorer, comparator, timeline and messages | `data/page/index.html` |

Each document also gets `run.json` (counts, quote checks, prompt hashes, cost) and `cost_report.md`.

## What keeps the output honest

- **Quotes are checked.** Every risk, related-risk link and `needs_quote` field must carry a phrase found in
  the paragraph it came from (verbatim, or near it after normalising spacing, marks and punctuation). No
  quote, no risk; no quote, the field falls back to its default.
- **The statement test.** Only the statement types you keep reach F and M; the rest go to
  `item_rows_dropped.csv` for review.
- **Placement follows the tree's rules in code.** A node that is not in the tree is refused; a node that
  takes no items moves to its branch's general node; further placements must quote the item's own words.
- **K and S are held to their input.** Ids, nodes and peers the input does not hold are dropped, a card
  with no source left is hidden, and numbers not in the input are listed under `unchecked_numbers`. What
  the model believes but cannot cite goes to `to_check`.
- **Nothing is merged across documents.** Change over time is read by comparing documents, never by
  merging their rows.

## Money

- Every answer is cached by its prompt (`data/cache/`), so a re-run pays only for calls whose prompt
  changed. Editing a prompt or `project.json` means paying again for the steps it touches.
- `--dry-run` prices a run without spending; `--max-cost` (default from `project.json`) stops a run before it
  passes the cap. `PTREE_OFFLINE=1` answers only from the cache.
- PDFs with a text layer, `.docx`, `.md` and `.txt` are read for free. Only scanned PDFs need Azure
  Document Intelligence.

## The tree file

`taxonomy/nodes.csv`, one node a row:

| Column | Meaning |
|---|---|
| `id` | unique and short (`A`, `A.1`, `A.1.3`) |
| `parent` | the parent's id; blank for a top-level node |
| `name` | what the page shows |
| `description` | what the node is for, in a sentence or two; the mapping step reads it |
| `joins_when` | optional: the test an item must pass to sit here |
| `not_when` | optional: what belongs elsewhere, and where |
| `takes_items` | `yes` or `no`; blank means yes for a node without children |
| `general` | `yes` on the one catch-all node of a top-level branch |
| `references` | optional: literature or sources behind the node, shown on the page |

A node's level is its depth, named by `levels` in `project.json`. Any depth works; the comparator and the
messages group by the second level.

## Layout

```
project.json     the one file to edit per project
taxonomy/        nodes.csv, the tree
sources/         one JSON per entity: attributes and documents
prompts/         C, C_reduce, E, F, M, K, S; {{placeholders}} are filled from project.json
ptree/           the package: run, register, parse, llm (cache, caps, retries), quotes, steps,
                 tree, stack, messages (K and S), page, fake (the stand-in model)
page/            template.html, the explorer page
example/         two fictional countries and run_example.sh
data/            created by runs; gitignored (cache, outputs, the page)
```

## Working on it

- Keep it basic: the example run is the test. Run `./example/run_example.sh` after a change and open the page.
- Never commit `.env` or `data/`.
- A prompt placeholder that is not known is left as it is, so a typo shows in the prompt rather than
  silently disappearing. `python3 -c "from ptree import config; print(config.load_prompt('E'))"` prints a
  filled prompt.
