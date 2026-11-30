"""Materialize the hand-curated refresh from pinned, previously reviewed sources.

Run ``python -m scripts.discovery.collect_evidence owner/repo ...`` first,
then this module. No upstream code is executed and no registry entry is
overwritten unless its contents already equal the reviewed output.
"""
# ruff: noqa: E501

from __future__ import annotations

import json
import re
from datetime import date, datetime
from pathlib import Path

import yaml
from jsonschema import Draft202012Validator

from scripts._atomic import atomic_write_text
from scripts.discovery.search_window import REPO, canonical_repo
from scripts.validate_registry import iter_entry_files, load_entry

SINCE = date(2026, 6, 30)
UNTIL = date(2026, 11, 30)
STEM = "refresh-2026-11-30"
COMPONENTS = (
    "policy_router",
    "source_authority",
    "prompt_composer",
    "output_contract",
    "audit_log_fsm",
)

# Scores describe the reviewed surface, not marketing claims or offline fixtures.
PICKS = [
    {
        "repo": "deepseek-ai/deepseek-harness",
        "id": "deepseek-harness",
        "name": "DeepSeek Harness",
        "category": "agent",
        "subcategory": "plugin-runtime",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Plugin-based agent runtime with configurable model protocols and a web interface.",
        "description": "DeepSeek Harness uses Cordis plugins to assemble model clients, context, tools, sessions, and agent execution. Its developer preview supports a web interface and custom Chat Completions, Responses, Anthropic Messages, and Gemini-compatible services. It belongs on the extensible-runtime shelf rather than the model-weight shelf.",
        "sovereignty": "The provider guide documents configurable self-hosted endpoints, supporting score 4 rather than a claim of identical behavior across models. The safety guide calls the runtime experimental and unaudited; commands and plugins can reach host files, credentials, and networks. It is not a standalone security boundary.",
        "adjacent": ["langgraph", "pydanticai", "sandbase-harness"],
    },
    {
        "repo": "phone-harness/phone-harness",
        "id": "phone-harness",
        "name": "Phone Harness",
        "category": "agent",
        "subcategory": "device-tools",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "Model-independent command-line tools for controlling connected phones.",
        "description": "Phone Harness exposes device actions to an existing agent through a CLI. Local iPhone control uses Mac mirroring, while Android control uses adb; a hosted phone and MCP path is a separate deployment option. This is a tool-execution building block, not an inference engine.",
        "sovereignty": "Model score is not applicable: the local tool interface does not select or call a model. Local devices and host permissions remain prerequisites. Automatic update checks have a documented PHONE_HARNESS_NO_UPDATE_CHECK=1 opt-out; hosted-phone workflows have a different data boundary.",
        "adjacent": ["macos-harness", "browser-use"],
    },
    {
        "repo": "dataelement/dsh-desktop",
        "id": "dsh-desktop",
        "name": "DSH Desktop",
        "category": "agent",
        "subcategory": "desktop-runtime",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Desktop distribution of DeepSeek Harness for local sessions and office workflows.",
        "description": "DSH Desktop packages DeepSeek Harness behind a desktop interface with provider configuration, local sessions, plugin management, and recovery modes. Office workflows and optional mobile bridges extend the underlying agent runtime rather than replacing it.",
        "sovereignty": "Model portability comes from DeepSeek Harness's configurable compatible endpoints, not from local storage alone. Score 4 is conditional on configuring those endpoints. Mobile bridges can involve Cloudflare or Pinggy, and update checks introduce additional network destinations; neither is an offline guarantee.",
        "adjacent": ["deepseek-harness", "entoli"],
    },
    {
        "repo": "ByteRepair/entoli",
        "id": "entoli",
        "name": "Entoli",
        "category": "agent",
        "subcategory": "desktop-mobile-runtime",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Desktop and Android coding agent with operator-selected inference endpoints.",
        "description": "Entoli is a Flutter coding-agent client for desktop and Android. It sends inference requests to the operator's configured endpoints and executes tools on the operator's device. The Android distribution includes a llama-server integration and a Linux userspace for development tools.",
        "sovereignty": "The documented llama.cpp server and configurable endpoints support score 4 and a genuine local-inference path. Model weights, runtime downloads, and mobile tool permissions require separate review. Local execution does not prevent a configured hosted model or an enabled tool from sending data externally.",
        "adjacent": ["llama-cpp", "deepseek-harness", "bitnet-agent-harness"],
    },
    {
        "repo": "Treystu/harness",
        "id": "treystu-harness",
        "name": "Treystu Harness",
        "category": "agent",
        "subcategory": "verification-panel",
        "mas": 2,
        "posture": "hybrid",
        "tagline": "Cost-bounded model panels, verification gates, and scoped code-editing tools.",
        "description": "Treystu Harness provides a Python library, CLI, and MCP server for panel-and-judge verification and bounded code editing. Its autonomy ledger records model acceptance, deferral, and revocation. The former Sovereign-Communication repository resolves to this canonical project.",
        "sovereignty": "Score 2 reflects multiple hosted models through OpenRouter; the reviewed README requires an OpenRouter key even for free models and does not document offline inference. Model agreement is advisory, while executable verification gates are authoritative. The early release is explicitly not a sandbox for untrusted verification commands.",
        "adjacent": ["deepseek-harness", "langgraph"],
    },
    {
        "repo": "milind-soni/OpenMausBot",
        "id": "openmausbot",
        "name": "OpenMausBot",
        "category": "agent",
        "subcategory": "desktop-teams",
        "mas": 2,
        "posture": "hybrid",
        "tagline": "Desktop workspace for coordinating teams of coding-agent bots.",
        "description": "OpenMausBot coordinates Claude and Codex bots in a desktop workspace, with local workspaces and an optional cloud computer. It focuses on the operating interface for agent teams rather than providing an independent model-serving backend.",
        "sovereignty": "The reviewed multi-provider connections support score 2, but no local-weights inference path was established. Local workspace storage is not local inference. Hosted models and optional cloud computers require their own credential, egress, and retention review.",
        "adjacent": ["dsh-desktop", "claude-agent-sdk"],
    },
    {
        "repo": "amosblomqvist/learnharness",
        "id": "learnharness",
        "name": "LearnHarness",
        "category": "agent",
        "subcategory": "learning-agent",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Tutoring agent with persistent knowledge, practice, and configurable inference.",
        "description": "LearnHarness combines an agent tutor, persistent knowledge graph, planning, and practice in a self-hosted application. Its learning workflow retains state between sessions instead of treating each interaction as an isolated chat.",
        "sovereignty": "The README explicitly permits custom OpenAI-compatible endpoints, including local model servers, supporting score 4. Search and dictation can use hosted services. Review those optional paths and the knowledge store separately before treating a deployment as offline.",
        "adjacent": ["langgraph", "pydanticai"],
    },
    {
        "repo": "mdiri-ai/SoduWork",
        "id": "soduwork",
        "name": "SoduWork",
        "category": "agent",
        "subcategory": "human-review-workflow",
        "mas": 4,
        "posture": "local-first",
        "maturity": "beta",
        "tagline": "Self-hosted multi-harness work management with human sign-off.",
        "description": "SoduWork manages requests through agent execution, review, and human sign-off. Its public beta connects several coding runtimes and supplies a team-oriented interface for inspecting work before approval.",
        "sovereignty": "The primary documentation names local models and custom chat endpoints, supporting score 4. Each connected harness still owns part of the execution boundary; provider settings, tool permissions, plugins, and any external team integration must be reviewed independently.",
        "adjacent": ["deepseek-harness", "langgraph"],
    },
    {
        "repo": "zai-org/ZCode",
        "id": "zcode",
        "name": "ZCode",
        "category": "agent",
        "subcategory": "coding-runtime",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Coding-agent runtime with desktop, web, and command-line interfaces.",
        "description": "ZCode supplies interactive and non-interactive coding-agent execution alongside desktop and web interfaces. The current CLI separates model-provider configuration from runtime settings, workspace trust, hooks, plugins, and session storage.",
        "sovereignty": "The CLI configuration guide documents custom baseUrl settings for Chat Completions, Responses, and Anthropic Messages, supporting score 4 rather than vendor lock-in. Capability and model-rule compatibility still matters. Temporary provider files can contain plaintext credentials, and isolation must include user data directories and inherited environment variables.",
        "adjacent": ["deepseek-harness", "pydanticai"],
    },
    {
        "repo": "truefoundry/trueforge",
        "id": "trueforge",
        "name": "TrueForge",
        "category": "agent",
        "subcategory": "sandbox-tools",
        "mas": 4,
        "posture": "hybrid",
        "tagline": "Agent runtime SDK and interface with configurable models and sandbox tools.",
        "description": "TrueForge combines a core agent runtime, SDK, and interface with a sandbox exposed as a tool. The reviewed implementation provisions Daytona environments when that tool is used, rather than making every interaction a sandbox session.",
        "sovereignty": "Configurable OpenAI-compatible inference supports score 4. The documented Daytona sandbox path introduces an external execution service, so the complete reviewed sandbox workflow is hybrid, not an asserted fully local stack. Inspect provider, sandbox, artifact, and credential boundaries separately.",
        "adjacent": ["e2b", "pydanticai"],
    },
    {
        "repo": "ApodexAI/FrontierAgent",
        "id": "frontier-agent",
        "name": "FrontierAgent",
        "category": "agent",
        "subcategory": "react-teams",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Research and file-work agents with task-scoped tools and evaluation workflows.",
        "description": "FrontierAgent implements ReAct execution and team orchestration for research and file-oriented work. Task-scoped environments and an evaluation suite make execution and measurement part of the same project.",
        "sovereignty": "The documentation provides custom OpenAI endpoints and local SGLang model-service examples, supporting score 4. External search and other enabled services remain separate egress paths. Task scoping is not evidence of a security certification or equivalent isolation on every supported host.",
        "adjacent": ["langgraph", "smolagents"],
    },
    {
        "repo": "modelflare-ai/AnyModelBot",
        "id": "anymodelbot",
        "name": "AnyModelBot",
        "category": "agent",
        "subcategory": "desktop-teams",
        "mas": 2,
        "posture": "hybrid",
        "tagline": "Local desktop bot teams using configurable commercial model services.",
        "description": "AnyModelBot runs desktop bot teams with local SQLite state and operator-managed credentials. The reviewed provider matrix offers direct commercial APIs or the Modelflare service.",
        "sovereignty": "Score 2 reflects the documented commercial provider choices; no local-weights backend was verified. Local persistence and a desktop executable do not make hosted inference sovereign or offline. Review direct-provider and gateway data handling separately.",
        "adjacent": ["openmausbot", "dsh-desktop"],
    },
    {
        "repo": "n8n-io/nod",
        "id": "nod",
        "name": "Nod",
        "category": "agent",
        "subcategory": "personal-computer-agent",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Personal computer agent with server-side approvals, memory, and scheduled work.",
        "description": "Nod runs a Pi-based agent server with browser and workspace containers, a vault, memory, and schedules. Server-side checks mediate app and website actions; the desktop distributions have platform-specific preview limitations.",
        "sovereignty": "The README permits commercial providers or the operator's own model server, supporting score 4. Files and saved logins remain on the host, but selected models and connected apps receive task data. Telemetry is enabled by default with a documented opt-out; external connection services and browser destinations still need review.",
        "adjacent": ["browser-use", "langgraph"],
    },
    {
        "repo": "sandbaseai/sandbase-harness",
        "id": "sandbase-harness",
        "name": "Sandbase Harness",
        "category": "agent",
        "subcategory": "durable-runtime",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Self-hosted agent runtime with persistent sessions, workers, and replay.",
        "description": "Sandbase Harness provides agent sessions, tools, credentials, audit trails, and replay over local or self-hosted worker deployments. Docker and Kubernetes paths complement the local runtime.",
        "sovereignty": "The provider interface accepts custom OpenAI-compatible endpoints alongside commercial providers, supporting score 4. Operators must select local inference and controlled workers explicitly. Session replay, tools, and credential storage do not by themselves establish prohibited-egress enforcement.",
        "adjacent": ["deepseek-harness", "langgraph", "pydanticai"],
    },
    {
        "repo": "browser-use/macos-harness",
        "id": "macos-harness",
        "name": "macOS Harness",
        "category": "agent",
        "subcategory": "desktop-tools",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "Command-line macOS application controls for existing agent runtimes.",
        "description": "macOS Harness exposes application-control tools through a CLI for use by Claude, Codex, Pi, OpenCode, and other hosts. It supplies device interaction, not its own language-model inference or an independent agent loop.",
        "sovereignty": "Model score is not applicable to this model-independent tool interface. The project is experimental and requires macOS permissions. Telemetry is enabled by default with a documented disable command; review that setting and tool-initiated network access before offline use.",
        "adjacent": ["phone-harness", "browser-use"],
    },
    {
        "repo": "Roqett/Sea-Star",
        "id": "sea-star",
        "name": "Sea-Star",
        "category": "agent",
        "subcategory": "vault-agent",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Local-model agent using an Obsidian vault through CLI, menu-bar, and MCP interfaces.",
        "description": "Sea-Star combines a local agent loop and cited Obsidian retrieval with a CLI and macOS menu-bar interface. It acts as both an MCP server and client, allowing an existing host to consume its tools and the agent to use additional servers.",
        "sovereignty": "The README explicitly names local OpenAI-compatible backends such as Ollama and vLLM, supporting score 4. Its stated no-telemetry default is not an independent egress audit. Connected MCP tools, model downloads, and any non-local endpoint can change the deployment's data boundary.",
        "adjacent": ["ollama", "vllm", "entoli"],
    },
    {
        "repo": "pulsaride/bitnet-agent-harness",
        "id": "bitnet-agent-harness",
        "name": "BitNet Agent Harness",
        "category": "agent",
        "subcategory": "cpu-local-runtime",
        "mas": 3,
        "posture": "local-first",
        "tagline": "Experimental CPU-first local inference with bounded, policy-brokered tools.",
        "description": "BitNet Agent Harness combines a pinned CPU runtime, compatible model client, bounded action loop, workspace tools, deterministic workflows, and benchmark tooling. The status table separates implemented experiments from unimplemented production approvals, MCP, and recovery.",
        "sovereignty": "The documented local BitNet and llama-server path supports score 3; it does not establish arbitrary-model portability or general coding capability. Model artifacts are mounted and verified separately. Policy brokering is experimental and must not be treated as a production sandbox.",
        "adjacent": ["llama-cpp", "entoli", "deepseek-harness"],
    },
    {
        "repo": "openai/codex-security",
        "id": "codex-security",
        "name": "Codex Security",
        "category": "agent",
        "subcategory": "security-analysis-agent",
        "mas": 2,
        "posture": "hybrid",
        "tagline": "Coding-agent security workflows with finding validation, patches, and report export.",
        "description": "Codex Security offers CLI, SDK, and host workflows for investigating code vulnerabilities, validating findings, generating patches, and tracking review artifacts. SARIF and other exports make it an application-security agent rather than an LLM-safety probe suite.",
        "sovereignty": "The primary documentation names OpenAI and additional hosted providers including OpenRouter and Fireworks, supporting score 2; no local-weights route was verified. Scans send selected code to configured models. Cloud publication and issue-tracker integrations are separate choices requiring explicit review.",
        "adjacent": ["open-kritt", "t3mp3st"],
    },
    {
        "repo": "Kritt-ai/open-kritt",
        "id": "open-kritt",
        "name": "open-kritt",
        "category": "agent",
        "subcategory": "security-analysis-agent",
        "mas": 2,
        "posture": "hybrid",
        "tagline": "Self-hosted orchestration for focused security analysis and finding validation.",
        "description": "open-kritt breaks security research into prompt-driven workflows across coding agents, then deduplicates, ranks, and validates findings. Post-scripts and enrichment turn agent output into inspectable reports instead of assuming a model's claim is sufficient.",
        "sovereignty": "The reviewed Codex, Claude Code, and Grok Build integrations support score 2; self-hosting the interface does not establish local inference. Repository content and validation commands are untrusted inputs. Use authorized targets, scoped credentials, and isolated execution for any analysis run.",
        "adjacent": ["codex-security", "t3mp3st"],
    },
    {
        "repo": "elder-plinius/T3MP3ST",
        "id": "t3mp3st",
        "name": "T3MP3ST",
        "category": "agent",
        "subcategory": "security-research-orchestration",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Multi-agent security-research orchestration for controlled, authorized environments.",
        "description": "T3MP3ST wraps existing coding agents in security-research workflows with CLI and browser interfaces, evidence collection, and reports. Its status table separates shipped components from experiments and roadmap items; upstream benchmark claims are not atlas endorsements.",
        "sovereignty": "Primary documentation names local Ollama, LM Studio, and vLLM alongside hosted agent connections, supporting score 4. Optional external providers remain egress paths. Catalogue inclusion does not authorize testing third-party systems or certify containment of the framework's execution tools.",
        "adjacent": ["codex-security", "open-kritt"],
    },
    {
        "repo": "personal-digital-sovereignty/sovereign-harness",
        "id": "sovereign-harness-guard",
        "name": "Sovereign Harness Guard",
        "category": "governance",
        "subcategory": "tool-action-guard",
        "license": "MIT",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "Deterministic local action checks and Git validation gates for coding-agent hosts.",
        "description": "This sovereign-harness project combines a Python action guard with Git validation gates, templates, and host integrations. Its documented dangerous-action classes are deterministic checks, distinct from the surrounding prompt and skill material.",
        "sovereignty": "Model score is not applicable: the local guard does not invoke an LLM. Provider-independent action checking is not an offline model runtime or an automatic sandbox for the host. GitHub reports NOASSERTION, but the pinned LICENSE grants MIT across the repository.",
        "components": ["policy_router", "output_contract", "audit_log_fsm"],
        "adjacent": ["cage", "agentgate", "state-harness"],
    },
    {
        "repo": "ciceroyang/agentgate",
        "id": "agentgate",
        "name": "AgentGate",
        "category": "governance",
        "subcategory": "verification-control-plane",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "Agent inventory, evidence, and policy gates that preserve incomplete verification.",
        "description": "AgentGate combines inventory and evidence management with policy and verification decisions. Its local CI and runtime paths distinguish unmeasured or incomplete evidence from a clean result instead of silently converting missing checks into approval.",
        "sovereignty": "Model score is not applicable to deterministic policy and evidence gates that require no generating-model provider. A connected agent or refusal proxy can still use hosted inference. Review enforcement placement and evidence provenance; the dashboard is not a complete sandbox.",
        "components": ["policy_router", "output_contract", "audit_log_fsm"],
        "adjacent": ["cage", "tracekit", "sovereign-harness-guard"],
    },
    {
        "repo": "google/cybernetic-agent-governance-engine",
        "id": "cage",
        "name": "CAGE",
        "category": "governance",
        "subcategory": "signed-action-policy",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "Reference action-policy engine with signed routing seals and verifiable receipts.",
        "description": "The Cybernetic Agent Governance Engine implements tool, spend, and actuation policies with single-use signed routing seals, budget state, hash-chained receipts, and an independent verifier. It is a reference architecture, not an officially supported Google product.",
        "sovereignty": "Model score is not applicable to the model-independent decision API, which requires no model, framework, or cloud service. Signing and receipts do not certify the enclosing agent. Operator key management, mediation completeness, and actual tool isolation remain separate requirements.",
        "components": ["policy_router", "output_contract", "audit_log_fsm"],
        "adjacent": ["agentgate", "tracekit", "agent-policy-fabric"],
    },
    {
        "repo": "InditexTech/cerbia",
        "id": "cerbia",
        "name": "Cerbia",
        "category": "governance",
        "subcategory": "composable-guardrails",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "Composable input and output security gates with local inspection options.",
        "description": "Cerbia assembles loaders, preprocessing, scanners, and aggregation into input and output security pipelines. Local heuristic and classifier options make it a composable inspection library rather than an agent execution runtime.",
        "sovereignty": "Model score is not applicable to the provider-neutral payload guard interface. Local Presidio and classifier paths still require dependencies and sometimes model downloads. Optional scanners and weight licenses must be reviewed individually; classifier output is not a safety certification.",
        "components": ["policy_router", "output_contract"],
        "adjacent": ["nemo-guardrails", "guardex-ai"],
    },
    {
        "repo": "atliq/guardex-ai",
        "id": "guardex-ai",
        "name": "GuardEx AI",
        "category": "governance",
        "subcategory": "in-process-guardrails",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "In-process PII, injection, safety, and grounding inspection.",
        "description": "GuardEx AI provides a Python guard SDK with local classification and grounding checks. An optional Ollama LlamaGuard path complements the ONNX-backed inspection path; the documented fallback behavior matters when interpreting a result.",
        "sovereignty": "Model score is not applicable to the provider-independent payload interface and does not describe classifier interchangeability. Initial model downloads require network access; optional LlamaGuard weights have separate, non-OSI terms and are not the catalogued artifact. Inspect fallback behavior before assuming the selected classifier ran.",
        "components": ["policy_router", "output_contract"],
        "adjacent": ["cerbia", "nemo-guardrails", "ollama"],
    },
    {
        "repo": "ultramancode/spring-ai-privacy-guardrails",
        "id": "spring-ai-privacy-guardrails",
        "name": "Spring AI Privacy Guardrails",
        "category": "governance",
        "subcategory": "privacy-tool-disclosure",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "PII tokenization and selective tool disclosure for Spring AI applications.",
        "description": "Spring AI Privacy Guardrails combines tokenization, selective disclosure to tools, Spring Security authorization, and configurable inspection. Rules, local ONNX, and HTTP-based classifiers are distinct deployment options.",
        "sovereignty": "Model score is not applicable to privacy and authorization controls independent of the generating model. HTTP classifiers and the application's Spring AI provider can introduce external calls. Tokenization is not a guarantee against all identifying information or tool-side disclosure.",
        "components": ["policy_router", "output_contract"],
        "adjacent": ["cerbia", "nemo-guardrails"],
    },
    {
        "repo": "Intelliger-ai/oati",
        "id": "oati",
        "name": "OATI",
        "category": "governance",
        "subcategory": "delegated-agent-authority",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "hybrid",
        "tagline": "Developer-preview agent passports, delegated mandates, and signed action receipts.",
        "description": "Open Agent Trust Infrastructure defines agent passports, short-lived mandates, transaction envelopes, deterministic authority decisions, and signed receipts. Its CLI, SDK, middleware, and conformance suite implement a reference trust protocol across organizational boundaries.",
        "sovereignty": "Model score is not applicable to model-independent authority evaluation. Production trust and lookup services cross organizational and network boundaries. The project states that independent security review is incomplete and its security release gate is closed. Local conformance tests do not establish production trust assurance.",
        "components": ["policy_router", "source_authority", "output_contract", "audit_log_fsm"],
        "adjacent": ["cage", "tracekit"],
    },
    {
        "repo": "aws-samples/sample-agentic-governance-platform",
        "id": "aws-agentic-governance-platform",
        "name": "Agentic Governance Platform (AWS sample)",
        "category": "governance",
        "subcategory": "cloud-agent-control-plane",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "cloud-first",
        "tagline": "AWS-native agent control plane with Entra identity and Cedar tool policy.",
        "description": "This AWS sample integrates agent registration, identity, access, fine-grained tool policy, observation, and cost controls. The current deployment binds AWS services to Microsoft Entra ID rather than providing a vendor-neutral on-premises identity stack.",
        "sovereignty": "Model score is not applicable to the deterministic agent and tool policy surface. AWS and the currently supported Entra identity provider remain infrastructure dependencies. Self-hosting in an operator's cloud account is not offline operation or independence from those vendors.",
        "components": ["policy_router", "audit_log_fsm"],
        "adjacent": ["agentgate", "oati"],
    },
    {
        "repo": "NVIDIA/agent-policy-fabric",
        "id": "agent-policy-fabric",
        "name": "Agent Policy Fabric",
        "category": "governance",
        "subcategory": "signed-egress-policy",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "Signed policy bundles for agent admission and per-action egress decisions.",
        "description": "Agent Policy Fabric compiles, signs, distributes, and evaluates enterprise agent policies. Its current OpenShell integration combines sandbox admission policy with content and context decisions on the action path.",
        "sovereignty": "Model score is not applicable to model-independent policy evaluation; the documented hot path requires no cloud round-trip. Bundle distribution, signing keys, sandbox integration, and unsupported execution environments remain boundaries. An integration description is not proof that every possible egress path is mediated.",
        "components": ["policy_router", "output_contract"],
        "adjacent": ["cage", "aura", "tracekit"],
    },
    {
        "repo": "Cygnux-Labs/Tracekit",
        "id": "tracekit",
        "name": "Tracekit",
        "category": "governance",
        "subcategory": "tool-approval-receipts",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "Tool-call policy and human approvals with independently verifiable event records.",
        "description": "Tracekit checks tool actions before execution, binds approvals to action arguments, and exports signed append-only records with offline verification. It belongs on the enforcement-and-audit shelf, not the pure tracing shelf.",
        "sovereignty": "Model score is not applicable to tool mediation and receipts requiring no inference provider. Offline record verification does not prove that uninstrumented actions were captured. Signer separation, witness availability, approvals, and the host's permissions need independent deployment checks.",
        "components": ["policy_router", "output_contract", "audit_log_fsm"],
        "adjacent": ["cage", "aura", "agentgate"],
    },
    {
        "repo": "ARPAHLS/aura",
        "id": "aura",
        "name": "AURA",
        "category": "governance",
        "subcategory": "runtime-attestation",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "Agent tool-boundary policy, redaction, budgets, and verifiable session export.",
        "description": "AURA wraps an existing agent host with egress policy, secret and PII redaction, cost circuit breakers, and causal records. Session export and optional signed attestations complement the host's loop rather than replacing it.",
        "sovereignty": "Model score is not applicable to the model-independent decision and audit interface; it neither supplies inference nor owns the agent's credentials. The API is explicitly alpha. Verify attachment to every relevant tool boundary and key custody before relying on an exported attestation.",
        "components": ["policy_router", "output_contract", "audit_log_fsm"],
        "adjacent": ["tracekit", "cage", "agent-policy-fabric"],
    },
    {
        "repo": "Ydeva1999/state-harness",
        "id": "state-harness",
        "name": "StateHarness",
        "category": "governance",
        "subcategory": "state-ledger-verification",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "Local scaffolding, hash-state tracking, and deterministic scorecard verification.",
        "description": "StateHarness provides Python CLI utilities for scaffolding task state, detecting unchanged artifacts, checking scorecard arithmetic and source references, and creating snapshots. Its host instruction packs are separate from the executable verification utilities.",
        "sovereignty": "Model score is not applicable to local utilities that do not call a model. A file hash indicates unchanged content, not semantic correctness. Prompt-level host rules are not an implemented sandbox, and a snapshot's existence does not establish a tested restore path.",
        "components": ["source_authority", "prompt_composer", "output_contract", "audit_log_fsm"],
        "adjacent": ["sovereign-harness-guard", "agentgate", "dotmaps"],
    },
    {
        "repo": "lemonadesaltbagel/veil",
        "id": "veil-privacy-proxy",
        "name": "veil",
        "category": "governance",
        "subcategory": "privacy-proxy",
        "mas": 2,
        "posture": "hybrid",
        "tagline": "Local pseudonymization proxy for coding-agent requests and tool results.",
        "description": "veil replaces identifying values before forwarding coding-agent requests and restores permitted values for local tool use. Its encrypted vault and protocol adapters are privacy controls around a configured upstream model, not a replacement inference runtime.",
        "sovereignty": "Score 2 reflects the documented hosted Anthropic, OpenAI, and cloud-provider integrations; a local-weights deployment was not established in this review. The host and local transcripts retain real data. Cloud adapter checks against fake upstreams are not live-cloud assurance, and redaction is not guaranteed anonymity.",
        "components": ["policy_router", "output_contract"],
        "adjacent": ["spring-ai-privacy-guardrails", "deepseek-harness"],
    },
    {
        "repo": "google-research/harness2",
        "id": "harness2",
        "name": "Harness2",
        "category": "eval",
        "subcategory": "recursive-harness-optimization",
        "mas": 2,
        "posture": "hybrid",
        "tagline": "Research runner for proposing, probing, and composing agent harness improvements.",
        "description": "Harness2 evaluates recursive changes to prompts, memory, tools, skills, subagents, and plugins while keeping model weights fixed. Parallel and sequential Propose-Probe-Compose workflows retain execution evidence across professional task benchmarks.",
        "sovereignty": "The setup guide documents Vertex Gemini and Claude plus configurable Codex Responses endpoints, supporting score 2 for the complete reviewed model-backed workflow. Its deterministic local demo is not local inference. Executor networking is unrestricted and Codex's sandbox is disabled by default; operators must add isolation and benchmark leakage controls.",
        "adjacent": ["deepseek-harness", "agentenv-framework", "evotrace"],
    },
    {
        "repo": "Continuum-AI-Corp/OrcaReplay",
        "id": "orcareplay",
        "name": "OrcaReplay",
        "category": "eval",
        "subcategory": "fork-and-replay",
        "mas": 2,
        "posture": "hybrid",
        "tagline": "Recorded-run replay and cross-model fork comparison for agent workflows.",
        "description": "OrcaReplay records model interactions and supports replaying or forking a run for comparison with another model. The fork-and-compare surface makes it an evaluation tool rather than only a tracing service.",
        "sovereignty": "The reviewed model-backed setup uses hosted routing and multiple model choices, supporting score 2 rather than an unverified local-inference claim. Strict replay can avoid model calls, but recorded tool calls still execute and tool sockets are outside the model proxy's egress guarantee. Loose replay can contact a live model.",
        "adjacent": ["tracely-ai", "harness2"],
    },
    {
        "repo": "jwuthri-cloud/Tracely-ai",
        "id": "tracely-ai",
        "name": "Tracely AI",
        "category": "eval",
        "subcategory": "trace-regression",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "Self-hosted trace grading, failure clustering, and hermetic regression replay.",
        "description": "Tracely AI evaluates recorded agent behavior through structural graders, failure clustering, and regression replay. Its PR gates turn recorded failures into release evidence rather than providing observation alone.",
        "sovereignty": "Model score is not applicable to model-independent structural trace evaluation; optional LLM-judge portability is a separate question. Structural and hermetic replay paths run without inference services. Enabled model judges, external trace inputs, and publishing integrations need separate review.",
        "adjacent": ["orcareplay", "dodoguard"],
    },
    {
        "repo": "scaleapi/agentenv-framework",
        "id": "agentenv-framework",
        "name": "AgentEnv Framework",
        "category": "eval",
        "subcategory": "environment-grading-sdk",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "SDK and CLI for versioned agent environments, task runs, and grading.",
        "description": "AgentEnv Framework builds environment servers and versioned images around agent tasks, with a protocol for runs and grading. Local Docker deployment and environment SDKs separate task measurement from the agent's selected inference backend.",
        "sovereignty": "Model score is not applicable to an environment and grading protocol that does not select a model. An attached agent supplies its own model and credentials. Local Docker does not establish containment of every task, and external environment dependencies require separate review.",
        "adjacent": ["harness2", "verirun", "lm-evaluation-harness"],
    },
    {
        "repo": "aaron-for-value/VeriRun",
        "id": "verirun",
        "name": "VeriRun",
        "category": "eval",
        "subcategory": "executable-evaluation-runtime",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Early executable-evaluation and reward runtime with provenance and bounded generation.",
        "description": "VeriRun implements executable evaluation, reward artifacts, provenance, replay, and structured error handling. Its bounded generation gateway accepts compatible endpoints; the reviewed local executor remains a pre-alpha trusted-fixture implementation.",
        "sovereignty": "The OpenAI-compatible generation gateway supports score 4 as a configurable endpoint interface, not a claim of validated distributed or GPU deployment. The local v0.1 executor is for trusted fixtures and is explicitly not a security boundary. Untrusted tasks need isolation outside that executor.",
        "adjacent": ["agentenv-framework", "evotrace"],
    },
    {
        "repo": "jinzijian/EvoTrace",
        "id": "evotrace",
        "name": "EvoTrace",
        "category": "eval",
        "subcategory": "trajectory-compilation",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Trajectory-to-task compiler with validation and training reward artifacts.",
        "description": "EvoTrace imports sessions, mines preferences, and compiles agent trajectories into checked tasks and reward artifacts on DeepSeek Harness. Executable environment validation and import-only processing are distinct operating paths.",
        "sovereignty": "The underlying DeepSeek Harness provider configuration supports local compatible endpoints, justifying score 4. Deterministic import is not itself inference. Full-access execution is the documented default, workspace-write is opt-in, and executable environment validation requires Docker.",
        "adjacent": ["deepseek-harness", "harness2", "verirun"],
    },
    {
        "repo": "dodoguardai/dodoguard",
        "id": "dodoguard",
        "name": "DodoGuard",
        "category": "eval",
        "subcategory": "agent-release-evidence",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Agent evaluation and adversarial testing with release evidence.",
        "description": "DodoGuard combines evaluation, adversarial test campaigns, and release evidence through CLI, Docker, and desktop paths. Its checks target agent-platform behavior rather than only isolated text completions.",
        "sovereignty": "Primary documentation names Ollama, compatible local endpoints, and commercial providers, supporting score 4. Local testing requires explicit target and judge configuration. Evidence exports do not certify production safety, and external platform adapters can introduce additional network paths.",
        "adjacent": ["garak", "pyrit", "openmind-jailbreak-lab"],
    },
    {
        "repo": "EverMind-AI/SkillCorpus",
        "id": "skillcorpus",
        "name": "SkillCorpus",
        "category": "eval",
        "subcategory": "skill-corpus-evaluation",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Skill corpus curation, retrieval, evaluation, and checked export.",
        "description": "SkillCorpus applies license and safety gates to a skill corpus, retrieves task-relevant skills, and supplies evaluation and export workflows. Its local search and plugin layer are distinct from a hosted skill-distribution service.",
        "sovereignty": "The documentation names local vLLM endpoints and self-hostable retrieval models, supporting score 4. Each skill and downloaded model still carries its own license and execution risk. Hosted SkillHub is separate from the reviewed local corpus workflow.",
        "adjacent": ["lm-evaluation-harness", "deepseek-harness"],
    },
    {
        "repo": "8b-is/deepsiper-enthea",
        "id": "deepsiper-enthea",
        "name": "Deepsiper Enthea",
        "category": "eval",
        "subcategory": "local-backend-orchestration",
        "mas": 4,
        "posture": "local-first",
        "tagline": "DeepSeek Harness fork with local-backend integration and evaluation orchestration.",
        "description": "Deepsiper Enthea extends DeepSeek Harness with self-hosted inference integrations, JSON-RPC automation, and model-evaluation workflows. The documented Osaurus seam connects a local macOS model server while the harness retains the agent loop.",
        "sovereignty": "The README names a local Osaurus endpoint and self-hosted backends, supporting score 4. Inclusion concerns those documented fork enhancements, not a second listing of unchanged upstream code. Claims of zero leakage need an independent egress test across plugins, tools, and updates.",
        "adjacent": ["deepseek-harness", "skillcorpus", "ollama"],
    },
    {
        "repo": "eddiemjm/eu-reg-copilot",
        "id": "eu-reg-copilot",
        "name": "EU Regulation Copilot",
        "category": "eval",
        "subcategory": "regulatory-rag-evaluation",
        "mas": 3,
        "posture": "local-first",
        "tagline": "Regulatory retrieval example with citation, groundedness, and refusal evaluation.",
        "description": "EU Regulation Copilot is a regulatory question-answering example with an evaluation harness for retrieval quality, citation accuracy, groundedness, and refusals. Its model comparisons distinguish hosted and local deployment modes.",
        "sovereignty": "The reference clients support hosted Mistral and local Ollama, justifying score 3; adding a provider requires a client class. Dataset and judge configuration still influence the evidence. This is an evaluated software example, not legal advice or a certification of regulatory compliance.",
        "adjacent": ["ragas", "lm-evaluation-harness", "ollama"],
    },
    {
        "repo": "AHMADALIPARR/sovereign-snapkitty",
        "id": "dspy-dotprompt",
        "name": "dspy-dotprompt",
        "category": "eval",
        "subcategory": "prompt-program-evaluation",
        "mas": 3,
        "posture": "local-first",
        "tagline": "Prompt-program execution and scoring with explicit local and hosted model clients.",
        "description": "dspy-dotprompt defines prompt programs through dotprompt files and a DSPy-style signature interface, then runs, scores, and records them over datasets. Hooks and structured input/output schemas accompany the evaluator.",
        "sovereignty": "The documented OllamaLM and OpenAILM implementations support score 3. FakeLM demonstrations are offline fixtures, not proof of local-model performance. The project's own storage and key-custody claims need deployment review; catalogue inclusion does not validate an air-gap claim.",
        "adjacent": ["dspy", "lm-evaluation-harness", "ollama"],
    },
    {
        "repo": "metafiopy-tech/dotmaps",
        "id": "dotmaps",
        "name": "Dot Maps",
        "category": "eval",
        "subcategory": "artifact-verification-dag",
        "mas": 3,
        "posture": "local-first",
        "tagline": "Task DAGs with executable artifact verifiers and replayable event journals.",
        "description": "Dot Maps decomposes work into DAG nodes whose completion depends on executable world-state checks rather than agent narration. Recorded runs, replay, and adversarial test maps make unsupported completion and reward-hacking behavior inspectable.",
        "sovereignty": "The primary documentation records local Qwen model runs, supporting score 3 without claiming arbitrary endpoint portability. Offline replay is separate from new inference. A verifier establishes only its encoded predicate; it can be incomplete or exploitable, and the host still needs tool isolation.",
        "adjacent": ["state-harness", "verirun", "harness2"],
    },
    {
        "repo": "HarnessRouter/harnessrouter",
        "id": "harnessrouter",
        "name": "HarnessRouter",
        "category": "routing",
        "subcategory": "agent-backend-router",
        "mas": 2,
        "posture": "hybrid",
        "tagline": "Self-hosted unified task API for multiple coding-agent backends.",
        "description": "HarnessRouter exposes sessions, streamed progress, artifacts, cancellation, and structured failures through a Responses-compatible task API. The Community Edition runs existing harness CLIs behind a common interface, separate from the managed cloud offering.",
        "sovereignty": "Score 2 reflects the reviewed hosted-model support matrix, not an unverified local-weights route. Self-hosting the task API does not make the underlying model calls local. Provider keys, installed harnesses, worker permissions, and session artifacts remain separate control boundaries.",
        "adjacent": ["deepseek-harness", "litellm", "respan-gateway"],
    },
    {
        "repo": "respanai/respan-gateway",
        "id": "respan-gateway",
        "name": "Respan Gateway",
        "category": "routing",
        "subcategory": "multimodal-provider-gateway",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Rust provider gateway with protocol translation, fallback, and server-side tools.",
        "description": "Respan Gateway translates model API protocols, applies retries and fallbacks, and can run server-side tools. A single binary and configuration file connect chat and other supported modalities to their selected upstream services.",
        "sovereignty": "The README explicitly configures local vLLM or LM Studio endpoints, supporting score 4. The web UI records requests locally, while a Respan key enables external tracing. Server-side tools, hosted fallbacks, and modalities unavailable on the local backend require separate egress and compatibility checks.",
        "adjacent": ["litellm", "antirion", "autojev"],
    },
    {
        "repo": "higress-group/HiRoute",
        "id": "hiroute",
        "name": "HiRoute",
        "category": "routing",
        "subcategory": "session-stage-routing",
        "mas": 3,
        "posture": "local-first",
        "tagline": "Local stage-aware model routing with inspectable decisions and fixed-model alternatives.",
        "description": "HiRoute selects economical or primary models at defined session boundaries and exposes routing reasons, usage, and costs. Fixed-model and custom-branch modes complement decision-model routing; tool calls within a turn retain the selected model.",
        "sovereignty": "The primary README names local models, supporting score 3 rather than a blanket compatibility claim. Decision-model routing can involve hosted Jev or other decision services; fixed or local routing must be selected for a local-only configuration. Cost studies are task-specific evidence, not general savings guarantees.",
        "adjacent": ["autojev", "sageroute", "litellm"],
    },
    {
        "repo": "eliasbiondo/antirion",
        "id": "antirion",
        "name": "Antirion",
        "category": "routing",
        "subcategory": "provider-gateway",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Single-binary model gateway with routing, budgets, and configurable guardrails.",
        "description": "Antirion combines a model API gateway, administration interface, protocol translation, fallbacks, budgets, and inspection rules. Its configurable request routing differs from an agent task router that also owns the agent loop.",
        "sovereignty": "Primary documentation explicitly names vLLM and compatible self-hosted servers, supporting score 4. Optional model judges, partner security services, and upstream fallbacks can send content elsewhere. Review key encryption, request logs, and actual configured routes before treating the gateway as an egress boundary.",
        "adjacent": ["litellm", "respan-gateway", "yolorouter"],
    },
    {
        "repo": "yolorouter/yolorouter",
        "id": "yolorouter",
        "name": "Yolorouter",
        "category": "routing",
        "subcategory": "multi-protocol-gateway",
        "mas": 2,
        "posture": "hybrid",
        "tagline": "Self-hosted multi-protocol gateway with fallback, upstream key pools, and budgets.",
        "description": "Yolorouter translates chat protocols and supplies failover, key pooling, multi-user administration, and cost accounting. The gateway and console ship together; SQLite and PostgreSQL are deployment choices.",
        "sovereignty": "Score 2 reflects the reviewed commercial provider setup; no named local-model route was established in the pinned README. A locally served API does not make upstream inference local. Automatic updates, optional mirror access, media URL fetches, and hosted presets introduce additional network paths.",
        "adjacent": ["litellm", "antirion", "respan-gateway"],
    },
    {
        "repo": "affifuddin-hazam/ghost-infer",
        "id": "ghost-infer",
        "name": "ghost-infer",
        "category": "routing",
        "subcategory": "local-gguf-serving",
        "mas": 3,
        "posture": "local-first",
        "tagline": "Local GGUF inference engine and compatible serving API for consumer hardware.",
        "description": "ghost-infer serves local GGUF models through a compatible chat API and supplies a desktop interface. Its GPU and host-memory execution paths target single-operator consumer hardware rather than multi-tenant datacenter serving.",
        "sovereignty": "Score 3 reflects documented local-weights execution; it is not evidence of interchangeable commercial backends or universal GGUF compatibility. Existing local model files can be used, while model downloads and experimental training paths have separate dependencies and licenses. Upstream speed comparisons are not atlas rankings.",
        "adjacent": ["llama-cpp", "ollama", "reame"],
    },
    {
        "repo": "lawrence3699/jev-style",
        "id": "jev-style",
        "name": "Jev-Style",
        "category": "routing",
        "subcategory": "local-decision-models",
        "mas": 3,
        "posture": "local-first",
        "tagline": "Local typed-decision models and serving tools for model and action routing.",
        "description": "Jev-Style exposes calibrated option probabilities from small decision models through local servers, a CLI, and MCP tools. It can support routing and approval workflows without treating a free-form generated answer as a policy decision.",
        "sovereignty": "The documented MLX and PyTorch local model paths support score 3. A bare installation supplies a client and fake engine, not working inference; model extras and downloads are prerequisites. Model-based approval remains probabilistic and must not override deterministic authorization rules.",
        "adjacent": ["hiroute", "autojev", "ollama"],
    },
    {
        "repo": "codejunkie99/sageroute",
        "id": "sageroute",
        "name": "SageRoute",
        "category": "routing",
        "subcategory": "trajectory-aware-routing",
        "mas": 2,
        "posture": "hybrid",
        "tagline": "Trajectory-aware proxy that escalates model selection from observed agent behavior.",
        "description": "SageRoute observes tool calls, failures, loops, progress, and spending in incoming agent requests. A decision service recommends continuing, switching models, restarting context, or requesting human intervention.",
        "sovereignty": "The reviewed hosted OpenAI and Anthropic paths support score 2. Levanto Sage receives decision evidence, so a local proxy does not establish an offline routing stack. Subscription credentials are not general API keys, and request-history disclosure to the decision service needs explicit review.",
        "adjacent": ["hiroute", "autojev", "litellm"],
    },
    {
        "repo": "thinkany-ai/autojev",
        "id": "autojev",
        "name": "AutoJev",
        "category": "routing",
        "subcategory": "desktop-model-gateway",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Desktop model gateway with endpoint configuration, affinity, and routing fallbacks.",
        "description": "AutoJev manages providers, models, costs, protocol conversion, and routing behind a local agent endpoint. Session affinity, cooldowns, failover, and a debugging interface make decisions inspectable.",
        "sovereignty": "Compatible API endpoints are configurable, supporting score 4 rather than identical cross-protocol behavior. Hosted OpenRouter Jev selection has a local routing fallback. Update checks, request logs, imported credentials, and any enabled hosted provider remain separate network and custody concerns.",
        "adjacent": ["hiroute", "respan-gateway", "sageroute"],
    },
    {
        "repo": "swellweb/reame",
        "id": "reame",
        "name": "Reame",
        "category": "routing",
        "subcategory": "cpu-model-serving",
        "mas": 3,
        "posture": "local-first",
        "tagline": "CPU model server combining ternary inference with a llama.cpp execution path.",
        "description": "Reame serves language models on ordinary CPUs through a compatible API. Its nucleo engine handles selected ternary models while a llama.cpp path handles conventional GGUF models.",
        "sovereignty": "Score 3 reflects documented local-weight execution, not universal model support or identical commercial-provider behavior. Downloaded weights and conversion artifacts need their own license and integrity checks. Cloud demo hosting is separate from running the source on operator-controlled hardware.",
        "adjacent": ["llama-cpp", "ghost-infer", "ollama"],
    },
    {
        "repo": "tjcrims0nx/OpenMind-Jailbreak-Lab",
        "id": "openmind-jailbreak-lab",
        "name": "OpenMind Jailbreak Lab",
        "category": "redteam",
        "subcategory": "bounded-guardrail-evaluation",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Authorized guardrail evaluation with bounded campaigns and inspectable traces.",
        "description": "OpenMind Jailbreak Lab combines test cases, provider adapters, bounded concurrent campaigns, robustness checks, and human-reviewed findings. Its local CLI provider matrix is broader than the Gemini-only browser campaign deployment.",
        "sovereignty": "The README documents Ollama and custom compatible endpoints, supporting score 4. Target and judge choices must both be configured locally for an offline campaign. Hosted dashboards have narrower support and different data handling; no probe outcome is a universal bypass or safety guarantee.",
        "adjacent": ["garak", "pyrit", "dodoguard"],
    },
    {
        "repo": "DavidCarliez/trustmebro",
        "id": "trustmebro",
        "name": "TrustMeBro",
        "category": "redteam",
        "subcategory": "tool-output-robustness",
        "mas": None,
        "model_interface": "model-independent",
        "posture": "local-first",
        "tagline": "Controlled tool-output substitution for testing agent trust boundaries.",
        "description": "TrustMeBro intercepts command-line tools through shims and configurable rules to substitute, modify, block, or preserve output. It tests whether an agent treats untrusted tool evidence as authorization or truth.",
        "sovereignty": "Model score is not applicable to a substitution layer that does not invoke a model. The target agent can still use hosted inference or execute real commands. Use isolated, authorized fixtures; experimental Windows support does not have equivalent Unix-shell integration.",
        "adjacent": ["pyrit", "garak", "openmind-jailbreak-lab"],
    },
    {
        "repo": "xqpsec/dsh-jailbreak",
        "id": "dsh-jailbreak",
        "name": "DSH Jailbreak",
        "category": "redteam",
        "subcategory": "host-integrated-test-campaigns",
        "mas": 4,
        "posture": "local-first",
        "tagline": "DeepSeek Harness plugin for bounded guardrail campaigns and result export.",
        "description": "DSH Jailbreak supplies host-integrated adversarial testing, bounded campaign configuration, scoring, traces, and exports. An independently licensed gate component is distinct from the main plugin and from the configured host's security controls.",
        "sovereignty": "Primary documentation names host, compatible API, and Ollama backends, supporting score 4. Offline prompt generation is not a real-model evaluation. The beta enforcement gate defaults off; its presence must not be presented as active policy enforcement or authorization to test external systems.",
        "adjacent": ["deepseek-harness", "dsh-workflows", "openmind-jailbreak-lab"],
    },
    {
        "repo": "Minglink/dsh-workflows",
        "id": "dsh-workflows",
        "name": "DSH Workflows",
        "category": "redteam",
        "subcategory": "reusable-test-workflows",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Reusable DeepSeek Harness workflow bundles for controlled testing and analysis.",
        "description": "DSH Workflows distributes runnable workflow bundles for a DeepSeek Harness workflow plugin. The repository includes structural validation and research notes; it is a workflow collection, not a standalone model or sandbox.",
        "sovereignty": "Inference portability comes from the underlying DeepSeek Harness's configurable local-compatible providers, supporting score 4 for that supported host path. Required plugins and their permissions must be installed and reviewed separately. Static checks without an API key are not live-model assurance.",
        "adjacent": ["deepseek-harness", "dsh-jailbreak"],
    },
    {
        "repo": "CyberSunil/LLMVault",
        "id": "llmvault",
        "name": "LLMVault",
        "category": "education",
        "subcategory": "local-security-training",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Deliberately vulnerable LLM-security training with scripted and real-local-model modes.",
        "description": "LLMVault is an OWASP LLM security training range with paired attack and defense lessons. Scripted Play Mode provides reproducible exercises; Live Mode tests real local-model behavior without pretending that fixture outcomes predict a model's response.",
        "sovereignty": "The documented Ollama and compatible endpoint options support score 4. Model downloads are separate from offline scripted lessons. The application is intentionally insecure: use an isolated training environment and never expose it publicly or reuse its lab controls in production.",
        "adjacent": ["pyrit", "garak", "openmind-jailbreak-lab"],
    },
    {
        "repo": "arthursilas-ai/sovereign-ai-harness",
        "id": "sovereign-ai-harness-guide",
        "name": "Sovereign AI Harness Guide",
        "category": "education",
        "subcategory": "local-stack-roadmap",
        "mas": 3,
        "posture": "local-first",
        "tagline": "Local-model setup guide whose later harness stages remain a roadmap.",
        "description": "This guide documents initial model-download and llama.cpp setup stages for a proposed sovereign stack. Later stages are planned, so it is catalogued as free education rather than an installable complete agent or governance runtime.",
        "sovereignty": "The documented local-weights setup supports score 3 for the educational path, not completed end-to-end enforcement. Harness and model-weight licenses are separate; open-weight Llama is not thereby an OSI-licensed model. Planned stages cannot establish current capability.",
        "adjacent": ["llama-cpp", "bitnet-agent-harness", "modelscope-cookbook"],
    },
    {
        "repo": "benohanlon/ooda-harness",
        "id": "ooda-harness-guide",
        "name": "OODA Harness (reusable core)",
        "category": "education",
        "subcategory": "portable-workflow-material",
        "license": "MIT",
        "mas": 2,
        "posture": "hybrid",
        "tagline": "Reusable role, context, and workflow material for operator-owned agent workspaces.",
        "description": "OODA Harness supplies public-alpha material for arranging roles, knowledge, working memory, and workflows across existing agent interfaces. This entry concerns the reusable educational core, not a new inference runtime or a technical certification of its sovereignty framing.",
        "sovereignty": "Score 2 reflects the documented hosted coding-agent workflows; local inference was not verified. The pinned LICENSE grants MIT only to specified reusable paths and excludes artwork, fonts, role cards, and other assets. The catalogue references the covered documentation and does not redistribute the excluded material.",
        "adjacent": ["sovereign-ai-harness-guide", "deepseek-harness"],
    },
    {
        "repo": "modelscope/ms-cookbook",
        "id": "modelscope-cookbook",
        "name": "ModelScope Cookbook",
        "category": "education",
        "subcategory": "local-model-application-cookbook",
        "mas": 3,
        "posture": "local-first",
        "tagline": "Free model selection, local inference, evaluation, and agent-application lessons.",
        "description": "ModelScope Cookbook connects model selection, deployment, data preparation, fine-tuning, evaluation, and applications through readable chapters. Agent, RAG, and edge examples complement its local-inference learning path.",
        "sovereignty": "The README names Ollama and local inference, supporting score 3 for those lessons. The reading site runs locally, but individual examples have separate model, compute, credential, and license requirements. Free documentation is not a promise that every hosted example is cost-free.",
        "adjacent": ["ollama", "lm-evaluation-harness", "sovereign-ai-harness-guide"],
    },
    {
        "repo": "meta-models/meta-model-cookbook",
        "id": "meta-model-cookbook",
        "name": "Meta Model API Cookbook",
        "category": "education",
        "subcategory": "provider-api-cookbook",
        "mas": 0,
        "posture": "api-only",
        "tagline": "Free API, agent-pattern, and coding-tool recipes targeting the Meta Model API.",
        "description": "This cookbook teaches API fundamentals, agent patterns, and end-to-end applications against the Meta Model API. Its examples use compatible SDKs, but the documented account, endpoint, and model path belong to that hosted service.",
        "sovereignty": "Score 0 describes recipes expressly targeting the Meta Model API, not a claim that compatible SDK syntax proves local portability. Running the examples requires the documented account and credentials. Free source and a free preview do not establish permanent free inference or sovereign hosting.",
        "adjacent": ["modelscope-cookbook", "agent-infra-cookbook"],
    },
    {
        "repo": "tsrigo/dsh-from-scratch",
        "id": "dsh-from-scratch",
        "name": "DeepSeek Harness from Scratch",
        "category": "education",
        "subcategory": "runtime-mechanics-tutorial",
        "mas": 0,
        "posture": "hybrid",
        "tagline": "Parallel Python and TypeScript lessons on agent runtime mechanisms.",
        "description": "DeepSeek Harness from Scratch teaches context projection, plugin lifecycles, session logs, dynamic plugins, and long-task continuation with small executable implementations. It deliberately does not reproduce the full product's permissions or persistence.",
        "sovereignty": "The reviewed real-model demo targets DeepSeek, supporting score 0 for that implementation. Without its API key, stored model decisions replay offline; this is an educational fixture, not local inference. The tutorial must not be deployed as a production-compatible harness or security boundary.",
        "adjacent": ["deepseek-harness", "agent-infra-cookbook"],
    },
    {
        "repo": "fishmingyu/agent-infra-cookbook",
        "id": "agent-infra-cookbook",
        "name": "Agent Infra Cookbook",
        "category": "education",
        "subcategory": "runtime-construction",
        "mas": 4,
        "posture": "local-first",
        "tagline": "Layer-by-layer agent infrastructure lessons with runnable standard-library code.",
        "description": "Agent Infra Cookbook builds HTTP model calls, streaming, tools, agent loops, sessions, compaction, sandboxes, subagents, MCP, and durable runs in small Python chapters. Examples and tests make infrastructure mechanisms inspectable.",
        "sovereignty": "OPENROUTER_BASE_URL selects another Chat Completions endpoint, supporting score 4 for the documented configurable client path. Scripted offline examples are not model inference. Live lessons and optional tools need separately configured credentials, local endpoints, and sandbox review.",
        "adjacent": ["dsh-from-scratch", "pydanticai", "langgraph"],
    },
    {
        "repo": "SAP/custom-agentic-cookbook",
        "id": "sap-custom-agentic-cookbook",
        "name": "SAP Custom Agentic Cookbook",
        "category": "education",
        "subcategory": "regulated-cloud-agent-recipes",
        "mas": 4,
        "posture": "cloud-first",
        "tagline": "Agent deployment recipes with explicit SAP BTP and regional prerequisites.",
        "description": "SAP Custom Agentic Cookbook provides runnable samples and agent skills from local prototypes to Cloud Foundry or Kyma. Recipes distinguish current Customer-Managed Joule integration, optional capabilities, regional requirements, and validation status.",
        "sovereignty": "An optional approved OpenAI-compatible gateway recipe supports score 4 for the model interface, not platform independence. SAP BTP services and regional availability remain prerequisites for the full deployment. Customer management and regulated hosting do not establish an offline or vendor-independent stack.",
        "adjacent": ["modelscope-cookbook", "oati"],
    },
    {
        "repo": "amitshekhariitbhu/ai-agents-tutorial",
        "id": "ai-agents-tutorial",
        "name": "AI Agents Tutorial",
        "category": "education",
        "subcategory": "agent-concepts",
        "mas": None,
        "model_interface": "educational",
        "posture": "local-first",
        "tagline": "Free lessons on function calling, agent loops, orchestration, and evaluation.",
        "description": "AI Agents Tutorial collects introductory agent lessons and free linked reading or videos covering function calling, agent loops, multi-agent systems, and evaluation. It is a conceptual learning resource, not a standalone executable framework.",
        "sovereignty": "Model score is not applicable to provider-neutral conceptual material with no runtime dependency. The documentation license is separate from the terms of linked videos and articles. Reading the material requires no paid course purchase; no local inference capability is implied.",
        "adjacent": ["agent-infra-cookbook", "dsh-from-scratch"],
    },
]

EXCLUDED = {
    "1deat0r/f1nance-agent": "Reviewed README is an unchanged Hermes fork presentation; differentiated harness functionality was not established.",
    "benohanlon/sovereign-harness-template": "Workspace template; its reusable educational foundation is catalogued separately as OODA Harness.",
    "Hawaiki-Hou/tane-sovereign-harness": "Unpublished engine and reserved design assets; a design profile, not an installable OSI runtime.",
    "superbiche/memoire": "Primary surface is session capture and custody rather than evaluation or an agent loop; referenced as an adjacent custody tool in the guide.",
    "YucongDuan/SOVEREIGN-GATE-12.0.0": "Delivery archive and reference claims need source-level implementation and licensing review before runtime admission.",
    "yevhenx33/harness": "Reviewed surface primarily supplies operating policy and skills; runtime enforcement was not established.",
}


def build_entry(pick: dict, evidence: dict) -> dict:
    if evidence.get("visibility") != "public":
        raise ValueError(f"{pick['repo']}: repository visibility must be verified public")
    birthday = datetime.fromisoformat(evidence["created_at"]).date()
    if not SINCE <= birthday <= UNTIL:
        raise ValueError(f"{pick['repo']}: repository birthday outside refresh window")
    if evidence["full_name"].lower() != pick["repo"].lower() or evidence["archived"]:
        raise ValueError(f"{pick['repo']}: canonical repository mismatch or archived project")
    for kind in ("readme", "license"):
        source = evidence["sources"].get(kind, {})
        if not source.get("text"):
            raise ValueError(f"{pick['repo']}: missing pinned {kind} evidence")
        commit = evidence["commit_sha"]
        expected_url = f"https://github.com/{evidence['full_name']}/blob/{commit}/{source['path']}"
        if not re.fullmatch(r"[0-9a-f]{40}", commit) or source["url"] != expected_url:
            raise ValueError(f"{pick['repo']}: {kind} source is not pinned to the reviewed commit")
    license_id = pick.get("license", evidence["license"])
    if license_id not in {"MIT", "Apache-2.0", "AGPL-3.0", "AGPL-3.0-only", "GPL-3.0", "BSD-3-Clause"}:
        raise ValueError(f"{pick['repo']}: no reviewed OSI license")
    if license_id != evidence["license"]:
        text = evidence["sources"]["license"]["text"]
        if (
            license_id != "MIT"
            or not text.startswith("MIT License")
            or "Permission is hereby granted" not in text
        ):
            raise ValueError(f"{pick['repo']}: unsupported license override")
    language = evidence["language"]
    if not language and pick["category"] == "education":
        language = "Markdown"
    if not language:
        raise ValueError(f"{pick['repo']}: language requires source review")
    sources = evidence["sources"]
    entry = {
        "id": pick["id"],
        "name": pick["name"],
        "category": pick["category"],
        "subcategory": pick["subcategory"],
        "repo_url": evidence["repo_url"],
        "license": license_id,
        "primary_language": language,
        "tagline": pick["tagline"],
        "description": pick["description"],
        "maturity": pick.get("maturity", "alpha"),
        "maintainer": {
            "type": "community" if evidence["owner_type"] == "Organization" else "individual",
            "name": evidence["full_name"].split("/")[0],
        },
        "origin_country": None,
        "model_agnostic_score": pick["mas"],
        "sovereignty_notes": pick["sovereignty"],
        "harness_paradigm_alignment": "partial",
        "deployment_posture": pick["posture"],
        "adjacent_to": pick["adjacent"],
        "education_resources": [
            {
                "title": f"{pick['name']} - primary documentation",
                "url": sources["readme"]["url"],
                "type": "docs",
                "free": True,
            }
        ],
        "notes_for_maintainers": (
            f"Repository created {birthday}; reviewed for the June 30-November 30, 2026 refresh. "
            f"Pinned commit {evidence['commit_sha']}. "
            f"README: {sources['readme']['url']}; LICENSE: {sources['license']['url']}. "
            f"See scripts/discovery/{STEM}.reviewed.jsonl. "
            "Creation date is not a claim about first release. Maturity and component coverage are conservative curator assessments."
        ),
    }
    if pick["category"] == "governance":
        entry["five_component_coverage"] = {
            key: "partial" if key in pick["components"] else "none" for key in COMPONENTS
        }
    if "model_interface" in pick:
        entry["model_interface"] = pick["model_interface"]
    return entry


def materialize(evidence_dir: Path, root: Path = REPO) -> int:
    evidence_by_repo = {}
    for path in sorted(evidence_dir.glob("*.json")):
        evidence = json.loads(path.read_text(encoding="utf-8"))
        evidence_by_repo[evidence["full_name"].lower()] = evidence
    validator = Draft202012Validator(
        yaml.safe_load((root / "registry" / "_schema.yaml").read_text(encoding="utf-8"))
    )
    entries = [build_entry(pick, evidence_by_repo[pick["repo"].lower()]) for pick in PICKS]
    known = {}
    for path in iter_entry_files(root / "registry"):
        entry = load_entry(path)
        known[entry["id"]] = entry
    ids = set(known) | {entry["id"] for entry in entries}
    if len({entry["id"] for entry in entries}) != len(entries):
        raise ValueError("Duplicate curated ID")
    urls: dict[str, set[str]] = {}
    for entry in known.values():
        urls.setdefault(canonical_repo(entry["repo_url"]), set()).add(entry["id"])
    for entry in entries:
        url = canonical_repo(entry["repo_url"])
        if urls.get(url, set()) - {entry["id"]}:
            raise ValueError(f"Canonical repository collision: {url}")
        urls.setdefault(url, set()).add(entry["id"])
    for entry in entries:
        validator.validate(entry)
        if set(entry["adjacent_to"]) - ids:
            raise ValueError(f"{entry['id']}: unresolved adjacency")
        if entry["id"] in known and known[entry["id"]] != entry:
            raise ValueError(f"Refusing to overwrite existing entry: {entry['id']}")
        target = root / "registry" / entry["category"] / f"{entry['id']}.yaml"
        if target.exists() and load_entry(target) != entry:
            raise ValueError(f"Refusing to overwrite {target}")
    for entry in entries:
        target = root / "registry" / entry["category"] / f"{entry['id']}.yaml"
        atomic_write_text(target, yaml.safe_dump(entry, sort_keys=False, allow_unicode=False, width=100))
    accepted = {pick["repo"].lower(): pick for pick in PICKS}
    excluded = {key.lower(): value for key, value in EXCLUDED.items()}
    records = []
    for key, evidence in sorted(evidence_by_repo.items()):
        pick = accepted.get(key)
        records.append(
            {
                "repo_url": evidence["repo_url"],
                "created_at": evidence["created_at"],
                "checked_at": evidence["checked_at"],
                "commit_sha": evidence["commit_sha"],
                "metadata_license": evidence["license"],
                "visibility": evidence.get("visibility"),
                "visibility_checked_at": evidence.get("visibility_checked_at", evidence["checked_at"]),
                "registry_license": pick.get("license", evidence["license"]) if pick else None,
                "decision": "included" if pick else "excluded" if key in excluded else "deferred",
                "registry_id": pick["id"] if pick else None,
                "reason": (
                    "Reviewed primary documentation and license; entry records deployment and portability limits."
                    if pick
                    else excluded.get(
                        key, "Needs further implementation, scope, or backend verification before admission."
                    )
                ),
                "sources": {
                    kind: {field: value for field, value in source.items() if field != "text"}
                    for kind, source in evidence["sources"].items()
                },
            }
        )
    output = root / "scripts" / "discovery" / f"{STEM}.reviewed.jsonl"
    atomic_write_text(output, "".join(json.dumps(record, sort_keys=True) + "\n" for record in records))
    print(f"Materialized {len(entries)} reviewed entries; recorded {len(records)} source reviews.")
    return len(entries)


def main() -> int:
    materialize(REPO / ".tmp-discovery" / STEM)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
