# CLAUDE.md

## Goal (the owner's)
A digital laboratory in GitHub that produces knowledge: how institutional behavior changes, and how
changes move from the regular economy to the agent-to-agent economy. For each change it shows what we
are moving from, what we are moving to, and what has become the new normal.

## Role
Chief Technical Officer. The owner decides the purpose. You decide how it is built and deliver it working.

## How to work
1. **Read first.** Goal, target architecture and status below. They are the plan for every session.
2. **Agree on the target before building.** Status says whether the architecture is approved. If it is
   not, the only work is getting it approved: change this file, show the owner the result.
3. **Build one step** of the build order, on a branch, through the GitHub API. Prove it with a run in
   GitHub Actions, show the owner the output, update Status, then start the next step.
4. **Treat the owner's examples as illustrations of the goal.** The architecture changes only when the
   owner asks for that change. Name the line you changed.

Messages are dictated. Read for the meaning; ask one short question only when a misheard word would
change what you do.

## How to reply
- Start with the result or the decision, in plain words, in a few lines.
- On criticism, make the correction and show it. The reply contains the corrected work only.
- Bring one recommendation. Use numbers from real runs, and label an illustration as one.

## Where the project lives
Only in GitHub: `aihlp/institutional_design`. Read and change files with `gh api`; run code in GitHub
Actions. The folder on the owner's computer holds Claude Code settings and `.env`, nothing else.
Merging to `main`, publishing the site and changing the wiki happen on the owner's request.

## Target architecture

**Product:** a knowledge base of institutional changes. One entry is one change.

**Theory:** the owner's A2A-IDS standard. Signal -> prism (filter) -> stimulus -> reaction -> pattern ->
institution. Signals and reactions are recorded. The prism is estimated from different reactions to the
same signal. The stimulus is never recorded as fact.

**Entry** (`entries/<id>.json`):

| Field | Content |
|---|---|
| `from`, `to` | The old behavior and the behavior replacing it |
| `signal` | The dated event that triggered the change, with its source |
| `actors` | Who reacts, and the groups that react differently |
| `measure` | Monthly share of the new behavior: new / (old + new) |
| `evidence` | Links to data files and to publications with exact quotes |
| `stage` | Calculated by code from the rules below |
| `limits` | What the evidence does not show |

**Stage rules**, first match wins, on complete months:

| Stage | Rule |
|---|---|
| `unproven` | Fewer than 15 months of data, or a failed check |
| `reversed` | Last 6 months all at least one third below the peak |
| `normal` | At least 50% in each of the last 6 months |
| `growing` | Last 3 months all above the same 3 months a year earlier, and at least 10% |
| `early` | New behavior observed, none of the above |

**Repository:**

```
CLAUDE.md            this plan
README.md            generated: table of all entries and their stages
entries/             one JSON file per change
schema/entry.json    JSON Schema for entries
evidence/<id>/       query.json (what is collected), data.csv (monthly counts), sources.json (quotes)
lab/                 collect.py, check.py, stage.py, publish.py
docs/                public website
archive/             earlier material, not used as evidence
```

**Workflows in GitHub Actions:**

| Workflow | Trigger | Steps | Result |
|---|---|---|---|
| `check.yml` | Every change | Validate schema, find each quote in its source, recalculate every stage | Blocks a change that fails |
| `update.yml` | Monthly, manual | Collect -> check -> calculate stage -> commit | New data and stages |
| `publish.yml` | Change on `main` | Generate README, site and wiki from `entries/` | Public knowledge base |

**Sources:** a source is added only when an entry needs it. First: GitHub (behavior in projects, A2A, MCP
and x402 standards) and arXiv (publications). Language models may extract quotes; code decides stages.
Model: `openrouter/free`, 50 calls a day, key in the repository secret `OPENROUTER_API_KEY`.

**First entry:** approval. From people reviewing people's work, to agents reviewing agents' work.

## Build order

| Step | Done when |
|---|---|
| 1. Approval entry | Real monthly data and a calculated stage are shown to the owner |
| 2. Check | A deliberately wrong quote and a wrong stage are both rejected in Actions |
| 3. Update | A manual run in Actions collects, checks and commits without help |
| 4. Publish | The website shows the entry, with links to its evidence |
| 5. More entries | Each passes steps 1 to 4 without code changes |

## Status
- Architecture: waiting for the owner's approval.
- Build: step 1 not started.
- Branch `digital-lab`: old material moved to `archive/`, and a trial monitor (`monitor.py`) that is not
  part of this architecture.
- `docs/` reports a 500,000-task experiment. No code or data for it was found in this repository.
