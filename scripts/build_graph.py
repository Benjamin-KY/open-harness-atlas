"""Build a force-directed knowledge-graph visualization from the registry.

Outputs:
  visuals/graph.svg          — static high-quality force-directed graph
                               (every entry as a node, adjacency edges,
                                category-colored, node-size by degree)
  visuals/graph-data.json    — the nodes + edges + metadata payload
                               used by the interactive HTML viewer
                               (consumed by visuals/index.html)
"""
import argparse
import json
from collections import defaultdict
from datetime import UTC, datetime
from io import StringIO
from pathlib import Path

import matplotlib.pyplot as plt
import networkx as nx
import yaml
from adjustText import adjust_text

try:
    from scripts._atomic import atomic_write_text
except ModuleNotFoundError:
    from _atomic import atomic_write_text  # type: ignore[no-redef]

try:
    from scripts.sovereignty import evidence_summary, load_evidence
except ModuleNotFoundError:
    from sovereignty import evidence_summary, load_evidence  # type: ignore[no-redef]

try:
    from scripts.build_sovereignty import OUTPUT as OUT_EVIDENCE
    from scripts.build_sovereignty import render as render_evidence
except ModuleNotFoundError:
    from build_sovereignty import OUTPUT as OUT_EVIDENCE
    from build_sovereignty import render as render_evidence

try:
    from scripts.build_frontdoor import main as build_frontdoor
except ModuleNotFoundError:
    from build_frontdoor import main as build_frontdoor

try:
    from scripts.stack_graph import build_stack_links
except ModuleNotFoundError:
    from stack_graph import build_stack_links

REPO = Path(__file__).resolve().parent.parent
REG = REPO / "registry"
OUT_SVG = REPO / "visuals" / "graph.svg"
OUT_JSON = REPO / "visuals" / "graph-data.json"
TIERS_PATH = REG / "_metadata" / "_tiers.json"
VELOCITY_PATH = REG / "_metadata" / "_velocity.json"
METADATA_DIR = REG / "_metadata"
USE_CASES_PATH = REPO / "companion" / "use_cases.yaml"
SUPPLY_CHAINS_PATH = REPO / "companion" / "supply_chains.yaml"
# Per-node sparkline data: how many recent star counts to emit per node.
SPARK_MAX_POINTS = 12

# A sidecar whose most-recent refreshed_at is older than this is treated
# as `data_missing` even if a tier was successfully computed from the
# stale data — the tier reflects pre-staleness reality but downstream
# adoption signals can no longer be trusted. 60 days is roughly 2x the
# refresh-metadata weekly cadence, so this only fires when the refresh
# job has been skipping an entry for multiple cycles (rate-limit, SAML
# block, repo gone). The viewer renders these as dotted-outlined +
# faded to flag them for curator follow-up.
SIDECAR_STALE_DAYS = 60

# BRAND palette (mirrors harmless-harnesses + scripts/build_visuals.py).
CAT_COLOR = {
    "governance": "#1f3a5f",
    "agent":      "#d68910",
    "eval":       "#28a745",
    "redteam":    "#c0392b",
    "routing":    "#3498db",
    "education":  "#7d3c98",
}
CAT_ORDER = ["governance", "agent", "eval", "redteam", "routing", "education"]
TIER_ORDER = ["landmark", "canonical", "established", "emerging", "dormant", "frontier", "unknown"]

# Per-tier visual encoding for the interactive (3D + 2D) viewers.
# The static SVG keeps a simpler encoding to stay legible at A4 print size.
TIER_OPACITY = {
    "landmark":    1.00,
    "canonical":   0.95,
    "established": 1.00,
    "emerging":    0.70,
    "dormant":     0.50,
    "frontier":    0.40,
    "unknown":     0.40,
}
TIER_RADIUS_MULTIPLIER = {
    "landmark":    1.30,
    "canonical":   1.10,
    "established": 1.00,
    "emerging":    0.85,
    "dormant":     0.80,
    "frontier":    0.70,
    "unknown":     0.70,
}
# `unknown` uses a distinct "dotted" stroke so operators can tell at a
# glance "this is a failed fetch / SSO-blocked org" apart from a
# `frontier` entry that legitimately has no adoption signal yet. `dormant`
# stays solid because the data IS present — the entry just hasn't been
# touched in 18+ months; that's a real signal, not a missing-data signal.
# The 2D viewer maps these to SVG stroke-dasharray patterns; the 3D viewer
# overlays a faint ring on `data_missing` nodes (set below in the payload).
TIER_OUTLINE = {
    "landmark":    "solid",
    "canonical":   "solid",
    "established": "solid",
    "emerging":    "solid",
    "dormant":     "solid",
    "frontier":    "dashed",
    "unknown":     "dotted",
}


def load_tiers() -> dict[str, str]:
    """Load id -> tier mapping. Returns {} if _tiers.json missing."""
    if not TIERS_PATH.exists():
        return {}
    try:
        return json.loads(TIERS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def load_velocity() -> dict[str, dict]:
    """Load id -> velocity stats. Returns {} if _velocity.json missing."""
    if not VELOCITY_PATH.exists():
        return {}
    try:
        return json.loads(VELOCITY_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def load_use_cases() -> tuple[list[dict], dict[str, list[dict]]]:
    """Load companion/use_cases.yaml and return (use_cases_list, by_entry_id).

    `by_entry_id[entry_id]` is a list of {id, level} dicts where
    `level in ("featured", "recommended", "auto")`. The viewer uses this
    to render per-entry "in N use cases" hints and to filter by lens.
    """
    if not USE_CASES_PATH.exists():
        return [], {}
    raw = yaml.safe_load(USE_CASES_PATH.read_text(encoding="utf-8")) or {}
    return raw.get("use_cases", []) or [], {}


def load_supply_chains() -> list[dict]:
    if not SUPPLY_CHAINS_PATH.exists():
        return []
    raw = yaml.safe_load(SUPPLY_CHAINS_PATH.read_text(encoding="utf-8")) or {}
    return raw.get("supply_chains", []) or []


def _matches_use_case(entry: dict, filters: dict, source_eligible: set[str]) -> bool:
    for field, filter_key in (
        ("category", "categories"),
        ("subcategory", "subcategories"),
        ("deployment_posture", "deployment_postures"),
    ):
        allowed = filters.get(filter_key) or []
        if allowed and entry.get(field) not in allowed:
            return False
    if filters.get("require_source_review") and entry["id"] not in source_eligible:
        return False
    minimum = filters.get("min_model_agnostic_score")
    if minimum is not None:
        score = entry.get("model_agnostic_score")
        independent = filters.get("include_model_independent") and (
            entry.get("model_interface") == "model-independent"
        )
        if not independent and (not isinstance(score, int) or score < minimum):
            return False
    return True


def resolve_use_case_membership(
    use_cases: list[dict],
    entries: list[dict],
    *,
    assessments: dict[str, dict] | None = None,
) -> tuple[dict[str, list[dict]], list[dict]]:
    """Compute per-entry use-case membership.

    Returns:
        membership: {entry_id: [{id, level}, ...]} sorted by level priority.
        enriched:   the same use_cases list with an added `members.auto`
                    array (IDs picked up by auto_match) so the viewer can
                    show the full membership without a second pass.

    Levels (highest precedence first): featured > recommended > auto.
    An entry only carries the highest level it qualifies for in a given
    use case (so a featured entry is never double-counted as recommended).
    """
    by_id = {e["id"]: e for e in entries}
    membership: dict[str, list[dict]] = defaultdict(list)
    enriched: list[dict] = []

    for uc in use_cases:
        uc_id = uc["id"]
        featured = [eid for eid in (uc.get("featured") or []) if eid in by_id]
        recommended = [
            eid for eid in (uc.get("recommended") or [])
            if eid in by_id and eid not in featured
        ]
        auto: list[str] = []
        auto_match = uc.get("auto_match") or {}
        cats = set(auto_match.get("categories") or [])
        subs = set(auto_match.get("subcategories") or [])
        postures = set(auto_match.get("deployment_postures") or [])
        min_score = auto_match.get("min_model_agnostic_score")
        include_independent = auto_match.get("include_model_independent", False)
        require_source = auto_match.get("require_source_review", False)
        eligible = set()
        if require_source:
            eligible = {
                eid for eid, assessment in (assessments or {}).items()
                if assessment["evidence_level"] == "source-reviewed"
            }
        if require_source or postures or min_score is not None or include_independent:
            featured = [eid for eid in featured if _matches_use_case(by_id[eid], auto_match, eligible)]
            recommended = [
                eid for eid in recommended if _matches_use_case(by_id[eid], auto_match, eligible)
            ]
        if cats or subs or postures or min_score is not None or include_independent or require_source:
            already = set(featured) | set(recommended)
            for e in entries:
                if e["id"] in already:
                    continue
                if _matches_use_case(e, auto_match, eligible):
                    auto.append(e["id"])

        for eid in featured:
            membership[eid].append({"id": uc_id, "level": "featured"})
        for eid in recommended:
            membership[eid].append({"id": uc_id, "level": "recommended"})
        for eid in auto:
            membership[eid].append({"id": uc_id, "level": "auto"})

        enriched.append({
            **uc,
            "members": {
                "featured": featured,
                "recommended": recommended,
                "auto": sorted(auto),
            },
        })

    return membership, enriched


def load_spark(entry_id: str) -> list[int]:
    """Return up to SPARK_MAX_POINTS recent star counts for an entry."""
    sidecar_path = METADATA_DIR / f"{entry_id}.json"
    if not sidecar_path.exists():
        return []
    try:
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    snapshots = sidecar.get("snapshots")
    if not isinstance(snapshots, list):
        return []
    pts: list[int] = []
    for snap in snapshots[-SPARK_MAX_POINTS:]:
        stars = snap.get("stars")
        if isinstance(stars, int):
            pts.append(stars)
    return pts


def _sidecar_latest_refresh(entry_id: str, metadata_dir: Path | None = None) -> datetime | None:
    """Return the most-recent ``refreshed_at`` from a sidecar, or ``None``.

    Handles both the snapshot shape (``snapshots`` array, current) and
    the legacy flat shape (top-level ``refreshed_at``, pre-Phase-4 entries
    that haven't been re-refreshed since the refactor). Returns ``None``
    if the sidecar is missing, unparseable, or has no usable timestamp.
    """
    base = metadata_dir or METADATA_DIR
    sidecar_path = base / f"{entry_id}.json"
    if not sidecar_path.exists():
        return None
    try:
        sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    if not isinstance(sidecar, dict):
        return None
    ts: str | None = None
    snapshots = sidecar.get("snapshots")
    if isinstance(snapshots, list) and snapshots:
        ts = snapshots[-1].get("refreshed_at") if isinstance(snapshots[-1], dict) else None
    if ts is None:
        ts = sidecar.get("refreshed_at")
    if not isinstance(ts, str):
        return None
    try:
        return datetime.strptime(ts.replace("Z", "+0000"), "%Y-%m-%dT%H:%M:%S%z")
    except ValueError:
        try:
            return datetime.fromisoformat(ts.replace("Z", "+00:00"))
        except ValueError:
            return None


def is_sidecar_stale(
    entry_id: str,
    *,
    stale_days: int = SIDECAR_STALE_DAYS,
    now: datetime | None = None,
    metadata_dir: Path | None = None,
) -> bool:
    """``True`` when the sidecar's latest refresh is older than ``stale_days``.

    A missing sidecar / unparseable JSON / no timestamp returns ``False``
    here — that case is already covered by the tier-unknown path of
    ``data_missing``. We only want this helper to fire for the
    *stale-but-present* case so the two conditions are independently
    distinguishable in tests and downstream tooling.
    """
    latest = _sidecar_latest_refresh(entry_id, metadata_dir=metadata_dir)
    if latest is None:
        return False
    reference = now or datetime.now(UTC)
    return (reference - latest).days > stale_days


def load_entries() -> list[dict]:
    entries = []
    for path in REG.rglob("*.yaml"):
        if path.name in ("_schema.yaml", "_TEMPLATE.yaml"):
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if data:
            entries.append(data)
    return entries


def build_graph(entries: list[dict]) -> nx.Graph:
    G = nx.Graph()
    by_id = {e["id"]: e for e in entries}
    for e in entries:
        maint = e.get("maintainer") or {}
        G.add_node(
            e["id"],
            name=e.get("name", e["id"]),
            category=e["category"],
            subcategory=e.get("subcategory", ""),
            url=e.get("repo_url", ""),
            tagline=e.get("tagline", "")[:240],
            mas=e.get("model_agnostic_score", 3),
            license=e.get("license", ""),
            primary_language=e.get("primary_language", ""),
            maturity=e.get("maturity", ""),
            origin_country=e.get("origin_country") or "",
            maintainer_type=maint.get("type", "") if isinstance(maint, dict) else "",
            maintainer_name=maint.get("name", "") if isinstance(maint, dict) else "",
            harness_alignment=e.get("harness_paradigm_alignment", ""),
            deployment_posture=e.get("deployment_posture", ""),
        )
    for e in entries:
        for tgt in e.get("adjacent_to", []) or []:
            if tgt in by_id:
                G.add_edge(e["id"], tgt)
    return G


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Detect SVG/JSON drift without writing files.")
    parser.add_argument("--skip-frontdoor", action="store_true",
                        help="Build graph/evidence before refreshing preview coverage.")
    args = parser.parse_args(argv)
    entries = load_entries()
    by_entry = {entry["id"]: entry for entry in entries}
    assessments, sovereignty_relationships = load_evidence(entries)
    tiers = load_tiers()
    velocity = load_velocity()
    use_cases_raw, _ = load_use_cases()
    supply_chains = load_supply_chains()
    membership, use_cases_enriched = resolve_use_case_membership(
        use_cases_raw, entries, assessments=assessments,
    )
    G = build_graph(entries)
    print(f"loaded {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
    if use_cases_enriched:
        def _uc_total(uc: dict) -> int:
            members = uc["members"]
            return len(members["featured"]) + len(members["recommended"]) + len(members["auto"])
        sizes = ", ".join(f"{uc['id']}={_uc_total(uc)}" for uc in use_cases_enriched)
        print(f"  use_cases: {len(use_cases_enriched)} ({sizes})")
    if supply_chains:
        print(f"  supply_chains: {len(supply_chains)} ({[c['id'] for c in supply_chains]})")
    if tiers:
        from collections import Counter
        dist = Counter(tiers.get(e["id"], "unknown") for e in entries)
        print("  tier distribution: " + " ".join(f"{t}={dist.get(t,0)}" for t in TIER_ORDER))
    else:
        print("  WARN: registry/_metadata/_tiers.json not found — all nodes will render as 'unknown'")
    if velocity:
        with_history = sum(
            1 for v in velocity.values()
            if isinstance(v.get("stars_per_week_4w"), (int, float))
        )
        print(f"  velocity: {len(velocity)} entries scored, {with_history} with >=2 snapshots")
    else:
        print("  WARN: registry/_metadata/_velocity.json not found — sparklines disabled")

    # Force-directed layout. Higher k = more spread; seed for reproducibility.
    pos = nx.spring_layout(G, seed=42, k=0.55, iterations=180, weight=None)

    # Node attributes for drawing.
    degrees = dict(G.degree())
    max_d = max(degrees.values()) if degrees else 1
    node_colors = [CAT_COLOR[G.nodes[n]["category"]] for n in G.nodes]
    node_sizes = [80 + (degrees[n] / max_d) * 720 for n in G.nodes]

    # --- Static SVG ---
    fig, ax = plt.subplots(figsize=(20, 15), dpi=120)
    fig.patch.set_facecolor("#ffffff")
    ax.set_facecolor("#ffffff")
    fig.subplots_adjust(top=0.92, bottom=0.04, left=0.02, right=0.98)

    nx.draw_networkx_edges(
        G, pos, ax=ax,
        width=0.5, alpha=0.15, edge_color="#1f3a5f",
    )
    nx.draw_networkx_nodes(
        G, pos, ax=ax,
        node_color=node_colors,
        node_size=node_sizes,
        linewidths=0.7, edgecolors="#ffffff",
        alpha=0.93,
    )

    # Label only the top-degree nodes per category. adjustText pushes labels
    # away from overlap and draws short leader-lines.
    label_count_per_cat = {"governance": 4, "agent": 5, "eval": 5,
                           "redteam": 4, "routing": 5, "education": 4}
    by_cat = defaultdict(list)
    for n in G.nodes:
        by_cat[G.nodes[n]["category"]].append(n)
    texts = []
    for cat, ids in by_cat.items():
        ids.sort(key=lambda i: degrees[i], reverse=True)
        for nid in ids[:label_count_per_cat[cat]]:
            x, y = pos[nid]
            nm = G.nodes[nid]["name"]
            display = nm if len(nm) <= 32 else nm[:30] + "…"
            texts.append(ax.text(
                x, y, display,
                fontsize=10, fontweight="700", color="#0d1f33",
                ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.28", facecolor="#ffffff",
                          edgecolor=CAT_COLOR[cat], alpha=0.95, linewidth=0.9),
                zorder=10,
            ))
    # A fixed iteration budget avoids machine-speed-dependent SVG output.
    adjust_text(
        texts,
        ax=ax,
        iter_lim=100,
        expand=(1.2, 1.4),
        force_text=(0.4, 0.6),
        force_static=(0.2, 0.3),
        arrowprops=dict(arrowstyle="-", color="#4a5d75", lw=0.5, alpha=0.7),
    )

    # Title + subtitle at the figure level so they aren't clipped.
    fig.suptitle(
        f"open-harness-atlas — knowledge graph "
        f"({G.number_of_nodes()} entries · {G.number_of_edges()} adjacency edges)",
        fontsize=17, color="#1f3a5f", weight="bold", x=0.02, ha="left", y=0.975,
    )
    fig.text(
        0.02, 0.945,
        "Force-directed layout. Node size = degree (neighbours in the graph). "
        "Edge = explicit adjacent_to. Auto-generated from registry/*/*.yaml.",
        fontsize=10.5, color="#4a5d75", ha="left",
    )

    # Legend.
    legend_handles = []
    cat_counts = {c: 0 for c in CAT_ORDER}
    for n in G.nodes:
        cat_counts[G.nodes[n]["category"]] += 1
    for cat in CAT_ORDER:
        legend_handles.append(
            plt.Line2D([0], [0], marker="o", color="w",
                       markerfacecolor=CAT_COLOR[cat], markersize=10,
                       label=f"{cat} ({cat_counts[cat]})")
        )
    ax.legend(handles=legend_handles, loc="lower right",
              frameon=True, fontsize=10, framealpha=0.95,
              edgecolor="#d8e1eb", facecolor="#ffffff",
              title="Category (count)", title_fontsize=10)

    ax.set_axis_off()
    if not args.check:
        OUT_SVG.parent.mkdir(parents=True, exist_ok=True)
    svg = StringIO()
    with plt.rc_context({"svg.hashsalt": "open-harness-atlas"}):
        fig.savefig(svg, format="svg", facecolor="#ffffff", edgecolor="none", metadata={"Date": None})
    svg_text = "\n".join(line.rstrip() for line in svg.getvalue().splitlines()) + "\n"
    out_png = OUT_SVG.with_suffix(".png")
    if not args.check:
        atomic_write_text(OUT_SVG, svg_text)
        fig.savefig(out_png, format="png", dpi=140,
                    facecolor="#ffffff", edgecolor="none")
    plt.close(fig)
    if not args.check:
        print(f"wrote {OUT_SVG.relative_to(REPO)}")
        print(f"wrote {out_png.relative_to(REPO)}")

    # --- JSON payload for the interactive HTML viewer ---
    # Compute aggregate stats for the sidebar.
    top_hubs = sorted(degrees.items(), key=lambda x: -x[1])[:12]
    lic_counts: dict[str, int] = defaultdict(int)
    mat_counts: dict[str, int] = defaultdict(int)
    country_counts: dict[str, int] = defaultdict(int)
    lang_counts: dict[str, int] = defaultdict(int)
    mas_counts: dict[int, int] = defaultdict(int)
    posture_counts: dict[str, int] = defaultdict(int)
    for n in G.nodes:
        lic_counts[G.nodes[n].get("license") or "Unknown"] += 1
        mat_counts[G.nodes[n].get("maturity") or "Unknown"] += 1
        country_counts[G.nodes[n].get("origin_country") or "Unknown"] += 1
        lang_counts[G.nodes[n].get("primary_language") or "Unknown"] += 1
        mas_counts[G.nodes[n].get("mas", 3)] += 1
        posture_counts[G.nodes[n].get("deployment_posture") or "unknown"] += 1

    # data_missing: union of two operational signals — unknown tier
    # (sidecar fetch failed / SSO-blocked / not yet refreshed) and
    # stale sidecar (refresh job has skipped this entry for > the
    # SIDECAR_STALE_DAYS window). Both warrant the same visual cue:
    # the data underlying the tier classification can't be trusted to
    # be current. Once flagged, tier_outline drops to "dotted" and
    # tier_opacity clamps to 0.40 so the entry visibly recedes — a
    # "needs attention" signal for the curator without removing it
    # from the catalogue.
    now_utc = datetime.now(UTC)
    data_missing_map = {
        n: (tiers.get(n, "unknown") == "unknown") or is_sidecar_stale(n, now=now_utc)
        for n in G.nodes
    }
    tier_for = {n: tiers.get(n, "unknown") for n in G.nodes}

    def _node_outline(n: str) -> str:
        if data_missing_map[n]:
            return "dotted"
        return TIER_OUTLINE[tier_for[n]]

    def _node_opacity(n: str) -> float:
        base = TIER_OPACITY[tier_for[n]]
        if data_missing_map[n]:
            return min(0.40, base)
        return base

    payload = {
        "meta": {
            "n_nodes": G.number_of_nodes(),
            "n_edges": G.number_of_edges(),
            "avg_degree": (
                round(sum(degrees.values()) / max(len(degrees), 1), 2)
            ),
            "density": round(nx.density(G), 4),
            "categories": [
                {"key": c, "color": CAT_COLOR[c], "count": cat_counts[c]}
                for c in CAT_ORDER
            ],
            "tiers": [
                {
                    "key": t,
                    "count": sum(1 for n in G.nodes if tier_for[n] == t),
                    "opacity": TIER_OPACITY[t],
                    "radius_mult": TIER_RADIUS_MULTIPLIER[t],
                    "outline": TIER_OUTLINE[t],
                }
                for t in TIER_ORDER
            ],
            "top_hubs": [
                {
                    "id": nid,
                    "name": G.nodes[nid]["name"],
                    "category": G.nodes[nid]["category"],
                    "degree": d,
                }
                for nid, d in top_hubs
            ],
            "licenses":  sorted(lic_counts.items(),     key=lambda x: -x[1]),
            "maturity":  sorted(mat_counts.items(),     key=lambda x: -x[1]),
            "countries": sorted(country_counts.items(), key=lambda x: -x[1]),
            "languages": sorted(lang_counts.items(),    key=lambda x: -x[1]),
            "mas":       sorted(mas_counts.items(), key=lambda x: (x[0] is None, x[0] or 0)),
            "deployment_posture": sorted(posture_counts.items(), key=lambda x: -x[1]),
        },
        "nodes": [
            {
                "id": n,
                "name": G.nodes[n]["name"],
                "category": G.nodes[n]["category"],
                "subcategory": G.nodes[n].get("subcategory", ""),
                "color": CAT_COLOR[G.nodes[n]["category"]],
                "url": G.nodes[n]["url"],
                "tagline": G.nodes[n]["tagline"],
                "degree": degrees[n],
                "mas": G.nodes[n]["mas"],
                "model_interface": by_entry[n].get("model_interface", "unassessed"),
                "sovereignty": evidence_summary(assessments.get(n)),
                "license": G.nodes[n].get("license", ""),
                "language": G.nodes[n].get("primary_language", ""),
                "maturity": G.nodes[n].get("maturity", ""),
                "country": G.nodes[n].get("origin_country", ""),
                "maintainer_type": G.nodes[n].get("maintainer_type", ""),
                "maintainer_name": G.nodes[n].get("maintainer_name", ""),
                "alignment": G.nodes[n].get("harness_alignment", ""),
                "deployment_posture": G.nodes[n].get("deployment_posture", ""),
                "tier": tier_for[n],
                "tier_opacity": _node_opacity(n),
                "tier_radius_mult": TIER_RADIUS_MULTIPLIER[tier_for[n]],
                "tier_outline": _node_outline(n),
                # data_missing — see comment above the data_missing_map
                # declaration. Set when either the tier couldn't be
                # computed (unknown) or the sidecar exists but its most
                # recent refresh is older than SIDECAR_STALE_DAYS. The
                # viewer surfaces this as a dotted outline + clamped
                # opacity regardless of underlying tier; downstream
                # tooling can also key off this field directly.
                "data_missing": data_missing_map[n],
                "stars": (velocity.get(n) or {}).get("stars"),
                "velocity_4w": (velocity.get(n) or {}).get("stars_per_week_4w"),
                "velocity_12w": (velocity.get(n) or {}).get("stars_per_week_12w"),
                "days_since_commit": (velocity.get(n) or {}).get("days_since_commit"),
                "spark": load_spark(n),
                "use_cases": membership.get(n, []),
            }
            for n in G.nodes
        ],
        "links": [{"source": s, "target": t} for s, t in G.edges],
        "use_cases": use_cases_enriched,
        "supply_chains": supply_chains,
        "stack_links": build_stack_links(supply_chains, entries),
        "sovereignty_relationships": sovereignty_relationships,
    }
    json_text = json.dumps(payload, indent=2)
    if args.check:
        drift = [
            str(path.relative_to(REPO))
            for path, content in ((OUT_SVG, svg_text), (OUT_JSON, json_text))
            if not path.exists() or path.read_text(encoding="utf-8") != content
        ]
        if drift:
            print(f"Graph drift detected: {', '.join(drift)}")
            return 1
        evidence_html = render_evidence()
        if not OUT_EVIDENCE.exists() or OUT_EVIDENCE.read_text(encoding="utf-8") != evidence_html:
            print("Sovereignty evidence view drift detected")
            return 1
        print("Graph SVG, JSON, and evidence view are current; no files were written.")
        return 0 if args.skip_frontdoor else build_frontdoor(["--check"])
    atomic_write_text(OUT_JSON, json_text)
    atomic_write_text(OUT_EVIDENCE, render_evidence())
    print(f"wrote {OUT_JSON.relative_to(REPO)}")
    print(f"wrote {OUT_EVIDENCE.relative_to(REPO)}")
    return 0 if args.skip_frontdoor else build_frontdoor([])


if __name__ == "__main__":
    raise SystemExit(main())
