"""Discover dated harness candidates without silently claiming exhaustive coverage.

Uses authenticated, read-only GitHub REST calls through ``gh``. Search results
are candidates, not registry entries. Repository birthdays are not release dates.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode, urlparse

import yaml

from scripts._atomic import atomic_write_text

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "scripts" / "discovery"
QUERIES = {
    "agent": [
        '"agent harness"',
        '"agent framework"',
        '"coding agent"',
        '"agent runtime"',
        "topic:agent-framework",
        "topic:agent-orchestration",
        "topic:computer-use",
        '"multi-agent framework"',
        '"browser agent"',
    ],
    "eval": [
        '"evaluation harness"',
        '"agent benchmark"',
        '"llm benchmark"',
        "topic:llm-evaluation",
        "topic:agent-evaluation",
        '"evaluation framework" llm',
    ],
    "redteam": [
        '"red team" llm',
        '"red teaming" agent',
        '"prompt injection"',
        '"jailbreak" benchmark',
        "topic:llm-security",
        "topic:ai-security",
    ],
    "routing": [
        '"llm gateway"',
        '"model router"',
        '"inference server" llm',
        "topic:llm-routing",
        "topic:openai-compatible-api",
    ],
    "governance": [
        '"llm guardrails"',
        '"agent governance"',
        '"policy enforcement" agent',
        "topic:ai-guardrails",
        '"structured output" llm',
    ],
    "education": [
        '"agent harness" tutorial',
        '"llm course"',
        '"agentic" cookbook',
        "topic:llm-from-scratch",
    ],
    "sovereign": [
        "sovereign harness",
        '"sovereign" agent',
        '"local-first" harness',
        '"offline" harness',
        '"air-gapped" agent',
    ],
}


def parse_window(since: str, until: str) -> tuple[date, date]:
    start, end = date.fromisoformat(since), date.fromisoformat(until)
    if start > end:
        raise ValueError("--since must not be later than --until")
    return start, end


def canonical_repo(url: str) -> str:
    parsed = urlparse(url)
    path = parsed.path.rstrip("/")
    if path.lower().endswith(".git"):
        path = path[:-4]
    return f"{parsed.netloc.lower()}{path.lower()}"


def existing_repos() -> set[str]:
    return {
        canonical_repo(yaml.safe_load(p.read_text(encoding="utf-8"))["repo_url"])
        for p in (REPO / "registry").glob("*/*.yaml")
        if not p.name.startswith("_")
    }


def gh_json(endpoint: str) -> dict:
    for attempt in range(3):
        proc = subprocess.run(
            ["gh", "api", endpoint],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=120,
            check=False,
        )
        if proc.returncode == 0:
            result = json.loads(proc.stdout)
            if not isinstance(result, dict):
                raise ValueError(f"Expected a GitHub object from {endpoint}")
            return result
        message = proc.stderr.strip()
        if "rate limit" not in message.lower() or attempt == 2:
            raise RuntimeError(f"GitHub GET failed: {message}")
        print("GitHub rate limit: waiting 65 seconds before retry.", flush=True)
        time.sleep(65)
    raise RuntimeError("GitHub retries exhausted")


def search(query: str, since: date, until: date, limit: int) -> tuple[list[dict], dict]:
    fields = "" if "in:" in query else " in:name,description"
    qualified = f"{query}{fields} created:{since}..{until} archived:false fork:false is:public"
    records: list[dict] = []
    total = 0
    page = 1
    while True:
        endpoint = "search/repositories?" + urlencode(
            {
                "q": qualified,
                "per_page": min(100, limit),
                "page": page,
                "sort": "stars",
                "order": "desc",
            }
        )
        result = gh_json(endpoint)
        if result.get("incomplete_results"):
            raise RuntimeError(f"GitHub returned incomplete search results: {qualified}")
        total = result["total_count"]
        records.extend(result["items"])
        if len(records) >= min(total, limit, 1000) or not result["items"]:
            break
        page += 1
    records = records[:limit]
    if any(record.get("private") is not False for record in records):
        raise ValueError("Discovery refuses private or visibility-unverified repositories")
    return records, {
        "query": qualified,
        "total_count": total,
        "retrieved": len(records),
        "truncated": total > len(records),
    }


def merge_hit(candidates: dict[str, dict], hit: dict, query: str, category: str) -> None:
    key = canonical_repo(hit["html_url"])
    if key not in candidates:
        candidates[key] = {
            field: hit.get(field)
            for field in (
                "full_name",
                "html_url",
                "description",
                "created_at",
                "pushed_at",
                "language",
                "license",
                "stargazers_count",
                "homepage",
                "default_branch",
                "private",
            )
        }
        candidates[key]["owner_type"] = hit["owner"]["type"]
        candidates[key]["matched_queries"] = []
        candidates[key]["matched_categories"] = []
    record = candidates[key]
    if query not in record["matched_queries"]:
        record["matched_queries"].append(query)
    if category not in record["matched_categories"]:
        record["matched_categories"].append(category)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--since", required=True)
    parser.add_argument("--until", required=True)
    parser.add_argument("--limit", type=int, default=100, help="Per-query cap (1..1000).")
    parser.add_argument("--stem", default="window", help="Output filename stem, not a path.")
    args = parser.parse_args(argv)
    try:
        since, until = parse_window(args.since, args.until)
    except ValueError as exc:
        parser.error(str(exc))
    if not 1 <= args.limit <= 1000:
        parser.error("--limit must be between 1 and 1000")
    if not args.stem or any(c not in "abcdefghijklmnopqrstuvwxyz0123456789-_" for c in args.stem):
        parser.error("--stem must contain only lowercase ASCII letters, digits, '-' or '_'")
    known = existing_repos()
    candidates: dict[str, dict] = {}
    coverage = []
    work = [(category, query, since, until) for category, queries in QUERIES.items() for query in queries]
    # Monthly name-only coverage catches new runtimes with no canonical topic tags.
    cursor = since
    while cursor <= until:
        following = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)
        end = min(until, following - timedelta(days=1))
        work.append(("harness", "harness in:name", cursor, end))
        cursor = following
    for category, query, start, end in work:
        hits, report = search(query, start, end, args.limit)
        report["category_hint"] = category
        coverage.append(report)
        for hit in hits:
            if not since.isoformat() <= hit["created_at"][:10] <= until.isoformat():
                raise ValueError(f"GitHub returned an out-of-window repo: {hit['full_name']}")
            merge_hit(candidates, hit, report["query"], category)
        print(f"[{category}] {query}: {len(hits)}/{report['total_count']}", flush=True)
    rows = sorted(candidates.values(), key=lambda r: (-r["stargazers_count"], r["full_name"].lower()))
    for row in rows:
        row["already_registered"] = canonical_repo(row["html_url"]) in known
    report = {
        "checked_at": datetime.now(UTC).isoformat(),
        "since": str(since),
        "until": str(until),
        "per_query_limit": args.limit,
        "unique_repositories": len(rows),
        "already_registered": sum(row["already_registered"] for row in rows),
        "scope": "Ranked GitHub discovery, not an exhaustive inventory or license/scope review.",
        "queries": coverage,
    }
    atomic_write_text(
        OUT / f"{args.stem}.candidates.jsonl",
        "".join(json.dumps(row, ensure_ascii=True) + "\n" for row in rows),
    )
    atomic_write_text(OUT / f"{args.stem}.coverage.json", json.dumps(report, indent=2) + "\n")
    print(f"Saved {len(rows)} unique candidates; {sum(q['truncated'] for q in coverage)} capped queries.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
