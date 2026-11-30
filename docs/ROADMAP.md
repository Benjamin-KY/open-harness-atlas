# Current status and roadmap

**Updated November 30, 2026.** This page distinguishes shipped repository
capabilities from unfinished work. The June monthly release ladder is
historical; its dates and version labels are not proof those features shipped.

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

## Shipped in this repository

- Six-category registry with schema validation, conservative notes, and
  separate OSI/free-use admission criteria.
- 3D and 2D graph viewers with entry-point lenses, directional supply chains,
  search, filtering, comparisons, path finding, and shared-view links.
- A broad sovereign candidate lens, with source-review status kept separate
  from discovery eligibility.
- N/A applicability for explicitly non-inference records; unchanged numeric
  model-portability definitions.
- Bounded source evidence, immutable line references, explicit unknowns, and
  typed component relationships distinct from general adjacency.
- Public-source discovery/refresh provenance, generated matrices and figures,
  current viewer previews, and automated validation/drift checks.
- Python helper entry points for validate, refresh, and build. These are not
  the previously proposed full interactive catalog-query CLI.

## Work that remains unverified or unimplemented

| Area | Current boundary | Completion evidence needed |
|---|---|---|
| Sovereignty review | Most entries lack structured source assessments | Comparable pinned reviews; independent dimensions and unknowns retained |
| Backend equivalence | No atlas-executed live model/backend checks | Reproducible execution records and matched workload tests |
| Per-entry static pages / API | Not shipped as the previously planned `/entry/` and `/api/` surface | Actual generated routes, schemas, tests, and live destinations |
| Neo4j companion | Placeholder domain and timestamp-refresh stub; no generated app | End-to-end build, realistic data, queries, and deployment/security checks |
| Rich catalog-query CLI | Not shipped by the current helper wrappers | Implemented command contracts, package/install tests, and documented examples |
| Longitudinal adoption | Sparse or missing repeated metadata snapshots | Repeated successful refreshes, with failure state and provenance preserved |
| DOI / publication | No DOI is declared in current citation metadata | Public identifier and a versioned archived dataset |

These are boundaries, not a promise to deliver every item by a particular
date. Prioritize source fidelity and repeatable evidence over catalog size,
polish, or optimistic feature claims.

## Next presentation and curation checks

Keep current README counts, viewer metadata, screenshots, and diagrams aligned
with source data. Preserve historical reports rather than presenting old
percentages as current review coverage. When eligibility changes, verify
retention/exclusion against the actual IDs and inspect the rendered viewer.

New admissions and scoring changes continue to follow
[GOVERNANCE.md](../GOVERNANCE.md). The one-time exception recorded for PR #4
does not replace the normal process for future substantive policy changes.

## Historical plan

The original June plan is preserved in the
[pre-refresh repository snapshot](https://github.com/Benjamin-KY/open-harness-atlas/blob/6ff8b32316c074c846ff0d0f4957bbe8703dfd4b/docs/ROADMAP.md).
It described an 860-entry baseline and proposed later monthly ships.
The actual November v0.5.0 work is documented in
[CHANGELOG.md](../CHANGELOG.md), the
[refresh report](refresh-2026-11-30.md), and the
[quality follow-up](sovereignty-quality-2026-11-30.md).
