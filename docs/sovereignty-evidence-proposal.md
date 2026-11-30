# Proposed v0.5.0: applicability and evidence, not a new ranking

**Status: review branch only. Not approved or merged policy.**

## Preserve the atlas's reasoning

The harness carries application identity, authority, and continuity; models
are replaceable dependencies. OSS licensing and local hosting are useful
properties, not proof of data/custodian sovereignty. Keep the six categories,
jurisdiction neutrality, conservative capability descriptions, OSI/free-use
admission criteria, and independent axes. No composite sovereignty score.

## Proposed model-score applicability

Numeric MAS 0-5 retains every definition in the
[existing rubric](sovereignty-rubric.md). Five means demonstrated interchangeable
inference behaviour, not merely that a library is independent of generating
models. Zero means provider lock-in, not absence of a model call.

Add optional `model_interface`: `inference`, `model-independent`, or
`educational`. Explicit inference requires an integer MAS. Non-inference
interfaces require `model_agnostic_score: null`, rendered **N/A (non-inference)**.
Legacy unlabelled numeric entries remain schema-compatible, not newly verified.
Eighteen November records are proposed applicability corrections.
Auxiliary classifiers, integrations, and hosted dependencies still require review.

## Evidence-qualified discovery

The sovereign lens requires local-first/local-only posture, a source-reviewed
assessment, and numeric MAS at least 3 or model-independent applicability.
Five current members are a curated shortlist, not the universe of sovereign
OSS. An unassessed entry is not a failed or rejected entry.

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
This proposal deliberately cannot express fixture or live-backend success without a
future schema and reproducible execution-record design. All inference
assessments here are **not-run**. Upstream fixtures are source evidence,
not tests executed by the atlas.

## Review and release gate

This is a material rubric change under GOVERNANCE §7/§9. The proposed minor
release is v0.5.0; `0.5.0.dev0` is only a review-branch version.
GitHub Discussions was disabled when checked on November 30, 2026.
The owner must enable Discussions, open a substantive proposal thread,
allow the required **14-day discussion window**, resolve review objections,
and approve the PR before merge. A draft PR or issue alone does not satisfy
that process. No repository settings or CI/security boundaries are changed.

Rollback before merge: close the draft PR; `main` is unaffected.
After an approved merge: revert the implementation commit normally, regenerate
artifacts, and record any policy reversal through the same governance process.
