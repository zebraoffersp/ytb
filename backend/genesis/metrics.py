"""Observations derived from committed states and events; never fed back into the simulation."""
from collections import Counter

from .engine import TickResult
from .models import RESOURCES, State


def _spread(values: list[int]) -> dict[str, int]:
    ordered = sorted(values)
    return {"min": ordered[0], "median": ordered[len(ordered) // 2], "max": ordered[-1], "sum": sum(ordered)}


def state_metrics(state: State) -> dict:
    active = sum(npc.health > 0 for npc in state.npcs)
    return {
        "tick": state.tick,
        "alive": active,  # docs name; it means active (health > 0), nobody dies in V1
        "incapacitated": len(state.npcs) - active,
        "needs": {
            name: _spread([getattr(npc, name) for npc in state.npcs])
            for name in ("health", "hunger", "thirst", "energy")
        },
        "inventory": {r: _spread([npc.inventory[r] for npc in state.npcs]) for r in RESOURCES},
        "world_stock": state.world_stock(),
        "regen": dict(state.ledger.regen),
        "consumed": dict(state.ledger.consumed),
        "construction": dict(state.ledger.construction),
    }


def tick_metrics(result: TickResult) -> dict:
    completed: Counter[str] = Counter()
    rejected: Counter[str] = Counter()
    for event in result.events:
        payload = event.core["payload"]
        if event.core["kind"] == "action_completed":
            completed[payload["action"]["type"]] += 1
        elif event.core["kind"] == "action_rejected":
            rejected[f"{payload['action']['type']}:{payload['reason']}"] += 1
    return {
        **state_metrics(result.state),
        "action_counts": dict(sorted(completed.items())),
        "rejected_counts": dict(sorted(rejected.items())),
        "state_hash": result.state_hash,
        "event_head_hash": result.event_head_hash,
    }
