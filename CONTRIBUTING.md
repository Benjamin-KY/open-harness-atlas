# Contributing to `open-harness-atlas`

Thanks for considering a contribution. This atlas is **hand-curated**, so
inclusion is an editorial decision — but the schema is open, the
process is transparent, and a well-formed entry still needs source-backed review
for a project that fits the [scope](#what-counts-as-a-harness).

---

## What counts as a harness?

See [`GOVERNANCE.md`](GOVERNANCE.md) for the full policy. In short, the
medium-scope cut covers six categories:

1. **Governance harnesses** — frameworks that enforce output contracts,
   citation discipline, refusal calibration, or audit trails on LLM
   responses or tool/action requests (e.g., Guardrails AI, NeMo Guardrails,
   AURA). Model-weight licences are checked separately; non-OSI work is excluded.
2. **Agent frameworks** — runtimes for tool-using, multi-turn agents
   (e.g., PydanticAI, LangGraph, CrewAI).
3. **Eval harnesses** — runners that measure model or system behaviour
   against task suites (e.g., `lm-evaluation-harness`, HELM, promptfoo,
   UK AISI `inspect`).
4. **Red-team / safety harnesses** — adversarial probes and
   attack-class coverage tools (e.g., PyRIT, garak, AgentDojo).
5. **Routing / model-agnostic infrastructure** — proxies and gateways
   that let one application target many providers (e.g., LiteLLM,
   RouteLLM, Aisuite).
6. **Free education resources** — courses, tutorials, cookbooks at
   zero monetary cost with an underlying OSS repository (e.g., the OpenAI
   Cookbook, Hugging Face Agents course, Karpathy nano-series).

The boundary is the **current feature surface**, not project lineage.
Pure retrieval, pure infrastructure databases, and tracing-only stacks are
out of scope. Projects such as Haystack, Langfuse, and Phoenix can qualify
through their shipped agent/eval/governance surfaces. See GOVERNANCE §8.

Sovereignty is a lens, not a seventh category. Source-review coverage is
separate from candidate eligibility. Explicit non-inference controls/tools
use `model_interface: model-independent` and `model_agnostic_score: null`
(N/A), not an invented maximum score. Educational non-inference surfaces
use `model_interface: educational`; inference scores retain their 0-5 meanings.

---

## Quick path — adding an entry

1. **Pick the category folder.** One of
   `registry/{governance,agent,eval,redteam,routing,education}/`.
2. **Copy the template:**
   ```powershell
   Copy-Item registry\_TEMPLATE.yaml registry\<category>\<my-entry>.yaml
   ```
3. **Fill the required fields.** See
   [`registry/_schema.yaml`](registry/_schema.yaml) for the full schema
   and field descriptions.
4. **Validate locally:**
   ```powershell
   python scripts\validate_registry.py
   python -m pytest -q
   ```
5. **Open a PR** using the *Add entry* issue template — the maintainer
   reviews against `GOVERNANCE.md`, runs CI (schema, uniqueness, tests, and drift),
   and either merges, requests changes, or explains a rejection.

Do not hand-edit generated matrices or figures. After changing a registry
record, rebuild the dependent artifacts before opening the PR:

```powershell
python scripts\compute_tier.py
python scripts\compute_velocity.py --rising
python scripts\build_matrices.py
python scripts\build_graph.py
python scripts\build_visuals.py
python scripts\build_frontdoor.py --check
```

Metadata refresh is a separate network operation; do not fabricate sidecars.
If entry counts or lens coverage change, refresh previews with
`python scripts\capture_previews.py --channel msedge` (the optional `previews` extra).

---

## What good looks like

A model entry — `registry/routing/litellm.yaml`:

```yaml
id: litellm
name: LiteLLM
category: routing
subcategory: provider-gateway
repo_url: https://github.com/BerriAI/litellm
homepage: https://www.litellm.ai/
license: MIT
primary_language: Python
tagline: Configure model backends behind a unified provider gateway.
description: |
  LiteLLM is a unified SDK and proxy that normalises calls to most major
  LLM providers (OpenAI, Anthropic, Google, Cohere, Hugging Face, local
  Ollama / vLLM / llama.cpp, etc.) into a single OpenAI-compatible
  interface, with token-budget, retry, fallback, and cost-tracking
  primitives built in.

  In the context of this atlas, LiteLLM is the canonical example of a
  *routing harness*: it does not constrain model output. A configurable
  provider interface is a useful building block; it does not by itself
  establish sovereignty or equivalent backend behaviour.
maturity: ga
maintainer:
  type: company
  name: BerriAI
origin_country: US
model_agnostic_score: 5
deployment_posture: local-first
five_component_coverage:
  policy_router: none
  source_authority: none
  prompt_composer: none
  output_contract: none
  audit_log_fsm: partial
education_resources:
  - title: LiteLLM Docs
    url: https://docs.litellm.ai/
    type: docs
    free: true
sovereignty_notes: |
  US-incorporated company; OSS core is MIT-licensed and self-hostable
  (Docker, K8s); supports any OpenAI-compatible local backend including
  Ollama, vLLM, llama.cpp — meaning the swap target can be a fully local
  model with no outbound API call.
harness_paradigm_alignment: partial
adjacent_to:
  - routellm
  - aisuite
```

---

## What a rejected entry looks like

Common reasons we will ask you to change or withdraw a PR:

| Reason | Fix |
|---|---|
| Project is not under an OSI-approved licence | Withdraw or fix at the source project. |
| Project is archived for 12+ months with no fork | Either point at an active fork (`repo_url`) or withdraw. |
| Description is marketing copy or vendor-cheerleading | Rewrite to neutral, citation-style prose per [`BRAND.md`](BRAND.md). |
| `model_agnostic_score` not justified in `sovereignty_notes` | Add 1–3 sentences explaining the score. |
| `five_component_coverage` mis-scored (e.g., marketing claim ≠ implementation) | Adjust to the [scoring rubric](docs/sovereignty-rubric.md). |
| Entry duplicates an existing one (e.g., same project under different name) | Update the existing entry instead. |
| Education entry costs money | Cannot be catalogued in `registry/education/`. Link from a different entry's `education_resources:` if relevant. |

---

## Auto-refreshed fields — do NOT hand-edit

`registry/_metadata/<id>.json` files are refreshed weekly by
`scripts/refresh_metadata.py` running in CI. They contain:

- `stars`
- `last_commit_at`
- `latest_release`
- `license_spdx` (cross-checked against the entry's declared `license`)
- `archived`
- `default_branch`
- `refreshed_at`

Normally these are bot-generated. Curated bulk refreshes must preserve the
fetch provenance and failure state; changing a number by hand does not establish
freshness. Do not claim unavailable metadata is a successful current fetch.

---

## Updating an existing entry

For corrections (tagline rewording, scoring adjustment, sovereignty notes
update), open a PR using the *Update entry* issue template. The bar is
the same as adding a new entry: schema validation passes, prose is
neutral, scores are justified.

For status changes (project archived, licence change, fork preferred),
the weekly refresh bot will flag most of these automatically.

---

## Visuals and matrices

Do not edit derived graphics by hand. `hero.svg`, `five-component-overlay.svg`, and
`model-agnostic-spectrum.svg` are emitted by `scripts/build_visuals.py`;
`graph.svg` / `graph.png` / `graph-data.json` by `scripts/build_graph.py`;
the docs matrices by `scripts/build_matrices.py`. Current README/docs counts,
viewer metadata, and preview captions come from `scripts/build_frontdoor.py`.
PNG previews are real browser captures with provenance in `visuals/previews.json`,
not hand-drawn or a guarantee of deployment behaviour. Run `make build` to
regenerate derived artifacts. To propose a *new* visual, follow `BRAND.md` and add
the generator to `scripts/build_visuals.py` so the SVG can never silently
drift from the registry data.

---

## Code contributions

Scripts under `scripts/` are Apache-2.0. Run `ruff` and the test suite
before opening a PR:

```powershell
ruff check scripts tests
python -m pytest -q
```

CI runs the same gates.

---

## Communication

- **Bug or scoping question** → open a GitHub issue.
- **Adding many entries / proposing a new category** → open a discussion
  first to align on scope, then a PR.
- **Sensitive disclosure (e.g., licence misrepresentation)** → email the
  maintainer rather than opening a public issue.

---

## License of contributions

By submitting a PR you agree your contribution is licensed under the
repository's dual scheme: **Apache-2.0** for code, **CC BY-SA 4.0** for
catalog content and visuals. See [`LICENSE`](LICENSE) and
[`LICENSE-DOCS`](LICENSE-DOCS).
