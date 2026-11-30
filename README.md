# open-harness-atlas

**Open harnesses for model-agnostic and sovereign AI workloads.**

Created by [Ben Kereopa-Yorke](https://github.com/Benjamin-KY).

A jurisdiction-neutral field guide to free, OSI-licensed governance, agent,
evaluation, red-team, routing, and education projects. Find the scaffolding
around a model: execution, policy, measurement, provider portability, and
continuity. **Capabilities and evidence, not a leaderboard.**

[![Code: Apache-2.0](https://img.shields.io/badge/code-Apache--2.0-1f3a5f?style=flat-square)](LICENSE)
[![Content: CC BY-SA 4.0](https://img.shields.io/badge/content-CC%20BY--SA%204.0-d68910?style=flat-square)](LICENSE-DOCS)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-28a745?style=flat-square)](pyproject.toml)
[![OSI-only inclusion](https://img.shields.io/badge/inclusion-OSI_only-1f3a5f?style=flat-square)](GOVERNANCE.md)

<!-- BEGIN ATLAS HERO -->
![Current catalog, candidate, and source coverage](visuals/hero.svg?v=eebf2e9a4c92769b)
<!-- END ATLAS HERO -->

## Start here

| I need to... | Open |
|---|---|
| Browse the whole ecosystem | [3D knowledge graph](https://benjamin-ky.github.io/open-harness-atlas/) |
| Find sovereign OSS building blocks | [Sovereign candidate lens](https://benjamin-ky.github.io/open-harness-atlas/#lens=sovereign-harness) |
| Inspect a whole application stack | [Layered sovereign reference stack](https://benjamin-ky.github.io/open-harness-atlas/#chain=sovereign-harness-stack) |
| Use a classic graph with compare/path tools | [2D viewer](https://benjamin-ky.github.io/open-harness-atlas/2d.html) |
| Inspect sources, unknowns, and control boundaries | [Sovereignty evidence](https://benjamin-ky.github.io/open-harness-atlas/sovereignty.html) |
| Understand the selection criteria | [Sovereign guide](docs/sovereign-harnesses.md), [taxonomy](docs/taxonomy.md), and [rubric](docs/sovereignty-rubric.md) |
| Assemble a stack rather than pick a single tool | [Seven design patterns](docs/patterns/README.md) and [worked example](docs/worked-example-model-agnostic-stack.md) |

## Current catalog

<!-- BEGIN ATLAS STATUS -->
**Current repository version: v0.5.0.**
Figures below are generated from the registry,
graph membership, and evidence records; they are not a sovereignty certification.

| Surface | Current coverage |
|---|---:|
| OSI-licensed projects and education resources | **930** |
| Sovereign discovery candidates | **736** |
| Source-reviewed evidence assessments | **6** |
| Reviewed starting points within the candidate pool | **5** |
| Explicit N/A model-score records (non-inference) | **18** |
| Adjacency edges | **3,517** |
| Directed curated stack links (not verified dependencies) | **28** |
| Entry-point lenses / directional supply chains | **9 / 7** |
| Entries with unavailable or stale adoption metadata | **86** |

Unreviewed candidates remain discoverable.
Missing metadata is not evidence that a project failed.
<!-- END ATLAS STATUS -->

The graph provides search, category/license/posture filters, adoption metadata,
path finding, comparison, curated tours, and shareable entry/lens/stack links.
Select a **Harness supply chain** to switch from the catalog network to a
role-labelled stack diagram. Every declared assembly connection is drawn,
including pairs that are not adjacent in the catalog. Explore candidate
alternatives per layer, inspect the project records, or export the stack SVG.
Layers outside active filters remain visible and are explicitly marked.
Degree drives node size, with adoption/freshness styling overlaid; base color
follows category. Popularity and
adoption metadata are **not** sovereignty scores.

Catalog edges mean **curated adjacency**. Stack arrows mean **curator-selected
assembly order**, not runtime call direction, dependency, or verified
interoperability. Source-backed component relationships retain their separate
provenance. No arbitrary links are added just to make the graph look connected.

<!-- BEGIN ATLAS PREVIEWS -->
### 3D catalog

[![3D catalog: 930 catalog entries and 3,517 adjacency edges](visuals/viewer-3d/preview.png?v=c9640092ad2dac88)](https://benjamin-ky.github.io/open-harness-atlas/)

*Captured November 30, 2026: 930 catalog entries and 3,517 adjacency edges. Click to open the live view.*

### Sovereign candidate lens

[![Sovereign candidate lens: 736 discovery candidates, not certified deployments](visuals/viewer-sovereign/preview.png?v=b6587cb71916e646)](https://benjamin-ky.github.io/open-harness-atlas/#lens=sovereign-harness)

*Captured November 30, 2026: 736 discovery candidates, not certified deployments. Click to open the live view.*

### Independent source evidence

[![Independent source evidence: 6 bounded source assessments, with unknowns explicit](visuals/sovereignty-evidence/preview.png?v=3f83fbe062603206)](https://benjamin-ky.github.io/open-harness-atlas/sovereignty.html)

*Captured November 30, 2026: 6 bounded source assessments, with unknowns explicit. Click to open the live view.*

### Layered sovereign stack

[![Layered sovereign stack: 9 role-labelled layers with 8 curated links; integration is not prevalidated](visuals/viewer-stack/preview.png?v=24404341b7f1edcf)](https://benjamin-ky.github.io/open-harness-atlas/#chain=sovereign-harness-stack)

*Captured November 30, 2026: 9 role-labelled layers with 8 curated links; integration is not prevalidated. Click to open the live view.*
<!-- END ATLAS PREVIEWS -->

The viewers load a revision-specific dataset and revalidate it on load. Their
header identifies the catalog version and data revision. **Reload catalog**
loads the current snapshot; an already-open tab is not a live subscription.

## Sovereign OSS: discovery is not certification

Sovereignty is a cross-category concern, **not a seventh category**. The
candidate lens uses recorded local-first/local-only posture plus model
portability of at least MAS 3, or an explicitly model-independent interface.
It helps find building blocks; it does not certify a deployed stack.

<!-- BEGIN ATLAS SOVEREIGN FIGURE -->
![Discovery and bounded source evidence are independent](visuals/sovereignty-overview.svg?v=6b791f9dc13314d7)
<!-- END ATLAS SOVEREIGN FIGURE -->

**Source-review coverage is separate from eligibility.** Unassessed candidates
remain in the lens. The evidence view distinguishes agent runtimes, controls,
and tool interfaces, with immutable source references and six independent
dimensions: model control, infrastructure, data egress, policy authority,
audit continuity, and custodian authority.

Bounded source-reviewed starting points include:

| Project | Catalogued surface | Boundary |
|---|---|---|
| [LongHorizon Harness](registry/agent/longhorizon-harness.yaml) | Agent runtime with external CLI adapters | Backend/role equivalence has not been executed by the atlas. |
| [macOS Harness](registry/agent/macos-harness.yaml) | Tool interface | Model independence is not strict sandboxing. |
| [AURA](registry/governance/aura.yaml) | Identity/policy control | A reviewed control path does not prove mediation of every action. |
| [GuardEx](registry/governance/guardex-ai.yaml) | Governance control | HTTP client mode has a configured network boundary. |
| [Agentgate](registry/governance/agentgate.yaml) | Policy evaluation control | Deterministic verdict logic is not a complete deployment audit. |

The broader [sovereign guide](docs/sovereign-harnesses.md) also profiles local
inference, education, hosted dependencies, and unpublished designs. Check
model-weight licenses separately from harness licenses. Verify telemetry,
tools, storage, permissions, egress, recovery, and the relevant custodians'
consent and revocation authority in the **assembled deployment**.

N/A means a declared non-inference surface. It is neither MAS 5 nor provider
lock-in. Numeric MAS 0-5 definitions remain unchanged; legacy numeric records
are not new inference tests. See the
[applicability decision](docs/sovereignty-evidence-proposal.md) and
[governance record](GOVERNANCE.md#v050-owner-authorized-exception).

## Six categories, independent dimensions

<!-- BEGIN ATLAS CATEGORIES -->
| Category | Primary surface | Entries |
|---|---|---:|
| [Governance](docs/governance-matrix.md) | Output contracts, policy, citations, refusal, audit | 116 |
| [Agent](docs/agent-matrix.md) | Tool-using, multi-turn runtimes | 286 |
| [Evaluation](docs/eval-matrix.md) | Benchmarks, regression, and application measurement | 219 |
| [Red-team](docs/redteam-matrix.md) | Adversarial probes and attack-class coverage | 113 |
| [Routing](docs/routing-matrix.md) | Provider gateways and inference/backend portability | 114 |
| [Education](docs/education-matrix.md) | Open-licensed courses, tutorials, and cookbooks | 82 |
| **Total** | | **930** |
<!-- END ATLAS CATEGORIES -->

Every project has one primary category. Adjacency links capture related
surfaces without duplicating entries. Deployment posture answers **where the
harness runs**; model portability answers **whether the model can be swapped**.
Neither alone establishes data or custodian sovereignty.

<!-- BEGIN ATLAS POSTURE FIGURE -->
![Current recorded deployment posture by category](visuals/deployment-posture.svg?v=d86858005f05b489)
<!-- END ATLAS POSTURE FIGURE -->

Read the [deployment definitions and current distribution](docs/deployment-posture.md).
The **Local-possible only** chip includes hybrid systems, so it does not mean
offline or zero-egress. Metadata marked unknown/stale is visibly distinguished
from adoption signals.

## The reasoning behind the atlas

The model is a replaceable dependency, not the application's identity or
authority. The harness carries the application's policy, tools, evidence,
state, and continuity when backends change. The atlas makes that open-source
layer discoverable without equating OSS licensing, local hosting, or a
project's marketing with sovereignty.

The [self-contained paradigm summary](docs/the-harness-paradigm-summary.md)
describes the five-component governance pattern:

| Component | Intended invariant |
|---|---|
| Policy router | Route every request into a known path before model calls. |
| Source authority | Require shippable claims to cite checked, permitted evidence. |
| Prompt composer | Make the governed template the authoritative system-role surface. |
| Output contract | Reject malformed or out-of-policy output. |
| Audit log + FSM | Record deterministic refusal, approval, and escalation transitions. |

Not every catalog entry implements this whole pattern. The
[governance matrix](docs/governance-matrix.md) and
[component overlay](visuals/five-component-overlay.svg) show declared coverage,
not winners. Backend replacement still needs workload-specific testing.
The reference stack spans inference, routing, evidence access, prompt
composition, orchestration, policy, authority, evaluation, and audit visibility.
Source allowlists, the authoritative prompt surface, deterministic escalation,
egress, and custodian consent still need implementation and verification;
selecting the listed projects does not automatically establish those invariants.
See [CHARTER.md](CHARTER.md) for the motivating context, jurisdiction neutrality,
and Indigenous-data-governance framing.

## What's current, what's historical

The November discovery window was **June 30-November 30, 2026**, based on
repository creation dates, not first-release dates. It produced 68 admissions;
the follow-up admitted LongHorizon Harness and QM. Coverage is curated, not
exhaustive: 41 discovery queries were capped.

- [Original November refresh](docs/refresh-2026-11-30.md): pinned sources,
  68 admissions, exclusions, and the original 13 deferrals.
- [Quality follow-up](docs/sovereignty-quality-2026-11-30.md): two admissions,
  11 continuing blockers, source inventories, and bounded evidence.
- [Changelog](CHANGELOG.md): June releases and subsequent corrections.
- [Roadmap/status](docs/ROADMAP.md): current capabilities versus the preserved
  June plan. Planned features are not presented as shipped.

Historical curation percentages and June screenshots are not current review
coverage. In particular, six source assessments are not a whole-atlas audit.
No upstream model equivalence, safety effectiveness, or zero-egress result is claimed.

## Contribute, build, and reproduce

See [CONTRIBUTING.md](CONTRIBUTING.md) for OSI/free-use inclusion, source-backed
notes, N/A applicability, and the PR flow.

```powershell
git clone https://github.com/Benjamin-KY/open-harness-atlas
Set-Location open-harness-atlas
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"

python scripts\validate_registry.py
python -m pytest -q
python -m ruff check scripts tests

python scripts\compute_tier.py
python scripts\compute_velocity.py --rising
python scripts\build_matrices.py
python scripts\build_graph.py
python scripts\build_visuals.py
python scripts\build_frontdoor.py --check
```

Serve the local viewers without a hosted backend:

```powershell
python -m http.server 8000 --bind 127.0.0.1 --directory visuals
# Open http://127.0.0.1:8000/
```

To refresh the committed previews:

```powershell
python -m pip install -e ".[dev,previews]"
python scripts\capture_previews.py --channel msedge
```

Use `--channel chromium` where Playwright Chromium is installed instead of
Edge. Capture uses a dedicated profile, verifies pinned viewer assets, and
checks the stale-five-entry cache regression before writing previews.
See [preview provenance](visuals/previews.json).

Metadata refresh is a separate network operation. The default tests are
hermetic. Registry/evidence schemas, generated figures, presentation blocks,
and screenshot coverage have drift checks.

## Repository map and optional companion

| Path | Purpose |
|---|---|
| `registry/` | Canonical curated records and metadata sidecars |
| `companion/use_cases.yaml`, `supply_chains.yaml` | Viewer lenses and directional stacks |
| `companion/sovereignty_evidence.yaml` | Sourced claims, unknowns, and typed relationships |
| `docs/` | Rubrics, matrices, profiles, patterns, and provenance |
| `visuals/` | Current SVGs, interactive viewers, and captured previews |
| `scripts/`, `tests/` | Validation, generation, capture, and regression checks |

The [Neo4j companion](companion/README.md) is a separate **unimplemented
scaffolding stub**, not the shipped 3D/2D viewers. The atlas does not require
Docker, Neo4j, an LLM account, or that companion to browse. Its planned
queries and applications are not presented as working capabilities.

## License and citation

**Code:** [Apache-2.0](LICENSE). **Catalog content and visuals:**
[CC BY-SA 4.0](LICENSE-DOCS).

Machine-readable citation metadata is in [CITATION.cff](CITATION.cff).
The atlas is self-contained; the course and research siblings provide
additional context but are not required to use its registry or viewers.
