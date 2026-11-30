"""Cache primary GitHub sources for curator review; never execute upstream code."""

from __future__ import annotations

import argparse
import base64
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote

from scripts._atomic import atomic_write_text
from scripts.discovery.search_window import REPO, gh_json


def collect(
    full_name: str,
    extra_paths: list[str] | None = None,
    *,
    commit_sha: str | None = None,
) -> dict:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", full_name):
        raise ValueError(f"Invalid GitHub owner/repo: {full_name!r}")
    if commit_sha is not None and not re.fullmatch(r"[0-9a-f]{40}", commit_sha):
        raise ValueError("Source commit must be a full lowercase hexadecimal SHA")
    resources = [("readme", "readme"), ("license", "license")]
    for path in extra_paths or []:
        if not re.fullmatch(r"[A-Za-z0-9_./-]+", path) or ".." in path.split("/") or path.startswith("/"):
            raise ValueError(f"Invalid repository-relative source path: {path!r}")
        resources.append((path, f"contents/{quote(path, safe='/')}"))
    endpoint = f"repos/{full_name}"
    meta = gh_json(endpoint)
    if meta.get("private") is not False:
        raise ValueError(f"{full_name}: only explicitly public repositories may be collected")
    canonical = meta["full_name"]
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", canonical):
        raise ValueError("GitHub returned an invalid canonical repository identity")
    record = {
        "full_name": canonical,
        "requested_repo": full_name,
        "checked_at": datetime.now(UTC).isoformat(),
        "repo_url": meta["html_url"],
        "created_at": meta["created_at"],
        "language": meta["language"],
        "description": meta["description"],
        "license": (meta.get("license") or {}).get("spdx_id"),
        "stars": meta["stargazers_count"],
        "archived": meta["archived"],
        "fork": meta["fork"],
        "owner_type": meta["owner"]["type"],
        "default_branch": meta["default_branch"],
        "visibility": "public",
        "sources": {},
    }
    head = gh_json(f"repos/{canonical}/commits/{commit_sha or meta['default_branch']}")
    if commit_sha is not None and head["sha"] != commit_sha:
        raise ValueError("GitHub did not resolve the requested immutable source commit")
    record["commit_sha"] = head["sha"]
    for kind, resource in resources:
        try:
            source = gh_json(f"repos/{canonical}/{resource}?ref={head['sha']}")
        except RuntimeError as exc:
            record["sources"][kind] = {"error": str(exc)}
            print(f"{canonical}: {kind} unavailable: {exc}", flush=True)
            continue
        if source.get("encoding") != "base64":
            raise ValueError(f"Unsupported source encoding for {canonical}/{resource}")
        content = base64.b64decode(source["content"]).decode("utf-8", errors="replace")
        record["sources"][kind] = {
            "path": source["path"],
            "blob_sha": source["sha"],
            "url": f"https://github.com/{canonical}/blob/{head['sha']}/{source['path']}",
            "text": content,
        }
    return record


def audit_public_cache(output: Path) -> None:
    """Verify visibility without replacing the commit-pinned source snapshot."""
    paths = sorted(output.glob("*.json"))
    if not paths:
        raise ValueError(f"{output}: no cached sources to audit")
    for path in paths:
        record = json.loads(path.read_text(encoding="utf-8"))
        name = record["full_name"]
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", name):
            raise ValueError(f"{path}: invalid repository identity")
        meta = gh_json(f"repos/{name}")
        if meta.get("private") is not False or meta["full_name"].lower() != name.lower():
            raise ValueError(f"{name}: public canonical identity could not be verified")
        record["visibility"] = "public"
        record["visibility_checked_at"] = datetime.now(UTC).isoformat()
        atomic_write_text(path, json.dumps(record, ensure_ascii=True, indent=2) + "\n")
    print("Public visibility checked; pinned source commits preserved.", flush=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repos", nargs="*")
    parser.add_argument("--path", action="append", default=[], help="Additional repository-relative source.")
    parser.add_argument("--audit-public-cache", action="store_true")
    args = parser.parse_args(argv)
    output = REPO / ".tmp-discovery" / "refresh-2026-11-30"
    output.mkdir(parents=True, exist_ok=True)
    if args.audit_public_cache:
        audit_public_cache(output)
    if not args.repos and not args.audit_public_cache:
        parser.error("provide repositories or --audit-public-cache")
    for full_name in args.repos:
        record = collect(full_name, args.path)
        filename = full_name.lower().replace("/", "--") + ".json"
        atomic_write_text(output / filename, json.dumps(record, ensure_ascii=True, indent=2) + "\n")
        print(f"Cached {record['full_name']} ({record['created_at']}, {record['license']})", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
