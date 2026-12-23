"""Reject invalid entries, quotes that are not in their source, and stages that do not match the data."""
import html
import json
import re
import sys
import time
import urllib.request

import jsonschema

from stage import ROOT, readme, results, stage


def fetch(url):
    for i in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "research-check"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return " ".join(html.unescape(r.read().decode("utf-8")).split())
        except Exception as e:
            print("retry:", url[:70], e, flush=True)
            time.sleep(6 * (i + 1))
    raise SystemExit(f"Source unavailable: {url}")


def quote_errors(sources, text_of):
    return [f"quote not found in arXiv {s['arxiv']}" for s in sources if " ".join(s["quote"].split()) not in text_of(s["arxiv"])]


def stage_errors(name, stored, calculated):
    return [] if stored == calculated else [f"{name}: stored result does not match the data"]


def self_test(sources, text_of, res):
    """The check is only useful if it catches mistakes, so give it known ones."""
    wrong = [{**sources[0], "quote": sources[0]["quote"].replace("most", "few")}]
    assert quote_errors(wrong, text_of), "a changed quote was accepted"
    name, r = next(iter(res.items()))
    assert stage_errors(name, {**r, "stage": "wrong"}, r), "a wrong stage was accepted"

    def months(shares):
        return {f"{2024 + i // 12}-{i % 12 + 1:02d}": {"agent_by_agent": round(200 * s), "human_by_human": 200 - round(200 * s)}
                for i, s in enumerate(shares)}
    cases = {"unproven": [0.3] * 10, "normal": [0.2] * 12 + [0.6] * 6, "growing": [0.02] * 12 + [0.2] * 6,
             "early": [0.03] * 18, "reversed": [0.6] * 12 + [0.2] * 6}
    for want, shares in cases.items():
        assert stage(months(shares)) == want, f"{want} data was classified as {stage(months(shares))}"
    assert stage(months([0.0] * 15 + [0.005] + [0.0] * 7)) == "unproven", "a single case was given a stage"
    print("Self-test passed: wrong quote, wrong stage and single-case evidence rejected, all five stages recognized")


def main():
    schema = json.loads((ROOT / "schema" / "entry.json").read_text(encoding="utf-8"))
    errors, cache, res = [], {}, results()

    def text_of(i):
        if i not in cache:
            cache[i] = fetch(f"https://export.arxiv.org/api/query?id_list={i}")
            time.sleep(3)
        return cache[i]

    for path in sorted((ROOT / "entries").glob("*.json")):
        e = json.loads(path.read_text(encoding="utf-8"))
        errors += [f"{path.name}: {x.message}" for x in jsonschema.Draft202012Validator(schema).iter_errors(e)]
        if e.get("id") != path.stem:
            errors.append(f"{path.name}: id does not match the file name")
        folder = ROOT / "evidence" / path.stem
        sources = json.loads((folder / "sources.json").read_text(encoding="utf-8"))
        errors += quote_errors(sources, text_of)
        page = fetch(e["signal"]["source"])
        if e["signal"]["what"] not in page or not re.search(rf'"datePublished":"{e["signal"]["date"]}', page):
            errors.append(f"{path.name}: signal title or date not found at its source")
        errors += stage_errors(path.stem, json.loads((folder / "result.json").read_text(encoding="utf-8")), res[path.stem])
    if (ROOT / "README.md").read_text(encoding="utf-8") != readme(res):
        errors.append("README.md does not match the entries and data")
    self_test(sources, text_of, res)
    if errors:
        sys.exit("REJECTED\n" + "\n".join(errors))
    print(f"ACCEPTED: {len(res)} entry, {len(cache)} quotes found in their sources, all stages recalculated")


if __name__ == "__main__":
    main()
