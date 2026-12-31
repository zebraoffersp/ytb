"""Editorial gate for an episode of several runs (ADR 0015, VS4.5). The records of EP002 are the good case; every damage has to be found."""
import copy
import json
import subprocess
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from editorial import branches, meaning, originality
from editorial.models import APPROVALS, BriefV2, Registry, RegistryV2, Review, SeriesV2
from editorial.review import approvals, check_brief, check_registry, continuity, entry, evaluate, read, read_any

ROOT = Path(__file__).resolve().parents[3]
FOLDER = "production/episodes/EP002-one-rule"
EPISODE = ROOT / FOLDER


def load(name: str) -> dict:
    return json.loads((EPISODE / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def board():
    return load("storyboard.json")


@pytest.fixture
def brief():
    return load("episode_brief.json")


@pytest.fixture
def series():
    return json.loads((ROOT / "production/series.json").read_text(encoding="utf-8"))


def problems(brief: dict, board: dict) -> list[str]:
    return check_brief(BriefV2.model_validate(brief), board, ROOT)


def test_the_brief_of_several_worlds_is_proven(brief, board):
    assert problems(brief, board) == []


@pytest.mark.parametrize(("change", "reason"), [
    (lambda b: b["key_events"][0].update(worlds=["a"]), "its sentences prove something about ['a', 'b']"),
    (lambda b: b["turning_point"].update(worlds=["a"]), "speaks of ['a'], its sentences prove something about ['b']"),
    (lambda b: b["turning_point"].update(text="Ở World A, ngày 20, giờ 14, cư dân 060 gục."), "does not name World B"),
    (lambda b: b["turning_point"].update(worlds=[]), "does not say of which worlds"),
    (lambda b: b["turning_point"].update(text="Ở World B, ngày 20, giờ 14, cư dân 083 gục."), "nothing about npc-083 in World B is proven"),
    (lambda b: b["outcome"].update(text="Trên các hòn đảo khác, 33 cư dân chỉ gục ở World A, 13 ở World B."), "like a sample of many"),
    (lambda b: b["outcome"].update(worlds=[], run_group="twelve_islands"), "speaks of worlds, not of a group"),
    (lambda b: b["causal_chain"][3].update(run_group="another"), "a group of runs that the brief does not have"),
    (lambda b: b["causal_chain"][4].pop("run_group") and b["causal_chain"][4].update(worlds=["b"]), "is an aggregate of many runs"),
    (lambda b: b["causal_chain"][4].update(text="Trên các hòn đảo khác, 060 cũng gục."), "says nothing about npc-060"),
    (lambda b: b["run_groups"]["twelve_islands"].update(seeds=list(range(201, 212))), "other runs than those of the group"),
    (lambda b: b["run_groups"]["twelve_islands"].update(policies=b["run_groups"]["twelve_islands"]["policies"][:1]), "other runs than those of the group"),
    (lambda b: b["run_groups"]["twelve_islands"]["datasets"].update(study="0" * 64), "other runs than those of the group"),
    (lambda b: b["run_groups"]["twelve_islands"]["datasets"].update(unused="0" * 64), "no sentence uses"),
    (lambda b: b["worlds"]["b"].update(run_id="another-run"), "other worlds than the brief names"),
    (lambda b: b["focal_characters"][1].update(worlds=["b"]), "npc-060 is spoken of in World A"),
    (lambda b: b.update(analytical_question=b["outcome"]), "analytical_question: must be a QUESTION"),
    (lambda b: b["outcome"].update(text="34 cư dân chỉ gục ở World A, 13 chỉ gục ở World B."), "no evidence for the number 34"),
])  # fmt: skip
def test_a_statement_about_another_world_or_group_is_found(change, reason, brief, board):
    change(brief)
    found = problems(brief, board)
    assert any(reason in p for p in found), found


@pytest.mark.parametrize("change", [
    lambda b: b["worlds"]["b"].update(role="canonical"),
    lambda b: b["worlds"]["b"].update(label="World A"),
    lambda b: b.pop("other_world_notice"),
    lambda b: b["focal_characters"][0].update(worlds=["d"]),
    lambda b: b["outcome"].update(run_group="twelve_islands"),
])  # fmt: skip
def test_a_brief_has_one_timeline_and_one_scope_per_statement(change, brief):
    change(brief)
    with pytest.raises(ValidationError):
        BriefV2.model_validate(brief)


def test_a_storyboard_that_mixes_runs_is_found(brief, board):
    mixed = copy.deepcopy(board)
    mixed["scenes"][0]["narration"][0]["evidence"][0]["run_id"] = mixed["worlds"]["b"]["run_id"]
    assert any("another run than its world" in p for p in problems(brief, mixed))
    mixed = copy.deepcopy(board)
    mixed["scenes"][0]["run_id"] = mixed["worlds"]["b"]["run_id"]
    assert any("drawn from another run" in p for p in problems(brief, mixed))
    one = json.loads((ROOT / "artifacts/evidence/EP001-FINAL/story/storyboard.json").read_text(encoding="utf-8"))
    assert problems(brief, one) == ["the storyboard is made from one run without a name"]


@pytest.mark.parametrize("change", [
    lambda s: s["worlds"][1].update(branch_of=None),
    lambda s: s["worlds"][1].update(role="main"),
    lambda s: s["worlds"][1].update(start_state_hash="0" * 64),
    lambda s: s["worlds"][1].update(changed=s["worlds"][0]["engine_version"]),
    lambda s: s["worlds"][1].update(branch_of="somewhere"),
    lambda s: s["worlds"][2].update(run_id=s["worlds"][1]["run_id"]),
])  # fmt: skip
def test_a_branch_starts_like_its_timeline_and_follows_other_rules(change, series):
    SeriesV2.model_validate(series)
    change(series)
    with pytest.raises(ValidationError):
        SeriesV2.model_validate(series)


def test_a_branch_never_becomes_the_timeline(brief, series, tmp_path):
    def found(b: dict, s: dict) -> list[str]:
        return continuity(SeriesV2.model_validate(s), BriefV2.model_validate(b), None, EPISODE)["problems"]

    assert found(brief, series) == []
    turned = copy.deepcopy(brief)
    turned["worlds"]["a"]["role"], turned["worlds"]["b"]["role"] = "experimental", "canonical"
    assert any("is canonical in the brief and experiment in the series" in p for p in found(turned, series))
    less = series | {"worlds": series["worlds"][:2]}
    assert any("not a registered world" in p for p in found(brief, less))
    assert any("the series says" in p for p in found(brief, series | {"cast_colours": {"npc-083": "#000000"}}))
    made = {"worlds": {k: {"database_sha256": w["database_sha256"]} for k, w in zip("abc", series["worlds"])}, "cast_colours": series["cast_colours"]}
    made["worlds"]["b"]["database_sha256"] = made["worlds"]["a"]["database_sha256"]
    (tmp_path / "replay_manifest.json").write_text(json.dumps(made), encoding="utf-8")
    result = continuity(SeriesV2.model_validate(series), BriefV2.model_validate(brief), tmp_path, EPISODE)
    assert result["problems"] == ["World B: the video was made from another database"]


def test_the_entry_of_an_episode_of_one_run_stays_as_it_was(brief, board):
    """Version 2 of the registry holds the first episode unchanged, and the new one beside it."""
    registry = read_any(ROOT / "production/episode_registry.json")
    now = json.loads((ROOT / "production/episode_registry.json").read_text(encoding="utf-8"))["episodes"][0]
    before = subprocess.run(["git", "show", "17485b5:production/episode_registry.json"], cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
    if before.returncode == 0:  # a downloaded copy has no history
        assert now == json.loads(before.stdout)["episodes"][0]
    second = entry(BriefV2.model_validate(brief), board, FOLDER)
    both = RegistryV2(format="genesis-episode-registry-v2", episodes=[registry.episodes[0], second])
    assert check_registry(both, ROOT, {}) == [] and json.loads(both.model_dump_json())["episodes"][0] == now
    with pytest.raises(ValidationError):
        Registry.model_validate_json(both.model_dump_json().replace("registry-v2", "registry-v1"))
    wrong = second.model_copy(update={"worlds": {k: w for k, w in second.worlds.items() if k != "c"}})
    assert check_registry(both.model_copy(update={"episodes": [registry.episodes[0], wrong]}), ROOT, {})


def test_two_episodes_are_compared_across_kinds_of_brief(brief, board):
    registry = read_any(ROOT / "production/episode_registry.json")
    first = registry.episodes[0]
    report = originality.judge(BriefV2.model_validate(brief), board, [(first, read(ROOT / first.storyboard))], {"EP001": read_any(ROOT / first.folder / "episode_brief.json")})
    assert report["thresholds"] == {"review": 0.35, "reject": 0.8} | {k: v for k, v in report["thresholds"].items() if k not in ("review", "reject")}
    assert report["status"] in ("REVIEW_REQUIRED", "ORIGINALITY_PASS") and report["compared"][0]["episode_id"] == "EP001"
    turned = BriefV2.model_validate(brief | {"episode_id": "EP003"})
    again = originality.judge(turned, board, [(entry(BriefV2.model_validate(brief), board, FOLDER), board)])
    assert again["status"] == "EPISODE_REJECTED"  # the same story under a new number
    in_three = next(s for b in board["scenes"] for s in b["narration"] if s["en"].startswith("083 collapses"))
    assert branches.spoken_of(in_three) == {("npc-083", w) for w in "abc"}
    assert meaning.claims(board, "npc-083") and branches.spoken_of(next(s for b in board["scenes"] for s in b["narration"] if s["en"] == "But 060 does.")) == {("npc-060", "b")}


def test_the_new_episode_is_ready_only_with_every_decision_of_people(series):
    quality, _ = evaluate(EPISODE, read_any(ROOT / "production/episode_registry.json"), SeriesV2.model_validate(series), date(2026, 12, 31))
    gates = quality["hard_gates"]
    assert gates["evidence"]["result"] == "PASS"
    # What the user has not decided is named; what is approved holds only for the very files that were approved
    given = read(EPISODE / "review.json", Review)
    wanted = quality["approval_checksums"]
    undecided = [n for n in APPROVALS if given.approvals[n].decision is None]
    # An approval of an earlier file does not carry over to a file drawn again
    open_points = [n for n in APPROVALS if n in undecided or given.approvals[n].sha256 != wanted[n]]
    assert [p.split(":")[0] for p in gates["human_approval"]["problems"]] == open_points
    assert gates["human_approval"]["result"] == ("BLOCKED" if open_points else "PASS")
    # An approved video is not enough: without all seven scores of a person the episode is not ready
    scored = all(s.human is not None for s in given.scores.values())
    assert (quality["scores"]["human_total"] is not None) == scored
    enough = scored and quality["scores"]["human_total"] >= 85
    assert (quality["overall"] == "PASS") == (enough and all(g["result"] == "PASS" for g in gates.values())) == (quality["status"] == "READY_FOR_THE_USER_TO_PUBLISH")
    assert len(approvals(Review.model_validate(given.model_dump() | {"approvals": {}}), wanted)["problems"]) == len(APPROVALS) == 8
    changed = approvals(given, {n: "0" * 64 for n in APPROVALS})["problems"]
    assert len(changed) == 8 and sum("does not refer to the present version" in p for p in changed) == 8 - len(undecided)
