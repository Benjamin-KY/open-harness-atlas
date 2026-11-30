"""Synchronize current README/docs figures, viewer metadata, and preview captions."""

from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from hashlib import sha256
from html import escape
from pathlib import Path

try:
    from scripts._atomic import atomic_write_text
    from scripts.atlas_snapshot import REPO, AtlasSnapshot, load_snapshot
except ModuleNotFoundError:
    from _atomic import atomic_write_text
    from atlas_snapshot import REPO, AtlasSnapshot, load_snapshot

SITE = "https://benjamin-ky.github.io/open-harness-atlas/"
CATEGORY_ROWS = [
    ("governance", "Governance", "Output contracts, policy, citations, refusal, audit", "governance-matrix"),
    ("agent", "Agent", "Tool-using, multi-turn runtimes", "agent-matrix"),
    ("eval", "Evaluation", "Benchmarks, regression, and application measurement", "eval-matrix"),
    ("redteam", "Red-team", "Adversarial probes and attack-class coverage", "redteam-matrix"),
    ("routing", "Routing", "Provider gateways and inference/backend portability", "routing-matrix"),
    ("education", "Education", "Open-licensed courses, tutorials, and cookbooks", "education-matrix"),
]
PREVIEWS = {
    "all": ("viewer-3d/preview.png", "", "3D catalog"),
    "sovereign": ("viewer-sovereign/preview.png", "#lens=sovereign-harness", "Sovereign candidate lens"),
    "evidence": ("sovereignty-evidence/preview.png", "sovereignty.html", "Independent source evidence"),
    "stack": ("viewer-stack/preview.png", "#chain=sovereign-harness-stack", "Layered sovereign stack"),
}


def replace_block(text: str, name: str, content: str) -> str:
    start, end = f"<!-- BEGIN {name} -->", f"<!-- END {name} -->"
    if text.count(start) != 1 or text.count(end) != 1:
        raise ValueError(f"Expected exactly one {name} presentation block")
    before, _, remainder = text.partition(start)
    _old, found, after = remainder.partition(end)
    if not found:
        raise ValueError(f"Unclosed {name} presentation block")
    return f"{before}{start}\n{content}\n{end}{after}"


def render_status(snapshot: AtlasSnapshot) -> str:
    return "\n".join(
        [
            f"**Current repository version: v{snapshot.version}.**",
            "Figures below are generated from the registry,",
            "graph membership, and evidence records; they are not a sovereignty certification.",
            "",
            "| Surface | Current coverage |",
            "|---|---:|",
            f"| OSI-licensed projects and education resources | **{snapshot.total:,}** |",
            f"| Sovereign discovery candidates | **{len(snapshot.candidates):,}** |",
            f"| Source-reviewed evidence assessments | **{snapshot.source_reviewed}** |",
            f"| Reviewed starting points within the candidate pool | **{snapshot.reviewed_candidates}** |",
            f"| Explicit N/A model-score records (non-inference) | **{snapshot.not_applicable}** |",
            f"| Adjacency edges | **{snapshot.edges:,}** |",
            f"| Directed curated stack links (not verified dependencies) | **{snapshot.stack_links}** |",
            f"| Entry-point lenses / directional supply chains | **{snapshot.lenses} / {snapshot.chains}** |",
            f"| Entries with unavailable or stale adoption metadata | **{snapshot.metadata_missing}** |",
            "",
            "Unreviewed candidates remain discoverable.",
            "Missing metadata is not evidence that a project failed.",
        ]
    )


def render_categories(snapshot: AtlasSnapshot, prefix: str = "docs/") -> str:
    lines = ["| Category | Primary surface | Entries |", "|---|---|---:|"]
    for key, label, description, matrix in CATEGORY_ROWS:
        lines.append(
            f"| [{label}]({prefix}{matrix}.md) | {description} | {snapshot.categories.get(key, 0)} |"
        )
    lines.append(f"| **Total** | | **{snapshot.total}** |")
    return "\n".join(lines)


def render_postures(snapshot: AtlasSnapshot) -> str:
    lines = [
        f"Recorded deployment posture across **{snapshot.total}** entries.",
        "These are curated classifications,",
        "not installation tests or independently verified air-gap guarantees.",
        "",
        "| Posture | Count | Share |",
        "|---|---:|---:|",
    ]
    for key in ("local-only", "local-first", "hybrid", "cloud-first", "api-only"):
        count = snapshot.postures.get(key, 0)
        lines.append(f"| `{key}` | {count} | {100 * count / snapshot.total:.1f}% |")
    return "\n".join(lines)


def figure_revision(root: Path, filename: str) -> str:
    content = (root / "visuals" / filename).read_text(encoding="utf-8")
    return sha256(content.encode("utf-8")).hexdigest()[:16]


def render_figure(root: Path, filename: str, prefix: str, label: str) -> str:
    return f"![{label}]({prefix}{filename}?v={figure_revision(root, filename)})"


def render_metadata(snapshot: AtlasSnapshot, kind: str, hero_revision: str = "") -> str:
    description = (
        f"{snapshot.total} OSS projects and education resources; "
        f"{len(snapshot.candidates)} sovereign discovery candidates. "
        "Review status is separate; candidate membership is not certification."
    )
    url = SITE if kind == "3D" else SITE + "2d.html"
    image = f"{SITE}hero.png?v={hero_revision or snapshot.revision}"
    return "\n".join(
        [
            f'<meta name="description" content="{description}">',
            f'<meta name="atlas-version" content="{escape(snapshot.version, quote=True)}">',
            f'<meta name="atlas-data-revision" content="{snapshot.revision}">',
            f'<meta property="og:title" content="open-harness-atlas - {kind} knowledge graph">',
            f'<meta property="og:description" content="{description}">',
            '<meta property="og:type" content="website">',
            f'<meta property="og:url" content="{url}">',
            f'<meta property="og:image" content="{image}">',
            '<meta property="og:image:type" content="image/png">',
            '<meta property="og:image:width" content="1200">',
            '<meta property="og:image:height" content="630">',
            f'<meta property="og:image:alt" content="{snapshot.total} catalog entries; '
            f"{len(snapshot.candidates)} sovereign candidates; "
            f'{snapshot.source_reviewed} source assessments">',
            '<meta name="twitter:card" content="summary_large_image">',
            f'<meta name="twitter:image" content="{image}">',
        ]
    )


def render_previews(snapshot: AtlasSnapshot, root: Path) -> str:
    metadata = json.loads((root / "visuals" / "previews.json").read_text(encoding="utf-8"))
    expected = {
        "entries": snapshot.total,
        "edges": snapshot.edges,
        "candidates": len(snapshot.candidates),
        "assessments": snapshot.source_reviewed,
        "lenses": snapshot.lenses,
        "chains": snapshot.chains,
        "stack_revision": snapshot.stack_revision,
    }
    if metadata["coverage"] != expected:
        raise ValueError("Screenshots have stale coverage; run scripts/capture_previews.py")
    captured = datetime.fromisoformat(metadata["captured_at"]).strftime("%B %d, %Y")
    lines = []
    for key, (path, url, label) in PREVIEWS.items():
        record = metadata["previews"][key]
        image = root / "visuals" / path
        if record["path"] != path or sha256(image.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError(f"Preview provenance mismatch: {path}")
        detail = {
            "all": f"{snapshot.total} catalog entries and {snapshot.edges:,} adjacency edges",
            "sovereign": f"{len(snapshot.candidates)} discovery candidates, not certified deployments",
            "evidence": f"{snapshot.source_reviewed} bounded source assessments, with unknowns explicit",
            "stack": f"{snapshot.stack_layers['sovereign-harness-stack']} role-labelled layers with "
            f"{snapshot.stack_layers['sovereign-harness-stack'] - 1} curated links; "
            "integration is not prevalidated",
        }[key]
        lines.extend(
            [
                f"### {label}",
                "",
                f"[![{label}: {detail}](visuals/{path}?v={record['sha256'][:16]})]({SITE}{url})",
                "",
                f"*Captured {captured}: {detail}. Click to open the live view.*",
                "",
            ]
        )
    return "\n".join(lines).rstrip()


def outputs(snapshot: AtlasSnapshot, root: Path, metadata_only: bool = False) -> dict[Path, str]:
    result = {}
    hero_revision = figure_revision(root, "hero.svg")
    stack_script = (root / "visuals" / "stack-view.js").read_text(encoding="utf-8")
    if re.search(r"</script", stack_script, re.IGNORECASE):
        raise ValueError("Stack renderer contains a reserved closing-script token")
    for filename, kind in (("index.html", "3D"), ("2d.html", "2D")):
        path = root / "visuals" / filename
        result[path] = replace_block(
            path.read_text(encoding="utf-8"), "ATLAS META", render_metadata(snapshot, kind, hero_revision)
        )
        result[path] = replace_block(
            result[path], "ATLAS STACK SCRIPT", "<script>\n" + stack_script + "\n</script>"
        )
    if metadata_only:
        return result
    path = root / "README.md"
    text = path.read_text(encoding="utf-8")
    for name, content in (
        ("ATLAS STATUS", render_status(snapshot)),
        ("ATLAS CATEGORIES", render_categories(snapshot)),
        ("ATLAS PREVIEWS", render_previews(snapshot, root)),
        (
            "ATLAS HERO",
            render_figure(root, "hero.svg", "visuals/", "Current catalog, candidate, and source coverage"),
        ),
        (
            "ATLAS POSTURE FIGURE",
            render_figure(
                root, "deployment-posture.svg", "visuals/", "Current recorded deployment posture by category"
            ),
        ),
        (
            "ATLAS SOVEREIGN FIGURE",
            render_figure(
                root,
                "sovereignty-overview.svg",
                "visuals/",
                "Discovery and bounded source evidence are independent",
            ),
        ),
    ):
        text = replace_block(text, name, content)
    result[path] = text
    for relative, block, content in (
        ("docs/taxonomy.md", "ATLAS CATEGORIES", render_categories(snapshot, "")),
        ("docs/deployment-posture.md", "ATLAS POSTURES", render_postures(snapshot)),
        ("docs/ROADMAP.md", "ATLAS STATUS", render_status(snapshot)),
        (
            "docs/deployment-posture.md",
            "ATLAS POSTURE FIGURE",
            render_figure(
                root,
                "deployment-posture.svg",
                "../visuals/",
                "Current recorded deployment posture by category",
            ),
        ),
        (
            "docs/sovereign-harnesses.md",
            "ATLAS SOVEREIGN FIGURE",
            render_figure(
                root,
                "sovereignty-overview.svg",
                "../visuals/",
                "Discovery and bounded source evidence are independent",
            ),
        ),
    ):
        path = root / relative
        result[path] = replace_block(result.get(path) or path.read_text(encoding="utf-8"), block, content)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--metadata-only", action="store_true", help="Prepare viewer headers before preview capture."
    )
    args = parser.parse_args(argv)
    rendered = outputs(load_snapshot(REPO), REPO, args.metadata_only)
    drift = [path for path, content in rendered.items() if path.read_text(encoding="utf-8") != content]
    if args.check:
        if drift:
            print("Presentation drift: " + ", ".join(str(path.relative_to(REPO)) for path in drift))
            return 1
        print("README, current documentation, viewer metadata, and preview provenance are current.")
        return 0
    for path in drift:
        atomic_write_text(path, rendered[path])
        print(f"Wrote {path.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
