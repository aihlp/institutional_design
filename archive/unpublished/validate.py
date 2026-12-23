#!/usr/bin/env python3
"""Validate every ontology/data/*.jsonl line against its schema. Exit 1 on any failure."""
import json
import sys
from pathlib import Path
import jsonschema

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "ontology" / "data"
SCHEMA_DIR = ROOT / "ontology" / "schemas"

FILES = {
    "sources.jsonl": "source.schema.json",
    "definitions.jsonl": "definition.schema.json",
    "entities.jsonl": "entity.schema.json",
    "hypotheses.jsonl": "hypothesis.schema.json",
    "tests.jsonl": "test.schema.json",
}


def validate_file(data_file: Path, schema_file: Path) -> list[str]:
    errors = []
    if not data_file.exists():
        return errors
    schema = json.loads(schema_file.read_text(encoding="utf-8"))
    seen_ids = set()
    for lineno, line in enumerate(data_file.read_text(encoding="utf-8").splitlines(), start=1):
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as e:
            errors.append(f"{data_file.name}:{lineno} invalid JSON: {e}")
            continue
        try:
            jsonschema.validate(obj, schema)
        except jsonschema.ValidationError as e:
            errors.append(f"{data_file.name}:{lineno} schema violation: {e.message}")
        obj_id = obj.get("id")
        if obj_id in seen_ids:
            errors.append(f"{data_file.name}:{lineno} duplicate id: {obj_id}")
        seen_ids.add(obj_id)
    return errors


def main() -> int:
    all_errors = []
    for data_name, schema_name in FILES.items():
        all_errors.extend(validate_file(DATA_DIR / data_name, SCHEMA_DIR / schema_name))
    if all_errors:
        for e in all_errors:
            print(f"[FAIL] {e}")
        print(f"\n{len(all_errors)} validation error(s).")
        return 1
    print("All ontology/data/*.jsonl files valid.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
