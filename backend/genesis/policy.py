"""Utility AI: emergency rules first, then the highest scoring legal candidate."""
from . import economy
from .actions import GATHER_ENERGY, MOVE_ENERGY
from .models import INVENTORY_CAP, RESERVE, WAIT, Action, Npc, State

EAT = Action("EAT")
DRINK = Action("DRINK")
REST = Action("REST")


def emergency(npc: Npc) -> Action | None:
    has_food, has_water = npc.inventory["food"] > 0, npc.inventory["water"] > 0
    if npc.hunger >= 75 and has_food:
        return EAT
    if npc.thirst >= 75 and has_water:
        return DRINK
    if npc.energy <= 15:
        return REST
    if npc.health == 0:
        if npc.thirst >= 50 and has_water:
            return DRINK
        if npc.hunger >= 50 and has_food:
            return EAT
        return REST
    return None


def _resource_goals(npc: Npc) -> dict[str, int]:
    """Score of obtaining each resource that is below its reserve."""
    scores = {
        "food": 100 + 2 * npc.hunger,
        "water": 110 + 2 * npc.thirst,
        "wood": 70 + npc.traits.diligence,
        "stone": 65 + npc.traits.diligence,
    }
    return {resource: score for resource, score in scores.items() if npc.inventory[resource] < RESERVE[resource]}


def candidates(state: State, npc: Npc) -> list[tuple[int, Action]]:
    """Legal non-emergency intents, best first. The order is total, so there are no random ties."""
    options = [(0, WAIT), (3 * (100 - npc.energy), REST)]
    if npc.inventory["food"] > 0:
        options.append((3 * npc.hunger, EAT))
    if npc.inventory["water"] > 0:
        options.append((3 * npc.thirst, DRINK))
    if sum(npc.inventory.values()) < INVENTORY_CAP:
        goals = _resource_goals(npc)
        for resource, tile in state.world.nearest_stocked(npc.tile, set(goals), state.stocks).items():
            if tile == npc.tile:
                if npc.energy >= GATHER_ENERGY:
                    options.append((goals[resource], Action("GATHER", target_tile=tile, resource=resource)))
            elif npc.energy >= MOVE_ENERGY:
                options.append((goals[resource], Action("MOVE", target_tile=tile, resource=resource)))
    build = Action("BUILD_SHELTER", target_tile=npc.tile)
    if economy.shelter_rejection(state, npc, build) is None:
        options.append((100 + npc.traits.ambition, build))
    options += [(80 + npc.traits.ambition, action) for action in economy.trade_options(state, npc)]
    options += [(60 + npc.traits.kindness, action) for action in economy.gift_options(state, npc)]
    options += [(25 + npc.traits.kindness // 2, action) for action in economy.talk_options(state, npc)]
    return sorted(options, key=_order)


def _order(option: tuple[int, Action]) -> tuple:
    score, action = option
    tile = -1 if action.target_tile is None else action.target_tile
    return (-score, action.type, tile, action.target_npc or "", action.resource or "", action.give or "", action.take or "")


def decide(state: State, npc: Npc) -> Action:
    return emergency(npc) or candidates(state, npc)[0][1]
