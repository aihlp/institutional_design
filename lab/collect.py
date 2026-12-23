"""Collect one study window from the GitHub API.

Usage: python -m lab.collect S001 2026-11-02
No account names of humans are stored.
"""
import csv
import os
import random
import sys
import time
from datetime import datetime, timedelta, timezone

import requests

from lab.common import STUDIES, read_json

FIELDS = ["window", "repo", "number", "group", "agent", "created_at", "outcome", "agent_reviewed"]
PR = """... on PullRequest { number createdAt mergedAt closedAt
  author { __typename login } repository { nameWithOwner isFork }
  reviews(first: 20) { nodes { submittedAt author { __typename login } } } }"""


def when(text):
    return datetime.fromisoformat(text.replace("Z", "+00:00"))


def outcome(pr, follow_up_days):
    """State of a pull request a fixed time after creation, so that old and new ones are comparable."""
    created = when(pr["createdAt"])
    limit = created + timedelta(days=follow_up_days)
    if pr["mergedAt"] and when(pr["mergedAt"]) <= limit:
        return "merged_fast" if when(pr["mergedAt"]) <= created + timedelta(days=1) else "merged_slow"
    if pr["closedAt"] and not pr["mergedAt"] and when(pr["closedAt"]) <= limit:
        return "rejected"
    return "open"


def agent_reviewed(pr, protocol):
    limit = when(pr["createdAt"]) + timedelta(days=protocol["follow_up_days"])
    skip = set(protocol["ignored_reviewers"]) | {pr["author"]["login"]}
    return any(r["author"] and r["author"]["__typename"] == "Bot" and r["author"]["login"] not in skip
               and r["submittedAt"] and when(r["submittedAt"]) <= limit for r in pr["reviews"]["nodes"])


def graphql(query):
    for attempt in range(6):
        try:
            r = requests.post("https://api.github.com/graphql", json={"query": query}, timeout=60,
                              headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}"})
            body = r.json()
            if r.ok and body.get("data") and not body.get("errors"):
                return body["data"]
            message = str(body.get("errors") or body)[:300]
        except (requests.RequestException, ValueError) as e:
            message = str(e)
        print(f"retry {attempt + 1}: {message}", flush=True)
        time.sleep(10 * (attempt + 1))
    raise SystemExit("GitHub API failed repeatedly; no partial data was saved.")


def search(queries, first):
    parts = [f'q{i}: search(type: ISSUE, first: {first}, query: "{q}") {{ nodes {{ {PR} }} }}'
             for i, q in enumerate(queries)]
    data = graphql("query { " + " ".join(parts) + " }")
    return [[n for n in data[f"q{i}"]["nodes"] if n and n.get("author")] for i in range(len(queries))]


def collect(protocol, window):
    start = datetime.fromisoformat(window).replace(tzinfo=timezone.utc)
    end = start + timedelta(days=protocol["window_days"])
    if end + timedelta(days=protocol["follow_up_days"]) > datetime.now(timezone.utc):
        raise SystemExit(f"Window {window} has not completed its follow-up period.")
    rng = random.Random(f"{protocol['seed']}:{window}")
    agents = {}
    for agent in protocol["agents"]:
        for hour in sorted(rng.sample(range(24 * protocol["window_days"]), protocol["hour_slots_per_agent"])):
            a = start + timedelta(hours=hour)
            b = a + timedelta(minutes=59, seconds=59)
            q = f"is:pr is:public author:app/{agent} created:{a:%Y-%m-%dT%H:%M:%SZ}..{b:%Y-%m-%dT%H:%M:%SZ}"
            for pr in search([q], protocol["prs_per_slot"])[0]:
                if not pr["repository"]["isFork"] and pr["author"]["login"] == agent:
                    agents.setdefault(pr["repository"]["nameWithOwner"], {})[pr["number"]] = pr
    repos = sorted(agents)
    rng.shuffle(repos)
    repos = repos[:protocol["max_repos_per_window"]]
    print(f"{window}: {len(agents)} repositories with agent work, {len(repos)} sampled", flush=True)

    last_day = end - timedelta(days=1)
    without = " ".join(f"-author:app/{a}" for a in protocol["agents"] + ["dependabot", "renovate"])
    rows, cap = [], protocol["max_prs_per_group_per_repo"]
    for i in range(0, len(repos), 10):
        batch = repos[i:i + 10]
        found = search([f"is:pr repo:{r} created:{window}..{last_day:%Y-%m-%d} {without}" for r in batch], 20)
        for repo, prs in zip(batch, found):
            humans = sorted((p for p in prs if p["author"]["__typename"] == "User"), key=lambda p: p["number"])
            bots = [agents[repo][n] for n in sorted(agents[repo])]
            if not humans:
                continue
            for group, items in (("agent", bots), ("human", humans)):
                for pr in rng.sample(items, min(cap, len(items))):
                    rows.append({"window": window, "repo": repo, "number": pr["number"], "group": group,
                                 "agent": pr["author"]["login"] if group == "agent" else "",
                                 "created_at": pr["createdAt"],
                                 "outcome": outcome(pr, protocol["follow_up_days"]),
                                 "agent_reviewed": int(agent_reviewed(pr, protocol))})
    return sorted(rows, key=lambda r: (r["repo"], r["group"], r["number"]))


def main():
    study, window = sys.argv[1:3]
    rows = collect(read_json(STUDIES / study / "protocol.json"), window)
    if not rows:
        raise SystemExit("No data found.")
    path = STUDIES / study / "data" / f"{window}.csv"
    path.parent.mkdir(exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"{path.name}: {len(rows)} pull requests from {len({r['repo'] for r in rows})} repositories")


if __name__ == "__main__":
    main()
