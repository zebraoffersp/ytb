import pytest
from conftest import tile

from genesis.actions import rejection
from genesis.models import Traits
from genesis.policy import candidates, decide

FULL = {"food": 3, "water": 3, "wood": 6, "stone": 2}


@pytest.mark.parametrize(
    ("needs", "inventory", "expected"),
    [
        ({"hunger": 75, "thirst": 100, "energy": 5}, FULL, "EAT"),
        ({"hunger": 74, "thirst": 75, "energy": 5}, FULL, "DRINK"),
        ({"hunger": 100, "thirst": 100, "energy": 15}, {}, "REST"),
        ({"health": 0, "hunger": 60, "thirst": 50}, FULL, "DRINK"),
        ({"health": 0, "hunger": 50, "thirst": 49}, FULL, "EAT"),
        ({"health": 0, "hunger": 49, "thirst": 49}, FULL, "REST"),
        ({"health": 0, "hunger": 100, "thirst": 100}, {}, "REST"),
    ],
)
def test_emergency_priority(scripted_state, needs, inventory, expected):
    state = scripted_state(["a"], [{"at": (0, 0), "inventory": inventory} | needs])
    assert decide(state, state.npcs[0]).type == expected


def test_scores_and_order_match_the_specification(scripted_state):
    person = {
        "at": (1, 0),
        "hunger": 30,
        "thirst": 10,
        "energy": 80,
        "traits": Traits(0, 0, 0, 40),
        "inventory": {"food": 1, "water": 1},
    }
    state = scripted_state(["fqas"], [person])
    actual = [(score, a.type, a.target_tile, a.resource) for score, a in candidates(state, state.npcs[0])]
    assert actual == [
        (160, "MOVE", tile(2, 0), "food"),
        (130, "MOVE", tile(3, 0), "water"),
        (110, "MOVE", tile(0, 0), "wood"),
        (105, "GATHER", tile(1, 0), "stone"),
        (90, "EAT", None, None),
        (60, "REST", None, None),
        (30, "DRINK", None, None),
        (0, "WAIT", None, None),
    ]


def test_ties_break_by_action_type_then_tile(scripted_state):
    state = scripted_state(["s.a"], [{"at": (1, 0), "hunger": 25, "thirst": 20, "energy": 50, "inventory": {"wood": 6, "stone": 2}}])
    best = candidates(state, state.npcs[0])[:3]
    assert [(score, a.type, a.target_tile) for score, a in best] == [(150, "MOVE", 0), (150, "MOVE", 2), (150, "REST", None)]


def test_no_gathering_beyond_the_reserve_or_the_cap(scripted_state):
    for inventory in (FULL, {"wood": 30}):
        state = scripted_state(["fqas"], [{"at": (0, 0), "inventory": inventory}])
        assert not {"MOVE", "GATHER"} & {a.type for _, a in candidates(state, state.npcs[0])}


@pytest.mark.parametrize("energy", [0, 1, 2, 3])
def test_candidates_are_legal_even_with_little_energy(scripted_state, energy):
    state = scripted_state(["fqas"], [{"at": (0, 0), "energy": energy, "inventory": {"food": 1}}])
    npc = state.npcs[0]
    assert all(rejection(state, npc, action) is None for _, action in candidates(state, npc))
