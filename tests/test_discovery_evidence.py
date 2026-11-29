"""Source integrity and safe materialization regressions for the dated refresh."""

import json
from copy import deepcopy

import pytest

from scripts.discovery import collect_evidence
from scripts.discovery import generate_refresh_2026_11_30 as refresh


@pytest.fixture
def evidence():
    pick = refresh.PICKS[0]
    commit = "a" * 40
    return {
        "full_name": pick["repo"],
        "repo_url": f"https://github.com/{pick['repo']}",
        "created_at": "2026-08-13T00:00:00Z",
        "checked_at": "2026-11-30T00:00:00Z",
        "commit_sha": commit,
        "archived": False,
        "owner_type": "Organization",
        "language": "TypeScript",
        "license": "MIT",
        "visibility": "public",
        "sources": {
            kind: {
                "path": path,
                "url": f"https://github.com/{pick['repo']}/blob/{commit}/{path}",
                "text": "Reviewed test evidence",
                "blob_sha": "b" * 40,
            }
            for kind, path in (("readme", "README.md"), ("license", "LICENSE"))
        },
    }


@pytest.mark.parametrize("path", ["../LICENSE", "/README.md", r"C:\secret", "docs/../../secret"])
def test_invalid_source_path_rejected_before_network(monkeypatch, path):
    calls = []
    monkeypatch.setattr(collect_evidence, "gh_json", lambda endpoint: calls.append(endpoint))
    with pytest.raises(ValueError, match="relative source path"):
        collect_evidence.collect("example/project", [path])
    assert calls == []


def test_private_repository_is_not_collected(monkeypatch):
    calls = []

    def response(endpoint):
        calls.append(endpoint)
        return {"private": True}

    monkeypatch.setattr(collect_evidence, "gh_json", response)
    with pytest.raises(ValueError, match="public repositories"):
        collect_evidence.collect("example/project")
    assert calls == ["repos/example/project"]


def test_public_audit_rejects_empty_cache(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(collect_evidence, "gh_json", lambda endpoint: calls.append(endpoint))
    with pytest.raises(ValueError, match="no cached sources"):
        collect_evidence.audit_public_cache(tmp_path)
    assert calls == []


def test_entry_rejects_out_of_window_birthday(evidence):
    evidence["created_at"] = "2026-06-29T23:59:59Z"
    with pytest.raises(ValueError, match="outside refresh window"):
        refresh.build_entry(refresh.PICKS[0], evidence)


def test_entry_requires_license_and_immutable_source(evidence):
    missing = deepcopy(evidence)
    missing["sources"]["license"] = {"error": "404"}
    with pytest.raises(ValueError, match="missing pinned license"):
        refresh.build_entry(refresh.PICKS[0], missing)
    evidence["sources"]["readme"]["url"] = "https://github.com/example/project/blob/main/README.md"
    with pytest.raises(ValueError, match="not pinned"):
        refresh.build_entry(refresh.PICKS[0], evidence)


def test_collision_prevents_all_registry_writes(tmp_path, monkeypatch, evidence):
    registry = tmp_path / "registry"
    (registry / "agent").mkdir(parents=True)
    (registry / "_schema.yaml").write_text("type: object\n", encoding="utf-8")
    existing = registry / "agent" / "different-id.yaml"
    original = f"id: different-id\nrepo_url: {evidence['repo_url']}.git\n"
    existing.write_text(original, encoding="utf-8")
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "source.json").write_text(json.dumps(evidence), encoding="utf-8")
    pick = {**refresh.PICKS[0], "adjacent": []}
    monkeypatch.setattr(refresh, "PICKS", [pick])
    with pytest.raises(ValueError, match="collision"):
        refresh.materialize(cache, tmp_path)
    assert existing.read_text(encoding="utf-8") == original
    assert not (registry / "agent" / f"{pick['id']}.yaml").exists()


def test_materialization_is_idempotent_and_preserves_edited_entries(tmp_path, monkeypatch, evidence):
    registry = tmp_path / "registry"
    (registry / "agent").mkdir(parents=True)
    (registry / "_schema.yaml").write_text("type: object\n", encoding="utf-8")
    (tmp_path / "scripts" / "discovery").mkdir(parents=True)
    cache = tmp_path / "cache"
    cache.mkdir()
    (cache / "source.json").write_text(json.dumps(evidence), encoding="utf-8")
    pick = {**refresh.PICKS[0], "adjacent": []}
    monkeypatch.setattr(refresh, "PICKS", [pick])
    assert refresh.materialize(cache, tmp_path) == 1
    target = registry / "agent" / f"{pick['id']}.yaml"
    original = target.read_bytes()
    assert refresh.materialize(cache, tmp_path) == 1
    assert target.read_bytes() == original
    edited = target.read_text(encoding="utf-8").replace(pick["name"], "Operator edit")
    target.write_text(edited, encoding="utf-8")
    with pytest.raises(ValueError, match="Refusing to overwrite"):
        refresh.materialize(cache, tmp_path)
    assert target.read_text(encoding="utf-8") == edited
