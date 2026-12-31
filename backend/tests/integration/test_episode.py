"""Episode manifest (ADR 0012): what it may hold, EP001 unchanged, and a second episode without new Python code."""
import inspect
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from cinema import bundle as bundling, cut as cutting, gate, produce, shots_083, shots_083_polish, shots_083_v2
from episode import components, manifest as models
from episode.loader import load
from story import narrative
from story.proof import Proof, ProofError

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE, FIXTURES = ROOT / "artifacts/evidence", ROOT / "backend/tests/fixtures/episodes"
EP001, SMALL = ROOT / "production/episodes/EP001-resident-083/manifest.json", FIXTURES / "test001_p30.json"
stored_runs = pytest.mark.skipif(not (ROOT / "data/vs1/balanced-p100-s2026.db").is_file(), reason="the stored VS1 runs are not in Git")


def text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_the_schema_file_is_written_from_the_models():
    assert text(models.SCHEMA) == models.schema()


def test_every_listed_proof_exists_and_takes_the_listed_arguments():
    helpers = {"init__"}
    written = {n[1:] for n, _ in inspect.getmembers(Proof, inspect.isfunction) if n.startswith("_")} - {"_init__"}
    assert written - helpers == set(components.PROOFS)
    for name, kinds in components.PROOFS.items():
        parameters = list(inspect.signature(getattr(Proof, f"_{name}")).parameters.values())[1:]
        if any(k.endswith("*") for k in kinds):
            assert parameters[-1].kind is inspect.Parameter.VAR_POSITIONAL
        else:
            assert len(parameters) == len(kinds), name
            assert [p.default is not inspect.Parameter.empty for p in parameters] == [k.endswith("?") for k in kinds], name


@stored_runs
@pytest.mark.parametrize(("path", "story", "module", "cut"), [
    (EP001, "EP001-FINAL/story", shots_083_polish, "EP001-POLISH/production/cut.json"),
    (FIXTURES / "ep001_v2_large.json", "EP001-FINAL/story", shots_083_v2, "EP001-FINAL/production/cut.json"),
    (FIXTURES / "ep001_v1.json", "VS2/story", shots_083, None),
])  # fmt: skip
def test_ep001_from_a_manifest_is_byte_identical(path, story, module, cut, tmp_path):
    episode = load(path)
    narrative.write(episode.script, narrative.build(episode.script, episode.root), tmp_path / "story")
    for file in (tmp_path / "story").iterdir():
        assert file.read_bytes() == (EVIDENCE / story / file.name).read_bytes(), file.name
    board, bundle = json.loads(text(EVIDENCE / story / "storyboard.json")), bundling.export(episode.database, episode.run.run_id)
    if cut:
        seconds = {i: s for c in [json.loads(text(EVIDENCE / cut))] for i, s in ((x["sentence_id"], x["to"] - x["from"]) for x in c["speech"])}
        assert gate.dump(cutting.build(board, bundle, episode.staging, seconds)) == gate.dump(cutting.build(board, bundle, module, seconds))
    else:
        assert gate.dump(cutting.build(board, bundle, episode.staging)) == gate.dump(cutting.build(board, bundle, module))


@stored_runs
def test_another_episode_needs_only_its_manifest(tmp_path):
    """Other resident, 30 instead of 100 residents, ten scenes, food instead of water, camera presets instead of key frames."""
    episode, first = load(SMALL), load(EP001)
    assert episode.script.HERO != first.script.HERO and len(episode.script.SCENES) != len(first.script.SCENES) and episode.run.run_id != first.run.run_id
    result = narrative.build(episode.script, episode.root)
    narrative.write(episode.script, result, tmp_path / "story")
    assert result["head"]["population"] == 30 and result["head"]["seed"] == 7
    everything = "".join(text(f) for f in (tmp_path / "story").iterdir())
    assert "083" not in re.sub(r"[0-9a-f]{32,}|\d{4,}", "", everything) and "zero two seven" in everything and "Resident 027" in everything
    cut = cutting.build(narrative.storyboard(result), bundling.export(episode.database, episode.run.run_id), episode.staging)
    assert cut["hero"] == "npc-027" and set(cut["cast_colours"]) == {"npc-027", "npc-001", "npc-006"}
    assert cut["scenes"][0]["camera"] == [[0.0, {"npc": "npc-027"}, 5.2], [cut["scenes"][0]["end"], {"npc": "npc-027"}, 5.9]]


@stored_runs
@pytest.mark.parametrize(("change", "reason"), [
    (lambda m: m.update(script="import os"), "Extra inputs"),
    (lambda m: m["scenes"][0]["sentences"][0]["checks"].append({"check": "init__", "args": []}), "Input should be"),
    (lambda m: m["scenes"][0]["sentences"][0]["checks"].append({"check": "cite", "args": ["@collapse"]}), "Input should be"),
    (lambda m: m["scenes"][0]["sentences"][0]["checks"][1].update(args=["@collapse", "npc-027", 1]), "takes"),
    (lambda m: m["scenes"][0]["sentences"][0]["checks"][1].update(args=[14068, "npc-027"]), "is not a event"),
    (lambda m: m["scenes"][0]["screen"]["checks"][0].update(args=["health", "@collapse", "__class__.x"]), "is not a path"),
    (lambda m: m["scenes"][0]["sentences"][1].update(en="{units.__class__} units."), "in braces"),
    (lambda m: m["runs"]["small"].update(database="data/../../secret.db"), "should match pattern"),
    (lambda m: m["runs"]["small"].update(database="C:/data/x.db"), "should match pattern"),
    (lambda m: m["runs"]["small"].update(database_sha256="0" * 64), "checksum"),
    (lambda m: m["runs"]["small"].update(state_hash="0" * 64), "the stored run has"),
    (lambda m: m["runs"]["small"].update(rules="0.3.0-vs1+water-crowd-v1"), "the stored run has"),
    (lambda m: m["runs"].update(second=m["runs"]["small"]), "at most 1 item"),
    (lambda m: m.update(gate={"max_seconds": 150}), "less than or equal to 120"),
    (lambda m: m.update(gate={"min_seconds": 30}), "greater than or equal to 60"),
    (lambda m: m.update(scenes=m["scenes"][:7]), "at least 8"),
    (lambda m: m.update(episode_id="EP777"), "needs its brief"),
    (lambda m: m.update(voice={"settings": "spec/voice.pilot.json"}), "has no voice"),
    (lambda m: m["events"].update(spare={"run": "small", "seq": 5}), "never used"),
    (lambda m: m["scenes"][0].update(focus="@nothing"), "not a named event"),
    (lambda m: m["cast"][1].update(npc="npc-031"), "not in the run"),
    (lambda m: m["cast"][1].update(colour="#4aa3ff"), "same colour"),
    (lambda m: m["thumbnail"].update(text="9 UNITS LEFT"), "without a claim"),
    (lambda m: m["thumbnail"].update(text="LEFT TO DIE"), "forbidden word"),
    (lambda m: m["scenes"][1]["overlays"][0].update(title="Resident 027 since day 5"), "neither the resident nor the first day"),
    (lambda m: m["scenes"][2]["overlays"][1].update(label="Field 7"), "numbered in the order"),
    (lambda m: m["scenes"][0]["time"].__setitem__(1, [{"at": "end"}, 721]), "is not in the run"),
    (lambda m: m["scenes"][0]["camera"][0].update(zoom_to=2.0), "right side of zoom"),
    (lambda m: m["scenes"][0]["overlays"].append({"kind": "shader", "from": {"at": "start"}, "to": {"at": "end"}}), "does not match any of the expected tags"),
    (lambda m: m["scenes"][0].update(sounds=[{"kind": "thunder", "event": "@collapse"}]), "Input should be"),
    (lambda m: m.pop("hud"), "contextual HUD"),
])  # fmt: skip
def test_a_manifest_that_is_not_plain_and_complete_data_is_refused(change, reason, tmp_path):
    value = json.loads(text(SMALL))
    change(value)
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ValueError, match=re.escape(reason)):
        load(path)


def test_a_key_given_twice_and_a_number_without_end_are_refused(tmp_path):
    path = tmp_path / "manifest.json"
    for old, new, reason in (('"hero": "npc-027",', '"hero": "npc-027", "hero": "npc-001",', "twice"), ('"time": 187.3', '"time": NaN', "not a number")):
        path.write_text(text(SMALL).replace(old, new), encoding="utf-8")
        with pytest.raises(ValueError, match=reason):
            models.read(path)


@stored_runs
@pytest.mark.parametrize(("change", "reason"), [
    (lambda m: m["scenes"][0]["sentences"][1].update(en="The field still holds 9 units."), "unproven number"),
    (lambda m: m["scenes"][0]["sentences"][2].update(en="Why can't 006 eat them?"), "unproven number"),
    (lambda m: m["scenes"][0]["sentences"][0]["checks"][1].update(args=["@weak", "npc-027"]), "health of npc-027"),
    (lambda m: m["scenes"][7]["sentences"][2]["checks"][1].update(args=["@same_field", "npc-001", "GATHER", None, "food"]), "event 14165 is"),
])  # fmt: skip
def test_a_false_sentence_stops_the_script(change, reason, tmp_path):
    value = json.loads(text(SMALL))
    change(value)
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    episode = load(path)
    with pytest.raises(ProofError, match=reason):
        narrative.build(episode.script, episode.root)


def test_the_thumbnail_is_compared_with_the_database():
    people = [(3, 2, 0, 90, 80, 0, 0)]
    truth = SimpleNamespace(size=8, states={5: {"people": people, "stock": [8] * 64}}, tick_of={5: 1})
    cut, shown = {"hero": "npc-000", "thumbnail": {"text": "8 LEFT", "tile": 19}}, {"hud": {"seq": 5}, "hero": [3, 2, 1]}

    def result(claims, cut=cut, shown=shown):
        return produce.check_thumbnail(truth, cut, shown, claims)["result"]

    true = [("health", 0), ("units", 8), ("on_tile", None)]
    assert result(true) == "PASS"
    assert result([("health", 1)]) == result([("units", 7)]) == result(true, shown=shown | {"hero": [3, 2, 0]}) == "FAIL"
    assert result(true, cut=cut | {"thumbnail": {"text": "8 LEFT", "tile": 20}}) == "FAIL"


def test_the_shared_code_holds_nothing_of_one_episode():
    """Exceptions: the locked modules of EP001, the picture size, and three tools that are about certain runs."""
    frozen = {"resident_083.py", "resident_083_v2.py", "shots_083.py", "shots_083_v2.py", "shots_083_polish.py"}
    files = [p for f in ("story", "cinema", "episode", "editorial", "experiments") for p in (ROOT / "backend" / f).glob("*.py") if p.name not in frozen]
    files += [*(ROOT / "frontend/src/cinema").glob("*.ts"), ROOT / "frontend/scripts/render.mjs"]
    found = []
    for path in files:
        code = re.sub(r'"""[\s\S]*?"""|/\*[\s\S]*?\*/|(^|\s)#\s.*|//.*', "", text(path))
        found += [f"{path.name}: {line.strip()}" for line in code.splitlines() if re.search(r"npc-\d{3}\b|\b083\b|eaa37ae7|\b720\b|p100-s2026|EP001", line)]
        if path.parent.name in ("story", "cinema", "episode", "editorial"):  # nor of one group of worlds
            found += [f"{path.name}: {line.strip()}" for line in code.splitlines() if re.search(r"\b060\b|739603af|c1d4181f|water-(reserve|crowd)|World [ABC]\b|\bEP002\b", line)]
    allowed = (
        "diagnosis.py: npc = Npc(id=\"npc-000\"",  # an invented resident of the recovery table
        "experiment.py: SEEDS, POPULATIONS, TICKS =",  # the 18 runs of VS1
        "produce.py: compose.ffmpeg(",  # 1280 x 720 pixels
    )
    assert [f for f in found if not f.startswith(allowed)] == []
