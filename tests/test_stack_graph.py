"""Stack composition is complete and directed, but never asserted as dependency evidence."""

import json
import shutil
import subprocess

import pytest

from scripts.atlas_snapshot import REPO
from scripts.build_graph import load_entries, load_supply_chains
from scripts.stack_graph import build_stack_links


def test_declared_stacks_have_every_ordered_connection():
    entries, chains = load_entries(), load_supply_chains()
    links = build_stack_links(chains, entries)
    for chain in chains:
        path = [link for link in links if link["chain_id"] == chain["id"]]
        assert len(path) == len(chain["chain"]) - 1
        for index, link in enumerate(path):
            assert (link["source"], link["target"]) == (
                chain["chain"][index]["id"],
                chain["chain"][index + 1]["id"],
            )
            assert (link["source_step"], link["target_step"]) == (index, index + 1)
            assert link["relation"] == "curated-composition"
            assert "not prevalidated" in link["verification"]


def test_missing_stack_project_is_not_silently_dropped():
    chain = {
        "id": "example",
        "chain": [{"id": "known", "role": "Inference"}, {"id": "missing", "role": "Policy"}],
    }
    with pytest.raises(ValueError, match="unknown stack project"):
        build_stack_links([chain], [{"id": "known"}])


def node_plan(payload):
    executable = shutil.which("node")
    if not executable:
        pytest.skip("Node unavailable; the browser capture verifies actual stack rendering")
    result = subprocess.run(
        [
            executable,
            "-e",
            "const s=require('./visuals/stack-view.js');"
            "const p=JSON.parse(require('fs').readFileSync(0,'utf8'));"
            "console.log(JSON.stringify(s.plan(p.chain,p.nodes,p.selections||{})));",
        ],
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        cwd=REPO,
        check=False,
    )
    return result


def test_multiple_roles_for_one_project_stay_distinct():
    chain = {"id": "example", "chain": [{"id": "one", "role": "Policy"}, {"id": "one", "role": "Audit"}]}
    result = node_plan({"chain": chain, "nodes": [{"id": "one", "name": "Combined control"}]})
    assert result.returncode == 0, result.stderr
    plan = json.loads(result.stdout)
    assert plan["stages"][0]["id"] != plan["stages"][1]["id"]
    assert plan["links"][0]["source"] != plan["links"][0]["target"]
    assert plan["links"][0]["sourceProject"] == plan["links"][0]["targetProject"] == "one"


def test_undeclared_alternative_is_rejected():
    chain = {"id": "example", "chain": [{"id": "one", "role": "Policy"}, {"id": "two", "role": "Audit"}]}
    result = node_plan(
        {
            "chain": chain,
            "nodes": [{"id": "one"}, {"id": "two"}, {"id": "other"}],
            "selections": {"0": "other"},
        }
    )
    assert result.returncode != 0
    assert "undeclared stack choice" in result.stderr
