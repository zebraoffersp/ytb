"""Directed trust, bounded memory and derived communities (docs/03-ECONOMY-SOCIAL.md)."""
from .events import EventLog
from .models import Memory, State

TRUST_LIMIT = 100
MEMORY_CAP = 64
COMMUNITY_TRUST = 10
COMMUNITY_SIZE = 3
# action type -> (reason, actor -> target, target -> actor)
TRUST_CHANGES = {"TALK": ("talk", 1, 1), "TRADE": ("trade", 2, 2), "GIFT": ("gift", 1, 5)}
SALIENCE = {"trade": 5, "gift": 7, "talk": 1, "shelter": 8, "rejection": 2}


def memory_kind(core: dict) -> str | None:
    """Which kind of memory an event creates, if any."""
    kind = core["kind"]
    if kind == "action_completed":
        return "talk" if core["payload"]["action"]["type"] == "TALK" else None
    return {
        "trade_completed": "trade",
        "gift_completed": "gift",
        "shelter_built": "shelter",
        "action_rejected": "rejection",
    }.get(kind)


def _set_trust(state: State, log: EventLog, pair: tuple[str, str], new: int, cause: int | None, reason: str) -> None:
    old = state.relations.get(pair, 0)
    new = max(-TRUST_LIMIT, min(TRUST_LIMIT, new))
    if new == old:
        return
    if new == 0:
        del state.relations[pair]
    else:
        state.relations[pair] = new
    log.emit("relation_changed", {"old": old, "new": new, "cause_seq": cause, "reason": reason}, *pair)


def update_trust(state: State, log: EventLog) -> None:
    for event in list(log.events):
        core = event.core
        if core["kind"] != "action_completed" or core["payload"]["action"]["type"] not in TRUST_CHANGES:
            continue
        reason, forward, backward = TRUST_CHANGES[core["payload"]["action"]["type"]]
        actor, target = core["actor_id"], core["target_id"]
        for pair, delta in (((actor, target), forward), ((target, actor), backward)):
            _set_trust(state, log, pair, state.trust(*pair) + delta, core["seq"], reason)


def decay_trust(state: State, log: EventLog) -> None:
    for pair in sorted(state.relations):
        old = state.relations[pair]
        _set_trust(state, log, pair, old - 1 if old > 0 else old + 1, None, "decay")


def remember(memories: list[Memory], new: list[Memory]) -> list[Memory]:
    """Add records once per event, then drop lowest salience first and oldest first until within the cap."""
    known = {memory.seq for memory in memories}
    result = list(memories)
    for memory in new:
        if memory.seq not in known:
            known.add(memory.seq)
            result.append(memory)
    result.sort(key=lambda m: m.seq)
    while len(result) > MEMORY_CAP:
        result.remove(min(result, key=lambda m: (m.salience, m.seq)))
    return result


def update_memories(state: State, log: EventLog) -> None:
    fresh: dict[str, list[Memory]] = {}
    for event in log.events:
        core = event.core
        kind = memory_kind(core)
        if kind is None:
            continue
        actor, target = core["actor_id"], core["target_id"]
        owners = [(actor, target)] if kind in ("rejection", "shelter") else [(actor, target), (target, actor)]
        for owner, other in owners:
            fresh.setdefault(owner, []).append(Memory(core["seq"], core["tick"], kind, other, SALIENCE[kind]))
    for npc in state.npcs:
        if npc.id not in fresh:
            continue
        before = {memory.seq for memory in npc.memories}
        npc.memories = remember(npc.memories, fresh[npc.id])
        after = {memory.seq for memory in npc.memories}
        if after != before:
            log.emit("memory_changed", {"added": sorted(after - before), "evicted": sorted(before - after)}, npc.id)


def communities(relations: dict[tuple[str, str], int]) -> list[list[str]]:
    """Connected components (3 or more members) where both directions have trust >= 10. Never fed back."""
    links: dict[str, set[str]] = {}
    for (a, b), trust in relations.items():
        if trust >= COMMUNITY_TRUST and relations.get((b, a), 0) >= COMMUNITY_TRUST:
            links.setdefault(a, set()).add(b)
    groups, seen = [], set()
    for start in sorted(links):
        if start in seen:
            continue
        group, stack = {start}, [start]
        while stack:
            for other in links[stack.pop()] - group:
                group.add(other)
                stack.append(other)
        seen |= group
        if len(group) >= COMMUNITY_SIZE:
            groups.append(sorted(group))
    return groups
