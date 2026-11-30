# Sovereign OSS harnesses

**The atlas catalogues sovereign OSS harnesses and open-source building
blocks for local-model, operator-controlled AI.** Registry-admitted runtime
and control examples follow the OSI-license inclusion policy. Educational
material, hosted-dependent tooling, and unpublished designs are labelled
separately; appearing in a profile does not establish an OSS runtime admission.

Sovereignty is a cross-category deployment and governance concern, not a
seventh harness category. A sovereign deployment gives its operators and
the relevant data custodians control over models, infrastructure, data,
policy, and the decision to delegate work.

**This section is a selection guide, not a certification.** An open-source
license, a local deployment path, or the word "sovereign" in a project name
does not establish sovereignty for the complete system.

## Cross-category lens

<!-- BEGIN ATLAS SOVEREIGN FIGURE -->
![Discovery and bounded source evidence are independent](../visuals/sovereignty-overview.svg?v=6b791f9dc13314d7)
<!-- END ATLAS SOVEREIGN FIGURE -->

Open the [sovereign OSS harness viewer lens](https://benjamin-ky.github.io/open-harness-atlas/#lens=sovereign-harness).
**Broad candidate discovery:** the lens uses recorded
`deployment_posture: local-only` or `local-first`, and either numeric MAS
at least 3 or an explicitly model-independent control/tool interface.
The [evidence view](../visuals/sovereignty.html) separately filters reviewed
and unassessed entries. Source review is not a requirement for discovery.
Featured/recommended entries are five source-reviewed starting points, not the
full set of candidates or a claim that unreviewed entries fail sovereignty.
These fields do not prove that a configuration has no external dependencies. A policy
engine, verifier, or tool library that does not call a model is a building
block, not an inference runtime. Under the v0.5.0
[applicability policy](sovereignty-evidence-proposal.md), such a surface
has N/A, not MAS 5 or 0. The six bounded assessments are not a full audit.
The original numeric 0-5 meanings are unchanged. The owner authorized this
policy under the [one-time governance exception](../GOVERNANCE.md#v050-owner-authorized-exception)
recorded for PR #4.

| Dimension | Evidence to require before deployment |
|---|---|
| Model control | A documented local-weights backend; test provider replacement with the same task suite. Check model-weight licenses separately from the harness license. |
| Infrastructure control | Installable source and a self-hosted runtime without a mandatory vendor account. Identify package, model-download, update, DNS, and license-check dependencies. |
| Data control | Documented storage, retention, deletion, telemetry, and egress behavior. Inspect prompts, traces, embeddings, tool outputs, and backups, not only model requests. |
| Policy and authority | Enforceable permissions, tool boundaries, approval gates, and output contracts. Model agreement is not authorization. |
| Audit and continuity | Exportable state and logs, independently reproducible verification, restore procedures, and an exit path from each service. |
| Custodian control | The people or communities with authority over the data determine consent, access, reuse, and revocation. Geographic hosting alone does not establish Indigenous data sovereignty. |

### Building blocks already in the atlas

These are existing registry entries, not newly created projects. The
descriptions below summarize their curated registry records; operators
must recheck upstream behavior and their own configuration.

| Layer | Starting points | Boundary to verify |
|---|---|---|
| Local inference | [llama.cpp](../registry/routing/llama-cpp.yaml) | Keep weights and inference on controlled hardware; inventory downloads and weight licenses. |
| Provider portability | [LiteLLM](../registry/routing/litellm.yaml) | Configure a local endpoint explicitly; disable unintended hosted fallbacks and inspect logging destinations. |
| Agent execution | [LangGraph](../registry/agent/langgraph.yaml) | Select local models, local checkpoint storage, and controlled tools; hosted observability is a separate choice. |
| Policy enforcement | [NeMo Guardrails](../registry/governance/nemo-guardrails.yaml) | Configure every rail's model and external action; distinguish deterministic controls from model-based checks. |

These components are complementary, not a prevalidated integration.
They remain discoverable in the sovereign lens even though they are not
featured source-reviewed entries. Missing assessments do not disqualify them.
Pair the assembled stack with evaluation and adversarial testing from the
existing atlas categories. Test loss of network connectivity, provider
withdrawal, prohibited egress, denied tool actions, and state recovery.

## Explicitly sovereign project profiles

The [quality follow-up](sovereignty-quality-2026-11-30.md) additionally admits
[LongHorizon Harness](../registry/agent/longhorizon-harness.yaml) and
[QM](../registry/agent/qm.yaml). QM's self-deployment choices do not establish
local-model portability; its conservative MAS 2 excludes it from the
source-qualified sovereign lens. Both retain explicit untested boundaries.

Primary sources checked on **November 30, 2026**. The profiles below
distinguish a project's own framing from verified deployment properties.
The [refresh report](refresh-2026-11-30.md) and
[source-review manifest](../scripts/discovery/refresh-2026-11-30.reviewed.jsonl)
record repository birthdays, immutable README and license references,
admissions, exclusions, and deferred reviews. Registry links below contain
the corresponding model-portability and deployment assessments.

### Local inference and operator-owned execution

**Registry-admitted OSS runtime examples.**

| Project | Published surface | Important boundary |
|---|---|---|
| [Entoli](../registry/agent/entoli.yaml) | Desktop and Android coding runtime; Android llama-server integration and configurable endpoints. | Review model downloads, weight licenses, local command access, and any hosted endpoint selected by the operator. |
| [Sea-Star](../registry/agent/sea-star.yaml) | Local-model agent, cited Obsidian retrieval, CLI, macOS menu-bar interface, and MCP integration. | A local model does not make connected MCP servers local; independently test the stated telemetry and egress behavior. |
| [BitNet Agent Harness](../registry/agent/bitnet-agent-harness.yaml) | Experimental CPU runtime, bounded action loop, policy-brokered tools, and benchmark tooling. | Not production-ready; production approvals, MCP, and recovery are explicitly not implemented. |
| [Deepsiper Enthea](../registry/eval/deepsiper-enthea.yaml) | DeepSeek Harness fork with a documented local Osaurus seam and evaluation orchestration. | Review the fork's plugins, updates, and tool destinations; its sovereignty framing is not a verified zero-egress result. |
| [dspy-dotprompt](../registry/eval/dspy-dotprompt.yaml) | Prompt-program execution, dataset scoring, records, and explicit Ollama/OpenAI clients. | FakeLM examples are fixtures, not evidence of local-model capability or an air gap. |

[DeepSeek Harness](../registry/agent/deepseek-harness.yaml) is another
recent, configurable building block, not a sovereignty certification.
Its safety guide explicitly warns that plugins and commands can access
host files, networks, and credentials.

### Local authority and independently checkable evidence

**Registry-admitted OSS control building blocks, not model runtimes.**

[Sovereign Harness Guard](../registry/governance/sovereign-harness-guard.yaml)
publishes a deterministic Python action guard and Git validation gates.
Its MIT license was checked directly despite GitHub's `NOASSERTION`
metadata. The guard is not an offline model, and host instruction packs
do not automatically become an enforced sandbox.

[StateHarness](../registry/governance/state-harness.yaml) supplies local
scaffolding, hash-state tracking, scorecard checks, and snapshots.
Unchanged hashes do not establish semantic correctness; prompt rules
and a snapshot's existence do not prove sandboxing or successful recovery.

The [CAGE reference engine](../registry/governance/cage.yaml),
[Agent Policy Fabric](../registry/governance/agent-policy-fabric.yaml),
[Tracekit](../registry/governance/tracekit.yaml), and
[AURA](../registry/governance/aura.yaml) provide complementary policy,
tool-mediation, receipt, or attestation surfaces. They do not require a
particular generating model. Verify key custody, policy distribution,
signer separation, and mediation of all relevant actions; an offline-valid
receipt cannot prove that an uninstrumented action never occurred.

## Education, hosted tooling, and unpublished designs

These profiles supply context and document boundaries. They are not
endorsements of complete, locally sovereign OSS execution stacks.

### Reusable sovereign workflow material is not a runtime

[OODA Harness's reusable core](../registry/education/ooda-harness-guide.yaml)
is catalogued as education. Its license grants MIT to specified reusable
paths, while artwork, fonts, role cards, and other assets have separate
terms. The private-workspace template is not separately admitted as a
new execution runtime.

[Sovereign AI Harness Guide](../registry/education/sovereign-ai-harness-guide.yaml)
documents initial download and llama.cpp setup stages. Later stages are
planned, not shipped. Model-weight licenses are separate from the guide's
license, and open-weight models are not automatically OSI-licensed.

### Treystu Harness (formerly Sovereign-Communication)

The project's [curated record and pinned sources](../registry/agent/treystu-harness.yaml)
describes a Python library, CLI, and MCP server for cost-bounded
multi-model verification and scoped code editing. Its license is MIT,
and the canonical repository is now `Treystu/harness`.

Its sovereignty framing centers on model acceptance, deferral, revocation,
and a hash-chained autonomy ledger. The documented default uses OpenRouter;
an OpenRouter key is required for model calls, including free models.
**Do not equate this consent-and-spend framing with offline inference,
data residency, or independence from a hosted gateway.**

The README explicitly says model agreement is advisory and actual
verification gates are authoritative. It also says the early public
release is not a sandbox for untrusted verification commands. A deployment
review must therefore examine command isolation, credentials, egress,
and verification authority separately.

### Publication-boundary example: Tāne / Hawaiki-Hou

The project's [pinned README](https://github.com/Hawaiki-Hou/tane-sovereign-harness/blob/81c942dcd6ec8d7259651ac0c41d99dbb5e3dffd/README.md)
describes a voice-first, local-first system designed through a Māori lens,
with a phone and operator-controlled Home Node, consent over cloud use,
and tikanga-based handling of knowledge.

**Publication status matters:** the README says the project is in
development, not ready to install, and that automatic checks will run
once the engine code is published. Images and designs carry an explicit
all-rights-reserved notice. This is a profile of a stated design direction,
not evidence of an installable OSI-licensed engine or a verified security
boundary. It is not admitted to the OSS registry on that basis.

Do not copy cultural imagery or treat the project's cultural framing as
an interchangeable technical feature. A future registry review would need
published engine source, an applicable OSI license, and evidence for its
deployment and governance claims.

### Cloud custody and regulated hosting are different axes

The [SAP Custom Agentic Cookbook](../registry/education/sap-custom-agentic-cookbook.yaml)
documents regional and regulated deployment considerations, but its full
stack depends on SAP BTP. The
[AWS Agentic Governance Platform sample](../registry/governance/aws-agentic-governance-platform.yaml)
depends on AWS and the currently supported Entra identity provider.
Operator-owned accounts and regional controls can be useful without
establishing independence from cloud vendors or offline operation.

[Memoire](https://github.com/superbiche/memoire) is a reviewed adjacent
custody service, not a newly admitted agent runtime: its primary surface
captures and searches session records. Retention, redaction, and deliberate
purge behavior still matter to the assembled system. Catalogue boundaries
do not diminish those operational concerns.

## Coverage limits

The requested recent-project window is **June 30 through November 30,
2026**, inclusive. The refresh retrieved **4,049 unique candidates through
46 queries**, collected **87 pinned source packs**, and admitted **68
projects** across the existing six categories. The `sovereign harness`
name/description query retrieved all **59** reported matches, but **41
broader queries were capped**. This is a curated snapshot, not an exhaustive
inventory of every public harness or a guarantee covering projects
published after collection. See the refresh report for exclusions and
deferred reviews.

Repository creation dates, first public releases, and later harness-feature
introductions are different events. These additions meet the recorded
repository-birthday window; no first-release claim is implied. Primary
sources were inspected, but upstream runtimes, performance claims, and
security boundaries were not executed or independently certified.

See [deployment posture](deployment-posture.md),
[the sovereignty rubric](sovereignty-rubric.md), and
[the inclusion policy](../GOVERNANCE.md) for the existing selection rules.
