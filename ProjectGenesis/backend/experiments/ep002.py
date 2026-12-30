"""The registered experiment of ADR 0013. Seeds, policies, thresholds and limits come from registration.json and are not repeated here.

Usage: python -m experiments.ep002 --plan                 (what would be run; runs nothing)
       python -m experiments.ep002 --run --out <folder>   (refused until approval.json names the checksum of the registration)
"""
import argparse
import json
import shutil
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import median

from app.persistence.store import RunStore
from app.services.simulation import Session, verify
from cinema.bundle import sha256
from genesis.config import RunConfig
from genesis.engine import initial_state, state_hash

from .measure import measure

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "artifacts" / "evidence" / "EP002-EXPERIMENT"
REGISTRATION, APPROVAL = FOLDER / "registration.json", FOLDER / "approval.json"
DATABASES = ROOT / "data" / "ep002"


class NotApproved(RuntimeError):
    """The experiment may not start."""


def registration(path: Path = REGISTRATION) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def plan(rules: dict) -> list[dict]:
    """Every run: twelve seeds with three policies for the verdict, and the story world."""
    jobs = [{"policy": p, "seed": s, "verdict": True} for s in rules["seeds"] for p in rules["policies"]]
    jobs += [{"policy": p, "seed": rules["story_world"]["seed"], "verdict": False} for p in rules["story_world"]["policies"]]
    return [j | {"rules": rules["policies"][j["policy"]]["rules"], "database": f"{j['policy']}-s{j['seed']}.db"} for j in jobs]


def config_of(rules: dict, seed: int) -> dict:
    default = json.loads((ROOT / "spec" / "config.default.json").read_text(encoding="utf-8"))
    return default | {"scenario_version": rules["scenario"], "population": rules["population"], "max_ticks": rules["ticks"], "seed": seed}


def check_approval(registered: Path = REGISTRATION, approval: Path = APPROVAL) -> None:
    if not approval.is_file():
        raise NotApproved("the user has not approved the start of the experiment")
    if json.loads(approval.read_text(encoding="utf-8")).get("registration_sha256") != sha256(registered):
        raise NotApproved("the approval belongs to another registration")


def technical(jobs: list[dict], rows: list[dict], starts: dict[int, set[str]], limit_reached: str | None = None) -> dict:
    """`rows`: measured runs with `verified`; `starts`: seed -> hashes of the first state."""
    found = {(r["seed"], r["rules"]) for r in rows}
    wanted = {(j["seed"], j["rules"]) for j in jobs}
    faults = [f"seed {r['seed']}, {r['rules']}: does not verify" for r in rows if not r["verified"]]
    faults += [f"seed {s}: the policies start from different states" for s, hashes in starts.items() if len(hashes) != 1]
    faults += [f"seed {s}, {r}: not registered" for s, r in sorted(found - wanted)]
    if len(found) != len(rows):
        faults.append("a run is there twice")
    waiting = [f"seed {s}, {r}: missing" for s, r in sorted(wanted - found)] + ([limit_reached] if limit_reached else [])
    return {"status": "TECHNICAL_FAIL" if faults else "TECHNICAL_BLOCKED" if waiting else "TECHNICAL_PASS", "problems": faults + waiting}


def hypothesis(rules: dict, base: dict[int, dict], other: dict[int, dict]) -> dict:
    """Paired by seed; `base` is policy A. A result that is not supported is a result, not an error."""
    limits, seeds = rules["verdict"], rules["seeds"]
    if set(base) != set(seeds) or set(other) != set(seeds):
        raise ValueError("every registered seed is needed, and no other")
    less = [base[s][limits["main_measure"]] - other[s][limits["main_measure"]] for s in seeds]
    zero = [median(side[s]["time_at_zero"]["share"] for s in seeds) for side in (base, other)]
    better, worse = sum(d > 0 for d in less), sum(d < 0 for d in less)
    supported = better >= limits["seeds_better_at_least"] and median(less) >= limits["median_reduction_at_least"] and zero[1] <= zero[0]
    return {
        "status": "HYPOTHESIS_SUPPORTED" if supported else "HYPOTHESIS_NOT_SUPPORTED",
        "finding": "fewer residents affected" if supported else "more residents affected" if worse >= limits["seeds_worse_at_least"] else "no improvement shown",
        "seeds_better": better, "seeds_worse": worse, "seeds_equal": len(seeds) - better - worse, "reduction_by_seed": dict(zip(seeds, less)), "median_reduction": median(less), "median_share_of_time_at_zero": zero,
    }  # fmt: skip


def story_potential(technical_status: str, base: dict, others: list[dict]) -> dict:
    """Is there anything to show beside EP001? Says nothing about how good the story is."""
    changed = {o["rules"]: sorted(set(base["affected"]) ^ set(o["affected"])) for o in others}
    good = technical_status == "TECHNICAL_PASS" and any(changed.values())
    return {"status": "STORY_POTENTIAL_PASS" if good else "STORY_POTENTIAL_FAIL", "residents_with_another_fate": changed}


def _one(job: tuple[Path, dict, dict]) -> dict:
    folder, rules, item = job
    began, path = time.perf_counter(), folder / item["database"]
    with RunStore(path, writable=True) as store:
        session = Session.create(store, config_of(rules, item["seed"]), item["rules"])
        session.advance(rules["ticks"])
        run_id = session.run_id
        verified = verify(store, run_id)["final_state"] == session.state_hash
    return measure(path, run_id) | {"policy": item["policy"], "database": path.name, "database_sha256": sha256(path), "verified": verified, "seconds": round(time.perf_counter() - began, 1)}


def run(out: Path, workers: int) -> dict:
    check_approval()
    rules = registration()
    jobs, limits, began = plan(rules), rules["limits"], time.perf_counter()
    DATABASES.mkdir(parents=True)
    out.mkdir(parents=True)
    rows, reached = [], None
    # In groups, so that a reached limit stops the experiment before the next runs start
    with ProcessPoolExecutor(workers) as pool:
        for i in range(0, len(jobs), workers):
            rows += pool.map(_one, [(DATABASES, rules, j) for j in jobs[i : i + workers]])
            used = sum(p.stat().st_size for p in DATABASES.iterdir())
            if max(r["seconds"] for r in rows) > limits["seconds_per_run"] or time.perf_counter() - began > limits["seconds_in_all"] or used > limits["disk_bytes"] or shutil.disk_usage(ROOT).free < limits["disk_bytes"]:
                reached = f"a limit was reached after {len(rows)} runs"
                break
    starts = {}
    for r in rows:
        with RunStore(DATABASES / r["database"]) as store:
            starts.setdefault(r["seed"], set()).add(next(store.ticks(r["run_id"]))["state_hash"])
    for seed in starts:
        starts[seed].add(state_hash(initial_state(RunConfig.from_dict(config_of(rules, seed)))))
    result = {"registration_sha256": sha256(REGISTRATION), "technical": technical(jobs, rows, starts, reached), "hypothesis": {}, "story_potential": None, "runs": rows}
    if result["technical"]["status"] == "TECHNICAL_PASS":
        by = {p: {r["seed"]: r for r in rows if r["policy"] == p and r["seed"] in rules["seeds"]} for p in rules["policies"]}
        result["hypothesis"] = {f"{b} against {a}": hypothesis(rules, by[a], by[b]) for b, a in rules["verdict"]["comparisons"]}
        series = json.loads((ROOT / "production" / "series.json").read_text(encoding="utf-8"))
        world = next(w for w in series["worlds"] if w["seed"] == rules["story_world"]["seed"])
        base = measure(ROOT / "data" / "vs1" / "balanced-p100-s2026.db", world["run_id"])
        result["story_potential"] = story_potential(result["technical"]["status"], base, [r for r in rows if r["seed"] == rules["story_world"]["seed"]])
    (out / "result.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(prog="experiments.ep002")
    step = parser.add_mutually_exclusive_group(required=True)
    step.add_argument("--plan", action="store_true")
    step.add_argument("--run", action="store_true")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    if args.plan:
        jobs = plan(registration())
        print(json.dumps({"runs": len(jobs), "for_the_verdict": sum(j["verdict"] for j in jobs), "registration_sha256": sha256(REGISTRATION), "approved": APPROVAL.is_file(), "jobs": jobs}, indent=1))
        return 0
    if args.out is None:
        parser.error("--run needs --out")
    try:
        result = run(args.out, args.workers)
    except NotApproved as exc:
        print(f"NOT STARTED: {exc}")
        return 1
    print(json.dumps({k: result[k] for k in ("technical", "hypothesis", "story_potential")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
