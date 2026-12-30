"""Measures of one stored run for ADR 0013. Read-only: everything comes from stored events."""
import json
from collections import Counter
from itertools import groupby
from pathlib import Path
from statistics import mean, median

from app.persistence.store import RunStore, event_core
from genesis.config import RunConfig
from genesis.engine import TICKS_PER_DAY
from genesis.models import State
from genesis.reducer import Projection
from story.diagnosis import NEAR, NEED, _reach

CRITICAL = 90  # a need at this level takes health
CAUSES = ("thirst_only", "hunger_only", "both")


def _cause(needs: dict) -> str:
    thirst, hunger = needs["thirst"] >= CRITICAL, needs["hunger"] >= CRITICAL
    return "both" if thirst and hunger else "thirst_only" if thirst else "hunger_only"


def measure(database: Path, run_id: str) -> dict:
    with RunStore(database) as store:
        row = store.run(run_id)
        config = json.loads(row["config_json"])
        initial = json.loads(next(store.checkpoints(run_id))["state_json"])
        world, size = State.from_canonical(initial, RunConfig.from_dict(config).scenario).world, initial["width"]
        projection = Projection(initial)
        people, tiles = projection.people, projection.state["tiles"]
        causes, first, down, spells = Counter(), {}, {}, []
        hours_at_zero = health = steps = gathers = units = conflicts = 0
        steps_for, lost, goals = Counter(), Counter(), {}
        access, sharing = {r: [] for r in NEED}, []
        for tick, cores in groupby(map(event_core, store.events(run_id)), key=lambda c: c["tick"]):
            for core in cores:
                kind, payload, actor = core["kind"], core["payload"], core["actor_id"]
                projection.apply(core)
                if kind == "metabolism_changed":
                    at_decision = [t["stock"] for t in tiles]  # everyone decides on this state
                    for change in payload["changes"]:
                        if change["before"]["health"] > 0 == change["after"]["health"]:
                            causes[_cause(change["after"])] += 1
                            first.setdefault(change["npc_id"], tick)
                            down[change["npc_id"]] = tick
                elif kind in ("action_completed", "action_rejected"):
                    action = payload["action"]
                    name, resource = action["type"], action["resource"]
                    if actor in goals and name in ("MOVE", "GATHER", "REST"):
                        tile, wanted = goals[actor]
                        gone = at_decision[tile] == 0 and (name == "REST" or resource == wanted)
                        lost[wanted] += gone
                        if gone or name != "REST":
                            del goals[actor]
                    if kind == "action_rejected":
                        conflicts += name == "GATHER" and payload["reason"] == "CONFLICT"
                    elif name == "MOVE":
                        steps += 1
                        steps_for[resource] += 1
                        if resource in NEED:
                            goals[actor] = (action["target_tile"], resource)
                    elif name == "GATHER" and resource == "water":
                        gathers += 1
                        units -= sum(d["delta"] for d in payload["resource_deltas"] if d["location"] == "tile")
                    if actor in down and people[actor]["health"] > 0:
                        spells.append(tick - down.pop(actor))
            zero = [p for p in people.values() if p["health"] == 0]
            hours_at_zero += len(zero)
            health += sum(p["health"] for p in people.values())
            wanted = Counter(t for t, r in goals.values() if r == "water")
            if wanted:
                sharing.append(sum(wanted.values()) / len(wanted))
            if tick % TICKS_PER_DAY == 0:
                stocks = [t["stock"] for t in tiles]
                for p in people.values():
                    if p["health"] > 0:
                        for r, found in _reach(world, p["y"] * size + p["x"], stocks).items():
                            access[r].append(found)
        last = row["last_tick"]
    hours = last * len(people)
    lengths = spells + [last - t + 1 for t in down.values()]

    def reach(rows: list[dict]) -> dict:
        near = [x["distance"] for x in rows if x["distance"] is not None]
        return {"steps_to_nearest_mean": round(mean(near), 2) if near else None, f"units_within_{NEAR}_steps_mean": round(mean(x["units_near"] for x in rows), 2) if rows else None, "nothing_reachable": len(rows) - len(near)}

    return {
        "seed": config["seed"], "rules": row["engine_version"], "run_id": run_id, "state_hash": row["state_hash"], "event_head_hash": row["event_head_hash"], "ticks": last,
        "residents_affected": len(first), "affected": sorted(first), "collapses": sum(causes.values()), "collapses_by_cause": {c: causes[c] for c in CAUSES},
        "time_at_zero": {"resident_hours": hours_at_zero, "share": hours_at_zero / hours, "median_spell_hours": median(lengths) if lengths else None, "longest_spell_hours": max(lengths, default=None), "spells_ended": len(spells), "still_down": len(down)},
        "mean_health": round(health / hours, 3),
        "walking": {"steps": steps, "steps_per_resident": steps / len(people), "steps_for_water": steps_for["water"], "steps_for_food": steps_for["food"]},
        "access": {r: reach(rows) for r, rows in access.items()},
        "competition": {"water_goals_emptied_before_arrival": lost["water"], "food_goals_emptied_before_arrival": lost["food"], "gathers_refused_for_conflict": conflicts, "residents_per_water_goal_mean": round(mean(sharing), 3) if sharing else None},
        "water_gathered": {"units": units, "gathers": gathers, "units_per_gather": round(units / gathers, 3) if gathers else None},
    }  # fmt: skip
