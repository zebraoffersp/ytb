"""T06 barter, T07 gift and shelter."""
import pytest
from conftest import tile

from genesis.actions import rejection
from genesis.canonical import GENESIS_HASH
from genesis.engine import step
from genesis.models import WAIT, Action, Traits
from genesis.policy import candidates

SELLER = {"at": (0, 0), "inventory": {"food": 4, "water": 2, "wood": 6, "stone": 2}}
BUYER = {"at": (1, 0), "inventory": {"food": 2, "water": 4, "wood": 6, "stone": 2}}
TRADE = Action("TRADE", target_npc="npc-001", give="food", take="water")
GIFT = Action("GIFT", target_npc="npc-001", resource="food")


def play(state, *intents):
    by_id = {npc.id: intent for npc, intent in zip(state.npcs, intents, strict=True)}
    return step(state, GENESIS_HASH, lambda _, npc: by_id[npc.id])


def of_kind(result, kind):
    return [event.core for event in result.events if event.core["kind"] == kind]


def test_t06_trade_moves_one_unit_each_way(scripted_state):
    result = play(scripted_state([".."], [SELLER, BUYER]), TRADE, WAIT)
    a, b = result.state.npcs
    assert (a.inventory["food"], a.inventory["water"]) == (3, 3)
    assert (b.inventory["food"], b.inventory["water"]) == (3, 3)
    action = of_kind(result, "action_completed")[0]
    trade = of_kind(result, "trade_completed")[0]
    assert trade["payload"] == {"action_seq": action["seq"], "give": "food", "take": "water", "quantity": 1}
    assert (trade["actor_id"], trade["target_id"]) == ("npc-000", "npc-001")
    assert result.state.trust("npc-000", "npc-001") == result.state.trust("npc-001", "npc-000") == 2


@pytest.mark.parametrize(
    ("seller", "buyer", "relations", "action", "reason"),
    [
        ({}, {}, {}, TRADE, None),
        ({}, {"at": (2, 0)}, {}, TRADE, "INVALID_TARGET"),
        ({"inventory": {"food": 0, "water": 2}}, {}, {}, TRADE, "INSUFFICIENT_RESOURCE"),
        ({"inventory": {"food": 3, "water": 2}}, {}, {}, TRADE, "RESERVE"),
        ({}, {"inventory": {"food": 2, "water": 0}}, {}, TRADE, "INSUFFICIENT_RESOURCE"),
        ({}, {"inventory": {"food": 2, "water": 3}}, {}, TRADE, "RESERVE"),
        ({}, {"inventory": {"food": 3, "water": 4}}, {}, TRADE, "CONFLICT"),
        ({"inventory": {"food": 4, "water": 3}}, {}, {}, TRADE, "CONFLICT"),
        ({}, {}, {("npc-000", "npc-001"): -1}, TRADE, "TRUST"),
        ({}, {}, {("npc-001", "npc-000"): -1}, TRADE, "TRUST"),
        ({}, {"inventory": {"food": 2, "water": 4, "wood": 24}}, {}, TRADE, None),  # full at 30, but 1 for 1
        ({}, {}, {}, Action("TRADE", target_npc="npc-000", give="food", take="water"), "INVALID_TARGET"),
        ({}, {}, {}, Action("TRADE", target_npc="npc-999", give="food", take="water"), "INVALID_TARGET"),
        ({}, {}, {}, Action("TRADE", target_npc="npc-001", give="food", take="food"), "INVALID_TARGET"),
        ({}, {}, {}, Action("TRADE", target_npc="npc-001", give="gold", take="food"), "INVALID_TARGET"),
        ({}, {}, {}, Action("TRADE", target_npc="npc-001"), "INVALID_TARGET"),
        ({"health": 0}, {}, {}, TRADE, "INCAPACITATED"),
    ],
)
def test_t06_trade_validation(scripted_state, seller, buyer, relations, action, reason):
    state = scripted_state(["..."], [SELLER | seller, BUYER | buyer])
    state.relations.update(relations)
    assert rejection(state, state.npcs[0], action) == reason


def test_t06_stale_trade_changes_nothing(scripted_state):
    """Both want the same swap; the first to resolve completes it and the second intent is out of date."""
    mirrored = Action("TRADE", target_npc="npc-000", give="water", take="food")
    result = play(scripted_state([".."], [SELLER, BUYER]), TRADE, mirrored)
    assert [npc.inventory["food"] for npc in result.state.npcs] == [3, 3]
    assert [npc.inventory["water"] for npc in result.state.npcs] == [3, 3]
    assert [e["payload"]["reason"] for e in of_kind(result, "action_rejected")] == ["RESERVE"]
    assert len(of_kind(result, "trade_completed")) == 1


def test_t06_partner_who_walked_away_cannot_trade(scripted_state):
    leave = Action("MOVE", target_tile=tile(3, 0))
    state = scripted_state(["...."], [SELLER, BUYER], tick=1)  # npc-001 resolves first
    result = play(state, TRADE, leave)
    assert [e["payload"]["reason"] for e in of_kind(result, "action_rejected")] == ["INVALID_TARGET"]


def test_trade_and_talk_scores_come_from_traits(scripted_state):
    seller = SELLER | {"traits": Traits(ambition=33, kindness=51, risk=0, diligence=0)}
    state = scripted_state([".."], [seller, BUYER])
    scores = {action.type: score for score, action in candidates(state, state.npcs[0])}
    assert scores["TRADE"] == 113
    assert scores["TALK"] == 50


@pytest.mark.parametrize(
    ("giver", "receiver", "reason"),
    [
        ({}, {"hunger": 75}, None),
        ({}, {"hunger": 74}, "CONFLICT"),
        ({}, {"hunger": 100, "health": 0}, None),
        ({"inventory": {"food": 3}}, {"hunger": 75}, "RESERVE"),
        ({"inventory": {}}, {"hunger": 75}, "INSUFFICIENT_RESOURCE"),
        ({}, {"hunger": 75, "inventory": {"stone": 30}}, "INVENTORY_CAP"),
        ({}, {"hunger": 75, "at": (2, 0)}, "INVALID_TARGET"),
    ],
)
def test_t07_gift_validation(scripted_state, giver, receiver, reason):
    state = scripted_state(["..."], [SELLER | giver, {"at": (1, 0)} | receiver])
    assert rejection(state, state.npcs[0], GIFT) == reason
    offered = [action for _, action in candidates(state, state.npcs[0]) if action.type == "GIFT"]
    assert offered == ([GIFT] if reason is None else [])


def test_t07_gift_transfers_one_unit_and_builds_trust(scripted_state):
    result = play(scripted_state([".."], [SELLER, {"at": (1, 0), "hunger": 80}]), GIFT, WAIT)
    assert [npc.inventory["food"] for npc in result.state.npcs] == [3, 1]
    assert result.state.trust("npc-001", "npc-000") == 5
    assert result.state.trust("npc-000", "npc-001") == 1
    assert [m.kind for npc in result.state.npcs for m in npc.memories] == ["gift", "gift"]


def test_t07_shelter_cost_ledger_and_limits(scripted_state):
    rich = {"at": (0, 0), "inventory": {"wood": 12, "stone": 4}}
    build = Action("BUILD_SHELTER", target_tile=0)
    result = play(scripted_state(["."], [rich, rich]), build, build)
    first, second = result.state.npcs
    assert result.state.shelters == {"npc-000": 0}
    assert (first.inventory["wood"], first.inventory["stone"], first.energy) == (6, 2, 93)
    assert (second.inventory["wood"], second.inventory["stone"], second.energy) == (12, 4, 98)
    assert result.state.ledger.construction == {"food": 0, "water": 0, "wood": 6, "stone": 2}
    assert [e["payload"]["reason"] for e in of_kind(result, "action_rejected")] == ["SHELTER_EXISTS"]
    again = play(result.state, build, WAIT)
    assert [e["payload"]["reason"] for e in of_kind(again, "action_rejected")] == ["SHELTER_EXISTS"]


@pytest.mark.parametrize(
    ("person", "action", "reason"),
    [
        ({"inventory": {"wood": 5, "stone": 2}}, Action("BUILD_SHELTER", target_tile=0), "INSUFFICIENT_RESOURCE"),
        ({"inventory": {"wood": 6, "stone": 1}}, Action("BUILD_SHELTER", target_tile=0), "INSUFFICIENT_RESOURCE"),
        ({"inventory": {"wood": 6, "stone": 2}, "energy": 4}, Action("BUILD_SHELTER", target_tile=0), "ENERGY"),
        ({"inventory": {"wood": 6, "stone": 2}}, Action("BUILD_SHELTER", target_tile=1), "INVALID_TARGET"),
        ({"inventory": {"wood": 6, "stone": 2}}, Action("BUILD_SHELTER", target_tile=0), None),
    ],
)
def test_t07_shelter_validation(scripted_state, person, action, reason):
    state = scripted_state([".."], [{"at": (0, 0)} | person])
    assert rejection(state, state.npcs[0], action) == reason


def test_rest_bonus_only_on_the_own_shelter(scripted_state):
    people = [{"at": (0, 0), "energy": 40, "inventory": {"wood": 6, "stone": 2}}, {"at": (0, 0), "energy": 40}]
    state = play(scripted_state(["."], people), Action("BUILD_SHELTER", target_tile=0), WAIT).state
    rested = play(state, Action("REST"), Action("REST")).state
    assert [npc.energy for npc in rested.npcs] == [40 - 2 - 5 - 2 + 25, 40 - 2 - 2 + 20]
