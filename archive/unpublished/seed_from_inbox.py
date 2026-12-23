#!/usr/bin/env python3
"""
One-time seed: run the real extraction call against inbox/institutional_theory_paper.txt
and write the result into ontology/data/*.jsonl following the new schemas.

Real OpenRouter call (counts against the 50/day budget). Run once, not in a loop.
"""
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from process_and_update import call_openrouter  # noqa: E402

DATA_DIR = ROOT / "ontology" / "data"
INBOX_FILE = ROOT / "inbox" / "institutional_theory_paper.txt"


def short_id(prefix: str, text: str) -> str:
    return f"{prefix}_{hashlib.sha256(text.encode('utf-8')).hexdigest()[:8]}"


def append_jsonl(path: Path, obj: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(obj, ensure_ascii=False) + "\n")


def main() -> int:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for name in ["sources.jsonl", "definitions.jsonl", "entities.jsonl", "hypotheses.jsonl", "tests.jsonl"]:
        (DATA_DIR / name).touch()

    title = "Defining Institutions: Why Modern Data Demands a New Empirical Institutional Theory"
    source_id = short_id("src", title)
    now = datetime.now(timezone.utc).isoformat()

    # Use the abstract only, to keep the call cheap and the extraction focused.
    text = INBOX_FILE.read_text(encoding="utf-8")
    abstract_start = text.find("Abstract")
    section2_start = text.find("1. The Paradox")
    abstract = text[abstract_start:section2_start].strip() if abstract_start != -1 else text[:1500]

    result, ok = call_openrouter(abstract)
    if not ok or not result:
        print("[FAIL] extraction call did not succeed, aborting seed (no partial/fake data written).")
        return 1

    append_jsonl(DATA_DIR / "sources.jsonl", {
        "id": source_id,
        "title": title,
        "url": None,
        "doi": None,
        "license": "author-provided, local inbox",
        "status": "extracted",
        "fetched_at": now,
    })

    for d in result.get("Definitions", []):
        term = d.get("text", "")[:80]
        append_jsonl(DATA_DIR / "definitions.jsonl", {
            "id": short_id("def", term),
            "term": term,
            "text": d.get("text", ""),
            "source_id": source_id,
            "status": "draft",
        })

    for e in result.get("Entities", []):
        name = e.get("text", "")
        append_jsonl(DATA_DIR / "entities.jsonl", {
            "id": short_id("ent", name),
            "name": name,
            "type": "concept-or-actor",
            "source_id": source_id,
        })

    # Central claim of the paper, encoded as a hypothesis. This is the proof case for the
    # operationalizability gate: it is a qualitative/definitional claim, not measurable
    # against any dataset this repo has (core/metrics_engine.py operates on behavioral
    # trace events, not on literature claims), so it is honestly marked not_operationalizable
    # rather than left to rot as "untested" or faked against unrelated data.
    claim = ("Institutions are empirically distinguishable, statistically stable clusters of "
             "behavioral trajectories, carved from data by the analyst rather than discovered "
             "as pre-existing rule-based entities.")
    append_jsonl(DATA_DIR / "hypotheses.jsonl", {
        "id": short_id("hyp", claim),
        "claim": claim,
        "method": "conceptual/definitional argument, not a quantitative test in the source paper",
        "source_id": source_id,
        "operationalizable": False,
        "metric_ref": None,
        "status": "not_operationalizable",
        "test_id": None,
    })

    print(f"[OK] Seeded from source {source_id}: "
          f"{len(result.get('Definitions', []))} definitions, "
          f"{len(result.get('Entities', []))} entities, 1 hypothesis.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
