#!/usr/bin/env python3
"""
CLI over ontology/data/*.jsonl — the actual "reach the data" surface.

Usage:
  query.py hypotheses [--status=STATUS] [--operationalizable=true|false]
  query.py definitions [--search=TEXT]
  query.py sources [--status=STATUS]
  query.py entities [--search=TEXT]
  query.py tests
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "ontology" / "data"

FILES = {
    "sources": "sources.jsonl",
    "definitions": "definitions.jsonl",
    "entities": "entities.jsonl",
    "hypotheses": "hypotheses.jsonl",
    "tests": "tests.jsonl",
}


def load(collection: str) -> list[dict]:
    path = DATA_DIR / FILES[collection]
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def parse_filters(args: list[str]) -> dict[str, str]:
    filters = {}
    for a in args:
        if a.startswith("--") and "=" in a:
            key, val = a[2:].split("=", 1)
            filters[key] = val
    return filters


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in FILES:
        print(__doc__)
        return 1
    collection = sys.argv[1]
    filters = parse_filters(sys.argv[2:])
    rows = load(collection)

    for key, val in filters.items():
        if key == "search":
            rows = [r for r in rows if val.lower() in json.dumps(r).lower()]
        elif key == "operationalizable":
            want = val.lower() == "true"
            rows = [r for r in rows if r.get("operationalizable") == want]
        else:
            rows = [r for r in rows if str(r.get(key)) == val]

    print(json.dumps(rows, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
