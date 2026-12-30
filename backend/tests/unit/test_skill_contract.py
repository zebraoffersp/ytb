"""tools/check_skills.py: the repository passes, and each kind of damage is found."""
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import check_skills  # noqa: E402

PARTS = ("docs", "spec", "skills", "prompts", "tools", "scripts", "examples", "production", "backend", "frontend/src", "frontend/scripts")


@pytest.fixture(scope="module")
def original(tmp_path_factory):
    root = tmp_path_factory.mktemp("repo")
    for part in PARTS:
        shutil.copytree(ROOT / part, root / part, ignore=shutil.ignore_patterns("__pycache__", "*.egg-info", "node_modules"))
    shutil.copytree(ROOT / "artifacts/evidence", root / "artifacts/evidence", ignore=shutil.ignore_patterns("*.png", "*.csv", "__pycache__"))
    for name in check_skills.CONTRACTS:
        shutil.copy(ROOT / name, root / name)
    return root


def test_the_repository_keeps_its_contract():
    assert check_skills.structure(ROOT) == [] and check_skills.content(ROOT) == []


SKILL = "skills/economy/SKILL.md"


def replace(old, new):
    return lambda text: text.replace(old, new, 1)


def manifest(change):
    def edit(text):
        value = json.loads(text)
        change(value)
        return json.dumps(value)
    return edit


@pytest.mark.parametrize(("file", "edit", "check", "reason"), [
    (SKILL, replace("name: economy", "name: social-memory"), "structure", "name used twice: social-memory"),
    (SKILL, replace("description: ", "about: "), "structure", "economy: front matter"),
    (SKILL, replace("docs/02-SIMULATION.md", "docs/02-WORLD.md"), "structure", "docs/02-WORLD.md does not exist"),
    (SKILL, replace("`economy.py`", "`market.py`"), "structure", "market.py does not exist"),
    (SKILL, replace("T03,", "T93,"), "structure", "test T93 does not exist"),
    (SKILL, lambda t: t + "\nSee ADR 0099.\n", "structure", "ADR 0099 does not exist"),
    (SKILL, lambda t: t + "\nSee ADR 0007.\n", "structure", "economy: cites ADR ['0007']"),
    (SKILL, lambda t: t + "\nRun `python -m genesis.market`.\n", "structure", "module genesis.market does not exist"),
    ("AGENTS.md", replace("- economy: ", "- trading: "), "structure", "AGENTS.md does not route to economy"),
    ("AGENTS.md", replace("- economy: ", "- trading: "), "structure", "routes to trading, which does not exist"),
    ("CLAUDE.md", lambda t: "Do as you like.", "structure", "CLAUDE.md does not send"),
    ("skills/manifest.json", manifest(lambda m: m["skills"].pop("economy")), "structure", "manifest: economy is missing"),
    ("skills/manifest.json", manifest(lambda m: m["skills"]["hybrid-ai"].update(state="implemented")), "structure", "hybrid-ai is implemented, which does not fit its list of code"),
    ("skills/manifest.json", manifest(lambda m: m["skills"]["economy"].update(not_built=["money"], state="partly_implemented")), "structure", "economy: the text does not say what is not built"),
    ("skills/manifest.json", manifest(lambda m: m["adrs"]["0003"].pop("note")), "structure", "ADR 0003: is approved, and nothing says what is open"),
    ("docs/adr/0013-water-policy-experiment.md", replace("Status: approved by the user", "Status: proposed"), "structure", "ADR 0013: is implemented_and_verified here, but its own status is not approved"),
    ("docs/adr/0016-experiment-lock.md", lambda t: t.replace("approved by the user", "proposed", 1), "structure", "ADR 0016: is partly_implemented here, but its own status is not approved"),
    ("skills/manifest.json", manifest(lambda m: m["adrs"]["0013"].pop("evidence")), "structure", "ADR 0013: is called verified without a report"),
    (SKILL, lambda t: t + "\nFollow npc-083 first.\n", "content", "economy: data of one episode"),
    (SKILL, lambda t: t + "\nRead 060 slowly.\n", "content", "economy: data of one episode"),
    (SKILL, lambda t: t + "\nThis voice ends on 2027-01-31.\n", "content", "economy: fixed date"),
    (SKILL, lambda t: t + "\n1. Use sorted directed edges and explicit bounded trust deltas.\n", "content", "same sentence in economy, social-memory"),
    ("AGENTS.md", lambda t: t + "\nThis is a specification at handoff.\n", "content", "AGENTS.md: out of date"),
])  # fmt: skip
def test_damage_is_found(original, file, edit, check, reason):
    path = original / file
    before = path.read_text(encoding="utf-8")
    after = edit(before)
    assert after != before
    path.write_text(after, encoding="utf-8")
    try:
        problems = getattr(check_skills, check)(original)
    finally:
        path.write_text(before, encoding="utf-8")
    assert any(reason in p for p in problems), problems


def test_an_example_line_may_name_an_episode(original):
    path = original / SKILL
    before = path.read_text(encoding="utf-8")
    path.write_text(before + "\nExample, EP001: npc-083 gives water.\n", encoding="utf-8")
    try:
        assert check_skills.content(original) == []
    finally:
        path.write_text(before, encoding="utf-8")
