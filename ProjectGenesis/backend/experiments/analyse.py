"""Everything of VS4.2 that is worked out after the runs. Reads stored runs, runs nothing new.

Usage: python -m experiments.analyse --out artifacts/evidence/EP002-EXPERIMENT
"""
import argparse
import csv
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

from app.persistence.store import RunStore

from . import score
from .ep002 import DATABASES, PROTOCOL, ROOT
from .fate import first_difference, parting, trace

COLUMNS = {
    "residents_affected": ("residents_affected",), "collapses": ("collapses",),
    "collapses_thirst_only": ("collapses_by_cause", "thirst_only"), "collapses_hunger_only": ("collapses_by_cause", "hunger_only"), "collapses_both": ("collapses_by_cause", "both"),
    "resident_hours_at_zero": ("time_at_zero", "resident_hours"), "share_of_time_at_zero": ("time_at_zero", "share"), "median_spell_hours": ("time_at_zero", "median_spell_hours"), "longest_spell_hours": ("time_at_zero", "longest_spell_hours"),
    "recoveries": ("detail", "recoveries"), "at_zero_at_the_end": ("detail", "end", "at_zero_health"),
    "health_at_the_end_mean": ("detail", "end", "health", "mean"), "health_at_the_end_median": ("detail", "end", "health", "median"), "mean_health": ("mean_health",),
    "steps": ("walking", "steps"), "steps_for_water": ("walking", "steps_for_water"), "steps_for_food": ("walking", "steps_for_food"),
    "water_gathered": ("detail", "gathered", "water"), "food_gathered": ("detail", "gathered", "food"), "wood_gathered": ("detail", "gathered", "wood"), "stone_gathered": ("detail", "gathered", "stone"),
    "water_consumed": ("detail", "consumed", "water"), "food_consumed": ("detail", "consumed", "food"), "water_per_gather": ("water_gathered", "units_per_gather"),
    "springs_emptied_before_arrival": ("competition", "water_goals_emptied_before_arrival"), "food_emptied_before_arrival": ("competition", "food_goals_emptied_before_arrival"), "gathers_refused_for_conflict": ("competition", "gathers_refused_for_conflict"), "residents_per_water_goal": ("competition", "residents_per_water_goal_mean"),
    "steps_to_nearest_water": ("access", "water", "steps_to_nearest_mean"), "steps_to_nearest_food": ("access", "food", "steps_to_nearest_mean"),
    "springs": ("detail", "map", "water", "tiles"), "springs_used": ("detail", "springs_used"), "water_on_map_at_start": ("detail", "map", "water", "units_at_start"), "water_on_map_at_end": ("detail", "map", "water", "units_at_end"), "food_on_map_at_start": ("detail", "map", "food", "units_at_start"), "food_on_map_at_end": ("detail", "map", "food", "units_at_end"),
    "share_of_springs_empty": ("detail", "map", "water", "share_of_tiles_empty_mean_of_days"), "share_of_water_from_5_busiest": ("detail", "share_of_water_from_5_busiest_springs"),
    "gifts": ("detail", "gifts"), "trades": ("detail", "trades"), "database_bytes": ("detail", "database_bytes"),
}  # fmt: skip


def value(row: dict, column: str):
    for key in COLUMNS[column]:
        row = row[key]
    return row


def _spread(values: list) -> dict:
    """Without a collapse there is no length of one: such seeds are counted, not replaced by a number."""
    known = [v for v in values if v is not None]
    return ({"median": median(known), "min": min(known), "max": max(known)} if known else {"median": None, "min": None, "max": None}) | ({"seeds_without_value": len(values) - len(known)} if len(known) < len(values) else {})


def summary(runs: list[dict], seeds: list[int]) -> dict:
    """Median, least and most of twelve seeds, per policy and for the paired difference to policy A."""
    by = {(r["policy"], r["seed"]): r for r in runs}
    out = {}
    for c in COLUMNS:
        out[c] = {p: _spread([value(by[p, s], c) for s in seeds]) for p in "ABC"}
        for p in "BC":
            both = [(value(by[p, s], c), value(by["A", s], c)) for s in seeds]
            gaps = [None if None in pair else pair[0] - pair[1] for pair in both]
            out[c][f"{p} minus A"] = _spread(gaps) | {"seeds_lower": sum(g is not None and g < 0 for g in gaps), "seeds_higher": sum(g is not None and g > 0 for g in gaps)}
    return out


def _at_zero(place: tuple[Path, str]) -> list[int]:
    with RunStore(place[0]) as store:
        return [json.loads(t["metrics_json"])["incapacitated"] for t in store.ticks(place[1], 1)]


def main() -> int:
    parser = argparse.ArgumentParser(prog="experiments.analyse")
    parser.add_argument("--out", type=Path, required=True)
    out = parser.parse_args().out
    protocol, result = json.loads(PROTOCOL.read_text(encoding="utf-8")), json.loads((out / "experiment_results.json").read_text(encoding="utf-8"))
    who, seeds = protocol["story_world"]["resident"], protocol["seeds"]
    runs, base = result["runs"], result["story_world_policy_A"]
    place = {(r["policy"], r["seed"]): (DATABASES / r["database"], r["run_id"]) for r in runs}
    world = base["seed"]
    place["A", world] = (ROOT / protocol["story_world"]["archive"], base["run_id"])
    story = {r["policy"]: r for r in [base, *runs] if r["seed"] == world}
    pairs = [(p, s) for s in (*seeds, world) for p in "BC" if ("A", s) in place and (p, s) in place]
    with ProcessPoolExecutor(12) as pool:
        partings = {k: pool.submit(parting, place["A", k[1]], place[k]) for k in pairs}
        traces = {p: pool.submit(trace, *place[p, world], who) for p in story}
        partings, traces = {k: v.result() for k, v in partings.items()}, {k: v.result() for k, v in traces.items()}
        firsts = {p: pool.submit(first_difference, place["A", world], place[p, world], (traces["A"]["hours"], traces[p]["hours"]), who) for p in story if p != "A"}
        firsts = {p: f.result() for p, f in firsts.items()}

    def write(name: str, data: dict) -> None:
        (out / name).write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")

    with open(out / "per_seed_comparison.csv", "w", encoding="utf-8", newline="") as f:
        table = csv.writer(f, lineterminator="\n")
        table.writerow(["seed", "for_the_verdict", "policy", "run_id", *COLUMNS, "residents_affected_minus_A", "first_tick_unlike_A", "seconds"])
        rows = {(r["policy"], r["seed"]): r for r in [*runs, base]}
        for s in (*seeds, world):
            for p in "ABC":
                if r := rows.get((p, s)):
                    ref = rows.get(("A", s))
                    table.writerow([s, s in seeds, p, r["run_id"], *(value(r, c) for c in COLUMNS), r["residents_affected"] - ref["residents_affected"] if ref else "", partings[p, s]["first_tick"] if (p, s) in partings else "", round(sum(r["seconds"].values()), 1) if "seconds" in r else ""])
    if result["technical"]["status"] == "TECHNICAL_PASS":
        write("summary.json", summary([r for r in runs if r["seed"] in seeds], seeds))
    write(f"resident_{who.removeprefix('npc-')}_comparison.json", {"format": "genesis-resident-comparison-v1", "npc_id": who, "seed": world, "note": "A is the archived run and was not made again. An hour is one tick.", "first_other_action_than_A": firsts, "versions": traces})

    evidence = {
        "PROVEN_BY_DESIGN": "Same start state, same deterministic engine, only the rule for springs differs. So every difference between two runs of a seed is an effect of the rule, but this does not say by which path.",
        "RECOMPUTED": "The decision was made again on the stored state, and one changed input alone gave the other action.",
        "STORED_EVENT": "Read from an event with its number.",
        "OBSERVED_ASSOCIATION": "Seen together. Not tested, and not to be told as a cause.",
    }
    items = [{"claim": f"seed {s}: {p} parts from A in hour {x['first_tick']}", "label": "RECOMPUTED" if x.get("every_stored_action_recomputed_from_the_shared_state") else "OBSERVED_ASSOCIATION"} | x for (p, s), x in partings.items()]
    for p, x in firsts.items():
        if x:
            items.append({"claim": f"{who} first acts otherwise under {p} in hour {x['tick']}", "label": x["label"]} | x)
    for p, t in traces.items():
        items += [{"claim": f"{who} reaches zero health under {p}: {c['cause']}", "label": "STORED_EVENT", "run_id": t["run_id"]} | c for c in t["collapses"]]
        items += [{"claim": f"{who} is above zero again under {p}", "label": "STORED_EVENT", "run_id": t["run_id"]} | c for c in t["spells"] if c["to"]]
    for p, t in traces.items():
        if p != "A":
            gap = {k: [traces["A"]["summary"][k], t["summary"][k]] for k in ("ever_at_zero", "collapses", "hours_at_zero", "at_zero_at_the_end")}
            items.append({"claim": f"the record of {who} under A and {p}", "label": "PROVEN_BY_DESIGN", "A_and_other": gap, "path_from_first_other_action_to_the_end": "OBSERVED_ASSOCIATION"})
    write("causal_evidence.json", {"format": "genesis-causal-evidence-v1", "labels": evidence, "items": items})

    rubric, scores = protocol["story_potential"], {}
    curves = {p: _at_zero(place[p, world]) for p in story}
    for p in [p for p in story if p != "A"]:
        less = [v for v in result["hypothesis"][f"{p} against A"].get("reduction_by_seed", {}).values()]
        parts = {
            "fate_difference": score.fate(rubric["fate_difference"], traces["A"], traces[p], story["A"], story[p]),
            "causal_evidence": score.causes(partings[p, world], firsts[p], traces["A"], traces[p]),
            "community_effect": score.community(rubric["community_effect"], less) if less else {"points": 0, "reason": "no verdict"},
            "surprise": {"points": None, "status": score.HUMAN}, "new_analysis": {"points": None, "status": score.HUMAN},
            "can_be_shown": score.visible(rubric["can_be_shown"], traces["A"], traces[p], (curves["A"], curves[p]), 64),
        }  # fmt: skip
        scores[p] = {"criteria": parts, "total": score.total(rubric, {k: v["points"] for k, v in parts.items()})}
    write("story_potential.json", {"format": "genesis-story-potential-v1", "scores": scores, "residents_at_zero_by_hour": curves})
    print(json.dumps({"scores": {p: s["total"] for p, s in scores.items()}, "firsts": firsts, "summaries": {p: t["summary"] for p, t in traces.items()}}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
