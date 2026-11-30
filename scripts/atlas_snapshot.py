"""Read one coherent registry/graph/evidence snapshot for presentation."""

from __future__ import annotations

import json
import tomllib
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import yaml

try:
    from scripts.sovereignty import evidence_summary, load_evidence
    from scripts.stack_graph import build_stack_links
    from scripts.validate_registry import iter_entry_files, load_entry
except ModuleNotFoundError:
    from sovereignty import evidence_summary, load_evidence
    from stack_graph import build_stack_links
    from validate_registry import iter_entry_files, load_entry

REPO = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class AtlasSnapshot:
    version: str
    total: int
    edges: int
    categories: dict[str, int]
    postures: dict[str, int]
    not_applicable: int
    candidates: frozenset[str]
    source_reviewed: int
    reviewed_candidates: int
    metadata_missing: int
    lenses: int
    chains: int
    stack_links: int
    stack_layers: dict[str, int]
    stack_revision: str
    revision: str


def load_snapshot(root: Path = REPO) -> AtlasSnapshot:
    entries = [load_entry(path) for path in iter_entry_files(root / "registry")]
    graph_text = (root / "visuals" / "graph-data.json").read_text(encoding="utf-8")
    graph = json.loads(graph_text)
    entry_ids = {entry["id"] for entry in entries}
    node_ids = {node["id"] for node in graph["nodes"]}
    if len(node_ids) != len(graph["nodes"]) or node_ids != entry_ids:
        raise ValueError("Presentation graph and registry differ; rebuild the graph first")
    if graph["meta"]["n_nodes"] != len(entries) or graph["meta"]["n_edges"] != len(graph["links"]):
        raise ValueError("Presentation graph counts disagree with its nodes/edges")
    by_id = {entry["id"]: entry for entry in entries}
    for node in graph["nodes"]:
        entry = by_id[node["id"]]
        fields = {
            "name": entry["name"],
            "category": entry["category"],
            "deployment_posture": entry["deployment_posture"],
            "mas": entry["model_agnostic_score"],
            "model_interface": entry.get("model_interface", "unassessed"),
        }
        if any(node.get(key) != value for key, value in fields.items()):
            raise ValueError(f"Graph curated fields lag registry: {entry['id']}")
    use_cases = yaml.safe_load((root / "companion" / "use_cases.yaml").read_text(encoding="utf-8"))
    graph_lenses = [
        {key: value for key, value in item.items() if key != "members"} for item in graph["use_cases"]
    ]
    if graph_lenses != use_cases["use_cases"]:
        raise ValueError("Graph lenses lag the canonical use-case configuration")
    chains = yaml.safe_load((root / "companion" / "supply_chains.yaml").read_text(encoding="utf-8"))
    if graph["supply_chains"] != chains["supply_chains"]:
        raise ValueError("Graph stacks lag the canonical supply-chain configuration")
    expected_stack_links = build_stack_links(chains["supply_chains"], entries)
    if graph.get("stack_links", []) != expected_stack_links:
        raise ValueError("Graph composition links lag the declared stack steps")
    lens = next(item for item in graph["use_cases"] if item["id"] == "sovereign-harness")
    candidates = frozenset(entry_id for ids in lens["members"].values() for entry_id in ids)
    node_candidates = {
        node["id"]
        for node in graph["nodes"]
        if any(item["id"] == "sovereign-harness" for item in node["use_cases"])
    }
    if candidates != node_candidates or not candidates <= entry_ids:
        raise ValueError("Sovereign lens lists disagree with node membership")
    assessments, relationships = load_evidence(entries, root / "companion" / "sovereignty_evidence.yaml")
    if graph.get("sovereignty_relationships", []) != relationships:
        raise ValueError("Graph relationships lag the canonical source evidence")
    for node in graph["nodes"]:
        if node.get("sovereignty") != evidence_summary(assessments.get(node["id"])):
            raise ValueError(f"Graph evidence summary is stale: {node['id']}")
    reviewed = {
        entry_id
        for entry_id, assessment in assessments.items()
        if assessment["evidence_level"] == "source-reviewed"
    }
    project = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    return AtlasSnapshot(
        version=project["version"],
        total=len(entries),
        edges=len(graph["links"]),
        categories=dict(Counter(entry["category"] for entry in entries)),
        postures=dict(Counter(entry["deployment_posture"] for entry in entries)),
        not_applicable=sum(entry["model_agnostic_score"] is None for entry in entries),
        candidates=candidates,
        source_reviewed=len(reviewed),
        reviewed_candidates=len(reviewed & candidates),
        metadata_missing=sum(node["data_missing"] for node in graph["nodes"]),
        lenses=len(graph["use_cases"]),
        chains=len(graph["supply_chains"]),
        stack_links=len(expected_stack_links),
        stack_layers={chain["id"]: len(chain["chain"]) for chain in graph["supply_chains"]},
        stack_revision=sha256(
            json.dumps(graph["supply_chains"], sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest(),
        revision=sha256(graph_text.encode("utf-8")).hexdigest()[:16],
    )
