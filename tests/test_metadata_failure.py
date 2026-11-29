"""Unavailable source metadata must not masquerade as a fresh successful snapshot."""

import json

import pytest

from scripts import compute_tier, refresh_metadata


@pytest.mark.parametrize(
    "metadata",
    [
        {"private": True},
        {"private": None},
        {"description": "Visibility unverified"},
    ],
)
def test_fetch_rejects_private_or_unverified_repository(monkeypatch, metadata):
    calls = []

    def request(path, token):
        calls.append(path)
        return metadata

    monkeypatch.setattr(refresh_metadata, "_gh_request", request)
    assert refresh_metadata._fetch_one("example", "project", None) is None
    assert calls == ["/repos/example/project"]


def test_failed_refresh_retains_history_and_marks_unknown(tmp_path, monkeypatch):
    original = {
        "created_at": "2023-01-01T00:00:00Z",
        "snapshots": [
            {
                "refreshed_at": "2026-06-15T00:00:00Z",
                "stars": 35000,
                "last_commit_at": "2026-06-14T00:00:00Z",
            }
        ],
    }
    sidecar = tmp_path / "example.json"
    sidecar.write_text(json.dumps(original), encoding="utf-8")
    monkeypatch.setattr(refresh_metadata, "METADATA_DIR", tmp_path)
    monkeypatch.setattr(
        refresh_metadata,
        "_iter_entries",
        lambda: [
            ("example", tmp_path / "example.yaml", {"repo_url": "https://github.com/example/project"}),
        ],
    )
    monkeypatch.setattr(refresh_metadata, "_fetch_one", lambda *args: None)
    assert refresh_metadata.main(["--only", "example", "--sleep", "0"]) == 1
    recorded = json.loads(sidecar.read_text(encoding="utf-8"))
    assert recorded["snapshots"] == original["snapshots"]
    assert recorded["created_at"] == original["created_at"]
    assert recorded["metadata_fetch_failure"]["reason"]
    monkeypatch.setattr(compute_tier, "METADATA_DIR", tmp_path)
    monkeypatch.setattr(compute_tier, "_iter_entries", lambda: [("example", tmp_path / "example.yaml")])
    assert compute_tier.compute_all() == {"example": "unknown"}


def test_successful_refresh_clears_failure_without_losing_history():
    old = {
        "created_at": "2023-01-01T00:00:00Z",
        "metadata_fetch_failure": {"reason": "lookup failed"},
        "snapshots": [{"refreshed_at": "2026-06-15T00:00:00Z", "stars": 100}],
    }
    fresh = {
        "refreshed_at": "2026-11-30T00:00:00Z",
        "stars": 200,
        "created_at": old["created_at"],
    }
    merged = refresh_metadata._merge_snapshot(old, fresh)
    assert "metadata_fetch_failure" not in merged
    assert merged["snapshots"] == [old["snapshots"][0], {"refreshed_at": fresh["refreshed_at"], "stars": 200}]


def test_check_mode_reports_failed_refresh_without_writing(tmp_path, monkeypatch):
    sidecar = tmp_path / "example.json"
    original = '{"snapshots": []}\n'
    sidecar.write_text(original, encoding="utf-8")
    monkeypatch.setattr(refresh_metadata, "METADATA_DIR", tmp_path)
    monkeypatch.setattr(
        refresh_metadata,
        "_iter_entries",
        lambda: [
            ("example", tmp_path / "example.yaml", {"repo_url": "https://github.com/example/project"}),
        ],
    )
    monkeypatch.setattr(refresh_metadata, "_fetch_one", lambda *args: None)
    assert refresh_metadata.main(["--check", "--only", "example", "--sleep", "0"]) == 1
    assert sidecar.read_text(encoding="utf-8") == original


def test_failed_fetch_does_not_overwrite_corrupt_history(tmp_path, monkeypatch):
    sidecar = tmp_path / "example.json"
    original = '{"snapshots": ['
    sidecar.write_text(original, encoding="utf-8")
    monkeypatch.setattr(refresh_metadata, "METADATA_DIR", tmp_path)
    monkeypatch.setattr(
        refresh_metadata,
        "_iter_entries",
        lambda: [
            ("example", tmp_path / "example.yaml", {"repo_url": "https://github.com/example/project"}),
        ],
    )
    monkeypatch.setattr(refresh_metadata, "_fetch_one", lambda *args: None)
    with pytest.raises(json.JSONDecodeError):
        refresh_metadata.main(["--only", "example", "--sleep", "0"])
    assert sidecar.read_text(encoding="utf-8") == original
