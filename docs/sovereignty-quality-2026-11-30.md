# Sovereignty quality follow-up - November 30, 2026

**v0.5.0 quality follow-up, not a whole-atlas audit or sovereignty certification.**

The original [November snapshot](refresh-2026-11-30.md) remains historically
accurate: 68 additions and 928 entries. This follow-up adds two of its
13 deferred projects, bringing the registry to **930 entries**.
The original discovery window remains June 30-November 30, 2026.

## Evidence and honest limits

Public, immutable README/license and bounded implementation sources were
collected for 81 repositories: 68 admissions plus 13 original deferrals.
Collection is not inspection. The compact
[source inventory](../scripts/discovery/sovereignty-quality-2026-11-30.sources.jsonl)
records source hashes, URLs, lengths, and inspection status without copying
upstream source into the atlas.

Bounded excerpts were inspected for the 13 deferrals and four existing
controls/tools. Six entries now have structured source assessments:
LongHorizon Harness, QM, macOS Harness, AURA, GuardEx, and Agentgate.
All other evidence-view entries are explicitly unassessed. No upstream
installers, agents, tests, models, or benchmarks were executed on the shared host.
No backend-equivalence, zero-egress, or safety-effectiveness result is claimed.

The [evidence view](../visuals/sovereignty.html) exposes independent dimensions,
source ranges, metadata availability, applicability, and a directed optional
component relationship. The graph's general adjacency remains unchanged in
meaning. The original v0.5.0 lens mistakenly made source-review coverage a
membership gate and reduced 735 candidates to five. All 731 hidden candidates
still existed in the registry; no entries had been removed.

The discovery correction removes that gate while preserving posture,
portability, and N/A applicability. The candidate pool has **736 entries**:
all 735 original candidates plus LongHorizon Harness. Five source-reviewed
starting points remain featured/recommended within that pool. The separate
evidence filter distinguishes reviewed from unassessed entries; neither
membership nor source review certifies an assembled deployment as sovereign.

## Follow-up admission decisions

| Project | Decision | Evidence boundary |
|---|---|---|
| AMAP-ML/LongHorizon-Harness | Admit, agent, MIT, MAS 3 | External agent CLI registry and documented self-hosted endpoint; behaviour/role differences untested. |
| yc-software/qm | Admit, agent, MIT, MAS 2 | Custom model-protocol configuration and separate deployment/sandbox choices; local-model compatibility not established. |
| AgnesAI-Labs/agnes-harness | Defer | Inspected provider is a deterministic workbench fixture; production adapters/host plugins need review. |
| aphesist/boopis | Defer | Policy types do not establish enforcement wiring or bundled Hermes/license boundaries. |
| Danielxu0208/rsi_eval | Defer | Codex-specific HarnessX adapter is not proof of primary runner/benchmark portability. |
| g2nnyS/project-amos | Defer | Shell classification explicitly is not a security boundary; inspect enforcement/grants. |
| imthi16/sanad-slm | Defer | Inspect inference router and separate weight/data licenses beyond chat alias/persistence code. |
| NorthwoodsSentinel/northwoods-pack | Defer | Inspect Cloudflare/Workers AI dependency, egress, and actual free-use conditions. |
| QoderAI/better-harness | Defer | Browser re-exports do not establish Node execution/provider boundaries. |
| refixai/proactivity-sdk | Defer | Example test store is not durable deployment evidence; inspect core/store adapters. |
| superwesleyhys-ux/factcircuit | Defer | Captured retrieval is not a model adapter; semantic runners and immutable audit handling need review. |
| TIGER-AI-Lab/WebsiteBench | Defer | Entry-point delegation is insufficient for runner/graders/assets/container terms. |
| xai-org/grok-build | Defer | Review model transport, free-use/authentication, and generated/build dependency scope. |

The [follow-up manifest](../scripts/discovery/sovereignty-quality-2026-11-30.reviewed.jsonl)
contains pinned commits and inspected line references for every decision.
Deferral is a specific continuing evidence blocker, not rejection or a
finding that the project is unsafe.

## Applicability correction and governance

Eighteen controls, tool interfaces, evaluation helpers, and conceptual resources
previously received MAS 5 despite lacking a demonstrated inference-portability
surface. v0.5.0 uses N/A with explicit applicability instead.
These corrections do not establish effectiveness, egress safety, or consent.

The [policy rationale and decision](sovereignty-evidence-proposal.md) preserves
numeric MAS definitions. On November 30, 2026, the owner explicitly authorized
merge of PR #4 under a one-time exception to the discussion window.
Discussions was disabled; no 14-day review was held or claimed. The normal
process remains unchanged for future substantive policy changes.

## Reproduction and verification

Source collection uses GitHub CLI authentication, only public repositories,
immutable commits from the original manifest, and explicit bounded paths:

```powershell
python -m scripts.discovery.review_implementations --decision all --include-details
python -m scripts.discovery.curate_quality_2026_11_30
python scripts\validate_registry.py
python scripts\build_matrices.py
python scripts\build_graph.py
python scripts\build_visuals.py
```

The graph builder also regenerates the self-contained evidence view; existing
CI/security boundaries do not need modification. Check mode compares SVG,
JSON, and the evidence view without writing files. A standalone
`python scripts/build_sovereignty.py --check` is also available.

Pages site assembly copies the evidence artifact alongside the two graph
viewers. Workflow permissions, triggers, and pinned actions are unchanged.

At the discovery/evidence-correction stage, all 168 hermetic tests passed,
alongside Ruff lint/format, registry and
evidence schemas, generator drift, semantic differences from the published
baseline, and credential-pattern scanning. Isolated Chromium checks exercised
2D/3D N/A details/filtering, evidence filters, source anchors, both themes,
mobile layout, and safe text rendering. The existing viewer dependency
bytes were verified against unchanged SRI pins; no CSP was weakened.

These are tests of atlas data/tooling/UI, not upstream runtimes, model behaviour,
classifier effectiveness, or the sovereignty of an assembled deployment.

The legacy deployment classifier preserves explicitly declared posture for N/A
entries, flags the result for low-confidence review, and rejects missing posture
rather than deriving an infrastructure claim from a nonexistent inference score.
