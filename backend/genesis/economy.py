"""Barter, gift and shelter rules (docs/03-ECONOMY-SOCIAL.md, ADR 0005)."""
from .models import INVENTORY_CAP, RESERVE, RESOURCES, Action, Npc, State

SHELTER_COST = {"wood": 6, "stone": 2}
SHELTER_ENERGY = 5
GIFT_NEEDS = {"food": "hunger", "water": "thirst"}
GIFT_NEED_LEVEL = 75


def neighbors(state: State, npc: Npc) -> list[Npc]:
    """Other NPCs within Manhattan distance 1, by ID."""
    return [other for other in state.npcs if other is not npc and state.distance(npc.tile, other.tile) <= 1]


def partner_rejection(state: State, npc: Npc, target: Npc | None) -> str | None:
    if target is None or target is npc or state.distance(npc.tile, target.tile) > 1:
        return "INVALID_TARGET"
    if state.trust(npc.id, target.id) < 0 or state.trust(target.id, npc.id) < 0:
        return "TRUST"
    return None


def _surplus_rejection(owner: Npc, resource: str) -> str | None:
    if owner.inventory[resource] == 0:
        return "INSUFFICIENT_RESOURCE"
    return None if owner.inventory[resource] > RESERVE[resource] else "RESERVE"


def trade_rejection(state: State, npc: Npc, action: Action) -> str | None:
    target = state.find(action.target_npc)
    if action.give not in RESOURCES or action.take not in RESOURCES or action.give == action.take:
        return "INVALID_TARGET"
    reason = (
        partner_rejection(state, npc, target)
        or _surplus_rejection(npc, action.give)
        or _surplus_rejection(target, action.take)
    )
    if reason:
        return reason
    # One unit each way leaves both totals unchanged, so the inventory cap cannot be exceeded.
    wanted = target.inventory[action.give] < RESERVE[action.give] and npc.inventory[action.take] < RESERVE[action.take]
    return None if wanted else "CONFLICT"


def gift_rejection(state: State, npc: Npc, action: Action) -> str | None:
    target = state.find(action.target_npc)
    if action.resource not in GIFT_NEEDS:
        return "INVALID_TARGET"
    reason = partner_rejection(state, npc, target) or _surplus_rejection(npc, action.resource)
    if reason:
        return reason
    if getattr(target, GIFT_NEEDS[action.resource]) < GIFT_NEED_LEVEL:
        return "CONFLICT"
    return "INVENTORY_CAP" if sum(target.inventory.values()) >= INVENTORY_CAP else None


def talk_rejection(state: State, npc: Npc, action: Action) -> str | None:
    target = state.find(action.target_npc)
    reason = partner_rejection(state, npc, target)
    if reason:
        return reason
    return "INVALID_TARGET" if target.health == 0 else None


def shelter_rejection(state: State, npc: Npc, action: Action) -> str | None:
    if action.target_tile != npc.tile:
        return "INVALID_TARGET"
    if npc.id in state.shelters or npc.tile in state.shelters.values():
        return "SHELTER_EXISTS"
    if any(npc.inventory[r] < amount for r, amount in SHELTER_COST.items()):
        return "INSUFFICIENT_RESOURCE"
    return "ENERGY" if npc.energy < SHELTER_ENERGY else None


def trade_options(state: State, npc: Npc) -> list[Action]:
    offers = [r for r in RESOURCES if npc.inventory[r] > RESERVE[r]]
    wants = [r for r in RESOURCES if npc.inventory[r] < RESERVE[r]]
    if not offers or not wants:
        return []
    options = [
        Action("TRADE", target_npc=other.id, give=give, take=take)
        for other in neighbors(state, npc)
        for give in offers
        for take in wants
    ]
    return [action for action in options if trade_rejection(state, npc, action) is None]


def gift_options(state: State, npc: Npc) -> list[Action]:
    offers = [r for r in GIFT_NEEDS if npc.inventory[r] > RESERVE[r]]
    if not offers:
        return []
    options = [Action("GIFT", target_npc=o.id, resource=r) for o in neighbors(state, npc) for r in offers]
    return [action for action in options if gift_rejection(state, npc, action) is None]


def talk_options(state: State, npc: Npc) -> list[Action]:
    options = [Action("TALK", target_npc=other.id) for other in neighbors(state, npc)]
    return [action for action in options if talk_rejection(state, npc, action) is None]
