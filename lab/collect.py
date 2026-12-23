"""Collect missing months for an entry from the GitHub API: python lab/collect.py review"""
import concurrent.futures as cf
import csv
import datetime as dt
import json
import os
import random
import sys
import time
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLASSES = ["human_by_human", "human_by_agent", "human_by_both", "agent_by_human", "agent_by_agent", "agent_by_both"]


def graphql(query):
    for i in range(7):
        try:
            req = urllib.request.Request("https://api.github.com/graphql", json.dumps({"query": query}).encode(),
                                         {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]})
            with urllib.request.urlopen(req, timeout=60) as r:
                body = json.load(r)
            if body.get("data") and not body.get("errors"):
                return body["data"]
            print("retry:", str(body.get("errors"))[:150], flush=True)
        except Exception as e:
            print("retry:", e, flush=True)
        time.sleep(5 * (i + 1))
    raise SystemExit("GitHub API failed. Nothing was saved.")


def classify(pr, q, other_bots):
    """Who wrote it and who reviewed it within the follow-up period. None if the actors are not covered."""
    author = pr.get("author")
    if not author:
        return None
    if author["__typename"] == "User":
        writer = "human"
    elif author["login"] in q["agent_authors"]:
        writer = "agent"
    else:
        return None
    limit = dt.datetime.fromisoformat(pr["createdAt"]) + dt.timedelta(days=q["follow_up_days"])
    kinds = set()
    for r in pr["reviews"]["nodes"]:
        who = r["author"]
        if not who or who["login"] == author["login"] or not r["submittedAt"] \
                or dt.datetime.fromisoformat(r["submittedAt"]) > limit:
            continue
        if who["__typename"] == "User":
            kinds.add("human")
        elif who["login"] in q["agent_reviewers"]:
            kinds.add("agent")
        else:
            other_bots[who["login"]] += 1
    if not kinds:
        return None
    return f"{writer}_by_{'both' if len(kinds) == 2 else kinds.pop()}"


def month_sample(month, q):
    start = dt.datetime.fromisoformat(month + "-01T00:00:00+00:00")
    end = (start + dt.timedelta(days=32)).replace(day=1)
    rng = random.Random(f"{q['seed']}:{month}")
    slots = rng.sample(range(int((end - start).total_seconds()) // q["seconds_per_sample"]), q["samples_per_month"])
    rows, bots, cut = [], Counter(), 0
    for i in range(0, len(slots), 4):
        parts = []
        for j, slot in enumerate(slots[i:i + 4]):
            a = start + dt.timedelta(seconds=slot * q["seconds_per_sample"])
            b = a + dt.timedelta(seconds=q["seconds_per_sample"] - 1)
            text = f"{q['search']} created:{a:%Y-%m-%dT%H:%M:%SZ}..{b:%Y-%m-%dT%H:%M:%SZ}"
            parts.append(f'q{j}: search(type:ISSUE, first:20, query:{json.dumps(text)}) {{ issueCount nodes {{ ... on PullRequest {{ '
                         "number createdAt repository { nameWithOwner } author { __typename login } "
                         "reviews(first:20) { nodes { submittedAt author { __typename login } } } } } }")
        for found in graphql("{" + " ".join(parts) + "}").values():
            cut += max(0, found["issueCount"] - 20)
            for pr in found["nodes"]:
                kind = classify(pr, q, bots) if pr else None
                if kind:
                    rows.append([month, pr["repository"]["nameWithOwner"], pr["number"], kind])
    print(f"{month}: {len(rows)} classified, {cut} beyond the page limit, other bots {bots.most_common(5)}", flush=True)
    return sorted(rows)


def main():
    folder = ROOT / "evidence" / sys.argv[1]
    q = json.loads((folder / "query.json").read_text(encoding="utf-8"))
    path = folder / "sample.csv"
    rows = list(csv.reader(path.open(encoding="utf-8")))[1:] if path.exists() else []
    have = {r[0] for r in rows}
    today = dt.datetime.now(dt.timezone.utc)
    month, wanted = dt.datetime.fromisoformat(q["first_month"] + "-01T00:00:00+00:00"), []
    while (following := (month + dt.timedelta(days=32)).replace(day=1)) + dt.timedelta(days=q["follow_up_days"]) <= today:
        if f"{month:%Y-%m}" not in have:
            wanted.append(f"{month:%Y-%m}")
        month = following
    with cf.ThreadPoolExecutor(4) as pool:
        for part in pool.map(lambda m: month_sample(m, q), wanted):
            rows += part
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["month", "repository", "pull_request", "class"])
        w.writerows(sorted(rows, key=lambda r: (r[0], r[1], int(r[2]))))
    print(f"{len(wanted)} months added")


if __name__ == "__main__":
    main()
