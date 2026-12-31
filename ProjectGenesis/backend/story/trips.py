"""How walks to water went in the runs of a stored experiment, counted from their events. Reads only: no engine step, no decision, no new run.

Usage: python -m story.trips --results <experiment_results.json> --databases <folder> --out <file.json>

A trip starts with the first MOVE to a spring. It ends when water is taken there, when taking is refused, or when the resident heads for another spring.
Trips that food or rest interrupted stay open and are not among the finished ones.
"""
import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from itertools import groupby
from pathlib import Path

from app.persistence.store import RunStore, event_core
from genesis.reducer import Projection

from .proof import ROOT, need

FORMAT = "genesis-trips-v1"
LITTLE = 2  # units; one GATHER takes at most this much, so one earlier visitor empties such a spring
COUNTS = ("started", "started_to_little", "finished", "took_water", "refused", "found_empty", "changed_before_empty")


def count(job: tuple[str, str]) -> dict:
    database, run_id = job
    n, going = dict.fromkeys(COUNTS, 0), {}
    with RunStore(Path(database)) as store:
        run = store.run(run_id)
        state = Projection(json.loads(next(store.checkpoints(run_id))["state_json"]))
        tiles = state.state["tiles"]
        for _, cores in groupby(map(event_core, store.events(run_id)), key=lambda c: c["tick"]):
            stock = None
            for core in cores:
                state.apply(core)
                if core["kind"] == "metabolism_changed":
                    stock = [t["stock"] for t in tiles]  # what every resident of this hour decides on
                if core["kind"] not in ("action_completed", "action_rejected"):
                    continue
                who, action, done = core["actor_id"], core["payload"]["action"], core["kind"] == "action_completed"
                if action["resource"] != "water" or action["type"] not in ("MOVE", "GATHER"):
                    continue
                goal = action["target_tile"]
                if who in going and going[who] != goal:
                    n["found_empty" if stock[going.pop(who)] == 0 else "changed_before_empty"] += 1
                    n["finished"] += 1
                if action["type"] == "MOVE" and who not in going:
                    going[who] = goal
                    n["started"] += 1
                    n["started_to_little"] += stock[goal] <= LITTLE
                elif action["type"] == "GATHER" and going.pop(who, None) is not None:
                    n["took_water" if done else "refused"] += 1
                    n["finished"] += 1
        return n | {"run_id": run_id, "event_head_hash": run["event_head_hash"]}


def collect(results: Path, databases: Path) -> dict:
    data = json.loads(results.read_text(encoding="utf-8"))
    rows = data["runs"]
    with ProcessPoolExecutor(8) as pool:
        counted = list(pool.map(count, [(str(databases / r["database"]), r["run_id"]) for r in rows]))
    for row, c in zip(rows, counted, strict=True):
        need(c.pop("event_head_hash") == row["event_head_hash"], f"{row['run_id']}: the database is not the run of the experiment")
    return {"format": FORMAT, "method": __doc__.split("\n\n")[2].replace("\n", " ").strip(), "little_means_at_most": LITTLE,
            "runs": [{k: r[k] for k in ("policy", "seed", "rules", "event_head_hash")} | c for r, c in zip(rows, counted, strict=True)]}  # fmt: skip


def main() -> int:
    parser = argparse.ArgumentParser(prog="story.trips")
    for name in ("results", "databases", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    found = collect((ROOT / args.results).resolve(), (ROOT / args.databases).resolve())
    args.out.write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
