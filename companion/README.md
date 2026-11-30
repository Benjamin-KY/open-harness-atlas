# Optional Neo4j companion: scaffolding only

The shipped interactive surfaces are the atlas's [3D](../visuals/index.html),
[2D](../visuals/2d.html), and [source-evidence](../visuals/sovereignty.html)
viewers. They read generated static data and do not require Neo4j, Docker,
or an LLM account.

This directory serves two distinct purposes:

| Files | Status |
|---|---|
| `use_cases.yaml`, `supply_chains.yaml` | Shipped, validated inputs for viewer lenses and directional stacks |
| `sovereignty_evidence.yaml` and schemas | Shipped bounded source claims, unknowns, and typed relationships |
| `domain/open-harnesses.yaml` | Hand-authored placeholder for a future Neo4j-backed application |
| `app/` | Not shipped; generated-app path is ignored by Git |

## What the stub actually does

`scripts/build_companion_domain.py` checks that the placeholder exists and,
outside check mode, updates its timestamp. It **does not** enumerate the
registry, emit a working query application, or populate Neo4j.

```powershell
python scripts\build_companion_domain.py --check
```

The previously documented graph-query examples and scaffolding command were
design intentions, not an end-to-end verified companion. The current
[status/roadmap](../docs/ROADMAP.md) keeps that distinction explicit.

## Future implementation boundary

A companion would need to generate real nodes/relationships from the same
registry, preserve N/A applicability and evidence provenance, and avoid
interpreting adjacency as an executable or mandatory dependency.
Deployment authentication, credentials, egress, and telemetry require their
own verification; no default security or privacy guarantee is claimed for
an application that has not been built.

See [create-context-graph](https://github.com/Benjamin-KY/create-context-graph)
for the upstream scaffolding project. Its availability and deployment choices
are separate from the self-contained static atlas.
