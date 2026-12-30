"""Checks that must hold after every tick, before the result is accepted."""
from .models import INVENTORY_CAP, RESOURCES, State


class InvariantError(RuntimeError):
    """The tick produced an impossible state and must be discarded."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise InvariantError(message)


def check_conservation(state: State) -> None:
    ledger, stock, held = state.ledger, state.world_stock(), state.inventory_totals()
    for r in RESOURCES:
        sources = ledger.initial_world_stock[r] + ledger.initial_inventory[r] + ledger.regen[r]
        sinks = stock[r] + held[r] + ledger.consumed[r] + ledger.construction[r]
        _require(sources == sinks, f"{r} not conserved at tick {state.tick}: {sources} != {sinks}")


def check_state(state: State) -> None:
    where = f"tick {state.tick}"
    world = state.world
    _require([n.id for n in state.npcs] == [f"npc-{i:03d}" for i in range(len(state.npcs))], f"NPC IDs at {where}")
    for npc in state.npcs:
        _require(world.is_land(npc.tile), f"{npc.id} is not on land at {where}")
        for name, value in npc.needs().items():
            _require(type(value) is int and 0 <= value <= 100, f"{npc.id} {name}={value!r} at {where}")
        _require(tuple(npc.inventory) == RESOURCES, f"{npc.id} inventory keys at {where}")
        _require(all(type(q) is int and q >= 0 for q in npc.inventory.values()), f"{npc.id} inventory at {where}")
        _require(sum(npc.inventory.values()) <= INVENTORY_CAP, f"{npc.id} exceeds inventory cap at {where}")
    _require(len(state.stocks) == len(world.cap), f"stock count at {where}")
    for tile, (stock, cap) in enumerate(zip(state.stocks, world.cap)):
        _require(type(stock) is int and 0 <= stock <= cap, f"tile {tile} stock={stock!r} at {where}")
    check_conservation(state)


def check_transition(previous: State, state: State, events: list) -> None:
    where = f"tick {state.tick}"
    _require(state.tick == previous.tick + 1, f"tick is not monotonic at {where}")
    _require(len(state.npcs) == len(previous.npcs), f"population changed at {where}")
    seqs = [event.core["seq"] for event in events]
    _require(seqs == list(range(previous.last_seq + 1, state.last_seq)), f"event sequence at {where}")
    actors = [e.core["actor_id"] for e in events if e.core["kind"] in ("action_completed", "action_rejected")]
    _require(sorted(actors) == [npc.id for npc in state.npcs], f"one intent per NPC violated at {where}")
