"""Read-only, fully described events for Story Discovery (ADR 0005, items 11 to 13)."""
from collections.abc import Iterable, Iterator
from itertools import groupby

from .reducer import Projection

DEDICATED = ("trade_completed", "gift_completed", "shelter_built")


def _person(projection: Projection, npc_id: str) -> dict:
    npc = projection.people[npc_id]
    return {
        "position": [npc["x"], npc["y"]],
        "needs": {k: npc[k] for k in ("health", "hunger", "thirst", "energy")},
        "inventory": dict(npc["inventory"]),
    }


def _snapshot(projection: Projection, core: dict) -> dict | None:
    kind, payload = core["kind"], core["payload"]
    people = [npc_id for npc_id in (core["actor_id"], core["target_id"]) if npc_id in projection.people]
    if kind in ("action_completed", "action_rejected"):
        return {npc_id: _person(projection, npc_id) for npc_id in people}
    if kind == "relation_changed":
        return {"trust": projection.trust.get((core["actor_id"], core["target_id"]), 0)}
    if kind == "memory_changed":
        return {"memory_seqs": [m["seq"] for m in projection.people[core["actor_id"]]["memories"]]}
    if kind == "metabolism_changed":
        return {c["npc_id"]: {"needs": _person(projection, c["npc_id"])["needs"]} for c in payload["changes"]}
    if kind == "resource_regenerated":
        return {"stock": projection.state["tiles"][payload["tile"]]["stock"]}
    return None


def _location(projection: Projection, core: dict) -> list[int] | None:
    if core["kind"] == "resource_regenerated":
        size = projection.state["width"]
        return [core["payload"]["tile"] % size, core["payload"]["tile"] // size]
    if core["actor_id"] in projection.people and core["kind"] != "relation_changed":
        npc = projection.people[core["actor_id"]]
        return [npc["x"], npc["y"]]
    return None


def _resource_changes(core: dict) -> list[dict]:
    payload = core["payload"]
    if core["kind"] == "resource_regenerated":
        return [{"location": "tile", "id": str(payload["tile"]), "resource": payload["resource"], "delta": payload["delta"]}]
    return payload.get("resource_deltas", [])


def _tick_view(run_id: str, projection: Projection, cores: list[dict]) -> list[dict]:
    views: dict[int, dict] = {}
    taken_from: dict[str, list[int]] = {}  # tile -> gathers so far in this tick
    for core in cores:
        kind, payload, seq = core["kind"], core["payload"], core["seq"]
        before, location = _snapshot(projection, core), _location(projection, core)
        projection.apply(core)
        view = {
            "event_id": f"{run_id}:{seq}",
            "seq": seq,
            "tick": core["tick"],
            "kind": kind,
            "actor_id": core["actor_id"],
            "target_id": core["target_id"],
            "action": payload.get("action"),
            "reason": payload.get("reason"),
            "location": location,
            "before": before,
            "after": _snapshot(projection, core),
            "resource_changes": _resource_changes(core),
            "relationship_changes": [],
            "related_events": [],
            "duplicates_seq": None,
        }
        related = view["related_events"]
        if kind in DEDICATED:
            source = views[payload["action_seq"]]
            for field in ("action", "location", "before", "after", "resource_changes", "relationship_changes"):
                view[field] = source[field]
            view["duplicates_seq"] = source["seq"]
            related.append({"seq": source["seq"], "basis": "action_seq"})
        elif kind == "relation_changed":
            change = {"from_id": core["actor_id"], "to_id": core["target_id"], "old": payload["old"], "new": payload["new"]}
            view["relationship_changes"] = [change]
            if payload["cause_seq"] is not None:
                cause = views[payload["cause_seq"]]
                cause["relationship_changes"].append(change)
                view["action"], view["location"] = cause["action"], cause["location"]
                view["duplicates_seq"] = cause["seq"]
                related.append({"seq": cause["seq"], "basis": "cause_seq"})
        elif kind == "memory_changed":
            related += [{"seq": s, "basis": "memory_added"} for s in payload["added"]]
            related += [{"seq": s, "basis": "memory_evicted"} for s in payload["evicted"]]
        elif kind == "action_completed" and payload["action"]["type"] == "GATHER":
            taken_from.setdefault(str(payload["action"]["target_tile"]), []).append(seq)
        elif kind == "action_rejected" and payload["action"]["type"] == "GATHER" and payload["reason"] == "CONFLICT":
            earlier = taken_from.get(str(payload["action"]["target_tile"]), [])
            related += [{"seq": s, "basis": "same_tick_gather_from_same_tile"} for s in earlier]
        views[seq] = view
    return list(views.values())


def event_views(run_id: str, initial_state: dict, cores: Iterable[dict]) -> Iterator[dict]:
    """Describe every event of a run, starting from tick 0."""
    projection = Projection(initial_state)
    for _, tick_cores in groupby(cores, key=lambda core: core["tick"]):
        yield from _tick_view(run_id, projection, list(tick_cores))


def involving(npc_id: str, view: dict) -> dict | None:
    """The view narrowed to one NPC, or None. Metabolism counts only when it cost the NPC health."""
    if npc_id in (view["actor_id"], view["target_id"]):
        return view
    if view["kind"] == "metabolism_changed" and npc_id in view["before"]:
        before, after = view["before"][npc_id], view["after"][npc_id]
        if after["needs"]["health"] < before["needs"]["health"]:
            return view | {"before": {npc_id: before}, "after": {npc_id: after}}
    return None
