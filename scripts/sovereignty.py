"""Validated, non-ranking sovereignty evidence shared by graph and evidence views."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import urlsplit

import yaml
from jsonschema import Draft202012Validator, FormatChecker

REPO = Path(__file__).resolve().parents[1]
EVIDENCE_PATH = REPO / "companion" / "sovereignty_evidence.yaml"
SCHEMA_PATH = REPO / "companion" / "_sovereignty.schema.yaml"
DIMENSIONS = (
    "model_control",
    "infrastructure",
    "data_egress",
    "policy_authority",
    "audit_continuity",
    "custodian_authority",
)


def load_evidence(entries: list[dict], path: Path = EVIDENCE_PATH) -> tuple[dict[str, dict], list[dict]]:
    if not path.exists():
        return {}, []
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    schema = yaml.safe_load(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(data)
    by_id = {entry["id"]: entry for entry in entries}
    assessments = {}
    for assessment in data["assessments"]:
        entry_id = assessment["id"]
        if entry_id not in by_id or entry_id in assessments:
            raise ValueError(f"{path}: unknown or duplicate assessment ID: {entry_id}")
        declared = by_id[entry_id].get("model_interface")
        if declared and declared != assessment["model_interface"]:
            raise ValueError(f"{entry_id}: assessment contradicts the registry model interface")
        code_sources = []
        for dimension in assessment["dimensions"].values():
            if dimension["status"] != "unassessed" and not dimension["sources"]:
                raise ValueError(f"{entry_id}: reviewed dimension has no sources")
            if dimension["status"] == "unassessed" and dimension["sources"]:
                raise ValueError(f"{entry_id}: unassessed dimension must not imply supporting evidence")
            for source in dimension["sources"]:
                validate_source(source, by_id[entry_id]["repo_url"])
                if source["kind"] == "code":
                    code_sources.append(source)
            if dimension["status"] == "source-reviewed" and not any(
                source["kind"] == "code" for source in dimension["sources"]
            ):
                raise ValueError(f"{entry_id}: source-reviewed dimension needs implementation evidence")
        if assessment["evidence_level"] == "source-reviewed" and (
            not code_sources
            or not any(
                dimension["status"] == "source-reviewed" for dimension in assessment["dimensions"].values()
            )
        ):
            raise ValueError(f"{entry_id}: source-reviewed assessment needs implementation evidence")
        check = assessment["backend_check"]
        if "source" in check:
            validate_source(check["source"], by_id[entry_id]["repo_url"])
        if check["status"] == "not-applicable" and assessment["model_interface"] == "inference":
            raise ValueError(f"{entry_id}: inference backend checks cannot be not applicable")
        assessments[entry_id] = assessment
    relationships = []
    seen = set()
    for relation in data["relationships"]:
        source_id, target_id = relation["source"], relation["target"]
        if source_id not in by_id or target_id not in by_id or source_id == target_id:
            raise ValueError(f"{path}: unresolved or self-referential evidence relationship")
        identity = (source_id, target_id, relation["relation"])
        if identity in seen:
            raise ValueError(f"{path}: duplicate evidence relationship")
        seen.add(identity)
        validate_source(relation["evidence"], by_id[source_id]["repo_url"])
        if relation["relation"] == "supports-backend" and relation["required"]:
            raise ValueError("Supported backends must not be misrepresented as mandatory dependencies")
        relationships.append(relation)
    return assessments, relationships


def validate_source(source: dict, repo_url: str) -> None:
    if source["end_line"] < source["start_line"]:
        raise ValueError("Source line range is reversed")
    parsed = urlsplit(source["url"])
    repo = urlsplit(repo_url).path.strip("/").removesuffix(".git")
    parts = parsed.path.strip("/").split("/")
    if (
        parsed.scheme != "https"
        or parsed.hostname != "github.com"
        or parsed.port is not None
        or len(parts) < 5
        or parsed.path != "/" + "/".join(parts)
        or parts[2] != "blob"
        or not re.fullmatch(r"[0-9a-f]{40}", parts[3])
        or not re.fullmatch(r"[A-Za-z0-9_./-]+", "/".join(parts[4:]))
    ):
        raise ValueError("Sources must use immutable HTTPS GitHub blob URLs")
    if "/".join(parts[:2]).lower() != repo.lower():
        raise ValueError("Source provenance belongs to another repository")
    if (
        any(p in {"", ".", ".."} for p in parts)
        or parsed.query
        or parsed.fragment
        or parsed.username
        or parsed.password
    ):
        raise ValueError("Unsafe source provenance URL")


def evidence_summary(assessment: dict | None) -> dict:
    if assessment is None:
        return {
            "surface": "unassessed",
            "model_interface": "unassessed",
            "evidence_level": "unassessed",
            "backend_check": {
                "status": "not-run",
                "reason": "No backend validation is recorded for this entry.",
            },
            "dimensions": {
                dimension: {
                    "status": "unassessed",
                    "claim": "No assessment is recorded for this dimension.",
                    "sources": [],
                }
                for dimension in DIMENSIONS
            },
        }
    return assessment
