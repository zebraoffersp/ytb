"""Episodes of several runs (ADR 0015, step 1): identity of every world, evidence, experiment figures, picture against its own database.

The frames in fixtures/episodes/test002_frames.json are what the page really reported in an exact render of TEST002.
"""
import copy
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from cinema import cut as cutting, gate, produce, verify
from editorial import review
from episode import components, manifest as models
from episode.loader import load
from story import worlds
from story.proof import ProofError

ROOT = Path(__file__).resolve().parents[3]
FIXTURES = ROOT / "backend/tests/fixtures/episodes"
THREE = FIXTURES / "test002_three_worlds.json"
stored_runs = pytest.mark.skipif(not (ROOT / "data/ep002/B-s2026.db").is_file(), reason="the stored runs are not in Git")


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def episode():
    return load(THREE)


@pytest.fixture(scope="module")
def book(episode):
    return worlds.Book(episode.script)


@pytest.fixture(scope="module")
def seen():
    return read(FIXTURES / "test002_frames.json")


@pytest.fixture(scope="module")
def truth(episode, seen):
    wanted = {k: {seen["thumbnail"]["hud"]["seq"]} for k in episode.worlds}
    for f in seen["frames"]:
        wanted[cutting.sim_time(seen["cut"], f["frame"] / 30)[0]["world"]].add(f["hud"]["seq"])
    return {k: verify.Truth(w.database, w.stored.run_id, wanted[k]) for k, w in episode.worlds.items()}


def test_the_schemas_are_written_from_the_models():
    assert models.SCHEMA_V2.read_text(encoding="utf-8") == models.schema(models.ManifestV2)
    assert not any(n in models.schema() for n in (*components.COMPARISONS, *components.WORLD_PROOFS))  # version 1 stays as it was


def test_every_listed_check_exists():
    for name in components.COMPARISONS:
        assert callable(getattr(worlds.Telling, f"_{name}"))
    for name in components.WORLD_PROOFS:
        assert callable(getattr(worlds.WorldProof, f"_{name}"))


# --- manifest and registry
def check_of(m, scene, sentence, n):
    return m["scenes"][scene]["sentences"][sentence]["checks"][n]


@stored_runs
@pytest.mark.parametrize(("change", "reason"), [
    (lambda m: m["runs"]["b"].update(run_id="00000000-0000-0000-0000-000000000000"), "b: the database holds"),
    (lambda m: m["runs"]["b"].update(run_id=m["runs"]["a"]["run_id"]), "two worlds have the same run_id"),
    (lambda m: m["runs"]["b"].update(database=m["runs"]["c"]["database"], database_sha256=m["runs"]["c"]["database_sha256"]), "two worlds have the same database"),
    (lambda m: m["runs"]["b"].update(database_sha256="0" * 64), "checksum"),
    (lambda m: m["runs"]["b"].update(state_hash="0" * 64), "b: the stored run has"),
    (lambda m: m["runs"]["b"].update(event_head_hash="0" * 64), "b: the stored run has"),
    (lambda m: m["runs"]["b"].update(start_state_hash="0" * 64), "seed, ticks and first state"),
    (lambda m: m["runs"]["b"].update(policy_id="water-crowd-v1", policy_label="as B, minus others heading there"), "b: the stored run has"),
    (lambda m: m["runs"]["b"].update(engine_version="0.2.0"), "b: the stored run has"),
    (lambda m: m["runs"]["b"].update(seed=7), "seed, ticks and first state"),
    (lambda m: m["runs"]["b"].update(ticks=[0, 700]), "seed, ticks and first state"),
    (lambda m: m["runs"]["b"].update(island="another"), "one island has two names"),
    (lambda m: m["runs"]["b"].update(label="World A"), "two worlds have the same label"),
    (lambda m: m["runs"]["b"].update(label="World 2"), "should match pattern"),
    (lambda m: m["runs"]["b"].update(policy_label="nearest spring"), "no two policies share it"),
    (lambda m: m["runs"]["b"].update(policy_label="the solution"), "is not used in this episode"),
    (lambda m: m["scenes"][1].update(focus="@a_first"), "@a_first is an event of the run a, not of b"),
    (lambda m: m["scenes"][0].update(time=[[{"at": "start"}, 49.1], [{"at": "end"}, "@b_first"]]), "@b_first is an event of the run b, not of a"),
    (lambda m: check_of(m, 0, 1, 0).update(run="b"), "@a_first is an event of the run a, not of b"),
    (lambda m: check_of(m, 0, 1, 0).update(run="d"), "d is not a run of the manifest"),
    (lambda m: check_of(m, 1, 0, 0).update(args=["h", "npc-083", "a", "d"]), "d is not a run of the manifest"),
    (lambda m: check_of(m, 1, 0, 0).update(run="a"), "names its worlds itself"),
    (lambda m: m["scenes"][0].update(run="d"), "runs named"),
    (lambda m: m["scenes"][0].update(follow="npc-060"), "who has no role"),
    (lambda m: m["scenes"][0]["time"].__setitem__(1, [{"at": "end"}, 721]), "is not in the run"),
    (lambda m: m["datasets"]["study"].update(sha256="0" * 64), "checksum"),
    (lambda m: m.update(hud="large"), "Input should be 'contextual'"),
    (lambda m: m.update(episode_id="EP777"), "needs its brief"),
    (lambda m: m.update(gate={"min_seconds": 20, "max_seconds": 150}), "need the approval"),
    (lambda m: m.update(gate={"min_seconds": 20, "max_seconds": 181, "longer_approved": "x"}), "less than or equal to 180"),
    (lambda m: m["scenes"][0].update(split={"run": "b"}), "Extra inputs"),
])  # fmt: skip
def test_a_manifest_that_mixes_up_its_worlds_is_refused(change, reason, tmp_path):
    value = read(THREE)
    change(value)
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(value), encoding="utf-8")
    with pytest.raises(ValueError, match=re.escape(reason)):
        load(path)


@stored_runs
def test_a_wrong_tick_is_refused(episode):
    story = copy.copy(episode.script)
    story.EVENTS = {("a", 8655): 51}
    story.WORLDS = {"a": episode.worlds["a"]}
    story.SCENES, story.DATASETS = [], {}
    with pytest.raises(ProofError, match="event 8655 of a belongs to tick 50, not 51"):
        worlds.Book(story)


# --- sentences
@stored_runs
def test_the_storyboard_says_of_every_scene_and_event_which_run_it_is(episode, book, seen):
    scenes = [book.scene(n, s) for n, s in enumerate(episode.script.SCENES, start=1)]
    assert json.loads(json.dumps(scenes)) == seen["storyboard"]["scenes"]
    assert [s["world"] for s in scenes] == ["a", "b", "c", "a"]
    ids = {k: w.stored.run_id for k, w in episode.worlds.items()}
    for e in (e for s in scenes for x in s["narration"] for e in x["evidence"]):
        assert e["run_id"] == ids[e["world"]]
    first, differs, study, fates = scenes[0]["narration"][0], scenes[1]["narration"][0], scenes[2]["narration"][0], scenes[3]["narration"][0]
    assert first["scope"] == differs["scope"] == fates["scope"] == "worlds" and first["en"].startswith("Three worlds")
    assert "hour fifty" in differs["en"] and {(e["world"], e["tick"]) for e in differs["evidence"]} == {("a", 50), ("b", 50)}
    assert "three times in World A, and zero times in World B" in fates["en"]
    assert study["scope"] == "seed_set" and study["evidence"] == [] and study["datasets"][0]["seeds"] == list(range(201, 213)) and len(study["datasets"][0]["run_ids"]) == 24
    assert scenes[2]["on_screen_text"]["en"].startswith("Median: 32 fewer residents")


A, B = ("collapses_of", "a", "n", "npc-083"), ("collapses_of", "b", "n", "npc-083")
STUDY = [("seeds_fewer", "a", "m", "all", "study", "C", "A")]


@stored_runs
@pytest.mark.parametrize(("en", "vi", "checks", "reason"), [
    ("083 collapses {n} times.", "083 gục {n} lần.", [B], "without naming it"),  # shown is World A
    ("083 collapses {n} times in World B.", "083 gục {n} lần trong World B.", [A], "nothing about it is proven"),
    ("083 collapses {n} times on these islands.", "083 gục {n} lần.", [A], "no sample of islands"),
    ("083 typically collapses {n} times.", "083 gục {n} lần.", [A], "more than was measured"),
    ("The rule leads to {n} collapses of 083.", "083 gục {n} lần.", [A], "a cause"),
    ("083 collapses {n} times.", "Luật khiến 083 gục {n} lần.", [A], "a cause"),
    ("083 survives {n} times.", "083 gục {n} lần.", [A], "not used in this episode"),
    ("083 is never at zero health.", "Máu của 083 chưa từng về không.", [("never_at_zero", "a", "npc-083")], "health is zero"),
    ("083 heads for the nearest spring in World B.", "083 đi tới suối gần nhất trong World B.", [("nearest", "b", 8638)], "follows other rules"),
    ("Fewer residents collapse in {m} of {all}.", "Ít cư dân gục hơn ở {m} trên {all}.", STUDY, "covers many islands"),
    ("Fewer collapse on {m} of {all} islands.", "Ít cư dân gục hơn ở {m} trên {all} hòn đảo.", STUDY, "what is counted"),
    ("Fewer residents collapse on {m} of {all} islands than in World B.", "Ít cư dân gục hơn ở {m} trên {all} hòn đảo.", STUDY, "other rules than those compared"),
    ("{n} fewer residents collapse on other islands.", "Ít hơn {n} cư dân gục ở các hòn đảo khác.", [("median_fewer", "a", "n", "study", "C", "A")], "has to be called one"),
    ("Fewer residents collapse on {m} of {all} islands, and 083 {n} times.", "Ít cư dân gục hơn ở {m} trên {all} hòn đảo, 083 {n} lần.", [*STUDY, A], "not of both"),
    ("Fewer residents collapse on {m} of {all} islands.", "Ít cư dân gục hơn ở {m} trên {all} hòn đảo.", [("seeds_fewer", "a", "m", "all", "study", "B", "C")], "not a comparison of this experiment"),
    ("World A has {n} and World B {n} collapses.", "World A có {n}, World B có {n} lần gục.", [A, B], "filled twice"),
])  # fmt: skip
def test_a_sentence_that_says_more_than_its_evidence_is_refused(book, en, vi, checks, reason):
    kind = "INFERRED" if any(c[0] == "nearest" for c in checks) else "OBSERVED"
    with pytest.raises(ProofError, match=re.escape(reason)):
        book.sentence("a", "S01-1", (en, vi, kind, checks), "083")


@stored_runs
def test_who_changed_sides_and_what_the_recorded_rule_chose(book):
    """The counts equal the stored measurement of the two story worlds, which was made by other code."""
    data = read(ROOT / "artifacts/evidence/EP002-EXPERIMENT/experiment_results.json")
    fallen = {"a": set(data["story_world_policy_A"]["affected"]), "b": set(next(r["affected"] for r in data["runs"] if (r["policy"], r["seed"]) == ("B", 2026)))}
    told = book.prove("a", [("changed_sides", "a", "x", "y", "a", "b"), ("chose_by_rule", "a", 8655)])
    assert told.slots == {"x": ("number", len(fallen["a"] - fallen["b"])), "y": ("number", len(fallen["b"] - fallen["a"]))} and told.scope == "worlds"
    assert book.prove("b", [("never_at_zero", "b", "npc-083")]).scope == "one_world"
    half = book.sentence("c", "S01-1", ("A median of {n} fewer residents collapse on other islands.", "Trung vị là ít hơn {n} cư dân gục ở các hòn đảo khác.", "OBSERVED", [("median_fewer", "c", "n", "study", "B", "A")]), "083")
    assert half["en"].startswith("A median of thirty-five point five") and "35,5" in half["vi"]


# --- figures of an experiment
ENTRY = SimpleNamespace(sha256="x", seeds=[1, 2, 3], policies={"A": "r0", "B": "r1"}, unit="residents")


def results() -> dict:
    """SYNTHETIC: three seeds, two policies."""
    people = {("A", 1): 5, ("B", 1): 2, ("A", 2): 4, ("B", 2): 4, ("A", 3): 1, ("B", 3): 2}
    rows = [{"policy": p, "seed": s, "rules": {"A": "r0", "B": "r1"}[p], "run_id": f"{p}{s}", "state_hash": "", "event_head_hash": "", "start_state_hash": f"start{s}", "residents_affected": n, "affected": [f"npc-{i:03d}" for i in range(n)]} for (p, s), n in people.items()]
    found = {"reduction_by_seed": {"1": 3, "2": 0, "3": -1}, "seeds_better": 1, "seeds_worse": 1, "seeds_equal": 1, "median_reduction": 0.0}
    return {"format": worlds.RESULTS, "technical": {"status": "TECHNICAL_PASS"}, "hypothesis": {"B against A": found}, "runs": rows}


def test_aggregates_are_worked_out_again_from_the_rows(tmp_path):
    file = tmp_path / "r.json"
    file.write_text(json.dumps(results()), encoding="utf-8")
    assert worlds.Study("s", file, ENTRY, {}).result("B", "A")["median_reduction"] == 0


@pytest.mark.parametrize(("change", "reason"), [
    (lambda d: d["hypothesis"]["B against A"].update(median_reduction=1.0), "median_reduction does not follow"),
    (lambda d: d["hypothesis"]["B against A"].update(seeds_better=3), "seeds_better does not follow"),
    (lambda d: d["hypothesis"]["B against A"]["reduction_by_seed"].update({"3": 1}), "reduction_by_seed does not follow"),
    (lambda d: d["runs"][0].update(residents_affected=9), "counts 9 residents and lists 5"),
    (lambda d: d["runs"][0].update(residents_affected=6, affected=[f"npc-{i:03d}" for i in range(6)]), "reduction_by_seed"),
    (lambda d: d["runs"].pop(), "not every seed has a run"),
    (lambda d: d["runs"].append(dict(d["runs"][0])), "is there twice"),
    (lambda d: d["runs"].append(d["runs"][0] | {"seed": 9}), "belong neither to the seeds"),
    (lambda d: d["runs"][1].update(start_state_hash="other"), "do not start from the same state"),
    (lambda d: d["runs"][1].update(rules="r0"), "was made with r0"),
    (lambda d: d["technical"].update(status="TECHNICAL_FAIL"), "technically not valid"),
    (lambda d: d.update(format="something"), "not a result file"),
])  # fmt: skip
def test_an_experiment_with_wrong_figures_is_refused(change, reason, tmp_path):
    data, file = results(), tmp_path / "r.json"
    change(data)
    file.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ProofError, match=re.escape(reason)):
        worlds.Study("s", file, ENTRY, {})


def test_a_row_of_a_shown_world_must_be_that_run(tmp_path):
    file = tmp_path / "r.json"
    file.write_text(json.dumps(results()), encoding="utf-8")
    world = SimpleNamespace(key="a", stored=SimpleNamespace(run_id="A1", state_hash="another", event_head_hash="", rules="r0"), start_state_hash="start1", seed=1)
    with pytest.raises(ProofError, match="is not the run that the world a shows"):
        worlds.Study("s", file, ENTRY, {"a": world})


# --- cut and picture
def bundles(episode) -> dict:
    return {k: {"run_id": w.stored.run_id} for k, w in episode.worlds.items()}


@stored_runs
def test_a_cut_refuses_runs_and_staging_of_another_world(episode, seen):
    board, swapped = seen["storyboard"], bundles(episode)
    swapped["a"], swapped["b"] = swapped["b"], swapped["a"]
    with pytest.raises(ProofError, match="belongs to other runs"):
        cutting.build(board, swapped, episode.staging)
    staging = SimpleNamespace(**vars(episode.staging) | {"SCENES": [episode.staging.SCENES[i] for i in (1, 0, 2, 3)]})
    with pytest.raises(ProofError, match="staged in another world"):
        cutting.build(board, bundles(episode), staging)


def test_worlds_change_at_a_hard_cut_with_a_dip_and_a_large_name(seen):
    cut = seen["cut"]
    assert cut["format"] == "genesis-cut-v2" and "run_id" not in cut and 20 <= cut["seconds"] <= 30
    for a, b in zip(cut["scenes"], cut["scenes"][1:]):
        assert a["end"] == b["start"] and a["dip_out"] == b["dip_in"] == cutting.DIP and b["banner_to"] == b["start"] + cutting.BANNER
    assert cut["scenes"][0]["dip_in"] == cut["scenes"][-1]["dip_out"] == 0


def problems(truth, seen, frames) -> list[str]:
    places = {}
    return [p for f in frames for p in verify.check_frame(truth, seen["cut"], seen["storyboard"], f, places)] + verify.check_chips(truth, seen["cut"], frames)


def enters(seen, world: str) -> dict:
    """First frame of the first scene in this world that is not the first of the video."""
    return next(f for f in seen["frames"] if "people" in f and f["world"] == world and f["frame"])


@stored_runs
def test_every_frame_is_compared_with_the_database_of_its_world(truth, seen):
    assert {f["world"] for f in seen["frames"]} == {"a", "b", "c"} and sum("people" in f for f in seen["frames"]) == 4
    assert problems(truth, seen, seen["frames"]) == []
    assert verify.check_chips(truth, seen["cut"], seen["frames"]) == []


@stored_runs
@pytest.mark.parametrize(("damage", "reason"), [
    (lambda b, a: b.update(run_id=a["run_id"]), "drawn from the run"),
    (lambda b, a: b.update({k: v for k, v in a.items() if k != "frame"}), "drawn from the run"),
    (lambda b, a: b["hud"].update(world=a["hud"]["world"]), "the world is called"),
    (lambda b, a: b["hud"].pop("world"), "the world is called None"),
    (lambda b, a: b["hud"]["boxes"].pop("world"), "the world is called"),
    (lambda b, a: b["hud"].update(seq=a["hud"]["seq"]), "stored order gives"),
    (lambda b, a: b.update(time=b["time"] + 1), "the cut says"),
    (lambda b, a: b.update(people=a["people"]), "is drawn at"),
    (lambda b, a: b.update(levels=a["levels"]), "do not show the stock of this world"),
    (lambda b, a: b.pop("people"), "does not report everyone"),
    (lambda b, a: b["hud"].update(labels=a["hud"]["labels"]), "spring labels"),
    (lambda b, a: b["hud"].update(chip=a["hud"]["chip"] or "Hour 50"), "on-screen text"),
    (lambda b, a: b["hud"].update(disclosure=None), "simulation notice"),
    (lambda b, a: b["hud"]["boxes"].update(chip=b["hud"]["boxes"]["world"]), "cover each other"),
])  # fmt: skip
def test_anything_left_of_the_world_before_is_found(damage, reason, truth, seen):
    frame, before = copy.deepcopy(enters(seen, "b")), next(f for f in seen["frames"] if f["world"] == "a" and "people" in f)
    damage(frame, copy.deepcopy(before))
    assert any(reason in p for p in problems(truth, seen, [frame]))


@stored_runs
def test_the_gate_wants_every_world_drawn_from_its_own_run(truth, seen):
    """Whole-tick states carry the world too; those of A given for B do not match the database of B."""
    probe = produce.check_thumbnail(truth, seen["cut"], seen["thumbnail"], [("health", 0), ("on_tile", None)])
    assert probe["result"] == gate.PASS and probe["tick"] == 480
    assert produce.check_thumbnail(truth, seen["cut"], seen["thumbnail"] | {"run_id": truth["b"].run_id}, [("health", 0)])["result"] == gate.FAIL
    people = [[p[0], p[1], int(p[2] == 0)] for p in truth["a"].committed[480]["people"]]
    levels = [[i, verify.level(t, truth["a"].committed[480]["stock"][i], truth["a"].caps[i])] for i, t in enumerate(truth["a"].terrain) if t in verify.TERRAIN_WITH_LEVEL]
    state, bundle = {"time": 480, "people": people, "levels": levels}, {"last_tick": 720}
    caps = {k: bundle | {"cap": truth[k].caps} for k in "ab"}
    assert [p for p in verify.check_states(truth["a"], caps["a"], [state]) if "drawn" in p] == []
    assert [p for p in verify.check_states(truth["b"], caps["b"], [state]) if "drawn" in p]


def test_the_editorial_gate_does_not_take_several_runs_for_one(seen):
    """Its brief names one run; until the brief can name more, an episode of several runs can not pass."""
    brief = review.read(ROOT / "production/episodes/EP001-resident-083/episode_brief.json", review.Brief)
    found = review.check_brief(brief, seen["storyboard"], ROOT)
    assert "the storyboard belongs to another run" in found and "the storyboard mixes events of several runs" in found
