# Deployment posture

**Where does the harness run?** This dimension is independent of model
portability, licensing, adoption, and evidence-review coverage.

Every registry record declares one of five postures. A classification is a
curated description, **not** an installation test, egress audit, or guarantee
that a particular assembled configuration is sovereign.

| Posture | Recorded meaning | Check in your deployment |
|---|---|---|
| `local-only` | Intended to run without required runtime network access after installation | Test disconnected execution, model/asset availability, and all tool paths. |
| `local-first` | Self-hosted/local operation is the primary documented path; cloud is optional | Check vendor accounts, updates, telemetry, storage, and chosen models. |
| `hybrid` | Local and cloud components are required together in the normal runtime path | Inventory required services, retention, credentials, and failure modes. |
| `cloud-first` | Managed/hosted operation is primary; local operation is secondary | Verify that the local option actually covers your workload. |
| `api-only` | The catalogued surface has no independent local execution path | Plan for service withdrawal, terms, availability, and data custody. |

## Current distribution

<!-- BEGIN ATLAS POSTURES -->
Recorded deployment posture across **930** entries.
These are curated classifications,
not installation tests or independently verified air-gap guarantees.

| Posture | Count | Share |
|---|---:|---:|
| `local-only` | 140 | 15.1% |
| `local-first` | 682 | 73.3% |
| `hybrid` | 48 | 5.2% |
| `cloud-first` | 39 | 4.2% |
| `api-only` | 21 | 2.3% |
<!-- END ATLAS POSTURES -->

<!-- BEGIN ATLAS POSTURE FIGURE -->
![Current recorded deployment posture by category](../visuals/deployment-posture.svg?v=d86858005f05b489)
<!-- END ATLAS POSTURE FIGURE -->

The source of these counts is `registry/*/*.yaml`; the graph mirrors them in
`meta.deployment_posture`. The old June 860-entry distribution is historical,
not the current catalog.

## Canonical records versus classifier suggestions

The curated YAML field is canonical. `scripts/compute_deployment_posture.py`
is an auxiliary heuristic over descriptions and sovereignty notes; it writes
`registry/_metadata/_deployment.json`, not the registry records themselves.
It is not a substitute for inspecting implementation and configuration.

For N/A model-score entries, that helper preserves the explicitly declared
posture and flags low-confidence review. It rejects missing posture rather
than deriving infrastructure claims from a nonexistent inference score.

The June curation used heuristics and an ensemble review for some records.
That historical review is not evidence that every current entry has been
source-reviewed or executed. The separate
[sovereignty evidence view](../visuals/sovereignty.html) records its much narrower,
bounded source scope and unassessed dimensions explicitly.

## Use it without conflating dimensions

In both graph viewers, the posture panel filters the recorded values.
**Local-possible only** includes `local-only`, `local-first`, and `hybrid`.
It therefore does **not** mean offline, no third-party service, or no egress.

The sovereign candidate lens uses only `local-only`/`local-first`, plus
model-portability/applicability criteria. It remains discovery, not certification.
See the [sovereign guide](sovereign-harnesses.md).

To select records locally:

```python
from pathlib import Path
from scripts.validate_registry import iter_entry_files, load_entry

local_candidates = [
    entry
    for path in iter_entry_files(Path("registry"))
    if (entry := load_entry(path))["deployment_posture"] in {"local-only", "local-first"}
]
```

As a curator, change the YAML posture only with source-backed justification
in `sovereignty_notes`. Rebuild the graph, figures, and front-door counts;
do not manually change an auxiliary sidecar to imply a reviewed deployment.

## Boundaries still to verify

- A local harness can use a hosted model, tool, browser, identity service,
  or observability backend.
- Downloads and model-weight licences are separate from runtime locality.
- Infrastructure location does not establish consent, access, reuse, or
  revocation authority for the relevant data custodians.
- Posture can drift as projects add managed offerings or change requirements.
- A category is a primary feature surface; it does not predict posture.

Model portability asks whether the backend can be replaced. Posture asks
where the harness runs. The [independent evidence dimensions](sovereignty-evidence-proposal.md)
also address data egress, policy, audit continuity, and custodian authority.
