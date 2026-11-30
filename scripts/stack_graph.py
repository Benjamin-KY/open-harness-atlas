"""Derive curator-declared assembly edges without inventing dependencies."""

from __future__ import annotations


def build_stack_links(chains: list[dict], entries: list[dict]) -> list[dict]:
    known = {entry["id"] for entry in entries}
    links = []
    for chain in chains:
        steps = chain["chain"]
        for step in steps:
            if step["id"] not in known:
                raise ValueError(f"{chain['id']}: unknown stack project {step['id']}")
        for index, (source, target) in enumerate(zip(steps[:-1], steps[1:], strict=True)):
            links.append(
                {
                    "id": f"{chain['id']}:{index}",
                    "chain_id": chain["id"],
                    "source": source["id"],
                    "target": target["id"],
                    "source_step": index,
                    "target_step": index + 1,
                    "source_role": source["role"],
                    "target_role": target["role"],
                    "relation": "curated-composition",
                    "label": "assembly order",
                    "verification": "curator-declared; integration not prevalidated",
                    "provenance": "companion/supply_chains.yaml",
                }
            )
    return links
