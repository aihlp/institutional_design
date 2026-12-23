# Institutional Design Lab — Target Architecture (v2)

Everything runs inside GitHub. No external server, no external DB, no paid
API. `openrouter/free` only. Budget: 50 LLM calls/day. No human review gate.

## 1. Data layer — truth is structured, not prose

Replacing scattered Markdown-as-database with one machine-queryable file per
registry, each a JSON Lines file (one JSON object per line → still git-diffable,
but actually parseable):

```
ontology/
  data/
    sources.jsonl        # {id, title, url, doi, license, status, fetched_at}
    definitions.jsonl    # {id, term, text, source_id, status}
    entities.jsonl       # {id, name, type, source_id}
    hypotheses.jsonl      # {id, claim, method, source_id, status, test_id}
    tests.jsonl           # {id, hypothesis_id, method, data_ref, result, run_at}
  schemas/                # JSON Schema per file above — validated in CI
  index.json              # generated: id -> {file, line, status} for O(1) lookup
  .state/
    call_budget.json      # {date: "2026-12-23", calls_used: 7}  — read/incremented once per run
```

Markdown (`wiki/`, `docs/`) is **always generated from this**, never hand-edited.
This is the actual fix for "what's in files vs wiki vs other sources": JSON
under `ontology/data/` is the only writable truth; everything else is a view.

## 2. Interaction layer — make it actually reachable

- `infrastructure/query.py` — a CLI (`query.py hypotheses --status=supported`,
  `query.py terms --search=institution`) over `index.json` + the JSONL files.
  This is the missing "proper output" surface — scripts and the output-drafting
  step both call this instead of grepping Markdown.
- `index.json` + a small static search page get published to GitHub Pages
  (`docs/explore/`) alongside the article output — a real searchable dictionary,
  not just prose to read top-to-bottom.
- Wiki stays the human-browsing view, regenerated from the same JSONL files by
  `infrastructure/wiki_tools/sync_wiki.py`.

## 3. Automation layer — one real pipeline, not four hopeful ones

**One** scheduled workflow, one job, sequential steps, single checkout,
single commit — using GitHub Actions the way it's actually designed to chain
work, not cross-workflow file-watching:

```yaml
# .github/workflows/research-cycle.yml
on:
  schedule: [{cron: "0 6 * * *"}]
  workflow_dispatch:
concurrency:
  group: research-cycle
  cancel-in-progress: false   # never run two cycles over each other
jobs:
  cycle:
    runs-on: ubuntu-latest
    steps:
      - checkout
      - discover_sources.py      # free APIs, no LLM call, appends candidates
      - validate.py               # JSON Schema check — the quality gate, no human needed
      - extract_knowledge.py      # LLM calls via openrouter/free, stops at budget
      - run_tests.py              # pure computation, flips hypothesis status
      - sync_wiki.py               # regenerate wiki/ from ontology/data/
      - generate_output.py        # drafts docs/ article if enough settled hypotheses
      - build_index.py            # rebuilds index.json + docs/explore/
      - commit & push (git pull --rebase guard, single commit)
```

Branch protection on `main` requires the `validate.py` schema check to pass —
that's the automated quality gate replacing human review. `deploy-pages.yml`
(already in repo) picks up the `docs/` commit and publishes.

## 4. Call budget mechanics

`call_budget.json` is read at the start of `extract_knowledge.py`, reset if
`date` != today, incremented on every `openrouter/free` call, written back
before the single end-of-run commit. `extract_knowledge.py` stops picking up
new candidates once `calls_used` hits 50, leaving the rest for tomorrow's run
— no Variable, no race, no external counter service.

## 5. GitHub free-tier constraints (verified, not assumed)

- **Actions minutes**: unlimited/free on this public repo with standard
  runners. Compute is not a limiting factor — only the 50 LLM-calls/day
  budget is.
- **Repo size**: no hard cap, but stay well under GitHub's ~10 GB guidance;
  50 MB/file triggers a warning, 100 MB/file is a hard block.
- **GitHub Pages**: free on public repos (already in use for `docs/`).
- **`GITHUB_TOKEN`**: 1,000 API requests/hour/repo — not a constraint for
  git pushes or the occasional label/API call.
- **Git LFS**: only ~1 GB free — deliberately not used.

**Consequence for the data layer**: `extract_knowledge.py` fetches a
source's text in-memory for the single extraction call and discards it —
raw article text is never written to disk or committed. `sources.jsonl`
holds only URL/DOI/license/title metadata. This keeps the repo
text-only and small by construction, avoids Git LFS entirely, and keeps
every file far under the 50 MB warning threshold.

## 6. Out of scope now

BotCore-based Wiki publishing layer — deferred, next phase.

## 7. The operationalizability gate (fixes the core flaw)

Most literature-derived claims are qualitative and cannot be tested against
anything this repo has — the only real test data is `datasets/registry/`
(Reddit/Wikipedia/GitHub/finance traces) via `core/metrics_engine.py` /
`clustering_engine.py`. Without a gate, hypotheses either rot forever at
`untested` or get a faked test against unrelated data. So:

- `hypotheses.jsonl` gains a required field `operationalizable: bool` +
  `metric_ref` (which existing metric/dataset it maps to, or null).
- The extraction step sets this via the same LLM call: can this claim be
  mapped to a measurable quantity this lab already computes? If no metric
  exists, `operationalizable: false`, `status: not_operationalizable` —
  an honest terminal state, not a stall.
- `run_tests.py` only ever touches `operationalizable: true` hypotheses.
  This is what keeps "hypothesis proved/tested" real instead of theater.

## 8. Source discovery scope for the A2A economy specifically

Academic APIs (arXiv/Semantic Scholar/Crossref) under-cover this topic —
its primary sources are protocol specs and implementation repos, not
journal papers. `discover_sources.py` targets three source types:
1. arXiv API (cs.MA, cs.AI categories) — academic.
2. GitHub REST search API (free, 1,000 req/hr via `GITHUB_TOKEN`) — for
   protocol spec repos (A2A, MCP, x402) and their release notes/CHANGELOGs.
3. A fixed curated RSS/URL list (Google A2A blog, Anthropic MCP docs,
   IETF drafts) — because the newest primary sources often predate any
   index.

## 9. Definition of Done — measurable, not a checklist of intentions

| # | Criterion | How verified |
|---|---|---|
| 1 | `ontology/data/*.jsonl` + schemas exist, non-empty | file exists, schema validates |
| 2 | Every hypothesis has `operationalizable` set — no hypothesis stuck unclassified | `query.py hypotheses --status=unclassified` returns 0 |
| 3 | At least 1 hypothesis reaches `supported`/`refuted` via a *real* metric run, not a placeholder | `tests.jsonl` entry has `data_ref` pointing at an actual `datasets/` run output |
| 4 | At least 1 article in `docs/` is generated *only* from `supported`/`refuted` entries | diff shows `generate_output.py` input was the registry, not free text |
| 5 | `research-cycle.yml` completes end-to-end unattended once, under budget | Actions run log, `calls_used <= 50` |
| 6 | Repo stays text-only, no file >50 MB, no Git LFS dependency added | `git ls-files` size check in CI |
| 7 | Wiki pages match `ontology/data/` content exactly (no drift) | `sync_wiki.py --check` exits 0 |

**Honest current status: 0 of 7 met.** Everything above section 9 is design;
nothing but the single proof LLM call and this document exists yet. No
further architecture revision until criterion 1 is actually built — the next
message from me should be code, not more document edits.

## 10. Build order

1. JSON Schemas + the four `.jsonl` files, seeded from the real paper already
   in `inbox/`.
2. `query.py`, `build_index.py`.
3. `sync_wiki.py`, `generate_output.py`.
4. `discover_sources.py`, `extract_knowledge.py` (extends existing
   `process_and_update.py` extraction call), `run_tests.py`, `validate.py`.
5. `research-cycle.yml` (replaces `knowledge.yml`'s role), branch protection
   requiring the validate check.
6. One live scheduled-equivalent run (`workflow_dispatch`), committed, as proof.
