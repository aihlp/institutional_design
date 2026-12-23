#!/usr/bin/env python3
"""
Regenerate wiki/*.md from ontology/data/*.jsonl — the single source of truth.
wiki/ is a generated view and must never be hand-edited; this script is the only writer.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = ROOT / "ontology" / "data"
WIKI_DIR = ROOT / "wiki"


def load(name: str) -> list[dict]:
    path = DATA_DIR / name
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def render_definitions(definitions: list[dict], sources_by_id: dict) -> str:
    lines = ["# Definitions", "", "_Generated from `ontology/data/definitions.jsonl`. Do not edit directly._", ""]
    for d in definitions:
        src = sources_by_id.get(d["source_id"], {}).get("title", "unknown source")
        lines.append(f"## {d['term']}")
        lines.append(f"{d['text']}")
        lines.append(f"- Source: {src}")
        lines.append(f"- Status: `{d['status']}`")
        lines.append("")
    return "\n".join(lines)


def render_hypotheses(hypotheses: list[dict], sources_by_id: dict) -> str:
    lines = ["# Hypotheses", "", "_Generated from `ontology/data/hypotheses.jsonl`. Do not edit directly._", ""]
    for h in hypotheses:
        src = sources_by_id.get(h["source_id"], {}).get("title", "unknown source")
        lines.append(f"## {h['claim'][:90]}")
        lines.append(f"- Full claim: {h['claim']}")
        lines.append(f"- Source: {src}")
        lines.append(f"- Operationalizable: `{h['operationalizable']}`")
        lines.append(f"- Status: `{h['status']}`")
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    sources = load("sources.jsonl")
    sources_by_id = {s["id"]: s for s in sources}
    definitions = load("definitions.jsonl")
    hypotheses = load("hypotheses.jsonl")

    WIKI_DIR.mkdir(parents=True, exist_ok=True)
    (WIKI_DIR / "definitions.md").write_text(render_definitions(definitions, sources_by_id), encoding="utf-8")
    (WIKI_DIR / "hypotheses.md").write_text(render_hypotheses(hypotheses, sources_by_id), encoding="utf-8")
    print(f"[OK] wiki/definitions.md ({len(definitions)} entries), "
          f"wiki/hypotheses.md ({len(hypotheses)} entries) regenerated from ontology/data/.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
