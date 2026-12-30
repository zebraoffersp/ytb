"""Export one verified run as a compact replay bundle for the renderer. Read-only: events are reduced, no engine rule runs."""
import argparse
import hashlib
import json
from itertools import groupby
from pathlib import Path

from app.persistence.store import RunStore, event_core
from app.services.simulation import check_stored
from genesis.scenarios import SCENARIOS

FORMAT = "genesis-replay-v1"
RESOURCES = ("food", "water", "wood", "stone")
TERRAINS = ("water", "plain", "forest", "quarry", "fertile", "spring")
NEEDS = ("health", "hunger", "thirst", "energy")
TICKS_PER_DAY = 24
# Where the ordered events of a tick are shown inside its hour. Display only: the order is stored, the spacing is staging.
NEEDS_PHASE, FIRST_ACTION_PHASE, LAST_ACTION_PHASE = 0.02, 0.7, 0.95


def sha256(path: Path) -> str:
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def action_phase(index: int, count: int) -> float:
    return FIRST_ACTION_PHASE + (LAST_ACTION_PHASE - FIRST_ACTION_PHASE) * index / max(count - 1, 1)


def _action(core: dict, index: dict) -> dict:
    payload, action = core["payload"], core["payload"]["action"]
    done = core["kind"] == "action_completed"
    return {
        "seq": core["seq"],
        "npc": index[core["actor_id"]],
        "type": action["type"],
        "ok": done,
        "resource": action["resource"],
        "tile": action["target_tile"],
        "target": index.get(core["target_id"]),
        "position": payload["position_after"] if done else None,
        "needs": [payload["needs_after"][n] for n in NEEDS] if done else None,
        "moved": [[d["location"], int(d["id"]) if d["location"] == "tile" else index[d["id"]], d["resource"], d["delta"]]
                  for d in payload.get("resource_deltas", []) if d["location"] in ("tile", "npc")],
    }  # fmt: skip


def _tick(tick: int, cores: list[dict], index: dict) -> dict:
    result = {"tick": tick, "last_seq": cores[-1]["seq"], "regen": [], "needs": None, "actions": [], "shelters": []}
    for core in cores:
        kind, payload = core["kind"], core["payload"]
        if kind == "resource_regenerated":
            result["regen"].append([core["seq"], payload["tile"], payload["after"]])
        elif kind == "metabolism_changed":
            changes = {c["npc_id"]: c["after"] for c in payload["changes"]}
            result["needs"] = {"seq": core["seq"], "values": [[changes[n][k] for k in NEEDS] if n in changes else None for n in index]}
        elif kind in ("action_completed", "action_rejected"):
            result["actions"].append(_action(core, index))
        elif kind == "shelter_built":
            result["shelters"].append([core["seq"], index[core["actor_id"]], payload["tile"]])
    return result


def export(database: Path, run_id: str) -> dict:
    with RunStore(database) as store:
        check_stored(store, run_id)
        row = store.run(run_id)
        config = json.loads(row["config_json"])
        initial = json.loads(next(store.checkpoints(run_id))["state_json"])
        cores = (event_core(r) for r in store.events(run_id))
        index = {npc["id"]: i for i, npc in enumerate(initial["npcs"])}
        ticks = [_tick(t, list(group), index) for t, group in groupby(cores, key=lambda c: c["tick"])]
    yields = SCENARIOS[config["scenario_version"]][len(index)].yields
    return {
        "format": FORMAT,
        "run_id": run_id,
        "scenario": config["scenario_version"],
        "seed": config["seed"],
        "engine_version": row["engine_version"],
        "last_tick": row["last_tick"],
        "last_seq": row["last_seq"],
        "state_hash": row["state_hash"],
        "event_head_hash": row["event_head_hash"],
        "database_sha256": sha256(database),
        "size": initial["width"],
        "ticks_per_day": TICKS_PER_DAY,
        "phases": [NEEDS_PHASE, FIRST_ACTION_PHASE, LAST_ACTION_PHASE],
        "terrain": [TERRAINS.index(t["terrain"]) for t in initial["tiles"]],
        "stock": [t["stock"] for t in initial["tiles"]],
        "cap": [yields[t["terrain"]].cap if t["terrain"] in yields else 0 for t in initial["tiles"]],
        "npcs": [{"id": n["id"], "start": [n["x"], n["y"]], "needs": [n[k] for k in NEEDS], "inventory": [n["inventory"][r] for r in RESOURCES]} for n in initial["npcs"]],
        "ticks": ticks,
    }


class Clock:
    """Maps event numbers to display time. Display time T is the committed state after tick T."""

    def __init__(self, bundle: dict):
        self.times = {}
        for tick in bundle["ticks"]:
            start = tick["tick"] - 1
            for seq, *_ in tick["regen"]:
                self.times[seq] = start + NEEDS_PHASE
            self.times[tick["needs"]["seq"]] = start + NEEDS_PHASE
            for i, action in enumerate(tick["actions"]):
                self.times[action["seq"]] = start + action_phase(i, len(tick["actions"]))

    def after(self, seq: int) -> float:
        """A moment at which the event is already visible."""
        return self.times[seq] + 1e-6


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(prog="cinema.bundle")
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--run", required=True)
    parser.add_argument("--out", type=Path, required=True, help="replay.json to write")
    args = parser.parse_args()
    write_json(args.out, export(args.database, args.run))
    print(f"{args.out}: {args.out.stat().st_size:,} bytes, sha256 {sha256(args.out)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
