"""T08 trust and communities, T09 memory."""
import pytest

from genesis.canonical import GENESIS_HASH
from genesis.engine import step
from genesis.models import WAIT, Action, Memory
from genesis.social import MEMORY_CAP, communities, remember

TALK = Action("TALK", target_npc="npc-001")


def play(state, *intents):
    by_id = {npc.id: intent for npc, intent in zip(state.npcs, intents, strict=True)}
    return step(state, GENESIS_HASH, lambda _, npc: by_id[npc.id])


def pair(scripted_state, tick=0, **relations):
    state = scripted_state([".."], [{"at": (0, 0)}, {"at": (1, 0)}], tick=tick)
    names = {"ab": ("npc-000", "npc-001"), "ba": ("npc-001", "npc-000")}
    state.relations.update({names[k]: v for k, v in relations.items()})
    return state


def relation_events(result):
    return [e.core for e in result.events if e.core["kind"] == "relation_changed"]


def test_t08_talk_raises_trust_both_ways_with_its_cause(scripted_state):
    result = play(pair(scripted_state), TALK, WAIT)
    assert result.state.relations == {("npc-000", "npc-001"): 1, ("npc-001", "npc-000"): 1}
    talk = next(e.core for e in result.events if e.core["kind"] == "action_completed" and e.core["target_id"])
    assert [e["payload"] for e in relation_events(result)] == [
        {"old": 0, "new": 1, "cause_seq": talk["seq"], "reason": "talk"}
    ] * 2


def test_t08_trust_is_clamped_and_unchanged_trust_is_not_an_event(scripted_state):
    result = play(pair(scripted_state, ab=100, ba=99), TALK, WAIT)
    assert set(result.state.relations.values()) == {100}
    assert [(e["actor_id"], e["payload"]["new"]) for e in relation_events(result)] == [("npc-001", 100)]


@pytest.mark.parametrize(("previous_tick", "expected"), [(0, {5, -3}), (23, {5, -3}), (24, {4, -2}), (48, {4, -2})])
def test_t08_decay_only_at_the_start_of_later_days(scripted_state, previous_tick, expected):
    result = play(pair(scripted_state, tick=previous_tick, ab=5, ba=-3), WAIT, WAIT)
    assert set(result.state.relations.values()) == expected


def test_t08_decay_to_zero_drops_the_edge(scripted_state):
    result = play(pair(scripted_state, tick=24, ab=1), WAIT, WAIT)
    assert result.state.relations == {}
    assert [e["payload"] for e in relation_events(result)] == [{"old": 1, "new": 0, "cause_seq": None, "reason": "decay"}]


def test_talk_needs_an_active_trusted_neighbour(scripted_state):
    for overrides, reason in (({"health": 0}, "INVALID_TARGET"), ({"at": (2, 0)}, "INVALID_TARGET")):
        state = scripted_state(["..."], [{"at": (0, 0)}, {"at": (1, 0)} | overrides])
        assert [e.core["payload"]["reason"] for e in play(state, TALK, WAIT).events if e.core["kind"] == "action_rejected"] == [reason]


def mutual(*links, trust=10):
    return {edge: trust for a, b in links for edge in ((a, b), (b, a))}


def test_t08_communities():
    assert communities(mutual(("a", "b"))) == []
    assert communities(mutual(("c", "b"), ("b", "a"))) == [["a", "b", "c"]]
    assert communities(mutual(("a", "b"), ("b", "c"), trust=9)) == []
    one_way = mutual(("a", "b"), ("b", "c")) | {("c", "b"): 9}
    assert communities(one_way) == []
    two = mutual(("z", "y"), ("y", "x"), ("b", "a"), ("a", "d"))
    assert communities(two) == communities(dict(reversed(two.items()))) == [["a", "b", "d"], ["x", "y", "z"]]


def memory(seq, salience=1):
    return Memory(seq, seq, "talk", None, salience)


def test_t09_cap_drops_lowest_salience_then_oldest():
    full = [memory(seq, 5) for seq in range(1, 61)] + [memory(seq, 1) for seq in range(61, 65)]
    result = remember(full, [memory(65, 2)])
    assert len(result) == MEMORY_CAP
    assert 61 not in [m.seq for m in result] and result[-1].seq == 65
    important = [memory(seq, 5) for seq in range(1, 65)]
    assert remember(important, [memory(65, 1)]) == important
    assert [m.seq for m in remember(important, [memory(65, 5)])] == list(range(2, 66))


def test_t09_duplicate_source_event_is_remembered_once():
    assert remember([memory(1)], [memory(1), memory(2), memory(2)]) == [memory(1), memory(2)]


def test_t09_memories_in_play_are_capped_and_point_to_real_events(scripted_state):
    state, head, sources = pair(scripted_state), GENESIS_HASH, {}
    back = Action("TALK", target_npc="npc-000")
    for _ in range(35):  # two talks per tick; without food both would soon be incapacitated
        result = step(state, head, lambda _, npc: TALK if npc.id == "npc-000" else back)
        state, head = result.state, result.event_head_hash
        sources |= {e.core["seq"]: e.core for e in result.events}
    talks = [seq for seq, core in sources.items() if core["kind"] == "action_completed"]
    assert len(talks) == 70
    for npc, other in zip(state.npcs, ("npc-001", "npc-000")):
        assert [m.seq for m in npc.memories] == talks[-64:]
        for m in npc.memories:
            source = sources[m.seq]
            assert (source["tick"], source["payload"]["action"]["type"], m.other_id) == (m.tick, "TALK", other)


def test_rejection_is_remembered_by_the_actor_only(scripted_state):
    state = scripted_state(["..."], [{"at": (0, 0)}, {"at": (2, 0)}])
    a, b = play(state, TALK, WAIT).state.npcs
    assert [(m.kind, m.other_id, m.salience) for m in a.memories] == [("rejection", "npc-001", 2)]
    assert b.memories == []
