"""Narration checks and collapse diagnosis (VS2). The stored test run uses seed 100, which is not an experiment seed."""
import json

import pytest

from app.persistence.store import RunStore
from app.services.simulation import Session
from story import resident_083, resident_083_v2
from story.diagnosis import diagnose, recovery_table, summary
from story.narrative import build_sentence, check_wording, english, render, spoken_words
from story.proof import Proof, ProofError, Run


@pytest.fixture(scope="module")
def stored(tmp_path_factory):
    raw = json.loads((resident_083_root() / "spec/config.default.json").read_text(encoding="utf-8"))
    path = tmp_path_factory.mktemp("vs2") / "run.db"
    with RunStore(path, writable=True) as store:
        session = Session.create(store, raw | {"population": 30, "seed": 100, "scenario_version": "island-scarcity-v1"})
        session.advance(192)
        rows = [dict(r) for r in store.events(session.run_id)]
    return path, session.run_id, [r | {"payload": json.loads(r["payload_json"])} for r in rows]


def resident_083_root():
    from pathlib import Path

    return Path(__file__).resolve().parents[3]


def moves(rows, npc):
    return [r for r in rows if r["actor_id"] == npc and r["kind"] == "action_completed" and r["payload"]["action"]["type"] == "MOVE"]


def test_facts_are_checked_against_the_stored_event(stored):
    path, run_id, rows = stored
    row = moves(rows, "npc-005")[0]
    run = Run(path, run_id, {"npc-005"}, {row["seq"]})
    goal = row["payload"]["action"]["target_tile"]
    proof = Proof(run)
    proof.check("fact", row["seq"], "action.target_tile", goal)
    proof.check("nearest", row["seq"])
    assert list(proof.evidence) == [row["seq"]] and proof.rules == ["nearest_stocked_goal"]
    for wrong in (("fact", row["seq"], "action.target_tile", goal + 1), ("act", row["seq"], "npc-005", "GIFT"), ("fact", 10**9, "kind", "x"), ("run_ends", row["seq"])):
        with pytest.raises(ProofError):
            Proof(run).check(*wrong)


def test_a_redirect_needs_a_goal_emptied_by_someone_else(stored):
    path, run_id, rows = stored
    last_gather, goals, cases = {}, {}, []
    for r in rows:
        action = r["payload"].get("action") if r["kind"] == "action_completed" else None
        if action and action["type"] == "GATHER":
            last_gather[action["target_tile"]] = r
        if action and action["type"] == "MOVE":
            old = goals.get(r["actor_id"])
            before = old and old["payload"]["action"]
            taken = old and last_gather.get(before["target_tile"])
            if taken and old["seq"] < taken["seq"] and before["resource"] == action["resource"] and before["target_tile"] != action["target_tile"]:
                cases.append((old, taken, r))
            goals[r["actor_id"]] = r
    run = Run(path, run_id, {r["actor_id"] for c in cases for r in c}, {r["seq"] for c in cases for r in c})

    def holds(old, taken, new):
        try:
            Proof(run).check("redirected", old["seq"], taken["seq"], new["seq"])
        except ProofError:
            return False
        return True

    by_others = [c for c in cases if c[1]["actor_id"] != c[0]["actor_id"]]
    by_itself = [c for c in cases if c[1]["actor_id"] == c[0]["actor_id"]]
    proven = [c for c in by_others if holds(*c)]
    assert proven and by_itself and not any(holds(*c) for c in by_itself)
    old, taken, new = proven[0]
    assert run.stock(old["payload"]["action"]["target_tile"], taken["seq"]) == 0
    assert not holds(taken, old, new)  # wrong order


def slot(run, *check):
    proof = Proof(run)
    proof.check(*check)
    assert proof.evidence
    return proof.slots["n"][1]


def test_facts_of_the_second_pilot_are_checked(stored):
    """Counted here from the stored events, without the code of the proofs."""
    path, run_id, rows = stored
    done = [r for r in rows if r["kind"] == "action_completed"]
    move = next(r for r in moves(rows, "npc-005") if r["tick"] > 1)
    end = max(r["seq"] for r in done if r["actor_id"] == "npc-005")
    drink = next(r for r in done if r["payload"]["action"]["type"] == "DRINK")
    hours = [(r["seq"], c) for r in rows if r["kind"] == "metabolism_changed" for c in r["payload"]["changes"]]
    fallen = [(s, c["npc_id"]) for s, c in hours if c["before"]["health"] > 0 == c["after"]["health"]]
    parched = next((s, c["npc_id"]) for s, c in hours if c["after"]["thirst"] >= 90 > c["after"]["hunger"] and c["after"]["health"] < c["before"]["health"])
    healthy = next((s, c["npc_id"]) for s, c in hours if c["after"]["thirst"] < 90)
    run = Run(path, run_id, {"npc-005", drink["actor_id"], parched[1], healthy[1]}, {move["seq"], drink["seq"], parched[0], healthy[0], end, fallen[0][0], fallen[-1][0]})
    Proof(run).check("fixed_rules")
    Proof(run).check("thirst_drains", *parched)
    Proof(run).check("drinks_own_water", drink["seq"], drink["actor_id"])
    assert fallen and slot(run, "collapse_count", "n", None, None) == len(fallen)
    assert slot(run, "collapse_count", None, "n", None) == len({n for _, n in fallen})
    assert 0 <= slot(run, "collapse_count", None, None, "n") <= len(fallen)
    goal, tick = move["payload"]["action"]["target_tile"], move["tick"]
    before = run.history["npc-005"][tick - 1]
    straight = abs(before["x"] - goal % 64) + abs(before["y"] - goal // 64)
    assert slot(run, "steps", "n", "npc-005", tick - 1, goal, move["seq"]) >= straight > 0
    assert slot(run, "heading_there", "n", goal, move["seq"] + 1, ("npc-005",)) == 1
    springs = [t for t, r in run.resources.items() if r == "water"]
    assert slot(run, "full_tiles", "n", "water", end) == sum(run.stock(t, rows[-1]["seq"]) == run.world.cap[t] for t in springs)
    run.mode = "ai"
    for wrong in (("fixed_rules",), ("thirst_drains", *healthy), ("drinks_own_water", move["seq"], "npc-005"), ("heading_there", "n", goal + 1, move["seq"] + 1, ("npc-005",)), ("full_tiles", "n", "water", move["seq"]),
                  ("steps", "n", "npc-005", tick - 1, 0, move["seq"])):  # fmt: skip
        with pytest.raises(ProofError):
            Proof(run).check(*wrong)


def test_sentences_state_only_proven_numbers(stored):
    path, run_id, rows = stored
    run = Run(path, run_id, {"npc-005"}, set())
    good = build_sentence(run, "x", ("{n} residents.", "{n} cư dân.", "OBSERVED", [("population", "n")]))
    assert good["en"] == "Thirty residents." and good["vi"] == "30 cư dân." and good["evidence"]
    for bad in (
        ("Thirty residents.", "Cư dân.", "OBSERVED", [("population", "n")]),  # number typed by hand
        ("Residents.", "30 cư dân.", "OBSERVED", [("population", "n")]),
        ("Residents.", "Cư dân.", "OBSERVED", [("population", "n")]),  # proven number not used
        ("Residents.", "Cư dân.", "OBSERVED", []),  # no evidence
        ("Residents.", "Cư dân.", "DRAMATIZED", [("run_ends", rows[-2]["seq"])]),
        ("{n} residents.", "{n} cư dân.", "INFERRED", [("population", "n")]),  # no rule was used
    ):
        with pytest.raises(ProofError):
            build_sentence(run, "x", bad)


@pytest.mark.parametrize(("en", "vi"), [("It died.", "x"), ("He rescued it.", "x"), ("It saves water.", "x"), ("It wanted water.", "x"), ("x", "Nó chết."), ("x", "030 cứu sống nó."), ("A third time.", "x"), ("x", "Sau 5 giờ.")])
def test_forbidden_words_and_loose_numbers(en, vi):
    with pytest.raises(ProofError):
        check_wording(en, vi)


def test_numbers_are_spelled_and_spoken():
    assert [english(n) for n in (0, 19, 34, 100, 130, 5613)] == ["zero", "nineteen", "thirty-four", "one hundred", "one hundred thirty", "five thousand six hundred thirteen"]
    assert render("{a} left", {"a": ("number", 5613)}, "vi", True) == "5.613 left"
    assert render("suối thứ {a}", {"a": ("ordinal", 4)}, "vi") == "Suối thứ tư"
    assert spoken_words("Resident 083 rests.") == 5


@pytest.mark.parametrize("script", [resident_083, resident_083_v2])
def test_script_wording_and_shape(script):
    assert 8 <= len(script.SCENES) <= 12 and 3 <= len(script.CAST) <= 5
    for scene in script.SCENES:
        assert scene["visual"] and scene["camera"]
        for en, vi, classification, checks in scene["sentences"]:
            check_wording(en, vi, script.HERO[4:])
            assert bool(checks) == (classification not in ("DRAMATIZED", "QUESTION"))


def test_diagnosis_counts_match_the_events(stored):
    path, run_id, rows = stored
    expected = sum(c["before"]["health"] > 0 == c["after"]["health"] for r in rows if r["kind"] == "metabolism_changed" for c in r["payload"]["changes"])
    before = path.read_bytes()
    run = {"name": "test", "scenario": "island-scarcity-v1", "population": 30, "seed": 100, "run_id": run_id, "database": path.name}
    result = diagnose(path.parent, run)
    assert path.read_bytes() == before
    figures = summary(result)
    assert figures["collapses"] == expected > 0
    assert figures["collapses"] == figures["recovered"] + figures["down_at_end"]
    assert all(c["missing"] for c in result["collapses"])


def test_recovery_from_zero_with_both_needs_at_the_maximum():
    up = {(r["food"], r["water"]): r["gets_up_after_ticks"] for r in recovery_table() if r["hunger_and_thirst"] == 100}
    assert up[1, 1] is None and up[0, 3] is None and up[3, 0] is None
    assert up[2, 1] == 4
