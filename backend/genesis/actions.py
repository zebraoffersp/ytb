"""Validation and effects of M1 actions. M2 adds BUILD_SHELTER, TRADE, GIFT and TALK."""
from .models import INVENTORY_CAP, Action, Npc, State

MOVE_ENERGY = 1
GATHER_ENERGY = 3
GATHER_AMOUNT = 2
INCAPACITATED_ACTIONS = ("DRINK", "EAT", "REST", "WAIT")
CONSUMES = {"EAT": "food", "DRINK": "water"}


class UnknownActionError(ValueError):
    """An action type this engine version does not implement; a programming error, not a game event."""


def clamp(value: int) -> int:
    return max(0, min(100, value))


def rejection(state: State, npc: Npc, action: Action) -> str | None:
    """Reason the action is illegal in the given state, or None if it is legal."""
    if action.type not in ("WAIT", "REST", "EAT", "DRINK", "MOVE", "GATHER"):
        raise UnknownActionError(action.type)
    if npc.health == 0 and action.type not in INCAPACITATED_ACTIONS:
        return "INCAPACITATED"
    if action.type in CONSUMES:
        return None if npc.inventory[CONSUMES[action.type]] > 0 else "INSUFFICIENT_RESOURCE"
    if action.type == "MOVE":
        if action.target_tile is None or not state.world.is_land(action.target_tile):
            return "INVALID_TARGET"
        if npc.energy < MOVE_ENERGY:
            return "ENERGY"
        if state.world.first_step(npc.tile, action.target_tile) is None:
            return "INVALID_TARGET"
    if action.type == "GATHER":
        if action.target_tile != npc.tile or action.resource is None:
            return "INVALID_TARGET"
        if state.world.resource[npc.tile] != action.resource:
            return "INVALID_TARGET"
        if npc.energy < GATHER_ENERGY:
            return "ENERGY"
        if sum(npc.inventory.values()) >= INVENTORY_CAP:
            return "INVENTORY_CAP"
        if state.stocks[npc.tile] == 0:
            return "CONFLICT"  # someone earlier in the resolution order took the last unit
    return None


def _delta(location: str, id_: str, resource: str, delta: int) -> dict:
    return {"location": location, "id": id_, "resource": resource, "delta": delta}


def apply(state: State, npc: Npc, action: Action) -> list[dict]:
    """Apply an action already checked with rejection(); return its resource deltas."""
    if action.type in CONSUMES:
        resource = CONSUMES[action.type]
        npc.inventory[resource] -= 1
        state.ledger.consumed[resource] += 1
        if action.type == "EAT":
            npc.hunger = clamp(npc.hunger - 35)
        else:
            npc.thirst = clamp(npc.thirst - 45)
        return [_delta("npc", npc.id, resource, -1), _delta("consumed", npc.id, resource, 1)]
    if action.type == "REST":
        npc.energy = clamp(npc.energy + 20)
        if npc.hunger < 70 and npc.thirst < 70:
            npc.health = clamp(npc.health + 4)
    elif action.type == "MOVE":
        npc.tile = state.world.first_step(npc.tile, action.target_tile)
        npc.energy -= MOVE_ENERGY
    elif action.type == "GATHER":
        amount = min(GATHER_AMOUNT, state.stocks[npc.tile], INVENTORY_CAP - sum(npc.inventory.values()))
        state.stocks[npc.tile] -= amount
        npc.inventory[action.resource] += amount
        npc.energy -= GATHER_ENERGY
        return [
            _delta("tile", str(npc.tile), action.resource, -amount),
            _delta("npc", npc.id, action.resource, amount),
        ]
    return []
