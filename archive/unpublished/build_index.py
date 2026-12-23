#!/usr/bin/env python3
"""Build ontology/index.json: id -> {file, status} for O(1) lookup, from ontology/data/*.jsonl."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "ontology" / "data"
INDEX_FILE = ROOT / "ontology" / "index.json"

FILES = ["sources.jsonl", "definitions.jsonl", "entities.jsonl", "hypotheses.jsonl", "tests.jsonl"]


def main() -> int:
    index = {}
    for name in FILES:
        path = DATA_DIR / name
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            index[obj["id"]] = {"file": name, "status": obj.get("status")}
    INDEX_FILE.write_text(json.dumps(index, indent=2, sort_keys=True), encoding="utf-8")
    print(f"[OK] indexed {len(index)} records -> {INDEX_FILE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
