"""Story discovery on hand-made situations. None of this is experiment output."""
import copy
import hashlib
import json
from dataclasses import replace

import pytest

from app.persistence.store import RunStore
from app.services.simulation import Session
from genesis.canonical import GENESIS_HASH
from genesis.engine import step
from genesis.event_view import event_views
from genesis.models import WAIT, Action, Traits
from genesis.policy import decide
from story.analysis import RunAnalysis
from story.beats import INFERRED, OBSERVED, BeatFinder
from story.candidates import StoryFinder, band, distinct, to_export
from story.claims import ClaimError, build_claims, check_claim
from story.discover import _export_candidate, analyse
from story.report import _potential_report
from story.supply import supply


def play(state, ticks, choose=decide):
    initial, head, cores = state.to_canonical(), GENESIS_HASH, []
    for _ in range(ticks):
        result = step(state, head, choose)
        state, head = result.state, result.event_head_hash
        cores += [event.core for event in result.events]
    views = list(event_views("run", initial, cores))
    finder, analysis = BeatFinder(initial), RunAnalysis(initial)
    for view in views:
        finder.feed(view)
        analysis.feed(view)
    return state, views, finder, analysis


@pytest.fixture
def rescue(scripted_state):
    """A starving NPC without reachable food; the neighbour waits until tick 7, then follows the normal rules."""
    people = [
        {"at": (0, 0), "health": 5, "hunger": 70, "inventory": {"wood": 6}},
        {"at": (1, 0), "inventory": {"food": 4, "water": 3, "wood": 6}, "traits": Traits(0, 100, 0, 0)},
    ]
    choose = lambda state, npc: WAIT if npc.id == "npc-001" and state.tick < 7 else decide(state, npc)  # noqa: E731
    return play(scripted_state([".."], people), 9, choose)


def types(beats):
    return [beat.type for beat in beats]


def test_rescue_is_found_as_one_proven_chain(rescue):
    state, views, finder, _ = rescue
    assert state.npcs[0].health == 4
    (candidate,) = [c for c in StoryFinder(finder, 2).candidates() if c.focal == "npc-000"]
    assert types(candidate.chain) == ["NEED_CRITICAL", "GIFT", "RELIEF", "RECOVERED"]
    assert {"DECLINE", "INCAPACITATED"} <= set(types(candidate.beats))
    assert [p["npc_id"] for p in candidate.cast] == ["npc-000", "npc-001"]
    assert candidate.scores["causal_evidence"] == 3
    assert candidate.scores["consequence"] == 4


def rescue_claims(rescue):
    _, views, finder, _ = rescue
    candidate = next(c for c in StoryFinder(finder, 2).candidates() if c.focal == "npc-000")
    return build_claims("run", "x", candidate, finder.beats), {v["seq"]: v for v in views}


def test_every_claim_is_cited_classified_and_verifiable(rescue):
    claims, views = rescue_claims(rescue)
    rules = {claim["link"]["rule"] for claim in claims if claim["link"]}
    assert rules == {"need_accumulates", "damage_accumulates", "gift_requires_need", "emergency_policy", "sole_source", "rest_heals_below_70"}
    for claim in claims:
        check_claim(claim, views)
        assert claim["evidence"] and claim["classification"] in (OBSERVED, INFERRED)
        assert set(claim["evidence"][0]) == {"run_id", "tick", "event_seq", "event_id"}
        assert (claim["rule"] is not None) == (claim["classification"] == INFERRED)
        assert claim["facts"] or claim["link"]
    json.dumps(claims)


def test_report_lists_every_claim_of_a_presented_candidate(rescue):
    claims, _ = rescue_claims(rescue)
    candidate = next(c for c in StoryFinder(rescue[2], 2).candidates() if c.focal == "npc-000")
    exported = _export_candidate("run", "x", candidate, claims)
    counts = {"candidates_considered": 1, "candidates_qualified": 1, "failed_criteria_counts": {}}
    text = _potential_report([{"run_id": "run", "name": "scripted", "stories": counts}], [exported], {c["claim_id"]: c for c in claims})
    assert "STORY_POTENTIAL_PASS" in text
    assert all((claim["rule_text"] if claim["link"] else claim["statement"]) in text for claim in claims)
    assert "STORY_POTENTIAL_FAIL" in _potential_report([], [], {})


def test_altered_claims_are_rejected(rescue):
    claims, views = rescue_claims(rescue)
    observed = next(c for c in claims if c["facts"])
    for change in (
        lambda c: c["facts"][0].update(value=999),
        lambda c: c["evidence"][0].update(tick=c["evidence"][0]["tick"] + 1),
        lambda c: c["evidence"][0].update(event_seq=10**6),
    ):
        broken = copy.deepcopy(observed)
        change(broken)
        with pytest.raises(ClaimError):
            check_claim(broken, views)
    links = [c for c in claims if c["link"]]
    seqs = sorted({s for c in links for s in (c["link"]["cause_seq"], c["link"]["effect_seq"])})
    for claim in links:
        reversed_link = copy.deepcopy(claim)
        reversed_link["link"].update(cause_seq=seqs[-1], effect_seq=seqs[0])
        with pytest.raises(ClaimError):
            check_claim(reversed_link, views)


def test_a_second_source_removes_the_sole_source_claim(rescue):
    claims, views = rescue_claims(rescue)
    claim = next(c for c in claims if c["link"] and c["link"]["rule"] == "sole_source")
    inside = next(s for s in sorted(views) if claim["link"]["cause_seq"] < s < claim["link"]["effect_seq"])
    extra = {"location": "npc", "id": "npc-000", "resource": "food", "delta": 1}
    forged = views | {inside: views[inside] | {"duplicates_seq": None, "resource_changes": [extra]}}
    with pytest.raises(ClaimError, match="sole_source"):
        check_claim(claim, forged)


def test_mixed_sources_are_never_claimed(scripted_state):
    """Food gathered twice before eating: the origin of the eaten unit cannot be known."""
    gather = Action("GATHER", target_tile=0, resource="food")
    plan = {1: gather, 2: gather, 3: Action("EAT")}
    state = scripted_state(["a"], [{"at": (0, 0), "hunger": 70}])
    _, _, finder, _ = play(state, 3, lambda s, npc: plan[s.tick])
    relief = next(b for b in finder.beats.values() if b.type == "RELIEF")
    assert [rule for _, rule in relief.causes] == ["emergency_policy"]
    state = scripted_state(["a"], [{"at": (0, 0), "hunger": 70}])
    _, _, finder, _ = play(state, 2, lambda s, npc: {1: gather, 2: Action("EAT")}[s.tick])
    relief = next(b for b in finder.beats.values() if b.type == "RELIEF")
    assert [rule for _, rule in relief.causes] == ["emergency_policy", "sole_source"]


def test_contest_bond_and_community_are_derived_from_events(scripted_state):
    gather = Action("GATHER", target_tile=0, resource="wood")
    talks = {"npc-000": "npc-001", "npc-001": "npc-002", "npc-002": "npc-000"}
    state = scripted_state(["f"], [{"at": (0, 0)}] * 3, stocks={0: 1})
    choose = lambda s, npc: gather if s.tick == 1 else Action("TALK", target_npc=talks[npc.id])  # noqa: E731
    state, views, finder, analysis = play(state, 12, choose)
    found = types(finder.beats.values())
    assert found.count("LAST_UNIT_LOST") == 2 and found.count("LAST_UNIT_TAKEN") == 1
    assert found.count("BOND") >= 2 and found.count("COMMUNITY_FORMED") == 1
    by_seq = {v["seq"]: v for v in views}
    for candidate in StoryFinder(finder, 3).candidates():
        for claim in build_claims("run", "x", candidate, finder.beats):
            check_claim(claim, by_seq)
        assert candidate.failures  # friendship without consequences does not qualify
    result = analysis.result(state.to_canonical())
    assert result["failed_actions"]["by_class"] == {
        "RESOURCE_COMPETITION": 2, "SIMULTANEOUS_SAME_SWAP": 0, "OUTDATED_INTENT": 0, "SOCIAL_REFUSAL": 0,
    }  # fmt: skip


def test_failures_are_classified_by_cause(scripted_state):
    seller = {"at": (0, 0), "inventory": {"food": 4, "water": 2}}
    buyer = {"at": (0, 0), "inventory": {"food": 2, "water": 4}}
    swap = {"npc-000": Action("TRADE", target_npc="npc-001", give="food", take="water")}
    swap["npc-001"] = Action("TRADE", target_npc="npc-000", give="water", take="food")
    state, _, _, analysis = play(scripted_state(["."], [seller, buyer]), 1, lambda _, npc: swap[npc.id])
    assert analysis.result(state.to_canonical())["failed_actions"]["by_class"]["SIMULTANEOUS_SAME_SWAP"] == 1
    distrust = scripted_state(["."], [seller, buyer])
    distrust.relations["npc-001", "npc-000"] = -1  # impossible under current rules, scripted to test the class
    state, _, _, analysis = play(distrust, 1, lambda _, npc: swap["npc-000"] if npc.id == "npc-000" else WAIT)
    assert analysis.result(state.to_canonical())["failed_actions"]["by_class"]["SOCIAL_REFUSAL"] == 1


def test_a_quiet_world_yields_no_candidate(scripted_state):
    _, _, finder, _ = play(scripted_state(["s.a"], [{"at": (0, 0)}, {"at": (2, 0)}]), 24)
    assert StoryFinder(finder, 2).candidates() == []


def test_band_and_distinct(rescue):
    assert [band(v, (1, 2, 4, 7, 14)) for v in (0, 1, 2, 4, 7, 14, 15)] == [5, 5, 4, 3, 2, 1, 0]
    candidates = StoryFinder(rescue[2], 2).candidates()
    assert len(candidates) == 2 and len(distinct(candidates, 3)) == 1  # both tell the same events


def test_every_qualified_candidate_is_exported_even_below_the_best_scores(rescue):
    best = StoryFinder(rescue[2], 2).candidates()[0]
    weak = {name: 0 for name in best.scores}
    unqualified = [replace(best, focal=f"high-{i}", beats=best.beats[i : i + 1], scores=weak | {"surprise": 5, "conflict_of_interest": 5}) for i in range(4)]
    qualified = replace(best, focal="low", beats=best.beats[4:5], scores={name: 3 for name in best.scores})
    assert all(c.failures for c in unqualified) and not qualified.failures
    assert [c.focal for c in to_export([*unqualified, qualified], 3)] == ["high-0", "high-1", "high-2", "low"]


def test_supply_matches_the_abundant_parameters(raw_config):
    result = supply(raw_config())
    assert result["food"]["tiles"] == 378 and result["water"]["tiles"] == 269
    assert result["food"]["initial_stock"] == 4536
    assert result["food"]["supply_to_need_ratio"] == round(378 * 4 / (96 / 35 * 100), 3)


def test_analysis_of_a_stored_run_never_writes(raw_config, tmp_path):
    path = tmp_path / "run.db"
    with RunStore(path, writable=True) as store:
        session = Session.create(store, raw_config(population=30, seed=100))
        session.advance(48)
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    first, second = (analyse(path, session.run_id, "test") for _ in range(2))
    assert first == second
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before
    assert first["behavior"]["survival"]["active_at_end"] == 30
