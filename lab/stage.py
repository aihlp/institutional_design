"""Calculate every stage from the evidence and write result.json and README.md. Code decides, not opinion."""
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULES = [
    ("unproven", "Fewer than 15 consecutive months, fewer than 50 cases in a compared month, or the new behavior seen fewer than 10 times in total"),
    ("reversed", "Each of the last 6 months is at least one third below the peak"),
    ("normal", "At least 50% in each of the last 6 months"),
    ("growing", "At least 10%, each of the last 3 months above the same month a year earlier, difference beyond chance"),
    ("early", "The new behavior is observed, but none of the above applies"),
]


def series(folder):
    count = defaultdict(Counter)
    with (folder / "sample.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            count[r["month"]][r["class"]] += 1
    return {m: dict(sorted(c.items())) for m, c in sorted(count.items())}


def pair(c):
    return c.get("agent_by_agent", 0), c.get("human_by_human", 0)


def pooled(cs):
    new, old = (sum(x) for x in zip(*map(pair, cs)))
    n = new + old
    return new / n if n else 0.0, n


def consecutive(months):
    n = [int(m[:4]) * 12 + int(m[5:]) for m in months]
    return all(b - a == 1 for a, b in zip(n, n[1:]))


def stage(data):
    months = list(data)
    rows = [data[m] for m in months]
    if len(rows) < 15 or not consecutive(months) or sum(pair(c)[0] for c in rows) < 10:
        return "unproven"
    last, before = rows[-3:], rows[-15:-12]
    if min(sum(pair(c)) for c in rows[-6:] + before) < 50:
        return "unproven"
    share = [pooled([c])[0] for c in rows]
    if max(share[-6:]) <= max(share) * 2 / 3:
        return "reversed"
    if min(share[-6:]) >= 0.5:
        return "normal"
    (now, n1), (then, n0) = pooled(last), pooled(before)
    margin = 1.96 * (now * (1 - now) / n1 + then * (1 - then) / n0) ** 0.5
    if now >= 0.1 and all(a > b for a, b in zip(share[-3:], share[-15:-12])) and now - then > margin:
        return "growing"
    return "early" if any(share) else "unproven"


def results():
    out = {}
    for path in sorted((ROOT / "entries").glob("*.json")):
        entry = json.loads(path.read_text(encoding="utf-8"))
        data = series(ROOT / "evidence" / entry["id"])
        rows = list(data.values())
        out[entry["id"]] = {"stage": stage(data), "through": list(data)[-1], "cases": sum(sum(c.values()) for c in rows),
                            "share_now": round(pooled(rows[-3:])[0], 4),
                            "share_year_ago": round(pooled(rows[-15:-12])[0], 4) if len(rows) >= 15 else None,
                            "months": {m: {"share": round(pooled([c])[0], 4), **c} for m, c in data.items()}}
    return out


def pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def readme(res):
    out = ["# Institutional change laboratory", "",
           "How institutional behavior changes as the regular economy moves toward an agent-to-agent economy. "
           "Each entry shows what we are moving from, what we are moving to, and how far the change has gone.", "",
           "| Institution | From | To | A year ago | Now | Stage |", "|---|---|---|---|---|---|"]
    entries = [json.loads((ROOT / "entries" / f"{i}.json").read_text(encoding="utf-8")) for i in res]
    for e in entries:
        r = res[e["id"]]
        out.append(f"| [{e['name']}](#{e['name'].lower().replace(' ', '-')}) | {e['from']} | {e['to']} | "
                   f"{pct(r['share_year_ago'])} | {pct(r['share_now'])} | **{r['stage']}** |")
    for e in entries:
        r, folder = res[e["id"]], f"evidence/{e['id']}"
        ms = list(r["months"])
        top = max(5, max(m["share"] for m in r["months"].values()) * 110)
        out += ["", f"## {e['name']}", "", f"**From:** {e['from']}  ", f"**To:** {e['to']}  ", f"**Stage:** {r['stage']}  ",
                f"**Signal:** [{e['signal']['what']}]({e['signal']['source']}), {e['signal']['date']}", "",
                f"**Measure:** {e['measure']}. \"Now\" is the three months to {r['through']}.", "",
                "```mermaid", "xychart-beta", '  title "Share of the new behavior, percent"',
                "  x-axis [" + ", ".join(f'"{m[2:]}"' for m in ms) + "]", f'  y-axis "percent" 0 --> {top:.1f}',
                "  line [" + ", ".join(f"{100 * r['months'][m]['share']:.1f}" for m in ms) + "]", "```", "",
                f"**Who reviews whom** (sample of {r['cases']:,} reviewed pull requests)", "",
                "| Author | Reviewers | A year ago | Now |", "|---|---|---|---|"]
        now, then = Counter(), Counter()
        for total, part in ((now, ms[-3:]), (then, ms[-15:-12])):
            for m in part:
                total.update({k: v for k, v in r["months"][m].items() if k != "share"})
        for a in ("human", "agent"):
            for b, label in (("human", "Humans only"), ("agent", "Agents only"), ("both", "Humans and agents")):
                k = f"{a}_by_{b}"
                out.append(f"| {a.capitalize()} | {label} | " + " | ".join(
                    pct(t[k] / sum(t.values()) if t else None) for t in (then, now)) + " |")
        out += ["", "**Publications**", ""]
        for s in json.loads((ROOT / folder / "sources.json").read_text(encoding="utf-8")):
            out.append(f"- {'Supports' if s['supports'] else 'Caution'}: \"{s['quote']}\" "
                       f"[{s['title']}](https://arxiv.org/abs/{s['arxiv']})")
        out += ["", "**Limits**", ""] + [f"- {x}" for x in e["limits"]]
        out += ["", f"Data: [sample]({folder}/sample.csv), [collection settings]({folder}/query.json), [result]({folder}/result.json)"]
    out += ["", "## Stage rules", "", "The first rule that matches decides.", "", "| Stage | Rule |", "|---|---|"]
    out += [f"| {a} | {b} |" for a, b in RULES]
    out += ["", "## How it works", "",
            "1. **Update** (16th of each month): GitHub Actions collects the last complete month and recalculates the stages.",
            "2. **Check** (every proposed change): rejects invalid entries, quotes missing from their source, and stages that do not match the data.",
            "3. **Publish** (on request): updates the website and the wiki.", "",
            "Code is in [lab/](lab/). Material from before December 2026 is in [archive/](archive/) and is not used as evidence.", ""]
    return "\n".join(out)


def main():
    res = results()
    for i, r in res.items():
        (ROOT / "evidence" / i / "result.json").write_text(json.dumps(r, indent=1) + "\n", encoding="utf-8")
        print(i, r["stage"], "now", r["share_now"], "year ago", r["share_year_ago"], "cases", r["cases"])
    (ROOT / "README.md").write_text(readme(res), encoding="utf-8")


if __name__ == "__main__":
    main()
