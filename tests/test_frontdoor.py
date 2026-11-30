"""Presentation must follow actual source data and fail visibly on stale artifacts."""

import json
import re
from dataclasses import replace
from html.parser import HTMLParser
from types import SimpleNamespace

import pytest
import yaml
from jsonschema import Draft202012Validator

from scripts import build_frontdoor
from scripts.atlas_snapshot import REPO, load_snapshot
from scripts.capture_previews import stale_fixture
from scripts.sovereignty import evidence_summary


@pytest.fixture
def snapshot_root(tmp_path):
    (tmp_path / "registry" / "agent").mkdir(parents=True)
    (tmp_path / "registry" / "governance").mkdir()
    entries = [
        {
            "id": "runtime",
            "name": "Runtime",
            "category": "agent",
            "deployment_posture": "local-only",
            "model_agnostic_score": 3,
        },
        {
            "id": "control",
            "name": "Control",
            "category": "governance",
            "deployment_posture": "local-first",
            "model_agnostic_score": None,
            "model_interface": "model-independent",
        },
    ]
    for entry in entries:
        path = tmp_path / "registry" / entry["category"] / (entry["id"] + ".yaml")
        path.write_text(yaml.safe_dump(entry), encoding="utf-8")
    (tmp_path / "visuals").mkdir()
    graph = {
        "meta": {"n_nodes": len(entries), "n_edges": 0},
        "links": [],
        "supply_chains": [],
        "nodes": [
            {
                "id": entry["id"],
                "name": entry["name"],
                "category": entry["category"],
                "deployment_posture": entry["deployment_posture"],
                "mas": entry["model_agnostic_score"],
                "model_interface": entry.get("model_interface", "unassessed"),
                "sovereignty": evidence_summary(None),
                "data_missing": False,
                "use_cases": [{"id": "sovereign-harness", "level": "auto"}],
            }
            for entry in entries
        ],
        "use_cases": [
            {
                "id": "sovereign-harness",
                "members": {"featured": [], "recommended": [], "auto": [entry["id"] for entry in entries]},
            }
        ],
    }
    (tmp_path / "visuals" / "graph-data.json").write_text(json.dumps(graph), encoding="utf-8")
    (tmp_path / "companion").mkdir()
    (tmp_path / "companion" / "use_cases.yaml").write_text(
        "version: 1\nuse_cases:\n  - id: sovereign-harness\n", encoding="utf-8"
    )
    (tmp_path / "companion" / "supply_chains.yaml").write_text(
        "version: 1\nsupply_chains: []\n", encoding="utf-8"
    )
    (tmp_path / "companion" / "sovereignty_evidence.yaml").write_text(
        "version: 1\nassessments: []\nrelationships: []\n", encoding="utf-8"
    )
    (tmp_path / "pyproject.toml").write_text('[project]\nversion = "1.2.3"\n', encoding="utf-8")
    return tmp_path


def test_snapshot_rejects_a_graph_that_lags_registry(snapshot_root):
    snapshot = load_snapshot(snapshot_root)
    (snapshot_root / "registry" / "agent" / "new.yaml").write_text(
        "id: new\nname: New\ncategory: agent\ndeployment_posture: local-first\nmodel_agnostic_score: 4\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="graph and registry differ"):
        load_snapshot(snapshot_root)
    assert "1.2.3" in build_frontdoor.render_status(snapshot)
    assert str(snapshot.not_applicable) in build_frontdoor.render_status(snapshot)


def test_snapshot_rejects_lens_node_disagreement(snapshot_root):
    path = snapshot_root / "visuals" / "graph-data.json"
    graph = json.loads(path.read_text(encoding="utf-8"))
    graph["nodes"][0]["use_cases"] = []
    path.write_text(json.dumps(graph), encoding="utf-8")
    with pytest.raises(ValueError, match="node membership"):
        load_snapshot(snapshot_root)


def test_snapshot_rejects_changed_filters_even_when_population_is_unchanged(snapshot_root):
    path = snapshot_root / "companion" / "use_cases.yaml"
    path.write_text(
        "version: 1\nuse_cases:\n  - id: sovereign-harness\n"
        "    auto_match:\n      require_source_review: true\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="lenses lag"):
        load_snapshot(snapshot_root)


@pytest.mark.parametrize(
    "field,value",
    [
        ("category", "eval"),
        ("deployment_posture", "cloud-first"),
        ("model_agnostic_score", 1),
    ],
)
def test_snapshot_rejects_curated_field_drift_without_count_changes(snapshot_root, field, value):
    path = snapshot_root / "registry" / "agent" / "runtime.yaml"
    entry = yaml.safe_load(path.read_text(encoding="utf-8"))
    entry[field] = value
    path.write_text(yaml.safe_dump(entry), encoding="utf-8")
    with pytest.raises(ValueError, match="curated fields lag"):
        load_snapshot(snapshot_root)


@pytest.mark.parametrize(
    "text",
    [
        "No markers",
        "<!-- BEGIN CURRENT -->\nold",
        "<!-- BEGIN CURRENT --><!-- BEGIN CURRENT --><!-- END CURRENT -->",
    ],
)
def test_missing_or_duplicate_markers_are_not_silently_accepted(text):
    with pytest.raises(ValueError):
        build_frontdoor.replace_block(text, "CURRENT", "new")


def test_frontdoor_check_reports_drift_without_writing(snapshot_root, monkeypatch):
    target = snapshot_root / "README.md"
    target.write_text("old presentation", encoding="utf-8")
    monkeypatch.setattr(build_frontdoor, "REPO", snapshot_root)
    monkeypatch.setattr(build_frontdoor, "outputs", lambda *_: {target: "new presentation"})
    assert build_frontdoor.main(["--check"]) == 1
    assert target.read_text(encoding="utf-8") == "old presentation"


def test_preview_coverage_mismatch_requires_recapture(snapshot_root):
    metadata = {"coverage": {"entries": 999, "edges": 0, "candidates": 2, "assessments": 0}}
    (snapshot_root / "visuals" / "previews.json").write_text(json.dumps(metadata), encoding="utf-8")
    with pytest.raises(ValueError, match="stale coverage"):
        build_frontdoor.render_previews(load_snapshot(snapshot_root), snapshot_root)


def test_contributor_example_matches_the_current_schema():
    text = (REPO / "CONTRIBUTING.md").read_text(encoding="utf-8")
    example = yaml.safe_load(re.search(r"```yaml\n(.*?)```", text, re.DOTALL)[1])
    schema = yaml.safe_load((REPO / "registry" / "_schema.yaml").read_text(encoding="utf-8"))
    Draft202012Validator(schema).validate(example)


def test_cache_fixture_changes_only_sovereign_membership():
    text = (REPO / "visuals" / "graph-data.json").read_text(encoding="utf-8")
    original, stale = json.loads(text), json.loads(stale_fixture(text))
    assert original["links"] == stale["links"] and original["meta"] == stale["meta"]
    original_lens = next(item for item in original["use_cases"] if item["id"] == "sovereign-harness")
    stale_lens = next(item for item in stale["use_cases"] if item["id"] == "sovereign-harness")
    assert original_lens["members"]["auto"] and stale_lens["members"]["auto"] == []
    for before, after in zip(original["nodes"], stale["nodes"], strict=True):
        assert {key: value for key, value in before.items() if key != "use_cases"} == {
            key: value for key, value in after.items() if key != "use_cases"
        }


def test_citation_version_matches_project_snapshot():
    citation = yaml.safe_load((REPO / "CITATION.cff").read_text(encoding="utf-8"))
    assert citation["version"] == load_snapshot().version


def test_metadata_config_is_escaped_in_attributes(snapshot_root):
    snapshot = replace(load_snapshot(snapshot_root), version='1.2.3"><script>alert(1)</script>')
    tags = []

    class Tags(HTMLParser):
        def handle_starttag(self, tag, attrs):
            tags.append((tag, dict(attrs)))

    parser = Tags()
    parser.feed(build_frontdoor.render_metadata(snapshot, "3D"))
    assert all(tag == "meta" for tag, _attrs in tags)
    version = next(attrs["content"] for _tag, attrs in tags if attrs.get("name") == "atlas-version")
    assert version == snapshot.version


@pytest.mark.parametrize("failure", [None, "build_graph", "build_matrices"])
def test_build_wrapper_includes_graph_and_stops_on_failure(monkeypatch, failure):
    from scripts.open_harness_atlas import cli

    calls = []

    def module(name):
        def main():
            calls.append(name)
            return 3 if name == failure else 0

        return SimpleNamespace(main=main)

    monkeypatch.setattr(cli, "_add_scripts_to_path", lambda: None)
    monkeypatch.setattr(cli.importlib, "import_module", module)
    assert cli.build() == (3 if failure else 0)
    expected = ["build_graph", "build_matrices", "build_visuals"]
    if failure:
        expected = expected[: expected.index(failure) + 1]
    assert calls == expected
