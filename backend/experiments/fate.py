"""Where runs that begin alike part, and what became of one resident in each (VS4.2). Read-only.

Stored runs are executed again in memory and must give their stored hashes. While that happens, every rule is asked what it would have
decided on the very same state. So a cause called RECOMPUTED was tested; everything else is a stored event or an association.
"""
import json
from collections.abc import Iterator
from itertools import groupby
from pathlib import Path

from app.persistence.store import RunStore, event_core
from app.services.rules import RULES, decide_of
from genesis.canonical import GENESIS_HASH
from genesis.config import RunConfig
from genesis.engine import State, initial_state, step
from genesis.models import Action

from .measure import _cause

CONTACT = ("TRADE", "GIFT", "TALK")


def intents(store: RunStore, run_id: str) -> Iterator[tuple[int, dict[str, dict]]]:
    """Tick -> resident -> what it decided, done or refused."""
    for tick, cores in groupby(map(event_core, store.events(run_id)), key=lambda c: c["tick"]):
        yield tick, {c["actor_id"]: c["payload"]["action"] for c in cores if c["kind"] in ("action_completed", "action_rejected")}


def again(store: RunStore, run_id: str, last: int) -> Iterator[tuple[State, list, State]]:
    """(state on which everyone decided, events, state after the tick), checked against the stored hashes."""
    row, hashes = store.run(run_id), {t["tick"]: t["state_hash"] for t in store.ticks(run_id)}
    state, head, decide = initial_state(RunConfig.from_dict(json.loads(row["config_json"]))), GENESIS_HASH, decide_of(row["engine_version"])
    for _ in range(last):
        seen: list[State] = []

        def spy(snapshot, npc, seen=seen):
            if not seen:
                seen.append(snapshot.copy())
            return decide(snapshot, npc)

        result = step(state, head, spy)
        if result.state_hash != hashes[result.state.tick]:
            raise ValueError(f"{run_id}: tick {result.state.tick} differs from the stored one")
        yield seen[0], result.events, result.state
        state, head = result.state, result.event_head_hash


def snapshot(store: RunStore, run_id: str, tick: int) -> State:
    *_, (state, _, _) = again(store, run_id, tick)
    return state


def parting(a: tuple[Path, str], b: tuple[Path, str]) -> dict:
    """The first hour in which two runs differ, and whether the rules alone explain it."""
    with RunStore(a[0]) as one, RunStore(b[0]) as two:
        rules = [one.run(a[1])["engine_version"], two.run(b[1])["engine_version"]]
        pairs = zip(one.ticks(a[1]), two.ticks(b[1]), strict=True)
        tick = next((x["tick"] for x, y in pairs if x["state_hash"] != y["state_hash"]), None)
        if tick is None:
            return {"rules": rules, "first_tick": None}
        if tick == 0:
            raise ValueError("the runs do not start alike")
        did = [next(who for t, who in intents(s, r) if t == tick) for s, r in ((one, a[1]), (two, b[1]))]
        state = snapshot(one, a[1], tick)
        rows = []
        for npc in state.npcs:
            left, right = did[0][npc.id], did[1][npc.id]
            if left != right:
                asked = [decide_of(r)(state, npc).to_dict() for r in rules]
                rows.append({
                    "npc_id": npc.id, "tile": npc.tile, "needs": npc.needs(), "actions": [left, right], "same_as_recomputed": asked == [left, right],
                    "goals": [{"tile": g["target_tile"], "stock": state.stocks[g["target_tile"]], "straight_distance": state.distance(npc.tile, g["target_tile"])} if g["target_tile"] is not None else None for g in (left, right)],
                })  # fmt: skip
        same = all(decide_of(r)(state, n).to_dict() == d[n.id] for r, d in zip(rules, did, strict=True) for n in state.npcs)
        return {"rules": rules, "first_tick": tick, "ticks_alike": tick - 1, "residents": rows, "every_stored_action_recomputed_from_the_shared_state": same}


def trace(database: Path, run_id: str, who: str) -> dict:
    """One resident, hour by hour, with what every rule would have decided there."""
    with RunStore(database) as store:
        row = store.run(run_id)
        own, size = row["engine_version"], None
        hours, contacts, spells, collapses, meals = [], [], [], [], []
        down, before = None, None
        for state, events, after in again(store, run_id, row["last_tick"]):
            size = state.world.size
            npc, tick = state.find(who), state.tick
            would = {r: f(state, npc).to_dict() for r, f in RULES.items()}
            done = None
            for e in events:
                core = e.core
                action = core["payload"].get("action") if core["kind"] in ("action_completed", "action_rejected") else None
                if core["kind"] == "metabolism_changed":
                    change = next(c for c in core["payload"]["changes"] if c["npc_id"] == who)
                    if change["before"]["health"] > 0 == change["after"]["health"]:
                        down = tick
                        collapses.append({"tick": tick, "seq": core["seq"], "cause": _cause(change["after"]), "needs": change["after"], "at": [npc.tile % size, npc.tile // size], "inventory": dict(npc.inventory)})
                if action and core["actor_id"] == who:
                    done = {"seq": core["seq"], "action": action, "result": core["payload"].get("reason", "done")}
                    if core["kind"] == "action_completed":
                        after_needs = core["payload"]["needs_after"]
                        units = -sum(d["delta"] for d in core["payload"]["resource_deltas"] if d["location"] == "tile")
                        if action["type"] in ("GATHER", "EAT", "DRINK") and action["resource"] in (None, "food", "water"):
                            meals.append({"tick": tick, "seq": core["seq"], "type": action["type"], "resource": action["resource"], "tile": action["target_tile"], "units": units or None})
                        if down and after_needs["health"] > 0:
                            spells.append({"from": down, "to": tick, "hours": tick - down, "ended_by": action["type"], "seq": core["seq"]})
                            down = None
                if action and action["type"] in CONTACT and who in (core["actor_id"], core["target_id"]):
                    contacts.append({"tick": tick, "seq": core["seq"], "kind": action["type"], "by": core["actor_id"], "with": core["target_id"], "resource": action["resource"], "give": action["give"], "take": action["take"], "result": core["payload"].get("reason", "done")})
            end = after.find(who)
            assert done is not None and done["action"] == would[own]
            hours.append({"tick": tick, "from": [npc.tile % size, npc.tile // size], "at": [end.tile % size, end.tile // size], **end.needs(), "food": end.inventory["food"], "water": end.inventory["water"], "action": done["action"]["type"], "resource": done["action"]["resource"], "goal": done["action"]["target_tile"], "result": done["result"], "seq": done["seq"], "rules_disagree": len({json.dumps(w) for w in would.values()}) > 1})
            before = end
    if down:
        spells.append({"from": down, "to": None, "hours": row["last_tick"] - down + 1, "ended_by": None})
    return {
        "npc_id": who, "rules": own, "run_id": run_id, "state_hash": row["state_hash"], "event_head_hash": row["event_head_hash"],
        "summary": {
            "ever_at_zero": bool(collapses), "collapses": len(collapses), "first_collapse": collapses[0]["tick"] if collapses else None, "hours_at_zero": sum(h["health"] == 0 for h in hours),
            "at_zero_at_the_end": before.health == 0, "end": before.needs() | {"at": hours[-1]["at"], "inventory": dict(before.inventory)},
            "steps": sum(h["action"] == "MOVE" and h["result"] == "done" for h in hours), "places_visited": len({tuple(h["at"]) for h in hours}),
            "hours_in_which_the_rules_disagree": sum(h["rules_disagree"] for h in hours),
            "contacts": {k: sum(c["kind"] == k and c["result"] == "done" for c in contacts) for k in CONTACT},
        },
        "collapses": collapses, "spells": spells, "gathered_and_consumed": meals, "contacts": contacts, "hours": hours,
    }  # fmt: skip


def first_difference(a: tuple[Path, str], b: tuple[Path, str], hours: tuple[list[dict], list[dict]], who: str) -> dict | None:
    """First hour in which the resident acts differently, and which single change of A's state or rule already gives B's action."""
    key = ("action", "resource", "goal", "result")
    tick = next((x["tick"] for x, y in zip(*hours, strict=True) if any(x[k] != y[k] for k in key)), None)
    if tick is None:
        return None
    with RunStore(a[0]) as one, RunStore(b[0]) as two:
        rules = [decide_of(s.run(r)["engine_version"]) for s, r in ((one, a[1]), (two, b[1]))]
        left, right = snapshot(one, a[1], tick), snapshot(two, b[1], tick)
    me, other = left.find(who), right.find(who)
    wanted: Action = rules[1](right, other)
    own = rules[0](left, me)
    changed = {}
    changed["rule"] = rules[1](left, me)
    swap = left.copy()
    swap.stocks = list(right.stocks)
    changed["stocks"] = rules[0](swap, swap.find(who))
    swap = left.copy()
    swap.npcs = [other.copy() if n.id == who else n for n in swap.npcs]
    changed["own condition"] = rules[0](swap, swap.find(who))
    swap = left.copy()
    swap.npcs = [n if n.id == who else right.find(n.id).copy() for n in swap.npcs]
    swap.relations = dict(right.relations)
    changed["other residents"] = rules[0](swap, swap.find(who))
    enough = [k for k, action in changed.items() if action == wanted] if own != wanted else []
    row = {
        "tick": tick, "actions": [own.to_dict(), wanted.to_dict()], "decision_differs": own != wanted, "each_alone_is_enough": enough,
        "needs": [me.needs(), other.needs()], "tiles": [me.tile, other.tile],
        "state_was_identical": left.to_canonical() == right.to_canonical(),
        "stocks_of_the_goals": [{"tile": t, "stock": [left.stocks[t], right.stocks[t]]} for t in sorted({x.target_tile for x in (own, wanted)} - {None})],
    }  # fmt: skip
    row["label"] = "RECOMPUTED" if enough else "OBSERVED_ASSOCIATION"
    return row
