"""Per-tick observations derived from committed states and events; never fed back into the simulation."""
from collections import Counter

from .engine import TickResult
from .models import RESOURCES, State
from .social import communities

CUMULATIVE = ("trade_count", "trade_rejected_count", "gift_count", "talk_count", "shelter_count")


def _spread(values: list[int]) -> dict[str, int]:
    ordered = sorted(values)
    return {"min": ordered[0], "median": ordered[len(ordered) // 2], "max": ordered[-1], "sum": sum(ordered)}


def _state_metrics(state: State) -> dict:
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
        "total_inventory": state.inventory_totals(),
        "world_stock": state.world_stock(),
        "regen": dict(state.ledger.regen),
        "consumed": dict(state.ledger.consumed),
        "construction": dict(state.ledger.construction),
        "community_count": len(communities(state.relations)),
    }


def initial_metrics(state: State) -> dict:
    return _state_metrics(state) | dict.fromkeys(CUMULATIVE, 0) | {"action_counts": {}, "rejected_counts": {}}


def tick_metrics(result: TickResult, previous: dict) -> dict:
    """Counters named *_count accumulate over the run; action_counts and rejected_counts are for this tick."""
    completed: Counter[str] = Counter()
    rejected: Counter[str] = Counter()
    for event in result.events:
        payload = event.core["payload"]
        if event.core["kind"] == "action_completed":
            completed[payload["action"]["type"]] += 1
        elif event.core["kind"] == "action_rejected":
            rejected[f"{payload['action']['type']}:{payload['reason']}"] += 1
    return _state_metrics(result.state) | {
        "trade_count": previous["trade_count"] + completed["TRADE"],
        "trade_rejected_count": previous["trade_rejected_count"]
        + sum(n for key, n in rejected.items() if key.startswith("TRADE:")),
        "gift_count": previous["gift_count"] + completed["GIFT"],
        "talk_count": previous["talk_count"] + completed["TALK"],
        "shelter_count": previous["shelter_count"] + completed["BUILD_SHELTER"],
        "action_counts": dict(sorted(completed.items())),
        "rejected_counts": dict(sorted(rejected.items())),
    }
