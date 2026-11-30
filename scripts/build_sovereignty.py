"""Generate a self-contained evidence view from validated registry/graph data."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

try:
    from scripts._atomic import atomic_write_text
    from scripts.sovereignty import REPO, load_evidence
    from scripts.validate_registry import iter_entry_files, load_entry
except ModuleNotFoundError:
    from _atomic import atomic_write_text
    from sovereignty import REPO, load_evidence
    from validate_registry import iter_entry_files, load_entry

TEMPLATE = Path(__file__).parent / "templates" / "sovereignty.html"
OUTPUT = REPO / "visuals" / "sovereignty.html"


def render() -> str:
    entries = [load_entry(path) for path in iter_entry_files(REPO / "registry")]
    assessments, relationships = load_evidence(entries)
    graph = json.loads((REPO / "visuals" / "graph-data.json").read_text(encoding="utf-8"))
    metadata = {node["id"]: node for node in graph["nodes"]}
    if set(metadata) != {entry["id"] for entry in entries}:
        raise ValueError("Graph and evidence registry differ; regenerate the graph first")
    payload = {
        "entries": [
            {
                "id": entry["id"],
                "name": entry["name"],
                "category": entry["category"],
                "posture": entry.get("deployment_posture", "unassessed"),
                "mas": entry["model_agnostic_score"],
                "interface": entry.get("model_interface", "unassessed"),
                "repo": entry["repo_url"],
                "notes": entry["sovereignty_notes"],
                "data_missing": metadata[entry["id"]]["data_missing"],
            }
            for entry in entries
        ],
        "assessments": assessments,
        "relationships": relationships,
    }
    encoded = json.dumps(payload, ensure_ascii=True, separators=(",", ":")).replace("<", "\\u003c")
    return TEMPLATE.read_text(encoding="utf-8").replace("__ATLAS_DATA__", encoded)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    rendered = render()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_text(encoding="utf-8") != rendered:
            print("Sovereignty evidence view drift detected")
            return 1
        print("Sovereignty evidence view is current")
        return 0
    atomic_write_text(OUTPUT, rendered)
    print("Wrote visuals/sovereignty.html")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
