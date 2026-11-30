"""Collect bounded, immutable implementation sources without executing upstream code."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from scripts._atomic import atomic_write_text
from scripts.discovery.collect_evidence import collect
from scripts.discovery.search_window import REPO, gh_json

MANIFEST = REPO / "scripts" / "discovery" / "refresh-2026-11-30.reviewed.jsonl"
CACHE = REPO / ".tmp-discovery" / "sovereignty-quality-2026-11-30"
CODE_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".rs", ".go", ".swift", ".dart", ".sh"}
MANIFEST_NAMES = {
    "pyproject.toml",
    "package.json",
    "Cargo.toml",
    "go.mod",
    "requirements.txt",
    "pubspec.yaml",
}
DETAIL_PATHS = {
    "amap-ml/longhorizon-harness": [
        "src/lh_harness/agent_registry.py",
        "src/lh_harness/adapters/cli_agent.py",
    ],
    "yc-software/qm": ["src/api/routes/admin/custom-providers.ts", "src/loops/runner.ts"],
    "superwesleyhys-ux/factcircuit": ["newsverify/providers.py", "newsverify/core.py"],
    "ciceroyang/agentgate": ["packages/policy/src/evaluate.mjs"],
}


def repository_name(url: str) -> str:
    match = re.fullmatch(r"https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", url)
    if not match or any(part in {".", ".."} for part in match[1].split("/")):
        raise ValueError("Review sources must be canonical HTTPS GitHub repositories")
    return match[1]


def collect_details(row: dict) -> None:
    name = repository_name(row["repo_url"])
    if not re.fullmatch(r"[0-9a-f]{40}", row["commit_sha"]):
        raise ValueError("Targeted review requires a full immutable commit SHA")
    paths = DETAIL_PATHS.get(name.lower())
    if not paths:
        return
    directory = CACHE / "details"
    directory.mkdir(exist_ok=True)
    target = directory / (name.lower().replace("/", "--") + ".json")
    if target.exists():
        cached = json.loads(target.read_text(encoding="utf-8"))
        if cached.get("commit_sha") != row["commit_sha"] or cached.get("visibility") != "public":
            raise ValueError("Targeted source cache does not match the reviewed public commit")
        if all(cached["sources"].get(path, {}).get("text") for path in paths):
            print(f"Retained targeted cache: {name}", flush=True)
            return
    result = collect(name, paths, commit_sha=row["commit_sha"])
    if not all(result["sources"].get(path, {}).get("text") for path in paths):
        raise ValueError(f"{name}: requested targeted implementation sources are unavailable")
    atomic_write_text(target, json.dumps(result, ensure_ascii=True, indent=2) + "\n")
    print(f"Collected targeted implementation sources: {name}", flush=True)


def select_paths(tree: dict, limit: int = 12) -> list[str]:
    if tree.get("truncated") is not False:
        raise ValueError("Repository tree is incomplete or its completeness is unverified")
    paths = []
    for item in tree["tree"]:
        path = item["path"]
        parts = path.split("/")
        if item.get("type") != "blob" or any(p.startswith(".") for p in parts):
            continue
        if any(p.lower() in {"node_modules", "vendor", "dist", "tests", "test", "docs"} for p in parts):
            continue
        if not re.fullmatch(r"[A-Za-z0-9_./-]+", path) or ".." in parts or path.startswith("/"):
            continue
        if Path(path).suffix not in CODE_SUFFIXES and Path(path).name not in MANIFEST_NAMES:
            continue
        if item.get("size", 0) > 200_000:
            continue
        name = Path(path).name
        rank = 0 if name in MANIFEST_NAMES else 1
        relevant = any(
            word in path.lower()
            for word in (
                "provider",
                "backend",
                "model",
                "ollama",
                "llama",
                "policy",
                "guard",
                "verif",
                "agent",
                "router",
                "main",
                "client",
                "runner",
            )
        )
        paths.append((rank, not relevant, path.count("/"), path))
    ordered = sorted(paths)
    manifests = [p[-1] for p in ordered if p[0] == 0][: min(3, limit)]
    code = [p[-1] for p in ordered if p[0] != 0]
    return manifests + code[: max(0, limit - len(manifests))]


def review(row: dict) -> dict:
    name = repository_name(row["repo_url"])
    initial = collect(name, commit_sha=row["commit_sha"])
    canonical = initial["full_name"]
    tree = gh_json(f"repos/{canonical}/git/trees/{initial['commit_sha']}?recursive=1")
    paths = select_paths(tree)
    result = collect(canonical, paths, commit_sha=initial["commit_sha"])
    result["implementation_selection"] = {
        "selection_version": 2,
        "tree_complete": True,
        "eligible_paths": [item["path"] for item in tree["tree"] if item.get("type") == "blob"],
        "selected_paths": paths,
        "limit": 12,
        "runtime_execution": "not-run",
        "selection_method": (
            "Bounded manifests and entrypoint/provider/control paths; not a complete code audit."
        ),
    }
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--decision", choices=["included", "deferred", "all"], default="deferred")
    parser.add_argument("--repo", action="append", default=[])
    parser.add_argument(
        "--include-details", action="store_true", help="Collect the four declared pinned follow-up seams."
    )
    args = parser.parse_args(argv)
    rows = [json.loads(line) for line in MANIFEST.read_text(encoding="utf-8").splitlines()]
    wanted = {name.lower() for name in args.repo}
    rows = [
        row
        for row in rows
        if (
            row["decision"] in {"included", "deferred"}
            if args.decision == "all"
            else row["decision"] == args.decision
        )
        and (not wanted or repository_name(row["repo_url"]).lower() in wanted)
    ]
    if not rows:
        raise ValueError("No reviewed manifest records matched the requested source selection")
    named_rows = [(row, repository_name(row["repo_url"])) for row in rows]
    for row, _name in named_rows:
        if not re.fullmatch(r"[0-9a-f]{40}", row["commit_sha"]):
            raise ValueError("Review requires a full immutable commit SHA")
    CACHE.mkdir(parents=True, exist_ok=True)
    for row, name in named_rows:
        target = CACHE / (name.lower().replace("/", "--") + ".json")
        if target.exists():
            cached = json.loads(target.read_text(encoding="utf-8"))
            if cached["commit_sha"] != row["commit_sha"] or cached.get("visibility") != "public":
                raise ValueError(f"{name}: existing cache does not match reviewed public source")
            if cached.get("implementation_selection", {}).get("selection_version") == 2:
                print(f"Retained pinned cache: {name}", flush=True)
                if args.include_details:
                    collect_details(row)
                continue
        result = review(row)
        atomic_write_text(target, json.dumps(result, ensure_ascii=True, indent=2) + "\n")
        print(
            f"Collected {name}: "
            f"{len(result['implementation_selection']['selected_paths'])} implementation paths",
            flush=True,
        )
        if args.include_details:
            collect_details(row)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
