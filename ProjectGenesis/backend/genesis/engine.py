"""Initial state and the ordered tick (docs/02-SIMULATION.md, Order per tick)."""
from collections.abc import Callable
from dataclasses import dataclass
from random import Random

from . import policy, social
from .actions import apply, clamp, rejection
from .canonical import digest
from .config import ConfigError, RunConfig
from .events import Event, EventLog
from .invariants import check_state, check_transition
from .models import RESOURCES, WAIT, Action, Ledger, Npc, State, Traits
from .world import generate_world

TICKS_PER_DAY = 24
Policy = Callable[[State, Npc], Action]


@dataclass(frozen=True, slots=True)
class TickResult:
    state: State
    events: list[Event]
    state_hash: str
    event_head_hash: str


def initial_state(config: RunConfig) -> State:
    """Tick 0. Draw order is part of the engine contract: terrain, spawns, then traits by NPC ID."""
    if config.mode != "rule":
        raise ConfigError("hybrid mode is not implemented before M3")
    rng = Random(config.seed)
    world = generate_world(rng, config.scenario)
    spawns = [i for i in range(len(world.terrain)) if world.is_land(i) and world.terrain[i] != "spring"]
    rng.shuffle(spawns)
    npcs = [
        Npc(
            id=f"npc-{i:03d}",
            name=f"Resident {i:03d}",
            tile=spawns[i],
            traits=Traits(
                ambition=rng.randrange(101),
                kindness=rng.randrange(101),
                risk=rng.randrange(101),
                diligence=rng.randrange(101),
            ),
            health=100,
            hunger=20,
            thirst=20,
            energy=90,
            inventory={"food": 3, "water": 3, "wood": 2, "stone": 0},
        )
        for i in range(config.population)
    ]
    zero = dict.fromkeys(RESOURCES, 0)
    ledger = Ledger(dict(zero), dict(zero), dict(zero), dict(zero), dict(zero))
    state = State(config.config_hash, 0, world, world.initial_stocks(), npcs, ledger, 0)
    ledger.initial_world_stock = state.world_stock()
    ledger.initial_inventory = state.inventory_totals()
    check_state(state)
    return state


def state_hash(state: State) -> str:
    return digest(state.to_canonical())


def _is_new_day(tick: int) -> bool:
    """Hour 0 of every day except the first."""
    return tick != 1 and (tick - 1) % TICKS_PER_DAY == 0


def _regenerate(state: State, log: EventLog) -> None:
    if not _is_new_day(state.tick):
        return
    for tile, resource in state.world.resource_tiles:
        before = state.stocks[tile]
        after = min(state.world.cap[tile], before + state.world.regen[tile])
        if after != before:
            state.stocks[tile] = after
            state.ledger.regen[resource] += after - before
            payload = {"tile": tile, "resource": resource, "before": before, "after": after, "delta": after - before}
            log.emit("resource_regenerated", payload)


def _metabolize(state: State, log: EventLog) -> None:
    changes = []
    for npc in state.npcs:
        before = npc.needs()
        npc.hunger = clamp(npc.hunger + 4)
        npc.thirst = clamp(npc.thirst + 5)
        npc.energy = clamp(npc.energy - 2)
        # "health -3 each": hunger and thirst damage add up.
        damage = 3 * (npc.hunger >= 90) + 3 * (npc.thirst >= 90)
        npc.health = clamp(npc.health - damage)
        changes.append({"npc_id": npc.id, "before": before, "after": npc.needs()})
    log.emit("metabolism_changed", {"changes": changes})


def _resolve(state: State, npc: Npc, intent: Action, log: EventLog) -> None:
    reason = rejection(state, npc, intent)
    if reason is not None:
        npc.last_action = WAIT
        log.emit("action_rejected", {"action": intent.to_dict(), "reason": reason}, npc.id, intent.target_npc)
        return
    size = state.world.size
    needs_before, tile_before = npc.needs(), npc.tile
    deltas = apply(state, npc, intent)
    npc.last_action = intent
    payload = {
        "action": intent.to_dict(),
        "resource_deltas": deltas,
        "needs_before": needs_before,
        "needs_after": npc.needs(),
        "position_before": [tile_before % size, tile_before // size],
        "position_after": [npc.tile % size, npc.tile // size],
    }
    log.emit("action_completed", payload, npc.id, intent.target_npc)
    action_seq = log.last_seq
    if intent.type == "TRADE":
        details = {"action_seq": action_seq, "give": intent.give, "take": intent.take, "quantity": 1}
        log.emit("trade_completed", details, npc.id, intent.target_npc)
    elif intent.type == "GIFT":
        details = {"action_seq": action_seq, "resource": intent.resource, "quantity": 1}
        log.emit("gift_completed", details, npc.id, intent.target_npc)
    elif intent.type == "BUILD_SHELTER":
        log.emit("shelter_built", {"action_seq": action_seq, "tile": npc.tile}, npc.id)


def step(previous: State, event_head_hash: str, decide: Policy = policy.decide) -> TickResult:
    """Compute the next tick. `previous` is never modified, so a failed tick can simply be dropped."""
    state = previous.copy()
    state.tick += 1
    log = EventLog(state.tick, previous.last_seq, event_head_hash)
    _regenerate(state, log)
    _metabolize(state, log)
    # Nothing changes while intents are collected, so every NPC sees the same snapshot.
    intents = [decide(state, npc) for npc in state.npcs]
    count = len(state.npcs)
    for offset in range(count):
        index = (state.tick - 1 + offset) % count
        _resolve(state, state.npcs[index], intents[index], log)
    social.update_trust(state, log)
    if _is_new_day(state.tick):
        social.decay_trust(state, log)
    social.update_memories(state, log)
    state.last_seq = log.last_seq + 1  # the tick_state event below is part of the hashed state
    check_state(state)
    check_transition(previous, state, log.events)
    final_hash = state_hash(state)
    log.emit("tick_state", {"state_hash": final_hash})
    return TickResult(state, log.events, final_hash, log.head_hash)
