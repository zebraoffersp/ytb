"""T02 metabolism and regeneration, T03 conflicts, T05 needs and recovery."""
import pytest
from conftest import tile

from genesis.actions import UnknownActionError, rejection
from genesis.canonical import GENESIS_HASH
from genesis.engine import state_hash, step
from genesis.models import WAIT, Action

EAT, DRINK, REST = Action("EAT"), Action("DRINK"), Action("REST")


def play(state, *intents):
    """One tick with scripted intents, in NPC order."""
    by_id = {npc.id: intent for npc, intent in zip(state.npcs, intents, strict=True)}
    return step(state, GENESIS_HASH, lambda _, npc: by_id[npc.id])


def kinds(result):
    return [event.core["kind"] for event in result.events]


def rejected(result):
    return {e.core["actor_id"]: e.core["payload"]["reason"] for e in result.events if e.core["kind"] == "action_rejected"}


ALL_RESOURCES = "fqas"
START = [20, 20, 12, 40]


@pytest.mark.parametrize(("previous_tick", "regenerates"), [(0, False), (1, False), (23, False), (24, True), (25, False), (48, True)])
def test_t02_regeneration_only_at_the_start_of_later_days(scripted_state, previous_tick, regenerates):
    result = play(scripted_state([ALL_RESOURCES], [{"at": (0, 0)}], tick=previous_tick), WAIT)
    expected = [22, 21, 16, 60] if regenerates else START
    assert result.state.stocks[:4] == expected
    assert kinds(result).count("resource_regenerated") == (4 if regenerates else 0)


def test_t02_regeneration_is_capped_and_logs_the_real_amount(scripted_state):
    state = scripted_state([ALL_RESOURCES], [{"at": (0, 0)}], tick=24, stocks={0: 39, 1: 40, 2: 22, 3: 79})
    result = play(state, WAIT)
    assert result.state.stocks[:4] == [40, 40, 24, 80]
    assert result.state.ledger.regen == {"food": 2, "water": 1, "wood": 1, "stone": 0}
    assert kinds(result).count("resource_regenerated") == 3


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ((100, 20, 20, 90), (100, 24, 25, 88)),
        ((100, 85, 20, 90), (100, 89, 25, 88)),
        ((100, 86, 20, 90), (97, 90, 25, 88)),
        ((100, 20, 85, 90), (97, 24, 90, 88)),
        ((100, 99, 99, 1), (94, 100, 100, 0)),
        ((2, 100, 100, 0), (0, 100, 100, 0)),
    ],
)
def test_t02_metabolism(scripted_state, before, after):
    names = ("health", "hunger", "thirst", "energy")
    result = play(scripted_state(["."], [{"at": (0, 0)} | dict(zip(names, before))]), WAIT)
    npc = result.state.npcs[0]
    assert tuple(getattr(npc, name) for name in names) == after


@pytest.mark.parametrize(("previous_tick", "winner", "loser"), [(0, "npc-000", "npc-001"), (1, "npc-001", "npc-000")])
def test_t03_last_unit_goes_to_the_rotating_first_actor(scripted_state, previous_tick, winner, loser):
    state = scripted_state(["f"], [{"at": (0, 0)}, {"at": (0, 0)}], tick=previous_tick, stocks={0: 1})
    gather = Action("GATHER", target_tile=0, resource="wood")
    result = play(state, gather, gather)
    people = {npc.id: npc for npc in result.state.npcs}
    assert people[winner].inventory["wood"] == 1
    assert people[loser].inventory["wood"] == 0
    assert people[loser].last_action == WAIT
    assert people[loser].energy == 98  # metabolism only; a rejected action costs nothing
    assert rejected(result) == {loser: "CONFLICT"}
    assert result.state.stocks[0] == 0


def test_t05_eat_and_drink(scripted_state):
    people = [
        {"at": (0, 0), "hunger": 50, "thirst": 50, "inventory": {"food": 1, "water": 1}},
        {"at": (0, 0), "hunger": 0, "thirst": 0, "inventory": {"food": 1, "water": 1}},
    ]
    result = play(scripted_state(["."], people), EAT, EAT)
    assert [npc.hunger for npc in result.state.npcs] == [19, 0]
    result = play(result.state, DRINK, DRINK)
    assert [npc.thirst for npc in result.state.npcs] == [15, 0]
    assert result.state.ledger.consumed == {"food": 2, "water": 2, "wood": 0, "stone": 0}
    assert set(rejected(play(result.state, EAT, DRINK)).values()) == {"INSUFFICIENT_RESOURCE"}


@pytest.mark.parametrize(
    ("hunger", "thirst", "health_after"),
    [(65, 64, 54), (66, 0, 50), (0, 65, 50)],  # after metabolism: 69/69 heals, 70 does not
)
def test_t05_rest_heals_only_below_70(scripted_state, hunger, thirst, health_after):
    state = scripted_state(["."], [{"at": (0, 0), "health": 50, "hunger": hunger, "thirst": thirst, "energy": 40}])
    npc = play(state, REST).state.npcs[0]
    assert (npc.health, npc.energy) == (health_after, 58)


def test_t05_incapacitated_npc_recovers_by_the_default_policy(scripted_state):
    person = {"at": (0, 0), "health": 0, "hunger": 60, "thirst": 60, "energy": 50, "inventory": {"food": 1, "water": 1}}
    state, head, actions = scripted_state(["."], [person]), GENESIS_HASH, []
    for _ in range(3):
        result = step(state, head)
        state, head = result.state, result.event_head_hash
        actions.append(state.npcs[0].last_action.type)
    assert actions == ["DRINK", "EAT", "REST"]
    assert state.npcs[0].health == 4


def test_t05_incapacitated_npc_cannot_move_or_gather(scripted_state):
    person = {"at": (0, 0), "health": 0}
    state = scripted_state(["f."], [person, person])
    result = play(state, Action("MOVE", target_tile=1), Action("GATHER", target_tile=0, resource="wood"))
    assert set(rejected(result).values()) == {"INCAPACITATED"}


def test_gather_respects_stock_and_inventory_cap(scripted_state):
    people = [{"at": (0, 0), "inventory": {"stone": n}} for n in (0, 29, 30)]
    gather = Action("GATHER", target_tile=0, resource="wood")
    result = play(scripted_state(["f"], people), gather, gather, gather)
    assert [npc.inventory["wood"] for npc in result.state.npcs] == [2, 1, 0]
    assert rejected(result) == {"npc-002": "INVENTORY_CAP"}
    assert result.state.stocks[0] == 17


@pytest.mark.parametrize(
    ("action", "energy", "reason"),
    [
        (Action("MOVE", target_tile=tile(1, 0)), 100, None),
        (Action("MOVE", target_tile=tile(1, 0)), 0, "ENERGY"),
        (Action("MOVE", target_tile=tile(0, 0)), 100, "INVALID_TARGET"),
        (Action("MOVE", target_tile=tile(2, 0)), 100, "INVALID_TARGET"),  # water
        (Action("MOVE", target_tile=tile(3, 0)), 100, "INVALID_TARGET"),  # land, unreachable
        (Action("MOVE", target_tile=-1), 100, "INVALID_TARGET"),
        (Action("MOVE", target_tile=4096), 100, "INVALID_TARGET"),
        (Action("MOVE"), 100, "INVALID_TARGET"),
        (Action("GATHER", target_tile=0, resource="wood"), 2, "ENERGY"),
        (Action("GATHER", target_tile=0, resource="food"), 100, "INVALID_TARGET"),
        (Action("GATHER", target_tile=tile(1, 0), resource="wood"), 100, "INVALID_TARGET"),
        (Action("GATHER", target_tile=0), 100, "INVALID_TARGET"),
    ],
)
def test_action_validation(scripted_state, action, energy, reason):
    state = scripted_state(["f.~."], [{"at": (0, 0), "energy": energy}])
    assert rejection(state, state.npcs[0], action) == reason


def test_actions_of_later_milestones_are_errors_not_events(scripted_state):
    state = scripted_state(["."], [{"at": (0, 0)}])
    with pytest.raises(UnknownActionError):
        play(state, Action("BUILD_SHELTER", target_tile=0))


def test_step_never_modifies_the_previous_state(scripted_state):
    state = scripted_state(["f"], [{"at": (0, 0)}], tick=24)
    before = state_hash(state)
    play(state, Action("GATHER", target_tile=0, resource="wood"))
    assert state_hash(state) == before
