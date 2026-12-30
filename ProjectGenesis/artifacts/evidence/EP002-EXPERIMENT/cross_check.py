"""Second count of the main numbers with plain sqlite3, without the code of the experiment; and policy A through the new path on archived runs."""
import json
import sqlite3
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def count(item):
    row, path = item
    db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True)
    fell, times, hours, empty = set(), 0, 0, None
    for (text,) in db.execute("SELECT payload_json FROM events WHERE kind='metabolism_changed' ORDER BY seq"):
        for c in json.loads(text)["changes"]:
            if c["before"]["health"] > 0 and c["after"]["health"] == 0:
                fell.add(c["npc_id"])
                times += 1
    hours = sum(json.loads(m)["incapacitated"] for (m,) in db.execute("SELECT metrics_json FROM ticks WHERE tick>0"))
    first = [json.loads(s) for (s,) in db.execute("SELECT state_json FROM checkpoints WHERE tick=0")][0]
    first.pop("config_hash")
    world = json.dumps(first, sort_keys=True)
    ok = (sorted(fell), times, hours) == (row["affected"], row["collapses"], row["time_at_zero"]["resident_hours"])
    return row["seed"], row["policy"], ok, world


def archived(name):
    from app.persistence.store import RunStore
    from app.services.simulation import verify
    with RunStore(ROOT / "data/vs1" / name) as store:
        run = store.runs()[0]
        return name, verify(store, run["id"])["final_state"] == run["state_hash"]


if __name__ == "__main__":
    result = json.loads((Path(__file__).parent / "experiment_results.json").read_text(encoding="utf-8"))
    items = [(r, ROOT / "data/ep002" / r["database"]) for r in result["runs"]] + [(result["story_world_policy_A"], ROOT / "data/vs1/balanced-p100-s2026.db")]
    with ProcessPoolExecutor(12) as pool:
        old = pool.map(archived, [f"balanced-p100-s{s}.db" for s in (42, 7, 2026)])
        rows = list(pool.map(count, items))
        old = list(old)
    worlds = {}
    for seed, _, _, world in rows:
        worlds.setdefault(seed, set()).add(world)
    print(f"runs whose residents, collapses and hours at zero agree: {sum(r[2] for r in rows)} of {len(rows)}")
    print(f"seeds with one identical start (text compared): {sum(len(w) == 1 for w in worlds.values())} of {len(worlds)}")
    print("archived runs of policy A give their stored hashes:", old)
    sys.exit(not (all(r[2] for r in rows) and all(len(w) == 1 for w in worlds.values()) and all(o[1] for o in old)))
