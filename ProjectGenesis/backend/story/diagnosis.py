"""Read-only diagnosis: why NPCs reach zero health while the island still holds food and water (VS2).

Usage: python -m story.diagnosis --dir data/vs1 --out <new folder> [--workers 9]
Everything is measured from stored events. The recovery table runs the unchanged engine on a hand-made one-NPC state in memory.
"""
import argparse
import json
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from itertools import groupby
from pathlib import Path
from statistics import mean, median

from app.persistence.store import RunStore, event_core
from genesis.canonical import GENESIS_HASH
from genesis.config import RunConfig
from genesis.engine import step
from genesis.models import RESOURCES, Ledger, Npc, State, Traits
from genesis.reducer import Projection
from genesis.world import World

NEED = {"food": "hunger", "water": "thirst"}
WINDOW = 48  # ticks looked at before a collapse
NEAR = 5  # steps counted as nearby


def _reach(world: World, start: int, stocks: list[int]) -> dict:
    """Breadth-first distances: steps to the nearest stocked tile and units within NEAR steps, per resource."""
    out = {r: {"distance": None, "nearest_stock": 0, "units_near": 0} for r in NEED}
    seen, layer, distance = {start}, [start], 0
    while layer and (distance <= NEAR or any(o["distance"] is None for o in out.values())):
        following = []
        for tile in sorted(layer):
            found = out.get(world.resource[tile])
            if found is not None and stocks[tile] > 0:
                if found["distance"] is None:
                    found["distance"], found["nearest_stock"] = distance, stocks[tile]
                if distance <= NEAR:
                    found["units_near"] += stocks[tile]
            for neighbor in world.neighbors[tile]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    following.append(neighbor)
        layer, distance = following, distance + 1
    return out


def _work(rows: list[dict]) -> dict:
    """What an NPC did in a list of its ticks."""
    gathers = [r for r in rows if r["type"] == "GATHER" and r["resource"] in NEED and r["units"]]
    return {
        "ticks": len(rows),
        "actions": dict(Counter(r["type"] for r in rows)),
        "gathers": len(gathers),
        "units": sum(r["units"] for r in gathers),
        "moves": sum(r["type"] == "MOVE" and r["resource"] in NEED for r in rows),
        "goals_lost": sum(r["goal_lost"] for r in rows),
    }


def _pooled(works: list[dict]) -> dict:
    ticks, gathers = sum(w["ticks"] for w in works), sum(w["gathers"] for w in works)
    if not ticks or not gathers:
        return {"npc_windows": len(works)}
    actions = sum((Counter(w["actions"]) for w in works), Counter())
    return {
        "npc_windows": len(works),
        "units_per_gather": round(sum(w["units"] for w in works) / gathers, 2),
        "moves_per_gather": round(sum(w["moves"] for w in works) / gathers, 2),
        "units_per_day": round(24 * sum(w["units"] for w in works) / ticks, 2),
        "goals_emptied_by_others_per_day": round(24 * sum(w["goals_lost"] for w in works) / ticks, 2),
        "share_of_ticks_percent": {a: round(100 * n / ticks, 1) for a, n in sorted(actions.items())},
    }


def diagnose(folder: Path, run: dict) -> dict:
    with RunStore(folder / run["database"]) as store:
        row = store.run(run["run_id"])
        scenario = RunConfig.from_dict(json.loads(row["config_json"])).scenario
        initial = json.loads(next(store.checkpoints(run["run_id"]))["state_json"])
        world, size = State.from_canonical(initial, scenario).world, initial["width"]
        projection = Projection(initial)
        stocks = [tile["stock"] for tile in initial["tiles"]]
        people = projection.people
        log: dict[str, list[dict]] = defaultdict(list)
        goals: dict[str, tuple[int, str]] = {}
        spells: dict[str, dict] = {}
        ended, collapses, daily = [], [], []
        cores = (event_core(r) for r in store.events(run["run_id"]))
        for tick, group in groupby(cores, key=lambda c: c["tick"]):
            for core in group:
                kind, payload, actor = core["kind"], core["payload"], core["actor_id"]
                projection.apply(core)
                if kind == "resource_regenerated":
                    stocks[payload["tile"]] = payload["after"]
                elif kind == "metabolism_changed":
                    # Everyone decides on the state that exists now, so distances and lost goals are measured here.
                    at_decision = list(stocks)
                    for change in payload["changes"]:
                        npc = people[change["npc_id"]]
                        if change["before"]["health"] > 0 == change["after"]["health"]:
                            here = npc["y"] * size + npc["x"]
                            spells[npc["id"]] = {"start": tick, "gifts": [], "on_stocked_tile": 0}
                            collapses.append(
                                {"npc_id": npc["id"], "tick": tick, "event_seq": core["seq"], "position": [npc["x"], npc["y"]],
                                 "needs": change["after"], "inventory": dict(npc["inventory"]),
                                 "missing": [r for r, need in NEED.items() if npc[need] >= 90],
                                 "island_units": {r: sum(s for t, s in enumerate(stocks) if world.resource[t] == r) for r in NEED},
                                 "reach": _reach(world, here, stocks)}
                            )  # fmt: skip
                        if npc["health"] == 0:
                            here = npc["y"] * size + npc["x"]
                            spells[npc["id"]]["on_stocked_tile"] += world.resource[here] in NEED and stocks[here] > 0
                elif kind in ("action_completed", "action_rejected"):
                    action = payload["action"]
                    units, resource = 0, action["resource"]
                    for delta in payload.get("resource_deltas", []):
                        if delta["location"] == "tile":
                            stocks[int(delta["id"])] += delta["delta"]
                            units -= delta["delta"]
                    lost = False
                    if actor in goals and action["type"] in ("MOVE", "GATHER", "REST"):
                        tile, wanted = goals[actor]
                        lost = at_decision[tile] == 0 and (action["type"] == "REST" or resource == wanted)
                        if lost or action["type"] != "REST":
                            del goals[actor]
                    if action["type"] == "MOVE" and resource in NEED and kind == "action_completed":
                        goals[actor] = (action["target_tile"], resource)
                    log[actor].append({"tick": tick, "type": action["type"], "resource": resource, "units": units, "goal_lost": lost})
                    if kind == "action_completed" and action["type"] == "GIFT" and people[core["target_id"]]["health"] == 0:
                        needs = {n: people[core["target_id"]][n] for n in NEED.values()}
                        spells[core["target_id"]]["gifts"].append({"tick": tick, "event_seq": core["seq"], "from": actor, "resource": resource} | needs)
                    if actor in spells and people[actor]["health"] > 0:
                        ended.append(spells.pop(actor) | {"npc_id": actor, "end": tick})
            if tick % 24 == 0:
                active = [n for n in people.values() if n["health"] > 0]
                daily.append({"day": tick // 24, "active": len(active), "reach": [_reach(world, n["y"] * size + n["x"], stocks) for n in active]})
        still_down = [spell | {"npc_id": npc, "end": None} for npc, spell in sorted(spells.items())]

    first = {}
    for collapse in collapses:
        first.setdefault(collapse["npc_id"], collapse)
    before, others = [], []
    never = [npc for npc in people if npc not in first]
    for npc, collapse in first.items():
        span = range(max(1, collapse["tick"] - WINDOW), collapse["tick"])
        before.append(_work([r for r in log[npc] if r["tick"] in span]))
        others += [_work([r for r in log[o] if r["tick"] in span]) for o in never]
    phases = []
    for start in range(1, row["last_tick"] // 24 + 1, 5):
        ticks = range(24 * (start - 1) + 1, 24 * (start + 4) + 1)
        down = {(s["npc_id"], t) for s in ended + still_down for t in range(s["start"], (s["end"] or row["last_tick"]) + 1)}
        works = [_work([r for r in rows if r["tick"] in ticks and (npc, r["tick"]) not in down]) for npc, rows in log.items()]
        reach = [x for d in daily if start <= d["day"] <= start + 4 for x in d["reach"]]
        phases.append({"days": f"{start}-{start + 4}", **_pooled(works), **_near(reach)})
    final = [t["stock"] for t in projection.state["tiles"]]
    active_tiles = [n["y"] * size + n["x"] for n in people.values() if n["health"] > 0]
    return {
        **{k: run[k] for k in ("name", "scenario", "population", "seed", "run_id")},
        "collapses": collapses,
        "first_collapses": len(first),
        "before_first_collapse": _pooled(before),
        "never_collapsed_same_ticks": _pooled(others),
        "phases": phases,
        "spells": {"recovered": ended, "not_recovered": still_down},
        "final_stock": {r: _final(world, final, r, active_tiles) for r in NEED},
    }


def _near(reach: list[dict]) -> dict:
    if not reach:
        return {}
    return {
        f"{r}_{name}": round(mean(x[r][key] for x in reach if x[r][key] is not None), 2)
        for r in NEED
        for name, key in (("steps_to_nearest", "distance"), ("units_on_nearest", "nearest_stock"), ("units_within_5_steps", "units_near"))
    }


def _final(world: World, stocks: list[int], resource: str, active: list[int]) -> dict:
    """Where the units left on the map are, relative to NPCs that can still walk."""
    tiles = [t for t, r in world.resource_tiles if r == resource]
    seen, layer, distance = dict.fromkeys(active, 0), list(dict.fromkeys(active)), 0
    while layer:
        distance += 1
        layer = [n for tile in layer for n in world.neighbors[tile] if n not in seen and seen.setdefault(n, distance) == distance]
    units = sum(stocks[t] for t in tiles)
    return {
        "units": units,
        "tiles": len(tiles),
        "tiles_with_0_or_1_unit": sum(stocks[t] <= 1 for t in tiles),
        "full_tiles": sum(stocks[t] == world.cap[t] for t in tiles),
        "units_more_than_5_steps_from_any_active_npc": sum(stocks[t] for t in tiles if seen.get(t, 999) > NEAR),
    }


def recovery_table(limit: int = 3) -> list[dict]:
    """Which stock in hand lets an NPC at zero health, hunger 100 and thirst 100 get up again, under the unchanged engine."""
    rows = []
    for level in (100, 60):
        for food in range(limit + 1):
            for water in range(limit + 1):
                zero = dict.fromkeys(RESOURCES, 0)
                npc = Npc(id="npc-000", name="Resident 000", tile=0, traits=Traits(50, 50, 50, 50), health=0, hunger=level, thirst=level,
                          energy=100, inventory=zero | {"food": food, "water": water})  # fmt: skip
                world = World(["plain"] + ["water"] * (64 * 64 - 1))
                state = State("0" * 64, 0, world, world.initial_stocks(), [npc], Ledger(*(dict(zero) for _ in range(5))), 0)
                state.ledger.initial_inventory = state.inventory_totals()
                head, up = GENESIS_HASH, None
                for _ in range(12):
                    result = step(state, head)
                    state, head = result.state, result.event_head_hash
                    if state.npcs[0].health > 0:
                        up = state.tick
                        break
                rows.append({"hunger_and_thirst": level, "food": food, "water": water, "gets_up_after_ticks": up})
    return rows


def _job(args: tuple[Path, dict]) -> dict:
    return diagnose(*args)


def _table(head: list[str], rows: list[list]) -> str:
    return "\n".join("| " + " | ".join(map(str, r)) + " |" for r in [head, ["---"] * len(head), *rows])


def summary(run: dict) -> dict:
    """The figures shown in the report for one run."""
    c, spells = run["collapses"], run["spells"]
    every = spells["recovered"] + spells["not_recovered"]
    missing = [(x, r) for x in c for r in x["missing"]]
    gifts = [g for s in every for g in s["gifts"]]
    return {
        "collapses": len(c),
        "steps_to_missing_resource_median": median(x["reach"][r]["distance"] for x, r in missing) if missing else None,
        "steps_to_missing_resource_max": max((x["reach"][r]["distance"] for x, r in missing), default=None),
        "units_on_that_tile_median": median(x["reach"][r]["nearest_stock"] for x, r in missing) if missing else None,
        "units_within_5_steps_median": median(x["reach"][r]["units_near"] for x, r in missing) if missing else None,
        "within_5_steps_percent": round(100 * mean(x["reach"][r]["distance"] <= NEAR for x, r in missing)) if missing else None,
        "missing_resource_in_hand": sum(x["inventory"][r] > 0 for x, r in missing),
        "recovered": len(spells["recovered"]),
        "down_at_end": len(spells["not_recovered"]),
        "ever_on_stocked_tile_while_down": sum(s["on_stocked_tile"] > 0 for s in every),
        "gifts_while_down": len(gifts),
        "gifts_with_other_need_70_or_more": sum(g["thirst" if g["resource"] == "food" else "hunger"] >= 70 for g in gifts),
    }


def report(runs: list[dict], table: list[dict]) -> str:
    hard = [r for r in runs if r["collapses"]]
    rows, work, phases, final = [], [], [], []
    for r in hard:
        s = summary(r)
        rows.append([r["name"], s["collapses"], f"{s['steps_to_missing_resource_median']} / {s['steps_to_missing_resource_max']}", s["units_on_that_tile_median"],
                     f"{s['within_5_steps_percent']}%", s["units_within_5_steps_median"], s["missing_resource_in_hand"], s["recovered"], s["down_at_end"], s["ever_on_stocked_tile_while_down"],
                     s["gifts_while_down"], s["gifts_with_other_need_70_or_more"]])  # fmt: skip
        for label, key in (("sắp kiệt sức", "before_first_collapse"), ("không bao giờ kiệt sức", "never_collapsed_same_ticks")):
            w = r[key]
            if "units_per_day" in w:
                share = w["share_of_ticks_percent"]
                work.append([r["name"], label, w["units_per_gather"], w["moves_per_gather"], w["units_per_day"], w["goals_emptied_by_others_per_day"], share.get("MOVE", 0), share.get("REST", 0)])  # fmt: skip
        f = r["final_stock"]
        final.append([r["name"], *(f"{f[k]['units']} / {f[k]['units_more_than_5_steps_from_any_active_npc']} / {f[k]['tiles_with_0_or_1_unit']} trên {f[k]['tiles']}" for k in NEED)])
    for name in sorted({(r["scenario"], r["population"]) for r in runs}):
        group = [r for r in runs if (r["scenario"], r["population"]) == name]
        for i in range(min(len(r["phases"]) for r in group)):
            p = [r["phases"][i] for r in group if "units_per_gather" in r["phases"][i]]
            if p:
                avg = lambda key, p=p: round(mean(x[key] for x in p), 2)  # noqa: E731
                phases.append([f"{name[0]}, {name[1]}", p[0]["days"], avg("units_per_gather"), avg("moves_per_gather"), avg("water_units_on_nearest"), avg("food_units_on_nearest"), avg("goals_emptied_by_others_per_day")])  # fmt: skip
    aid = [[t["hunger_and_thirst"], t["food"], t["water"], t["gets_up_after_ticks"] or "không"] for t in table]
    return f"""# Số liệu: vì sao NPC kiệt sức khi đảo vẫn còn tài nguyên

Phân tích chỉ đọc trên các run VS1. Engine không thay đổi. Dữ liệu đầy đủ: collapse_diagnosis.json. Các run Abundant không có lần kiệt sức nào.

## Tại thời điểm kiệt sức
Khoảng cách là số bước tới ô gần nhất còn loại tài nguyên đang thiếu (nhu cầu từ 90 trở lên), trung vị / lớn nhất.

{_table(["Run", "Lần kiệt sức", "Khoảng cách", "Đơn vị trên ô đó (trung vị)", "Có ô trong 5 bước", "Tổng đơn vị trong 5 bước (trung vị)", "Có sẵn trong túi", "Lần hồi phục", "Còn kiệt sức cuối run", "Từng nằm trên ô còn thức ăn/nước", "Quà nhận khi kiệt sức", "Quà đến khi nhu cầu kia từ 70"], rows)}

## Hiệu quả thu thập trong {WINDOW} tick trước lần kiệt sức đầu tiên
So với NPC không bao giờ kiệt sức trong cùng khoảng thời gian. Chỉ tính thức ăn và nước. Nhu cầu tối thiểu là 5,41 đơn vị mỗi ngày.

{_table(["Run", "Nhóm", "Đơn vị/lần thu thập", "Bước đi/lần thu thập", "Đơn vị/ngày", "Mục tiêu bị người khác lấy cạn/ngày", "% thời gian đi", "% thời gian nghỉ"], work)}

## Diễn biến theo thời gian (NPC còn hoạt động, trung bình 3 seed)
{_table(["Kịch bản, số NPC", "Ngày", "Đơn vị/lần thu thập", "Bước đi/lần thu thập", "Nước trên ô gần nhất", "Thức ăn trên ô gần nhất", "Mục tiêu bị lấy cạn/ngày"], phases)}

## Tài nguyên còn lại cuối run
Tổng đơn vị / phần cách mọi NPC còn hoạt động hơn {NEAR} bước / số ô chỉ còn 0 hoặc 1 đơn vị.

{_table(["Run", "Thức ăn", "Nước"], final)}

## Cần có gì trong túi để tự đứng dậy khi máu bằng 0
Chạy engine hiện tại, không sửa đổi, với một NPC dựng sẵn trong bộ nhớ (không phải dữ liệu của run nào).

{_table(["Đói và khát ban đầu", "Thức ăn", "Nước", "Hồi phục sau số tick"], aid)}
"""


def main() -> int:
    parser = argparse.ArgumentParser(prog="story.diagnosis")
    parser.add_argument("--dir", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    manifest = json.loads((args.dir / "manifest.json").read_text(encoding="utf-8"))
    args.out.mkdir(parents=True)
    with ProcessPoolExecutor(args.workers) as pool:
        runs = list(pool.map(_job, [(args.dir, run) for run in manifest["runs"]]))
    table = recovery_table()
    value = {"window_ticks": WINDOW, "near_steps": NEAR, "runs": [r | {"summary": summary(r)} for r in runs], "recovery_table": table}
    (args.out / "collapse_diagnosis.json").write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (args.out / "collapse_figures.md").write_text(report(runs, table), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
