# v0.5.0: applicability and evidence, not a new ranking

**Status: owner-approved for v0.5.0 on November 30, 2026; adopted through PR #4.**

## Preserve the atlas's reasoning

The harness carries application identity, authority, and continuity; models
are replaceable dependencies. OSS licensing and local hosting are useful
properties, not proof of data/custodian sovereignty. Keep the six categories,
jurisdiction neutrality, conservative capability descriptions, OSI/free-use
admission criteria, and independent axes. No composite sovereignty score.

## Model-score applicability

Numeric MAS 0-5 retains every definition in the
[existing rubric](sovereignty-rubric.md). Five means demonstrated interchangeable
inference behaviour, not merely that a library is independent of generating
models. Zero means provider lock-in, not absence of a model call.

Optional `model_interface` declares `inference`, `model-independent`, or
`educational`. Explicit inference requires an integer MAS. Non-inference
interfaces require `model_agnostic_score: null`, rendered **N/A (non-inference)**.
Legacy unlabelled numeric entries remain schema-compatible, not newly verified.
Eighteen November records receive applicability corrections.
Auxiliary classifiers, integrations, and hosted dependencies still require review.

## Candidate discovery and independent evidence

The sovereign lens uses recorded local-first/local-only posture and numeric
MAS at least 3 or model-independent applicability. It is a broad candidate
pool, not a sovereignty certification. Five source-reviewed starting points
are featured/recommended within it; source-review status is not a membership
gate. An unassessed entry is not a failed or rejected entry.

The separate [evidence view](../visuals/sovereignty.html) presents all entries
and six dimensions: model control, infrastructure, data egress, policy
authority, audit continuity, and custodian authority. Each claim carries an
evidence state and immutable source/line ranges. Source review is bounded,
not execution, complete-code inspection, safety validation, or certification.
Custodian consent/revocation is unassessed unless actual governance evidence exists.

Typed directed relationships are distinct from `adjacent_to`. The initial
relationship describes an optional external CLI, not a mandatory dependency.
No relationship is inferred from general graph adjacency.

Backend checks support `not-run` and `not-applicable`.
This evidence schema deliberately cannot express fixture or live-backend success without a
future schema and reproducible execution-record design. All inference
assessments here are **not-run**. Upstream fixtures are source evidence,
not tests executed by the atlas.

## Owner authorization and release decision

This is treated as a material rubric change under GOVERNANCE §7/§9 and
released as minor version v0.5.0. The implementation was first published
as a draft PR with version `0.5.0.dev0`.

On **November 30, 2026**, the repository owner explicitly authorized a
one-time exception to the discussion window and merge of
[PR #4](https://github.com/Benjamin-KY/open-harness-atlas/pull/4).
GitHub Discussions was disabled; no 14-day discussion was held or claimed.
The exception is recorded in GOVERNANCE and CHANGELOG and applies only to
this PR. Future substantive policy changes retain the normal process.
Repository settings, security protections, workflow permissions, triggers,
and pinned actions remain unchanged; Pages assembly adds only an asset-copy step.

Rollback: revert the PR's merge commit normally, regenerate artifacts, and
record any policy reversal through the normal governance process.
