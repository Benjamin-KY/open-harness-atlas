"""Immutable source selection must fail closed and never execute upstream code."""

import json

import pytest

from scripts.discovery import collect_evidence, review_implementations


@pytest.mark.parametrize("tree", [{"tree": []}, {"tree": [], "truncated": True}])
def test_incomplete_tree_rejected(tree):
    with pytest.raises(ValueError, match="incomplete"):
        review_implementations.select_paths(tree)


def test_selection_excludes_unsafe_and_unbounded_paths():
    paths = [
        "src/provider.py",
        "pyproject.toml",
        "../secret.py",
        ".env",
        "vendor/model.py",
        "node_modules/agent.js",
        "tests/model.py",
    ]
    tree = {
        "truncated": False,
        "tree": [{"path": p, "type": "blob", "size": 10} for p in paths]
        + [{"path": "src/huge_model.py", "type": "blob", "size": 200_001}],
    }
    assert review_implementations.select_paths(tree) == ["pyproject.toml", "src/provider.py"]
    assert review_implementations.select_paths(tree, limit=1) == ["pyproject.toml"]


def test_manifest_heavy_repository_still_selects_implementation():
    tree = {
        "truncated": False,
        "tree": [{"path": f"packages/p{i}/package.json", "type": "blob", "size": 10} for i in range(15)]
        + [{"path": "src/provider.ts", "type": "blob", "size": 10}],
    }
    selected = review_implementations.select_paths(tree)
    assert len(selected) == 4
    assert "src/provider.ts" in selected


@pytest.mark.parametrize("sha", ["main", "../main", "a" * 39, "G" * 40])
def test_invalid_pin_rejected_before_network(monkeypatch, sha):
    calls = []
    monkeypatch.setattr(collect_evidence, "gh_json", lambda endpoint: calls.append(endpoint))
    with pytest.raises(ValueError, match="full lowercase"):
        collect_evidence.collect("example/project", commit_sha=sha)
    assert calls == []


@pytest.mark.parametrize(
    "url",
    [
        "https://github.com/owner\\..\\secret/repo",
        "https://github.com/../repo",
        "https://attacker.example/owner/repo",
        "https://github.com/owner/repo?ref=main",
    ],
)
def test_review_identity_rejected_before_cache_path_creation(url):
    with pytest.raises(ValueError, match="canonical"):
        review_implementations.repository_name(url)


def test_targeted_cache_is_public_and_pinned(tmp_path, monkeypatch):
    monkeypatch.setattr(review_implementations, "CACHE", tmp_path)
    calls = []
    row = {"repo_url": "https://github.com/yc-software/qm", "commit_sha": "a" * 40}

    def collect(name, paths, *, commit_sha):
        calls.append((name, paths, commit_sha))
        return {
            "visibility": "public",
            "commit_sha": commit_sha,
            "sources": {path: {"text": "Reviewed source"} for path in paths},
        }

    monkeypatch.setattr(review_implementations, "collect", collect)
    review_implementations.collect_details(row)
    review_implementations.collect_details(row)
    assert len(calls) == 1
    target = tmp_path / "details" / "yc-software--qm.json"
    cached = json.loads(target.read_text(encoding="utf-8"))
    cached["visibility"] = "private"
    target.write_text(json.dumps(cached), encoding="utf-8")
    with pytest.raises(ValueError, match="public"):
        review_implementations.collect_details(row)
    assert len(calls) == 1


def test_unavailable_targeted_source_is_not_success(tmp_path, monkeypatch):
    monkeypatch.setattr(review_implementations, "CACHE", tmp_path)
    monkeypatch.setattr(review_implementations, "collect", lambda *args, **kwargs: {"sources": {}})
    row = {"repo_url": "https://github.com/yc-software/qm", "commit_sha": "a" * 40}
    with pytest.raises(ValueError, match="unavailable"):
        review_implementations.collect_details(row)
    assert not list((tmp_path / "details").glob("*.json"))


def test_invalid_manifest_cannot_access_cache(tmp_path, monkeypatch):
    manifest = tmp_path / "manifest.jsonl"
    manifest.write_text(
        json.dumps(
            {
                "decision": "included",
                "repo_url": "https://github.com/owner\\..\\secret/repo",
                "commit_sha": "a" * 40,
            }
        ),
        encoding="utf-8",
    )
    cache = tmp_path / "cache"
    monkeypatch.setattr(review_implementations, "MANIFEST", manifest)
    monkeypatch.setattr(review_implementations, "CACHE", cache)
    with pytest.raises(ValueError, match="canonical"):
        review_implementations.main(["--decision", "all"])
    assert not cache.exists()


def test_all_followups_do_not_collect_exclusions(tmp_path, monkeypatch):
    manifest = tmp_path / "manifest.jsonl"
    rows = [
        {"decision": decision, "repo_url": f"https://github.com/owner/{decision}", "commit_sha": "a" * 40}
        for decision in ["included", "deferred", "excluded"]
    ]
    manifest.write_text("\n".join(json.dumps(row) for row in rows), encoding="utf-8")
    monkeypatch.setattr(review_implementations, "MANIFEST", manifest)
    monkeypatch.setattr(review_implementations, "CACHE", tmp_path / "cache")
    calls = []

    def review(row):
        calls.append(row["decision"])
        return {"implementation_selection": {"selected_paths": []}}

    monkeypatch.setattr(review_implementations, "review", review)
    assert review_implementations.main(["--decision", "all"]) == 0
    assert calls == ["included", "deferred"]
