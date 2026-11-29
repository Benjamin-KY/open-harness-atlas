"""Focused regression tests for dated discovery and canonical repo deduplication."""

from datetime import date

import pytest

from scripts.discovery import search_window


def test_window_rejects_reversed_dates():
    with pytest.raises(ValueError, match="later"):
        search_window.parse_window("2026-11-30", "2026-06-30")


def test_merge_deduplicates_url_case_and_collects_queries():
    candidates = {}
    hit = {
        "html_url": "https://github.com/Example/Harness",
        "full_name": "Example/Harness",
        "owner": {"type": "Organization"},
    }
    search_window.merge_hit(candidates, hit, "agent query", "agent")
    search_window.merge_hit(
        candidates,
        {**hit, "html_url": "https://github.com/example/harness/"},
        "sovereign query",
        "sovereign",
    )
    assert len(candidates) == 1
    row = next(iter(candidates.values()))
    assert row["matched_queries"] == ["agent query", "sovereign query"]
    assert row["matched_categories"] == ["agent", "sovereign"]


def test_search_records_truncation_without_claiming_complete(monkeypatch):
    monkeypatch.setattr(
        search_window,
        "gh_json",
        lambda _: {
            "total_count": 5000,
            "incomplete_results": False,
            "items": [{"id": 1, "private": False}],
        },
    )
    hits, coverage = search_window.search("harness", date(2026, 6, 30), date(2026, 11, 30), 1)
    assert hits == [{"id": 1, "private": False}]
    assert coverage["truncated"] is True
    assert coverage["total_count"] == 5000


def test_search_does_not_treat_incomplete_response_as_success(monkeypatch):
    monkeypatch.setattr(
        search_window,
        "gh_json",
        lambda _: {
            "total_count": 1,
            "incomplete_results": True,
            "items": [],
        },
    )
    with pytest.raises(RuntimeError, match="incomplete"):
        search_window.search("harness", date(2026, 6, 30), date(2026, 11, 30), 100)


def test_search_requires_public_visibility_even_if_api_ignores_qualifier(monkeypatch):
    endpoints = []

    def response(endpoint):
        endpoints.append(endpoint)
        return {"total_count": 1, "incomplete_results": False, "items": [{"private": True}]}

    monkeypatch.setattr(search_window, "gh_json", response)
    with pytest.raises(ValueError, match="private"):
        search_window.search("harness", date(2026, 6, 30), date(2026, 11, 30), 100)
    assert "is%3Apublic" in endpoints[0]
