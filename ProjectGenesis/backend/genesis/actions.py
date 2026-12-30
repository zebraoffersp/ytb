"""Validation and effects of every action."""
from . import economy
from .models import INVENTORY_CAP, Action, Npc, State

MOVE_ENERGY = 1
GATHER_ENERGY = 3
GATHER_AMOUNT = 2
INCAPACITATED_ACTIONS = ("DRINK", "EAT", "REST", "WAIT")
CONSUMES = {"EAT": "food", "DRINK": "water"}
SHELTER_REST_BONUS = 5
SOCIAL_AND_BUILDING = {
    "TRADE": economy.trade_rejection,
    "GIFT": economy.gift_rejection,
    "TALK": economy.talk_rejection,
    "BUILD_SHELTER": economy.shelter_rejection,
}
BASIC = ("WAIT", "REST", "EAT", "DRINK", "MOVE", "GATHER")


class UnknownActionError(ValueError):
    """An action type this engine version does not implement; a programming error, not a game event."""


def clamp(value: int) -> int:
    return max(0, min(100, value))


def rejection(state: State, npc: Npc, action: Action) -> str | None:
    """Reason the action is illegal in the given state, or None if it is legal."""
    if action.type not in BASIC and action.type not in SOCIAL_AND_BUILDING:
        raise UnknownActionError(action.type)
    if npc.health == 0 and action.type not in INCAPACITATED_ACTIONS:
        return "INCAPACITATED"
    if action.type in SOCIAL_AND_BUILDING:
        return SOCIAL_AND_BUILDING[action.type](state, npc, action)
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


def _transfer(giver: Npc, receiver: Npc, resource: str) -> list[dict]:
    giver.inventory[resource] -= 1
    receiver.inventory[resource] += 1
    return [_delta("npc", giver.id, resource, -1), _delta("npc", receiver.id, resource, 1)]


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
        at_home = state.shelters.get(npc.id) == npc.tile
        npc.energy = clamp(npc.energy + 20 + (SHELTER_REST_BONUS if at_home else 0))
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
    elif action.type == "TRADE":
        target = state.find(action.target_npc)
        return _transfer(npc, target, action.give) + _transfer(target, npc, action.take)
    elif action.type == "GIFT":
        return _transfer(npc, state.find(action.target_npc), action.resource)
    elif action.type == "BUILD_SHELTER":
        deltas = []
        for resource, amount in economy.SHELTER_COST.items():
            npc.inventory[resource] -= amount
            state.ledger.construction[resource] += amount
            deltas += [_delta("npc", npc.id, resource, -amount), _delta("construction", npc.id, resource, amount)]
        npc.energy -= economy.SHELTER_ENERGY
        state.shelters[npc.id] = npc.tile
        return deltas
    return []
