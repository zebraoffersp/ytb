"""Water policies B and C of ADR 0013. They change one thing: which spring is the goal when a resident walks to water.

Everything else, including gathering where one stands, is taken from policy A (`genesis.policy`). Only integers are used.
"""
from genesis import policy
from genesis.models import Action, Npc, State

STEP_COST = 1  # units of stock given up for one step; not tuned
CROWD_COST = 2  # units one GATHER takes (GATHER_AMOUNT); not tuned
WATER = "water"


def heading_for(state: State, npc: Npc) -> dict[int, int]:
    """Spring -> number of other residents that can walk and whose last action was MOVE or GATHER for water there."""
    found: dict[int, int] = {}
    for other in state.npcs:
        last = other.last_action
        if last and other.id != npc.id and other.health > 0 and last.type in ("MOVE", "GATHER") and last.resource == WATER:
            found[last.target_tile] = found.get(last.target_tile, 0) + 1
    return found


def goal(state: State, npc: Npc, crowd_cost: int) -> int | None:
    """Spring with the greatest stock - steps - crowd_cost x others; ties: fewer steps, then the lowest index."""
    world, others = state.world, heading_for(state, npc) if crowd_cost else {}
    most = max((state.stocks[t] for t, r in world.resource_tiles if r == WATER), default=0)
    seen, layer, steps = {npc.tile}, [npc.tile], 0
    best, value = None, 0
    # Further away nothing can be worth more than `most - steps`, so the search may stop there.
    while layer and (best is None or most - STEP_COST * steps > value):
        for tile in sorted(layer):
            if world.resource[tile] == WATER and state.stocks[tile] > 0:
                worth = state.stocks[tile] - STEP_COST * steps - crowd_cost * others.get(tile, 0)
                if best is None or worth > value:
                    best, value = tile, worth
        following = []
        for tile in layer:
            for neighbor in world.neighbors[tile]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    following.append(neighbor)
        layer, steps = following, steps + 1
    return best


def _decide(state: State, npc: Npc, crowd_cost: int) -> Action:
    if action := policy.emergency(npc):
        return action
    options = policy.candidates(state, npc)
    for i, (score, action) in enumerate(options):
        if action.type == "MOVE" and action.resource == WATER:  # absent when standing on water: then policy A gathers here
            options[i] = (score, Action("MOVE", target_tile=goal(state, npc, crowd_cost), resource=WATER))
    return min(options, key=policy._order)[1]


def reserve(state: State, npc: Npc) -> Action:
    """Policy B."""
    return _decide(state, npc, 0)


def crowd(state: State, npc: Npc) -> Action:
    """Policy C."""
    return _decide(state, npc, CROWD_COST)
