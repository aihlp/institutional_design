"""Collect, validate, calculate and publish the agent economy monitor. Standard library only."""
import concurrent.futures as cf
import datetime as dt
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CFG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
DATA = ROOT / "data" / "monthly.json"


def fetch(url, body=None, headers=None, tries=6):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, json.dumps(body).encode() if body else None,
                                         {"User-Agent": "research-monitor", **(headers or {})})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("utf-8")
        except Exception as e:
            print(f"retry {i + 1} {url[:60]}: {e}", flush=True)
            time.sleep(8 * (i + 1))
    raise RuntimeError(f"source unavailable: {url[:80]}")


def graphql(query):
    for i in range(5):
        r = json.loads(fetch("https://api.github.com/graphql", {"query": query},
                             {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"]}))
        if r.get("data") and not r.get("errors"):
            return r["data"]
        print("graphql:", str(r.get("errors"))[:200], flush=True)
        time.sleep(10 * (i + 1))
    raise RuntimeError("GitHub query failed")


def months():
    y, m = map(int, CFG["start"].split("-"))
    today, out = dt.date.today(), []
    while (y, m) < (today.year, today.month):
        out.append(f"{y}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def span(month):
    y, m = map(int, month.split("-"))
    nxt = dt.date(y + (m == 12), m % 12 + 1, 1)
    return f"{month}-01", str(nxt - dt.timedelta(days=1))


def counts(queries, kind):
    field = "issueCount" if kind == "ISSUE" else "repositoryCount"
    out = []
    for i in range(0, len(queries), 8):
        part = queries[i:i + 8]
        d = graphql("{" + " ".join(f"q{j}: search(type:{kind}, query:{json.dumps(q)}) {{ {field} }}"
                                   for j, q in enumerate(part)) + "}")
        out += [d[f"q{j}"][field] for j in range(len(part))]
    return out


def table(ms, names, query, kind):
    flat = counts([query(n, *span(m)) for m in ms for n in names], kind)
    return {m: dict(zip(names, flat[i * len(names):(i + 1) * len(names)])) for i, m in enumerate(ms)}


def agent_work(ms):
    ids = {"all": "", **{k: f"author:app/{v} " for k, v in CFG["agents"].items()}}
    return table(ms, list(ids), lambda n, a, b: f"is:pr is:public {ids[n]}created:{a}..{b}", "ISSUE")


def adoption(ms):
    return table(ms, CFG["agent_topics"] + CFG["regular_topics"],
                 lambda t, a, b: f"topic:{t} created:{a}..{b}", "REPOSITORY")


def company(author):
    user = author.get("user") or {}
    text = (user.get("company") or "").lower() + " " + (author.get("email") or "").split("@")[-1].lower()
    if "noreply" in text:
        text = text.replace("users.noreply.github.com", "")
    for name, keys in CFG["companies"].items():
        if any(re.search(rf"\b{k}\b", text) for k in keys):
            return name
    return "Other company" if (user.get("company") or "").strip() else "Unknown"


def standards(ms):
    out = {}
    for name, repo in CFG["standards"].items():
        owner, project = repo.split("/")
        found, cursor = {m: Counter() for m in ms}, None
        while True:
            after = f', after:"{cursor}"' if cursor else ""
            d = graphql(f"""{{ repository(owner:"{owner}", name:"{project}") {{ defaultBranchRef {{ target {{ ... on Commit {{
              history(first:100, since:"{ms[0]}-01T00:00:00Z"{after}) {{ pageInfo {{ hasNextPage endCursor }}
              nodes {{ committedDate author {{ email user {{ login company }} }} }} }} }} }} }} }} }}""")
            h = d["repository"]["defaultBranchRef"]["target"]["history"]
            for c in h["nodes"]:
                login = ((c["author"].get("user") or {}).get("login") or "")
                if c["committedDate"][:7] in found and not login.endswith("[bot]"):
                    found[c["committedDate"][:7]][company(c["author"])] += 1
            if not h["pageInfo"]["hasNextPage"]:
                break
            cursor = h["pageInfo"]["endCursor"]
        out[name] = {m: dict(sorted(v.items())) for m, v in found.items()}
    return {m: {n: out[n][m] for n in out} for m in ms}


def arxiv(query):
    url = "https://export.arxiv.org/api/query?max_results=0&search_query=" + urllib.parse.quote(query)
    text = fetch(url)
    time.sleep(3)
    return int(re.search(r"totalResults[^>]*>(\d+)<", text).group(1))


def research(ms):
    phrases = " OR ".join(f'abs:"{p}"' for p in CFG["research_phrases"])
    out = {}
    for m in ms:
        a, b = (x.replace("-", "") for x in span(m))
        when = f"submittedDate:[{a}0000 TO {b}2359]"
        out[m] = {"all": arxiv(f"cat:cs.* AND {when}"), "agents": arxiv(f"cat:cs.* AND ({phrases}) AND {when}")}
    return out


def jobs(ms):
    pattern, out = re.compile(CFG["job_pattern"], re.I), {}
    for m in ms:
        title = dt.date(*map(int, m.split("-")), 1).strftime("Ask HN: Who is hiring? (%B %Y)")
        q = urllib.parse.urlencode({"tags": "story,author_whoishiring", "query": title})
        hits = json.loads(fetch("https://hn.algolia.com/api/v1/search?" + q))["hits"]
        story = next((h for h in hits if h["title"] == title), None)
        if story:
            item = json.loads(fetch(f"https://hn.algolia.com/api/v1/items/{story['objectID']}"))
            posts = [html.unescape(re.sub("<[^>]+>", " ", c["text"])) for c in item["children"] if c.get("text")]
            out[m] = {"all": len(posts), "agents": sum(bool(pattern.search(p)) for p in posts)}
    return out


def measures(d):
    """Four shares: the agent part of a larger total, in percent."""
    def share(part, whole):
        return round(100 * part / whole, 3) if whole else None
    out = {k: {} for k in ("work", "adoption", "research", "jobs")}
    for m in d["months"]:
        w, a = d["agent_work"].get(m), d["adoption"].get(m)
        if w:
            out["work"][m] = share(sum(v for k, v in w.items() if k != "all"), w["all"])
        if a:
            new = sum(a[t] for t in CFG["agent_topics"])
            out["adoption"][m] = share(new, new + sum(a[t] for t in CFG["regular_topics"]))
        for k in ("research", "jobs"):
            if d[k].get(m):
                out[k][m] = share(d[k][m]["agents"], d[k][m]["all"])
    return out


def verdict(series, ms):
    """Compare the last three months with the same three months one year earlier."""
    last, base = [series.get(m) for m in ms[-3:]], [series.get(m) for m in ms[-15:-12]]
    if len(base) < 3 or None in last + base:
        return "not enough data", None, None
    now, before, r = sum(last) / 3, sum(base) / 3, CFG["change_ratio"]
    if now >= before * r and min(last) > max(base):
        return "rising", before, now
    if now * r <= before and max(last) < min(base):
        return "falling", before, now
    return "no clear change", before, now


def warnings(d):
    out = []
    for name in ("agent_work", "adoption", "research", "jobs"):
        missing = [m for m in d["months"] if m not in d[name]]
        if missing:
            out.append(f"{name}: no data for {', '.join(missing)}")
        rows = [(m, d[name][m]) for m in d["months"] if m in d[name]]
        for (m0, a), (m1, b) in zip(rows, rows[1:]):
            for k in a:
                if max(a[k], b[k]) >= 1000 and (b[k] < a[k] * 0.4 or b[k] > a[k] * 2.5):
                    out.append(f"{name}: {k} jumped from {a[k]:,} ({m0}) to {b[k]:,} ({m1}); cause not checked")
    return out + d["failed"]


def collect():
    ms, jobs_ = months(), {"agent_work": agent_work, "adoption": adoption, "standards": standards,
                          "research": research, "jobs": jobs}
    d = {"collected": str(dt.date.today()), "months": ms, "failed": []}
    with cf.ThreadPoolExecutor(5) as pool:
        futures = {n: pool.submit(f, ms) for n, f in jobs_.items()}
        for n, f in futures.items():
            try:
                d[n] = f.result()
            except Exception as e:
                d[n] = {}
                d["failed"].append(f"{n}: collection failed ({e})")
    return d


def chart(title, series, ms):
    pts = [(m, series[m]) for m in ms if series.get(m) is not None]
    labels = ", ".join(f'"{m[2:]}"' for m, _ in pts)
    top = max(v for _, v in pts) * 1.1 or 1
    return (f'```mermaid\nxychart-beta\n  title "{title}"\n  x-axis [{labels}]\n'
            f'  y-axis "percent" 0 --> {top:.2f}\n  line [{", ".join(f"{v:.2f}" for _, v in pts)}]\n```')


NAMES = {"work": ("Agent work", "Code changes on public GitHub opened by six known AI agents"),
         "adoption": ("Adoption", "New projects tagged MCP, A2A or x402, compared with OpenAPI and GraphQL"),
         "research": ("Research", "Computer science papers on arXiv about AI agents"),
         "jobs": ("Jobs", "Hacker News job posts that mention AI agents, agentic work or MCP")}


def report(d):
    ms, shares = d["months"], measures(d)
    lines = ["# Agent Economy Monitor", "",
             "How institutional behavior is changing as work moves from people to AI agents. "
             "Measured monthly from public data.", "",
             f"**Data through {ms[-1]}.** Collected {d['collected']}.", "",
             "## What is changing", "", "| Measure | A year ago | Now | Result |", "|---|---|---|---|"]
    for k, (name, what) in NAMES.items():
        v, before, now = verdict(shares[k], ms)
        cells = ("n/a", "n/a") if now is None else (f"{before:.2f}%", f"{now:.2f}%")
        lines.append(f"| **{name}**: {what} | {cells[0]} | {cells[1]} | **{v}** |")
    lines += ["", f"Each figure averages three months ({ms[-3]} to {ms[-1]}, and the same months a year earlier). "
              f"\"Rising\" means at least {CFG['change_ratio']} times higher, with every recent month above "
              "every month in the earlier period. \"Falling\" is the reverse.", ""]
    if d["agent_work"]:
        lines += ["## Who does the agent work", "", "| Agent | A year ago | Now |", "|---|---|---|"]
        tot = {p: Counter() for p in ("then", "now")}
        for p, part in (("then", ms[-15:-12]), ("now", ms[-3:])):
            for m in part:
                tot[p].update({k: v for k, v in d["agent_work"][m].items() if k != "all"})
        for a in sorted(CFG["agents"], key=lambda a: -tot["now"][a]):
            lines.append(f"| {a} | " + " | ".join(
                f"{tot[p][a]:,} ({100 * tot[p][a] / max(1, sum(tot[p].values())):.0f}%)" for p in ("then", "now")) + " |")
        lines.append("")
    if d["standards"]:
        lines += ["## Who writes the rules", "", "Share of code changes to each standard, last 12 months.", "",
                  "| Standard | Changes | Largest identified companies | Company unknown |", "|---|---|---|---|"]
        for s in CFG["standards"]:
            c = Counter()
            for m in ms[-12:]:
                c.update(d["standards"][m][s])
            n = sum(c.values()) or 1
            top = [f"{k} {100 * v / n:.0f}%" for k, v in c.most_common() if k not in ("Unknown", "Other company")][:3]
            lines.append(f"| {s} | {sum(c.values()):,} | {', '.join(top) or 'none identified'} | {100 * c['Unknown'] / n:.0f}% |")
        lines.append("")
    lines += ["## Trends", ""]
    for k, (name, _) in NAMES.items():
        if any(v is not None for v in shares[k].values()):
            lines += [chart(name, shares[k], ms), ""]
    lines += ["## Data warnings", ""] + ([f"- {w}" for w in warnings(d)] or ["None."])
    lines += ["", "## Limits", "",
              "- Agent work is a minimum: work submitted under a person's account is not visible.",
              "- Tags show what projects claim, not what they use.",
              "- Company is taken from public profiles and email domains, so it is incomplete.",
              "- Hacker News represents technology jobs, not the whole job market.",
              "- These measures show change. They do not prove its cause or measure the whole economy.", "",
              "## How it works", "",
              "GitHub Actions runs [monitor.py](monitor.py) on the 3rd of each month. It collects the data, checks it, "
              "applies the fixed rules above and rewrites this page. [config.json](config.json) sets what is measured. "
              "All counts are in [data/monthly.json](data/monthly.json).", "",
              "Earlier project material is in [archive/](archive/).", ""]
    return "\n".join(lines)


def main():
    if "--report-only" in sys.argv:
        d = json.loads(DATA.read_text(encoding="utf-8"))
    else:
        d = collect()
        DATA.parent.mkdir(exist_ok=True)
        DATA.write_text(json.dumps(d, indent=1) + "\n", encoding="utf-8")
    text = report(d)
    if "--check" in sys.argv:
        if text != (ROOT / "README.md").read_text(encoding="utf-8"):
            raise SystemExit("README.md does not match the stored data")
        print("Report reproduced exactly from the stored data")
        return
    (ROOT / "README.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
