"""Behavioural statistics of a whole run, computed from committed events and the final state."""
import math
from collections import Counter
from collections.abc import Iterable

from .models import RESOURCES, State
from .social import communities


def gini(values: list[int]) -> float:
    """0 = everyone holds the same, towards 1 = one holds everything."""
    ordered, total = sorted(values), sum(values)
    if total == 0:
        return 0.0
    weighted = sum((2 * i - len(ordered) - 1) * v for i, v in enumerate(ordered, start=1))
    return round(weighted / (len(ordered) * total), 4)


def diversity(counts: Counter) -> float:
    """Shannon entropy of action types in bits."""
    total = sum(counts.values())
    return round(-sum(n / total * math.log2(n / total) for n in counts.values()), 4) if total else 0.0


def _spread(values: list) -> dict:
    ordered = sorted(values)
    return {"min": ordered[0], "median": ordered[len(ordered) // 2], "max": ordered[-1]}


def summarize(state: State, cores: Iterable[dict]) -> dict:
    ids = [npc.id for npc in state.npcs]
    completed, rejected = Counter(), Counter()
    per_npc_actions = {i: Counter() for i in ids}
    per_npc_events = {i: Counter() for i in ids}
    partners: dict[str, set] = {i: set() for i in ids}
    lowest_health = {i: 100 for i in ids}
    helped = Counter()
    for core in cores:
        kind, payload = core["kind"], core["payload"]
        if kind == "metabolism_changed":
            for change in payload["changes"]:
                lowest_health[change["npc_id"]] = min(lowest_health[change["npc_id"]], change["after"]["health"])
            continue
        if kind == "action_completed":
            completed[payload["action"]["type"]] += 1
            per_npc_actions[core["actor_id"]][payload["action"]["type"]] += 1
        elif kind == "action_rejected":
            rejected[f"{payload['action']['type']}:{payload['reason']}"] += 1
        elif kind == "gift_completed":
            helped[core["actor_id"]] += 1
        if kind in ("trade_completed", "gift_completed") or (
            kind == "action_completed" and payload["action"]["type"] == "TALK"
        ):
            partners[core["actor_id"]].add(core["target_id"])
            partners[core["target_id"]].add(core["actor_id"])
        for npc_id in {core["actor_id"], core["target_id"]} & per_npc_events.keys():
            per_npc_events[npc_id][kind] += 1
    trust = Counter(state.relations.values())
    groups = communities(state.relations)
    holdings = [sum(npc.inventory.values()) for npc in state.npcs]
    return {
        "tick": state.tick,
        "trades": {
            "completed": completed["TRADE"],
            "rejected": {k: v for k, v in sorted(rejected.items()) if k.startswith("TRADE:")},
        },
        "shelters_built": completed["BUILD_SHELTER"],
        "gifts": {"completed": completed["GIFT"], "givers": len(helped)},
        "talks": completed["TALK"],
        "actions_completed": dict(sorted(completed.items())),
        "actions_rejected": dict(sorted(rejected.items())),
        "holdings": {
            "note": "units held; not money. Shelters are counted separately.",
            "per_resource": {r: _spread([npc.inventory[r] for npc in state.npcs]) for r in RESOURCES},
            "total_units": _spread(holdings),
            "gini_total_units": gini(holdings),
            "shelter_owners": len(state.shelters),
        },
        "trust": {
            "directed_edges": len(state.relations),
            "possible_edges": len(ids) * (len(ids) - 1),
            "histogram": {str(k): trust[k] for k in sorted(trust)},
        },
        "communities": {
            "definition": "3+ NPCs connected by mutual trust >= 10",
            "count": len(groups),
            "groups": groups,
        },
        "action_diversity_bits": {
            "all": diversity(completed),
            "per_npc": _spread([diversity(per_npc_actions[i]) for i in ids]),
        },
        "characters": {
            i: {
                "events": dict(sorted(per_npc_events[i].items())),
                "actions": dict(sorted(per_npc_actions[i].items())),
                "social_partners": len(partners[i]),
                "lowest_health": lowest_health[i],
            }
            for i in ids
        },
    }
