from copy import deepcopy
from html.parser import HTMLParser
from shlex import split
from shutil import copyfile
from urllib.parse import urlsplit

import pytest
import yaml
from jsonschema import Draft202012Validator, ValidationError

from scripts.build_graph import load_entries, load_use_cases, resolve_use_case_membership
from scripts.sovereignty import DIMENSIONS, REPO, load_evidence, validate_source

SOURCE = {
    "url": "https://github.com/example/control/blob/" + "a" * 40 + "/src/policy.py",
    "kind": "code",
    "start_line": 1,
    "end_line": 12,
}
ENTRIES = [
    {
        "id": "example-control",
        "repo_url": "https://github.com/example/control",
        "model_interface": "model-independent",
    }
]


def evidence():
    dimensions = {
        name: {"status": "unassessed", "claim": "This dimension has not been assessed.", "sources": []}
        for name in DIMENSIONS
    }
    dimensions["policy_authority"] = {
        "status": "source-reviewed",
        "claim": "The local control accepts explicit policy configuration.",
        "sources": [deepcopy(SOURCE)],
    }
    return {
        "version": 1,
        "assessments": [
            {
                "id": "example-control",
                "surface": "control",
                "model_interface": "model-independent",
                "reviewed_at": "2026-11-30",
                "evidence_level": "source-reviewed",
                "dimensions": dimensions,
                "backend_check": {
                    "status": "not-applicable",
                    "reason": "This surface does not implement an inference backend.",
                },
            }
        ],
        "relationships": [],
    }


def save(tmp_path, data):
    path = tmp_path / "evidence.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path


def test_evidence_resolves_source_and_preserves_unknowns(tmp_path):
    assessments, relations = load_evidence(ENTRIES, save(tmp_path, evidence()))
    assert assessments["example-control"]["dimensions"]["custodian_authority"]["status"] == "unassessed"
    assert relations == []


@pytest.mark.parametrize(
    "url",
    [
        "https://attacker.example/example/control/blob/" + "a" * 40 + "/src/policy.py",
        "http://github.com/example/control/blob/" + "a" * 40 + "/src/policy.py",
        "https://github.com/example/control/blob/main/src/policy.py",
        "https://github.com/example/control/blob/" + "a" * 40 + "/../policy.py",
        "https://github.com/another/control/blob/" + "a" * 40 + "/src/policy.py",
    ],
)
def test_source_validation_is_independently_strict(url):
    with pytest.raises(ValueError):
        validate_source({**SOURCE, "url": url}, ENTRIES[0]["repo_url"])


@pytest.mark.parametrize(
    "fault",
    [
        "duplicate",
        "reversed",
        "no-code",
        "live-claim",
        "fixture-claim",
        "interface",
    ],
)
def test_rejects_misleading_assessments(tmp_path, fault):
    data = evidence()
    item = data["assessments"][0]
    if fault == "duplicate":
        data["assessments"].append(deepcopy(item))
    elif fault == "reversed":
        item["dimensions"]["policy_authority"]["sources"][0]["end_line"] = 0
    elif fault == "no-code":
        item["dimensions"]["policy_authority"]["sources"][0]["kind"] = "documentation"
    elif fault == "live-claim":
        item["backend_check"]["status"] = "live-backend-tested"
    elif fault == "fixture-claim":
        item["backend_check"]["status"] = "fixture-only"
    else:
        item["model_interface"] = "inference"
    with pytest.raises((ValueError, ValidationError)):
        load_evidence(ENTRIES, save(tmp_path, data))


def test_supported_backend_is_not_required_dependency(tmp_path):
    data = evidence()
    data["relationships"] = [
        {
            "source": "example-control",
            "target": "example-backend",
            "relation": "supports-backend",
            "required": True,
            "claim": "This component supports an optional inference backend.",
            "evidence": SOURCE,
        }
    ]
    with pytest.raises(ValueError, match="mandatory"):
        load_evidence(
            ENTRIES + [{"id": "example-backend", "repo_url": "https://github.com/example/backend"}],
            save(tmp_path, data),
        )


def test_model_score_applicability():
    entry = yaml.safe_load((REPO / "registry" / "agent" / "macos-harness.yaml").read_text(encoding="utf-8"))
    schema = yaml.safe_load((REPO / "registry" / "_schema.yaml").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema)
    validator.validate(entry)
    for interface, score in [("inference", None), ("model-independent", 5), ("educational", 0)]:
        with pytest.raises(ValidationError):
            validator.validate({**entry, "model_interface": interface, "model_agnostic_score": score})


@pytest.mark.parametrize("require_source", [False, True])
def test_lens_keeps_eligibility_separate_from_optional_source_review(require_source):
    entries = [
        {
            "id": "control",
            "category": "governance",
            "deployment_posture": "local-only",
            "model_interface": "model-independent",
            "model_agnostic_score": None,
        },
        {
            "id": "runtime",
            "category": "agent",
            "deployment_posture": "local-first",
            "model_agnostic_score": 3,
        },
        {
            "id": "unknown",
            "category": "agent",
            "deployment_posture": "local-first",
            "model_agnostic_score": 5,
        },
        {
            "id": "hosted",
            "category": "agent",
            "deployment_posture": "cloud-first",
            "model_agnostic_score": 5,
        },
        {
            "id": "low-score",
            "category": "agent",
            "deployment_posture": "local-first",
            "model_agnostic_score": 2,
        },
    ]
    lens = {
        "id": "sovereign",
        "featured": ["unknown", "hosted", "low-score"],
        "auto_match": {
            "categories": ["governance", "agent"],
            "deployment_postures": ["local-only", "local-first"],
            "min_model_agnostic_score": 3,
            "include_model_independent": True,
            "require_source_review": require_source,
        },
    }
    membership, enriched = resolve_use_case_membership(
        [lens],
        entries,
        assessments={
            id_: {"evidence_level": "source-reviewed"}
            for id_ in ["control", "runtime", "hosted", "low-score"]
        },
    )
    expected = {"control", "runtime"} if require_source else {"control", "runtime", "unknown"}
    assert set(membership) == expected
    assert enriched[0]["members"]["featured"] == ([] if require_source else ["unknown"])


def test_sovereign_discovery_does_not_depend_on_assessment_coverage():
    entries = load_entries()
    lens = next(item for item in load_use_cases()[0] if item["id"] == "sovereign-harness")
    assessments, _ = load_evidence(entries)
    without_reviews, _ = resolve_use_case_membership([lens], entries)
    with_reviews, _ = resolve_use_case_membership([lens], entries, assessments=assessments)
    assert without_reviews == with_reviews
    assert "langgraph" in without_reviews
    assert "llama-cpp" in without_reviews
    assert any(entry_id not in assessments for entry_id in without_reviews)


def test_html_payload_cannot_terminate_data_script(tmp_path, monkeypatch):
    import json

    from scripts import build_sovereignty

    entry = {
        "id": "control",
        "name": "</script><script>alert(1)</script>",
        "category": "governance",
        "model_agnostic_score": None,
        "model_interface": "model-independent",
        "repo_url": "https://github.com/example/control",
        "sovereignty_notes": "A control for testing.",
    }
    visuals = tmp_path / "visuals"
    visuals.mkdir()
    (visuals / "graph-data.json").write_text(
        json.dumps({"nodes": [{"id": "control", "data_missing": False}]})
    )
    monkeypatch.setattr(build_sovereignty, "REPO", tmp_path)
    monkeypatch.setattr(build_sovereignty, "iter_entry_files", lambda _: ["unused"])
    monkeypatch.setattr(build_sovereignty, "load_entry", lambda _: entry)
    monkeypatch.setattr(build_sovereignty, "load_evidence", lambda _: ({}, []))
    html = build_sovereignty.render()
    assert "</script><script>alert(1)</script>" not in html
    assert "\\u003c/script>" in html


def test_graph_check_reports_drift_without_creating_files(tmp_path, monkeypatch):
    from scripts import build_graph

    entries = [
        entry
        for entry in build_graph.load_entries()
        if entry["id"] in {"macos-harness", "longhorizon-harness"}
    ]
    monkeypatch.setattr(build_graph, "load_entries", lambda: entries)
    monkeypatch.setattr(build_graph, "load_evidence", lambda _: ({}, []))
    monkeypatch.setattr(build_graph, "load_use_cases", lambda: ([], {}))
    monkeypatch.setattr(build_graph, "load_supply_chains", lambda: [])
    monkeypatch.setattr(build_graph, "REPO", tmp_path)
    monkeypatch.setattr(build_graph, "OUT_SVG", tmp_path / "graph.svg")
    monkeypatch.setattr(build_graph, "OUT_JSON", tmp_path / "graph-data.json")
    monkeypatch.setattr(build_graph, "OUT_EVIDENCE", tmp_path / "sovereignty.html")
    monkeypatch.setattr(build_graph, "render_evidence", lambda: "current evidence")
    monkeypatch.setattr(build_graph, "build_frontdoor", lambda _: 0)
    assert build_graph.main(["--check"]) == 1
    assert not list(tmp_path.iterdir())
    assert build_graph.main([]) == 0
    before = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    assert build_graph.main(["--check"]) == 0
    assert before == {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    build_graph.OUT_EVIDENCE.write_text("stale evidence", encoding="utf-8")
    before = {path.name: path.read_bytes() for path in tmp_path.iterdir()}
    assert build_graph.main(["--check"]) == 1
    assert before == {path.name: path.read_bytes() for path in tmp_path.iterdir()}


def test_pages_packages_evidence_links_from_both_viewers(tmp_path):
    workflow = yaml.safe_load((REPO / ".github" / "workflows" / "pages.yml").read_text(encoding="utf-8"))
    assemble = next(
        step["run"] for step in workflow["jobs"]["build"]["steps"] if step["name"] == "Assemble site"
    )
    site = tmp_path / "_site"
    site.mkdir()
    for line in assemble.splitlines():
        command = split(line)
        if len(command) == 3 and command[0] == "cp" and command[1].endswith(".html"):
            source = (REPO / command[1]).resolve()
            destination = (tmp_path / command[2]).resolve()
            assert source.parent == (REPO / "visuals").resolve()
            assert destination.parent == site.resolve()
            copyfile(source, destination)

    class EvidenceLinks(HTMLParser):
        def __init__(self):
            super().__init__()
            self.paths = []

        def handle_starttag(self, tag, attrs):
            href = dict(attrs).get("href") or ""
            if tag == "a" and urlsplit(href).path == "sovereignty.html":
                self.paths.append(urlsplit(href).path)

    for name in ("index.html", "2d.html"):
        links = EvidenceLinks()
        links.feed((site / name).read_text(encoding="utf-8"))
        assert links.paths, f"{name} has no evidence link"
        for path in links.paths:
            assert (site / path).read_bytes() == (REPO / "visuals" / path).read_bytes()
