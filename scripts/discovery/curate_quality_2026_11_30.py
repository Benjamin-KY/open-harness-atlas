"""Materialize the bounded sovereignty follow-up; never execute upstream code."""

from __future__ import annotations

import json
from hashlib import sha256

import yaml
from jsonschema import Draft202012Validator

from scripts._atomic import atomic_write_text
from scripts.discovery.generate_refresh_2026_11_30 import build_entry
from scripts.discovery.review_implementations import CACHE, MANIFEST, repository_name
from scripts.sovereignty import DIMENSIONS, REPO, load_evidence

PICKS = [
    {
        "repo": "AMAP-ML/LongHorizon-Harness",
        "id": "longhorizon-harness",
        "name": "LongHorizon Harness",
        "category": "agent",
        "subcategory": "computer-use",
        "mas": 3,
        "model_interface": "inference",
        "posture": "local-first",
        "tagline": "Manage, execute, audit, and checkpoint computer-use tasks across agent CLI backends.",
        "description": (
            "LongHorizon Harness coordinates bounded computer-use rounds around external agent CLIs. "
            "Manager, executor, and auditor roles share durable task state and intervention controls. "
            "The reviewed source registers Codex, Claude Code, OpenCode, and DeepSeek Harness adapters."
        ),
        "sovereignty": (
            "Multiple agent CLIs and a documented self-hosted endpoint override support conservative MAS 3. "
            "Backend-specific adapters and role permissions remain; behavioural equivalence was not tested. "
            "Local task execution can still send prompts to hosted models. Native Windows limitations and "
            "external CLI/model terms must be checked separately."
        ),
        "adjacent": ["deepseek-harness", "macos-harness"],
    },
    {
        "repo": "yc-software/qm",
        "id": "qm",
        "name": "QM",
        "maintainer_type": "company",
        "category": "agent",
        "subcategory": "team-agent-runtime",
        "mas": 2,
        "model_interface": "inference",
        "posture": "local-first",
        "tagline": (
            "Self-deployable team agents with scoped workspaces, permissions, memory, "
            "and provider configuration."
        ),
        "description": (
            "QM supplies a team-agent runtime with web and Slack surfaces, scoped persistent workspaces, "
            "tools, and administrative controls. Its source exposes custom model-provider protocols and "
            "deployment/sandbox choices. Postgres and deployment-specific dependencies remain external."
        ),
        "sovereignty": (
            "Custom Anthropic/OpenAI protocol configuration supports conservative MAS 2; the reviewed "
            "admin route does not establish first-class local-weights execution or backend equivalence. "
            "Docker hosting and local sandboxes are configurable independently of model egress. "
            "Hosted sandbox, Slack, browser, model, and storage dependencies require deployment review."
        ),
        "adjacent": ["e2b", "langgraph"],
    },
]

# Continuing blockers are evidence-specific, not rejection or safety findings.
DEFERRED = {
    "AgnesAI-Labs/agnes-harness": (
        "The reviewed workbench provider is a deterministic fixture, not the production adapter. "
        "Review packages/ai production adapters and plugin/host boundaries before assigning portability."
    ),
    "aphesist/boopis": (
        "Sandbox policy types and platform-specific limits are present; review enforcement wiring, "
        "the Hermes integration, and bundled dependency/license scope before describing runtime guarantees."
    ),
    "Danielxu0208/rsi_eval": (
        "The HarnessX adapter explicitly calls Codex and normalizes tool schemas. Review the primary "
        "evaluation runner and benchmark/license boundaries to distinguish runner portability "
        "from this adapter."
    ),
    "g2nnyS/project-amos": (
        "The inspected shell classifier explicitly is not a security boundary. Trace its enforcement "
        "call site and reviewer/grant integration before assigning native governance coverage."
    ),
    "imthi16/sanad-slm": (
        "The chat route resolves model aliases and conditionally persists usage/content. Review the "
        "inference router plus separate model-weight/data licenses; code licensing alone does not cover them."
    ),
    "NorthwoodsSentinel/northwoods-pack": (
        "Identity assembly is implemented on Cloudflare D1 and documents Workers AI. Review runtime "
        "model/egress choices and actual free-tier limits before accepting no-lock-in/free-use claims."
    ),
    "QoderAI/better-harness": (
        "The inspected client is browser-safe re-exports, not the server's execution boundary. "
        "Review Node provider activation and comparison/verification execution before runtime admission."
    ),
    "refixai/proactivity-sdk": (
        "The inspected Eve example uses createTestStore and explicitly requires a different store "
        "for durable deployment. Review the core governance/store adapters rather than score "
        "demo persistence."
    ),
    "superwesleyhys-ux/factcircuit": (
        "ReplayProvider is captured retrieval, not a model adapter. Review semantic/model runners "
        "and immutable audit handling to separate the offline evidence core from optional Codex/API tracing."
    ),
    "TIGER-AI-Lab/WebsiteBench": (
        "The inspected entrypoint delegates to websitebench.cli. Review the runner, graders, task "
        "assets/licenses, and container/hosted dependencies before describing benchmark execution."
    ),
    "xai-org/grok-build": (
        "AgentBuilder exposes permission, tool, memory, and filesystem controls. Review actual model "
        "transport, free-use/authentication conditions, and generated/build dependency scope "
        "before admission."
    ),
}

INSPECTED = {
    "AgnesAI-Labs/agnes-harness": ("tools/acceptance/workbench-provider.ts", 1, 60, False),
    "AMAP-ML/LongHorizon-Harness": ("src/lh_harness/agent_registry.py", 97, 120, True),
    "aphesist/boopis": ("crates/hx-sandbox/src/policy.rs", 1, 75, False),
    "Danielxu0208/rsi_eval": ("integrations/harnessx/provider.py", 1, 100, False),
    "g2nnyS/project-amos": ("workflow/shell-policy.ts", 1, 75, False),
    "imthi16/sanad-slm": ("apps/api/src/sanad_api/routers/chat.py", 1, 75, False),
    "NorthwoodsSentinel/northwoods-pack": ("src/identity.ts", 1, 75, False),
    "QoderAI/better-harness": ("packages/harness-studio/src/client.ts", 1, 39, False),
    "refixai/proactivity-sdk": ("examples/eve/agent/proactivity.ts", 1, 48, False),
    "superwesleyhys-ux/factcircuit": ("newsverify/providers.py", 1, 16, True),
    "TIGER-AI-Lab/WebsiteBench": ("src/websitebench/__main__.py", 1, 4, False),
    "xai-org/grok-build": ("crates/codegen/xai-grok-agent/src/builder.rs", 1, 60, False),
    "yc-software/qm": ("src/api/routes/admin/custom-providers.ts", 50, 101, True),
}


def pack(repo: str, *, detail: bool = False) -> dict:
    directory = CACHE / "details" if detail else CACHE
    return json.loads((directory / (repo.lower().replace("/", "--") + ".json")).read_text(encoding="utf-8"))


def source(repo: str, key: str, start: int, end: int, *, detail: bool = False) -> dict:
    item = pack(repo, detail=detail)["sources"][key]
    if end > len(item["text"].splitlines()):
        raise ValueError(f"{repo}: evidence range exceeds {key}")
    return {
        "url": item["url"],
        "kind": "documentation"
        if key == "readme"
        else ("upstream-test" if key == "tools/acceptance/workbench-provider.ts" else "code"),
        "start_line": start,
        "end_line": end,
    }


def assessment(entry: dict, surface: str, claims: dict[str, tuple[str, dict]]) -> dict:
    dimensions = {
        name: {
            "status": "unassessed",
            "claim": "No assessment is recorded for this dimension.",
            "sources": [],
        }
        for name in DIMENSIONS
    }
    for name, (claim, provenance) in claims.items():
        dimensions[name] = {
            "status": "source-reviewed" if provenance["kind"] == "code" else "documentation-reviewed",
            "claim": claim,
            "sources": [provenance],
        }
    independent = entry["model_interface"] != "inference"
    return {
        "id": entry["id"],
        "surface": surface,
        "model_interface": entry["model_interface"],
        "reviewed_at": "2026-11-30",
        "evidence_level": "source-reviewed",
        "dimensions": dimensions,
        "backend_check": {
            "status": "not-applicable" if independent else "not-run",
            "reason": (
                "Application-model interchangeability does not apply to this control/tool surface; "
                "any auxiliary classifiers and integrations remain untested."
                if independent
                else "Source inspection only; no fixture or live-model execution was performed."
            ),
        },
    }


def main() -> int:
    entries = [
        yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted((REPO / "registry").glob("*/*.yaml"))
    ]
    validator = Draft202012Validator(
        yaml.safe_load((REPO / "registry" / "_schema.yaml").read_text(encoding="utf-8"))
    )
    by_id = {e["id"]: e for e in entries}
    for pick in PICKS:
        entry = build_entry(pick, pack(pick["repo"], detail=True))
        entry["maintainer"]["type"] = pick.get("maintainer_type", entry["maintainer"]["type"])
        entry["notes_for_maintainers"] += (
            " Follow-up admission: scripts/discovery/sovereignty-quality-2026-11-30.reviewed.jsonl; "
            "the original November manifest retains the historical deferral."
        )
        validator.validate(entry)
        target = REPO / "registry" / entry["category"] / (entry["id"] + ".yaml")
        if target.exists() and yaml.safe_load(target.read_text(encoding="utf-8")) != entry:
            raise ValueError(f"Refusing to overwrite changed entry: {target}")
        for adjacent in entry["adjacent_to"]:
            if adjacent not in by_id:
                raise ValueError(f"Unresolved adjacency: {adjacent}")
        atomic_write_text(target, yaml.safe_dump(entry, sort_keys=False, allow_unicode=True))
        by_id[entry["id"]] = entry

    specs = [
        (
            "macos-harness",
            "tool-interface",
            {
                "policy_authority": (
                    "Managed and user policy layers configure app/URL access. Defaults allow apps and "
                    "do not require first-use approval; strict terminal blocking is opt-in.",
                    source("browser-use/macos-harness", "src/macos_harness/policy.py", 69, 89),
                ),
                "model_control": (
                    "Documentation presents shell actions for external coding agents, "
                    "not an inference backend.",
                    source("browser-use/macos-harness", "readme", 3, 17),
                ),
            },
        ),
        (
            "aura",
            "control",
            {
                "policy_authority": (
                    "Identity policy is resolved from session configuration; missing or unverified "
                    "identities raise when verification is required. This is not proof that every "
                    "egress path is mediated.",
                    source("ARPAHLS/aura", "aura/identity/policy.py", 15, 59),
                ),
                "model_control": (
                    "Documentation describes mediation without owning the agent loop or credentials; "
                    "independence is not demonstrated backend-equivalence testing.",
                    source("ARPAHLS/aura", "readme", 7, 9),
                ),
            },
        ),
        (
            "guardex-ai",
            "control",
            {
                "data_egress": (
                    "HTTP transport is configured for the supplied server, with localhost as the "
                    "default base URL. README in-process claims must not be applied to HTTP-client mode.",
                    source("atliq/guardex-ai", "guardex/client.py", 48, 117),
                ),
                "policy_authority": (
                    "Client configuration exposes fail_open, default false, with documented "
                    "transport-failure "
                    "behaviour. This is not an assessment of classifier effectiveness.",
                    source("atliq/guardex-ai", "guardex/client.py", 48, 92),
                ),
            },
        ),
        (
            "agentgate",
            "control",
            {
                "policy_authority": (
                    "Local policy evaluation distinguishes clean, findings, and incomplete; required missing "
                    "evidence cannot count as a pass. No runtime interception guarantee follows "
                    "from this scanner.",
                    source("ciceroyang/agentgate", "packages/policy/src/evaluate.mjs", 86, 99, detail=True),
                ),
            },
        ),
        (
            "longhorizon-harness",
            "agent-runtime",
            {
                "model_control": (
                    "The registry declares multiple external CLI adapter choices. "
                    "Backend-specific role/reasoning behaviour remains and was not live-tested.",
                    source(
                        "AMAP-ML/LongHorizon-Harness",
                        "src/lh_harness/agent_registry.py",
                        97,
                        120,
                        detail=True,
                    ),
                ),
                "infrastructure": (
                    "Task execution and run directories are local; a base_url can select a "
                    "self-hosted model. "
                    "Local execution alone does not imply local model inference.",
                    source("AMAP-ML/LongHorizon-Harness", "readme", 328, 341),
                ),
            },
        ),
        (
            "qm",
            "agent-runtime",
            {
                "model_control": (
                    "An authorized administrator can configure model protocol, base URL, and model list. "
                    "This route does not demonstrate local-model compatibility or no behavioural drift.",
                    source(
                        "yc-software/qm", "src/api/routes/admin/custom-providers.ts", 50, 101, detail=True
                    ),
                ),
                "infrastructure": (
                    "Hosting and sandbox choices are independently enumerated; Docker permits "
                    "a local sandbox. "
                    "Listed hosted alternatives are options, not mandatory inference dependencies.",
                    source("yc-software/qm", "cli/src/providers.ts", 1, 33),
                ),
                "audit_continuity": (
                    "Administrative provider reads/updates call an audit hook. Persistence, tamper evidence, "
                    "and continuity across backend replacement have not been assessed.",
                    source("yc-software/qm", "src/api/routes/admin/custom-providers.ts", 38, 47, detail=True),
                ),
            },
        ),
    ]
    assessments = [assessment(by_id[entry_id], surface, claims) for entry_id, surface, claims in specs]
    relations = [
        {
            "source": "longhorizon-harness",
            "target": "deepseek-harness",
            "relation": "uses-component",
            "required": False,
            "claim": (
                "The external dsh CLI is an optional agent adapter; "
                "the registry also declares other agent backends."
            ),
            "evidence": source(
                "AMAP-ML/LongHorizon-Harness", "src/lh_harness/agent_registry.py", 97, 120, detail=True
            ),
        }
    ]
    path = REPO / "companion" / "sovereignty_evidence.yaml"
    atomic_write_text(
        path,
        yaml.safe_dump(
            {"version": 1, "assessments": assessments, "relationships": relations},
            sort_keys=False,
            allow_unicode=True,
        ),
    )
    load_evidence(list(by_id.values()), path)
    decisions = []
    admitted = {pick["repo"]: pick["id"] for pick in PICKS}
    for line in MANIFEST.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        if row["decision"] != "deferred":
            continue
        name = row["repo_url"].removeprefix("https://github.com/")
        if name not in admitted and name not in DEFERRED:
            raise ValueError(f"Deferred decision missing: {name}")
        decisions.append(
            {
                "repo_url": row["repo_url"],
                "commit_sha": row["commit_sha"],
                "reviewed_at": "2026-11-30",
                "decision": "included" if name in admitted else "deferred",
                "entry_id": admitted.get(name),
                "reason": (
                    "Pinned runner/provider source establishes an in-scope OSS agent runtime; "
                    "conservative scoring."
                )
                if name in admitted
                else DEFERRED[name],
                "runtime_execution": "not-run",
                "readme_source": pack(name)["sources"]["readme"]["url"],
                "license_source": pack(name)["sources"]["license"]["url"],
                "inspected_source": source(
                    name,
                    INSPECTED[name][0],
                    INSPECTED[name][1],
                    INSPECTED[name][2],
                    detail=INSPECTED[name][3],
                ),
                "inspected_scope": "Bounded source excerpts only; not a whole-repository or security audit.",
            }
        )
    if len(decisions) != 13:
        raise ValueError("The follow-up must account for all 13 original deferrals")
    atomic_write_text(
        REPO / "scripts" / "discovery" / "sovereignty-quality-2026-11-30.reviewed.jsonl",
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in decisions),
    )
    collected = []
    source_rows = [
        row
        for line in MANIFEST.read_text(encoding="utf-8").splitlines()
        if (row := json.loads(line))["decision"] in {"included", "deferred"}
    ]
    for row in sorted(source_rows, key=lambda row: row["repo_url"].lower()):
        name = repository_name(row["repo_url"])
        cache_path = CACHE / (name.lower().replace("/", "--") + ".json")
        cached = json.loads(cache_path.read_text(encoding="utf-8"))
        if cached["commit_sha"] != row["commit_sha"] or cached["visibility"] != "public":
            raise ValueError(f"{name}: source inventory does not match the reviewed public commit")
        detail_path = CACHE / "details" / cache_path.name
        snapshots = [cached]
        if detail_path.exists():
            snapshots.append(json.loads(detail_path.read_text(encoding="utf-8")))
        sources = {}
        for snapshot in snapshots:
            if snapshot["commit_sha"] != row["commit_sha"] or snapshot["visibility"] != "public":
                raise ValueError(f"{name}: supplemental inventory does not match the reviewed public commit")
            for item in snapshot["sources"].values():
                sources[item["url"]] = {
                    "url": item["url"],
                    "blob_sha": item["blob_sha"],
                    "sha256": sha256(item["text"].encode("utf-8")).hexdigest(),
                    "line_count": len(item["text"].splitlines()),
                }
        collected.append(
            {
                "repo_url": cached["repo_url"],
                "commit_sha": cached["commit_sha"],
                "visibility": cached["visibility"],
                "runtime_execution": "not-run",
                "selection": cached["implementation_selection"]["selection_method"],
                "sources": sorted(sources.values(), key=lambda item: item["url"]),
                "inspection_status": "bounded-excerpts-reviewed"
                if cached["full_name"] in INSPECTED
                or cached["full_name"]
                in {
                    "browser-use/macos-harness",
                    "ARPAHLS/aura",
                    "atliq/guardex-ai",
                    "ciceroyang/agentgate",
                }
                else "collected-not-reviewed",
            }
        )
    if len(collected) != 81:
        raise ValueError("Expected 68 admitted and 13 deferred source inventories")
    atomic_write_text(
        REPO / "scripts" / "discovery" / "sovereignty-quality-2026-11-30.sources.jsonl",
        "".join(json.dumps(row, sort_keys=True) + "\n" for row in collected),
    )
    print(
        f"Materialized {len(PICKS)} admissions, {len(assessments)} assessments, and 13 follow-up decisions."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
