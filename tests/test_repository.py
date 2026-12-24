"""Checks the files themselves: no keys, valid workflows, complete guides, working links."""
import json
import re
from pathlib import Path

import pytest

from microagents.registry import AGENTS

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = sorted((ROOT / "n8n").glob("*/*.json"))
DOCS = [ROOT / "README.md", ROOT / "CHANGELOG.md", *sorted((ROOT / "docs").glob("*.md")), *sorted((ROOT / "agents").glob("*/README.md"))]
SECRET = re.compile(r"tvly-(?!test-)[A-Za-z0-9_-]{10,}|sk-(?!test-)[A-Za-z0-9_-]{20,}|gh[pous]_[A-Za-z0-9]{20,}|ntn_[A-Za-z0-9]{20,}|\b\d{9,10}:[A-Za-z0-9_-]{35}\b")


def test_no_keys_in_any_file():
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix in {".json", ".py", ".md", ".yml", ".toml", ".example"} and not {".git", ".venv"} & set(p.parts):
            assert not SECRET.search(p.read_text(encoding="utf-8")), p.name


def test_there_are_40_workflows():
    assert len(WORKFLOWS) == 40


@pytest.mark.parametrize("path", WORKFLOWS, ids=lambda p: f"{p.parent.name}-{p.name[6:8]}")
def test_workflow_is_complete(path):
    w = json.loads(path.read_text(encoding="utf-8"))
    names = {n["name"] for n in w["nodes"]}
    assert not any(n.get("credentials") for n in w["nodes"])
    for source, outputs in w["connections"].items():
        assert source in names
        assert all(c["node"] in names for kind in outputs.values() for branch in kind for c in branch or [])


@pytest.mark.parametrize("agent_id", AGENTS)
def test_guide_has_all_parts(agent_id):
    folder = next((ROOT / "agents").glob(f"{agent_id}-*"))
    text = (folder / "README.md").read_text(encoding="utf-8")
    for part in ("The problem", "Features", "Architecture", "Input", "Output", "API requirements", "Installation and configuration", "Run it", "Tests", "Security and human review", "Limits", "Estimated cost", "Commercial use"):
        assert f"## {part}" in text, part
    AGENTS[agent_id].Input.model_validate(json.loads((folder / "example-input.json").read_text(encoding="utf-8")))


@pytest.mark.parametrize("path", DOCS, ids=lambda p: p.parent.name + "-" + p.stem)
def test_links_to_files_work(path):
    for link in re.findall(r"\]\((?!https?:|#)([^)#]+)", path.read_text(encoding="utf-8")):
        assert (path.parent / link).exists(), link
