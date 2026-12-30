"""Extra counts for the brief of EP002, from stored events only. No engine step, no decision function and no new run.

Usage (repository root): python production/episodes/EP002-one-rule/evidence/derive.py
"""
import json
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import groupby
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "backend"))

from app.persistence.store import RunStore, event_core  # noqa: E402
from genesis.reducer import Projection  # noqa: E402

EXPERIMENT = ROOT / "artifacts/evidence/EP002-EXPERIMENT"
AREA = (30, 49, 4, 17)  # x and y of the north-central area, chosen AFTER looking at where residents lay in this world: exploratory
WORLD, PEOPLE = 2026, ("npc-083", "npc-060", "npc-097", "npc-030", "npc-086")


def group(stock: int) -> str:
    return "1-2" if stock <= 2 else "3-5" if stock <= 5 else "6-9" if stock <= 9 else "10 or more"


def walk(job: tuple[dict, Path]) -> dict:
    row, database = job
    with RunStore(database) as store:
        state = Projection(json.loads(next(store.checkpoints(row["run_id"]))["state_json"]))
        daily = [json.loads(t["metrics_json"])["incapacitated"] for t in store.ticks(row["run_id"]) if t["tick"] % 24 == 0]
        tiles, people, size = state.state["tiles"], state.people, state.state["width"]
        going: dict[str, dict] = {}
        ends, chosen, falls, moved = Counter(), Counter(), {p: [] for p in people}, Counter()
        for tick, cores in groupby(map(event_core, store.events(row["run_id"])), key=lambda c: c["tick"]):
            now = None
            for core in cores:
                kind, payload, who = core["kind"], core["payload"], core["actor_id"]
                state.apply(core)
                if kind == "metabolism_changed":
                    now = [t["stock"] for t in tiles]  # what everyone decides on
                    for c in payload["changes"]:
                        if c["before"]["health"] > 0 == c["after"]["health"]:
                            hungry, thirsty = c["after"]["hunger"] >= 90, c["after"]["thirst"] >= 90
                            falls[c["npc_id"]].append({"tick": tick, "seq": core["seq"], "cause": "both" if hungry and thirsty else "thirst" if thirsty else "hunger", "at": [people[c["npc_id"]]["x"], people[c["npc_id"]]["y"]]})
                elif kind in ("action_completed", "action_rejected"):
                    a, trip = payload["action"], going.get(who)
                    if a["type"] == "MOVE" and kind == "action_completed":
                        moved[who] += 1
                    water = a["resource"] == "water" and a["type"] in ("MOVE", "GATHER")
                    if trip and water and a["target_tile"] != trip["tile"]:
                        ends[(trip["stock"], "found empty" if now[trip["tile"]] == 0 else "changed to another spring that suited better")] += 1
                        going.pop(who)
                        trip = None
                    if water and a["type"] == "MOVE" and not trip:
                        stock = now[a["target_tile"]]
                        going[who] = {"tile": a["target_tile"], "stock": group(stock)}
                        chosen[group(stock)] += 1
                    if trip and water and a["type"] == "GATHER":
                        ends[(trip["stock"], "took water" if kind == "action_completed" else "arrived, refused")] += 1
                        going.pop(who)
    fates = {p: {"falls": falls[p], "steps": moved[p], "end": {k: people[p][k] for k in ("health", "hunger", "thirst", "x", "y")}} for p in people if row["seed"] == WORLD}
    return {"policy": row["policy"], "seed": row["seed"], "chosen": dict(chosen), "ends": {f"{a} | {b}": n for (a, b), n in sorted(ends.items())}, "down_by_day": daily, "fates": fates, "affected": row["affected"], "size": size}


def area(job: tuple[dict, Path]) -> dict:
    row, database = job
    with RunStore(database) as store:
        saved = [json.loads(c["state_json"]) for c in store.checkpoints(row["run_id"])]
    x0, x1, y0, y1 = AREA
    inside = lambda x, y: x0 <= x <= x1 and y0 <= y <= y1  # noqa: E731
    down = [n for n in saved[-1]["npcs"] if n["health"] == 0]
    food = [sum(t["stock"] for t in s["tiles"] if t["resource"] == "food" and inside(t["index"] % s["width"], t["index"] // s["width"])) for s in saved]
    return {"down_at_the_end": len(down), "of_these_inside": sum(inside(n["x"], n["y"]) for n in down), "residents_inside_by_day": [sum(inside(n["x"], n["y"]) for n in s["npcs"]) for s in saved], "food_inside_by_day": food}


def spread(values: list) -> dict:
    return {"median": median(values), "min": min(values), "max": max(values)}


def main() -> int:
    result = json.loads((EXPERIMENT / "experiment_results.json").read_text(encoding="utf-8"))
    base = result["story_world_policy_A"]
    jobs = [(r, ROOT / "data/ep002" / r["database"]) for r in result["runs"]] + [(base, ROOT / "data/vs1/balanced-p100-s2026.db")]
    with ProcessPoolExecutor(12) as pool:
        rows = list(pool.map(walk, jobs))
        areas = dict(zip("BCA", pool.map(area, sorted((j for j in jobs if j[0]["seed"] == WORLD), key=lambda j: "BCA".index(j[0]["policy"])))))
    by = {(r["policy"], r["seed"]): r for r in rows}
    seeds = sorted({r["seed"] for r in rows} - {WORLD})
    trips = {}
    for p in "ABC":
        for place, group_of in (("twelve_seeds", seeds), ("world_of_EP001", [WORLD])):
            chosen, ends = Counter(), Counter()
            for s in group_of:
                chosen.update(by[p, s]["chosen"])
                ends.update(by[p, s]["ends"])
            trips[f"{p} {place}"] = {
                "trips_started": sum(chosen.values()), "stock_of_the_chosen_spring": dict(sorted(chosen.items())),
                "share_started_to_1_or_2_units": round(chosen["1-2"] / sum(chosen.values()), 4),
                "how_trips_ended": dict(sorted(ends.items())),
                "share_found_empty": round(sum(n for k, n in ends.items() if k.endswith("found empty")) / sum(ends.values()), 4),
                "share_changed_before_empty": round(sum(n for k, n in ends.items() if k.endswith("suited better")) / sum(ends.values()), 4),
            }  # fmt: skip
    moves = {}
    for p in "BC":
        table = {}
        for s in (*seeds, WORLD):
            a, b = set(by["A", s]["affected"]), set(by[p, s]["affected"])
            table[str(s)] = {"no_longer": len(a - b), "newly": len(b - a), "in_both": len(a & b), "in_neither": 100 - len(a | b)}
        moves[f"{p} against A"] = {"by_seed": table, "twelve_seeds": {k: spread([table[str(s)][k] for s in seeds]) for k in ("no_longer", "newly", "in_both", "in_neither")}}
    curve = {p: [spread([by[p, s]["down_by_day"][d] for s in seeds]) for d in range(31)] for p in "ABC"}
    world = {p: {"affected": by[p, WORLD]["affected"], "down_by_day": by[p, WORLD]["down_by_day"], "people": by[p, WORLD]["fates"]} for p in "ABC"}
    newly = sorted(set(world["B"]["affected"]) - set(world["A"]["affected"]))
    out = {
        "format": "genesis-ep002-derived-v1", "method": "Read from stored events with the reducer. A trip starts with the first MOVE to a spring and ends when water is taken there, the taking is refused, or another spring becomes the goal. Trips interrupted by food or rest stay open.",
        "trips": trips, "who_changed_sides": moves, "residents_down_by_day_twelve_seeds": curve,
        "world_of_EP001": {p: {"affected": w["affected"], "down_by_day": w["down_by_day"], "people": {n: w["people"][n] for n in sorted({*PEOPLE, *newly})}} for p, w in world.items()},
        "newly_affected_under_B": newly,
        "north_central_area_world_of_EP001": {"x_and_y": AREA, "tiles": (AREA[1] - AREA[0] + 1) * (AREA[3] - AREA[2] + 1), "note": "chosen after looking at the result, one world only", **areas},
    }  # fmt: skip
    (Path(__file__).parent / "derived.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"trips": trips, "sides": {k: v["twelve_seeds"] | {"2026": v["by_seed"]["2026"]} for k, v in moves.items()}, "by_seed_B": moves["B against A"]["by_seed"]}, indent=1))
    for d in range(0, 31, 3):
        print(d, {p: (curve[p][d]["median"], curve[p][d]["min"], curve[p][d]["max"], world[p]["down_by_day"][d]) for p in "ABC"})
    for n in out["world_of_EP001"]["A"]["people"]:
        print(n, {p: ([(f["tick"], f["cause"], f["at"]) for f in world[p]["people"][n]["falls"]], world[p]["people"][n]["end"]) for p in "ABC"})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
