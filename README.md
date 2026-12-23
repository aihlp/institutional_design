# Institutional change laboratory

How institutional behavior changes as the regular economy moves toward an agent-to-agent economy. Each entry shows what we are moving from, what we are moving to, and how far the change has gone.

| Institution | From | To | A year ago | Now | Stage |
|---|---|---|---|---|---|
| [Review of work](#review-of-work) | A person's work is reviewed by other people | An AI agent's work is reviewed only by other AI agents | 0.0% | 0.0% | **unproven** |

## Review of work

**From:** A person's work is reviewed by other people  
**To:** An AI agent's work is reviewed only by other AI agents  
**Stage:** unproven  
**Signal:** [Copilot code review now generally available](https://github.blog/changelog/2025-04-04-copilot-code-review-now-generally-available/), 2025-04-04

**Measure:** Reviewed pull requests with an agent author and only agent reviewers, divided by those plus pull requests with a human author and only human reviewers. "Now" is the three months to 2026-11.

```mermaid
xychart-beta
  title "Share of the new behavior, percent"
  x-axis ["25-01", "25-02", "25-03", "25-04", "25-05", "25-06", "25-07", "25-08", "25-09", "25-10", "25-11", "25-12", "26-01", "26-02", "26-03", "26-04", "26-05", "26-06", "26-07", "26-08", "26-09", "26-10", "26-11"]
  y-axis "percent" 0 --> 5.0
  line [0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.4, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
```

**Who reviews whom** (sample of 7,952 reviewed pull requests)

| Author | Reviewers | A year ago | Now |
|---|---|---|---|
| Human | Humans only | 86.4% | 77.4% |
| Human | Agents only | 1.2% | 8.1% |
| Human | Humans and agents | 11.4% | 14.1% |
| Agent | Humans only | 0.8% | 0.4% |
| Agent | Agents only | 0.0% | 0.0% |
| Agent | Humans and agents | 0.1% | 0.1% |

**Publications**

- Supports: "We find that most AI-generated PRs receive no review and, when reviewed, are largely dominated by AI agents rather than humans." [These Aren't the Reviews You're Looking For How Humans Review AI-Generated Pull Requests](https://arxiv.org/abs/2605.02273)
- Caution: "However, these efficiency gains do not translate into better review quality." [From Human-Centric to Agentic Code Review: The Impact of Different Generations of Generative AI Technology on Review Quality](https://arxiv.org/abs/2607.13196)
- Caution: "the direction of these trends flips under different but equally defensible analysis choices" [3100 Opinions on Code Review in an AI World: Building Causal Theory from Practitioner Discourse](https://arxiv.org/abs/2607.07980)

**Limits**

- Covers public software projects on GitHub, not the whole economy.
- Agent work submitted under a person's account counts as human, so the agent share is a minimum.
- Only listed AI agents are recognized. Other bots are left out and counted separately.
- Shows how often the new behavior occurs, not whether it protects quality as well as human review.

Data: [sample](evidence/review/sample.csv), [collection settings](evidence/review/query.json), [result](evidence/review/result.json)

## Stage rules

The first rule that matches decides.

| Stage | Rule |
|---|---|
| unproven | Fewer than 15 consecutive months, fewer than 50 cases in a compared month, or the new behavior seen fewer than 10 times in total |
| reversed | Each of the last 6 months is at least one third below the peak |
| normal | At least 50% in each of the last 6 months |
| growing | At least 10%, each of the last 3 months above the same month a year earlier, difference beyond chance |
| early | The new behavior is observed, but none of the above applies |

## How it works

1. **Update** (16th of each month): GitHub Actions collects the last complete month and recalculates the stages.
2. **Check** (every proposed change): rejects invalid entries, quotes missing from their source, and stages that do not match the data.
3. **Publish** (on request): updates the website and the wiki.

Code is in [lab/](lab/). Material from before December 2026 is in [archive/](archive/) and is not used as evidence.
