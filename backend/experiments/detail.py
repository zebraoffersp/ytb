"""Further descriptive measures of one stored run (VS4.2): end of the run, resources, map, size. Read-only."""
import json
from collections import Counter
from itertools import groupby
from pathlib import Path
from statistics import mean, median

from app.persistence.store import RunStore, event_core
from genesis.models import RESOURCES

TOP = 5  # springs counted as the busiest


def _spread(values: list) -> dict:
    return {"min": min(values), "median": median(values), "mean": round(mean(values), 2), "max": max(values)}


def detail(database: Path, run_id: str) -> dict:
    with RunStore(database) as store:
        saved = [json.loads(c["state_json"]) for c in store.checkpoints(run_id)]
        first, last = saved[0], saved[-1]
        if last["tick"] != store.run(run_id)["last_tick"]:
            raise ValueError("the run does not end at a checkpoint")
        metrics = json.loads(list(store.ticks(run_id, last["tick"]))[-1]["metrics_json"])
        gathered, taken, actions, recovered = Counter(), Counter(), Counter(), 0
        for _, cores in groupby(map(event_core, store.events(run_id)), key=lambda c: c["tick"]):
            for core in cores:
                if core["kind"] != "action_completed":
                    continue
                payload = core["payload"]
                actions[payload["action"]["type"]] += 1
                recovered += payload["needs_before"]["health"] == 0 < payload["needs_after"]["health"]
                for d in payload["resource_deltas"]:
                    if d["location"] == "tile":
                        gathered[d["resource"]] -= d["delta"]
                        if d["resource"] == "water":
                            taken[int(d["id"])] -= d["delta"]
    half = first["width"] // 2
    maps = {}
    for r in RESOURCES:
        tiles = [t for t in first["tiles"] if t["resource"] == r]
        parts = Counter()
        for t in tiles:
            x, y = t["index"] % first["width"], t["index"] // first["width"]
            parts[("north" if y < half else "south") + ("west" if x < half else "east")] += t["stock"]
        maps[r] = {
            "tiles": len(tiles), "units_at_start": sum(t["stock"] for t in tiles), "units_at_end": sum(last["tiles"][t["index"]]["stock"] for t in tiles),
            "units_at_start_by_quarter": dict(sorted(parts.items())), "empty_tiles_at_end": sum(last["tiles"][t["index"]]["stock"] == 0 for t in tiles),
            "share_of_tiles_empty_mean_of_days": round(mean(mean(s["tiles"][t["index"]]["stock"] == 0 for t in tiles) for s in saved[1:]), 4) if tiles else None,
        }  # fmt: skip
    water = sum(taken.values())
    return {
        "end": {need: _spread([n[need] for n in last["npcs"]]) for need in ("health", "hunger", "thirst", "energy")} | {"at_zero_health": sum(n["health"] == 0 for n in last["npcs"])},
        "recoveries": recovered,
        "gathered": {r: gathered[r] for r in RESOURCES}, "consumed": last["ledger"]["consumed"], "regrown": last["ledger"]["regen"],
        "map": maps, "springs_used": len(taken), f"share_of_water_from_{TOP}_busiest_springs": round(sum(n for _, n in taken.most_common(TOP)) / water, 4) if water else None,
        "actions": dict(sorted(actions.items())), "gifts": metrics["gift_count"], "trades": metrics["trade_count"], "shelters": metrics["shelter_count"],
        "events": last["last_seq"], "database_bytes": database.stat().st_size,
    }  # fmt: skip
