# Agent Economy Monitor

How institutional behavior is changing as work moves from people to AI agents. Measured monthly from public data.

**Data through 2026-11.** Collected 2026-12-23.

## What is changing

| Measure | A year ago | Now | Result |
|---|---|---|---|
| **Agent work**: Code changes on public GitHub opened by six known AI agents | 1.88% | 0.51% | **falling** |
| **Adoption**: New projects tagged MCP, A2A or x402, compared with OpenAPI and GraphQL | 65.78% | 84.58% | **rising** |
| **Research**: Computer science papers on arXiv about AI agents | n/a | n/a | **not enough data** |
| **Jobs**: Hacker News job posts that mention AI agents, agentic work or MCP | 10.93% | 18.27% | **rising** |

Each figure averages three months (2026-09 to 2026-11, and the same months a year earlier). "Rising" means at least 1.25 times higher, with every recent month above every month in the earlier period. "Falling" is the reverse.

## Who does the agent work

| Agent | A year ago | Now |
|---|---|---|
| Devin | 11,287 (3%) | 144,644 (33%) |
| GitHub Copilot | 375,852 (83%) | 134,533 (31%) |
| Cursor | 370 (0%) | 85,338 (20%) |
| Claude | 532 (0%) | 45,531 (11%) |
| Google Jules | 62,573 (14%) | 23,258 (5%) |
| OpenAI Codex | 0 (0%) | 1 (0%) |

## Who writes the rules

Share of code changes to each standard, last 12 months.

| Standard | Changes | Largest identified companies | Company unknown |
|---|---|---|---|
| A2A | 234 | Google 34%, Microsoft / GitHub 4%, Amazon 2% | 26% |
| MCP | 2,143 | Anthropic 49%, Microsoft / GitHub 9%, Amazon 4% | 17% |
| x402 | 1,192 | Coinbase 6%, Amazon 0% | 76% |

## Trends

```mermaid
xychart-beta
  title "Agent work"
  x-axis ["25-01", "25-02", "25-03", "25-04", "25-05", "25-06", "25-07", "25-08", "25-09", "25-10", "25-11", "25-12", "26-01", "26-02", "26-03", "26-04", "26-05", "26-06", "26-07", "26-08", "26-09", "26-10", "26-11"]
  y-axis "percent" 0 --> 3.64
  line [0.05, 0.06, 0.06, 0.09, 0.18, 0.28, 0.70, 1.18, 1.40, 1.70, 2.55, 3.05, 3.31, 2.60, 2.75, 2.22, 1.51, 0.94, 0.87, 0.81, 0.71, 0.51, 0.32]
```

```mermaid
xychart-beta
  title "Adoption"
  x-axis ["25-01", "25-02", "25-03", "25-04", "25-05", "25-06", "25-07", "25-08", "25-09", "25-10", "25-11", "25-12", "26-01", "26-02", "26-03", "26-04", "26-05", "26-06", "26-07", "26-08", "26-09", "26-10", "26-11"]
  y-axis "percent" 0 --> 94.20
  line [26.61, 34.52, 67.48, 77.19, 67.94, 72.66, 68.52, 66.46, 65.59, 65.67, 66.07, 66.08, 72.00, 79.71, 77.45, 80.71, 61.25, 58.17, 75.84, 74.73, 82.99, 85.64, 85.12]
```

```mermaid
xychart-beta
  title "Jobs"
  x-axis ["25-01", "25-02", "25-03", "25-04", "25-05", "25-06", "25-07", "25-08", "25-09", "25-10", "25-11", "25-12", "26-01", "26-02", "26-03", "26-04", "26-05", "26-06", "26-07", "26-08", "26-09", "26-10", "26-11"]
  y-axis "percent" 0 --> 20.93
  line [5.07, 4.81, 6.52, 7.89, 7.36, 9.27, 10.70, 12.13, 9.06, 10.65, 13.08, 9.60, 13.04, 11.49, 13.14, 16.10, 15.29, 15.48, 13.44, 13.82, 18.03, 19.03, 17.75]
```

## Data warnings

- agent_work: GitHub Copilot jumped from 23 (2025-04) to 4,954 (2025-05); cause not checked
- agent_work: GitHub Copilot jumped from 4,954 (2025-05) to 13,223 (2025-06); cause not checked
- agent_work: GitHub Copilot jumped from 13,223 (2025-06) to 36,690 (2025-07); cause not checked
- agent_work: Google Jules jumped from 178 (2025-06) to 1,783 (2025-07); cause not checked
- agent_work: Cursor jumped from 67 (2025-06) to 3,257 (2025-07); cause not checked
- agent_work: Google Jules jumped from 1,783 (2025-07) to 13,408 (2025-08); cause not checked
- agent_work: Cursor jumped from 3,257 (2025-07) to 12 (2025-08); cause not checked
- agent_work: Google Jules jumped from 95,580 (2026-01) to 4,807 (2026-02); cause not checked
- agent_work: Cursor jumped from 640 (2026-02) to 3,190 (2026-03); cause not checked
- agent_work: Cursor jumped from 3,635 (2026-04) to 12,150 (2026-05); cause not checked
- agent_work: GitHub Copilot jumped from 58,556 (2026-10) to 18,585 (2026-11); cause not checked
- agent_work: Google Jules jumped from 10,180 (2026-10) to 3,428 (2026-11); cause not checked
- adoption: openapi jumped from 624 (2026-04) to 1,980 (2026-05); cause not checked
- adoption: openapi jumped from 2,372 (2026-06) to 783 (2026-07); cause not checked
- research: no data for 2025-01, 2025-02, 2025-03, 2025-04, 2025-05, 2025-06, 2025-07, 2025-08, 2025-09, 2025-10, 2025-11, 2025-12, 2026-01, 2026-02, 2026-03, 2026-04, 2026-05, 2026-06, 2026-07, 2026-08, 2026-09, 2026-10, 2026-11
- research: collection failed (source unavailable: https://export.arxiv.org/api/query?max_results=0&search_query=cat%3Acs.%2A%20AND)

## Limits

- Agent work is a minimum: work submitted under a person's account is not visible.
- Tags show what projects claim, not what they use.
- Company is taken from public profiles and email domains, so it is incomplete.
- Hacker News represents technology jobs, not the whole job market.
- These measures show change. They do not prove its cause or measure the whole economy.

## How it works

GitHub Actions runs [monitor.py](monitor.py) on the 3rd of each month. It collects the data, checks it, applies the fixed rules above and rewrites this page. [config.json](config.json) sets what is measured. All counts are in [data/monthly.json](data/monthly.json).

Earlier project material is in [archive/](archive/).
