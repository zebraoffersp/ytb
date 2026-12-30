"""The registered experiment of ADR 0013. Seeds, policies, thresholds and limits come from registration.json and are not repeated here.

Usage: python -m experiments.ep002 --plan                 (what would be run; runs nothing)
       python -m experiments.ep002 --run --out <folder>   (refused until approval.json names the checksum of the registration)
"""
import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from statistics import median

from app.persistence.store import RunStore
from app.services.simulation import Session, verify
from cinema.bundle import sha256
from genesis.config import RunConfig
from genesis.engine import initial_state, state_hash

from .detail import detail
from .measure import measure

ROOT = Path(__file__).resolve().parents[2]
FOLDER = ROOT / "artifacts" / "evidence" / "EP002-EXPERIMENT"
REGISTRATION, APPROVAL, PROTOCOL = FOLDER / "registration.json", FOLDER / "approval.json", FOLDER / "experiment_protocol.json"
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


def check_lock(protocol: Path = PROTOCOL) -> None:
    """The protocol names the files that make and judge the runs. A changed file stops the start."""
    locked = json.loads(protocol.read_text(encoding="utf-8"))["locked_files"]
    if (amended := protocol.with_name("amendment.json")).is_file():  # repairs are named one by one, with the reason
        locked |= {name: change["sha256_after"] for name, change in json.loads(amended.read_text(encoding="utf-8"))["files"].items()}
    changed = [name for name, digest in locked.items() if sha256(ROOT / name) != digest]
    if changed:
        raise NotApproved(f"changed after the protocol was locked: {', '.join(changed)}")


def one(rules: dict, item: dict, folder: Path = DATABASES) -> dict:
    began, path = time.perf_counter(), folder / item["database"]
    if path.exists():
        raise FileExistsError(path)
    with RunStore(path, writable=True) as store:
        session = Session.create(store, config_of(rules, item["seed"]), item["rules"])
        session.advance(rules["ticks"])
        run_id, simulated = session.run_id, time.perf_counter()
        verified = verify(store, run_id)["final_state"] == session.state_hash
        start = next(store.ticks(run_id))["state_hash"]
    checked = time.perf_counter()
    row = measure(path, run_id) | {"detail": detail(path, run_id)}
    seconds = {"simulate_and_store": simulated - began, "verify": checked - simulated, "measure": time.perf_counter() - checked}
    return row | {"policy": item["policy"], "database": path.name, "database_sha256": sha256(path), "start_state_hash": start, "verified": verified, "seconds": {k: round(v, 1) for k, v in seconds.items()}}


def _size(folder: Path) -> int:
    total = 0
    for p in folder.iterdir():
        try:
            total += p.stat().st_size
        except FileNotFoundError:  # SQLite removes its side files while this looks
            continue
    return total


def earlier(jobs: list[dict], out: Path, folder: Path = DATABASES) -> tuple[list[dict], list[dict]]:
    """After a broken supervisor: what was started is never started again. Returns the log of it and what is still to do."""
    log, rest = [], []
    for j in jobs:
        made = out / "work" / f"{j['policy']}-s{j['seed']}.json"
        if made.is_file():
            log.append({"policy": j["policy"], "seed": j["seed"], "status": "COMPLETED", "seconds": round(sum(json.loads(made.read_text(encoding="utf-8"))["seconds"].values()), 1), "exit_code": None, "error": None, "before_the_supervisor_was_repaired": True})
        elif (folder / j["database"]).exists():
            log.append({"policy": j["policy"], "seed": j["seed"], "status": "CRASH", "seconds": None, "exit_code": None, "error": "started before the supervisor broke and never finished"})
        else:
            rest.append(j)
    return log, rest


def supervise(jobs: list[dict], out: Path, command, limits: dict, workers: int, folder: Path = DATABASES, pause: float = 0.5) -> tuple[list[dict], dict]:
    """One process per run. Crash and timeout are recorded, nothing is repeated, and a limit for all stops everything."""
    began, waiting, busy, log, reached, peak = time.perf_counter(), list(jobs), [], [], None, 0
    while waiting or busy:
        while waiting and len(busy) < workers and not reached:
            item = waiting.pop(0)
            name = f"{item['policy']}-s{item['seed']}"
            errors = open(out / "work" / f"{name}.err", "w+", encoding="utf-8")
            busy.append((item, name, errors, time.perf_counter(), subprocess.Popen(command(item, out / "work" / f"{name}.json"), stdout=errors, stderr=errors)))
        time.sleep(pause)
        used, passed = _size(folder), time.perf_counter() - began
        peak = max(peak, used)
        if not reached and (used > limits["disk_bytes"] or shutil.disk_usage(folder).free < limits["disk_bytes"]):
            reached = "the limit for the disk was reached"
        if not reached and passed > limits["seconds_in_all"]:
            reached = "the limit for the whole time was reached"
        still = []
        for item, name, errors, started, process in busy:
            took, code = time.perf_counter() - started, process.poll()
            late = code is None and took > limits["seconds_per_run"]
            if code is None and not late and not reached:
                still.append((item, name, errors, started, process))
                continue
            if code is None:
                process.kill()
                process.wait()
            made = out / "work" / f"{name}.json"
            errors.seek(0)
            status = "COMPLETED" if code == 0 and made.is_file() else "TIMEOUT" if late else "STOPPED_BY_LIMIT" if code is None else "CRASH"
            log.append({"policy": item["policy"], "seed": item["seed"], "status": status, "seconds": round(took, 1), "exit_code": code, "error": None if status == "COMPLETED" else errors.read()[-2000:]})
            errors.close()
            with open(out / "run_log.jsonl", "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(log[-1]) + "\n")
            print(json.dumps(log[-1]), flush=True)
        busy = still
        if reached:
            log += [{"policy": j["policy"], "seed": j["seed"], "status": "NOT_STARTED", "seconds": 0, "exit_code": None, "error": reached} for j in waiting]
            waiting = []
    return log, {"seconds_in_all": round(time.perf_counter() - began, 1), "workers": workers, "peak_bytes": peak, "limit_reached": reached}


def run(out: Path, workers: int, go_on: bool = False) -> dict:
    check_approval()
    check_lock()
    rules = registration()
    jobs = plan(rules)
    if not go_on:
        DATABASES.mkdir(parents=True)
        (out / "work").mkdir(parents=True)
    before, rest = earlier(jobs, out)
    spent = json.loads((FOLDER / "amendment.json").read_text(encoding="utf-8"))["seconds_used_before"] if go_on else 0
    log, usage = supervise(rest, out, lambda j, made: [sys.executable, "-X", "utf8", "-m", "experiments.ep002", "--one", j["policy"], str(j["seed"]), "--out", str(made)], rules["limits"] | {"seconds_in_all": rules["limits"]["seconds_in_all"] - spent}, workers)
    log, usage = before + log, usage | {"seconds_used_before": spent}
    rows = [json.loads(p.read_text(encoding="utf-8")) for j in jobs if (p := out / "work" / f"{j['policy']}-s{j['seed']}.json").is_file()]
    result = conclude(rules, jobs, rows, log, usage)
    (out / "experiment_results.json").write_text(json.dumps(result, indent=1) + "\n", encoding="utf-8", newline="\n")
    return result


def conclude(rules: dict, jobs: list[dict], rows: list[dict], log: list[dict], usage: dict) -> dict:
    starts = {s: {state_hash(initial_state(RunConfig.from_dict(config_of(rules, s))))} for s in {j["seed"] for j in jobs}}
    for r in rows:
        starts[r["seed"]].add(r["start_state_hash"])
    series = json.loads((ROOT / "production" / "series.json").read_text(encoding="utf-8"))
    world = next(w for w in series["worlds"] if w["seed"] == rules["story_world"]["seed"])
    archive = ROOT / json.loads(PROTOCOL.read_text(encoding="utf-8"))["story_world"]["archive"]
    base = measure(archive, world["run_id"]) | {"detail": detail(archive, world["run_id"]), "policy": "A", "archived": True}
    with RunStore(archive) as store:
        base["start_state_hash"] = next(store.ticks(world["run_id"]))["state_hash"]
    starts[base["seed"]].add(base["start_state_hash"])
    parts = {v: ([j for j in jobs if j["verdict"] == v], [r for r in rows if (r["seed"] in rules["seeds"]) == v]) for v in (True, False)}
    status = {v: technical(j, r, {s: h for s, h in starts.items() if (s in rules["seeds"]) == v}, usage["limit_reached"] if len(r) < len(j) else None) for v, (j, r) in parts.items()}
    result = {"format": "genesis-experiment-result-v1", "registration_sha256": sha256(REGISTRATION), "protocol_sha256": sha256(PROTOCOL), "technical": status[True], "technical_story_world": status[False]}
    if status[True]["status"] == "TECHNICAL_PASS":
        by = {p: {r["seed"]: r for r in parts[True][1] if r["policy"] == p} for p in rules["policies"]}
        result["hypothesis"] = {f"{b} against {a}": hypothesis(rules, by[a], by[b]) for b, a in rules["verdict"]["comparisons"]}
    else:
        result["hypothesis"] = {f"{b} against {a}": {"status": "HYPOTHESIS_INCONCLUSIVE", "finding": "the runs do not allow a verdict"} for b, a in rules["verdict"]["comparisons"]}
    result["material_exists"] = story_potential(status[False]["status"], base, parts[False][1])
    return result | {"start_state_hashes": {str(s): sorted(h) for s, h in sorted(starts.items())}, "usage": usage, "log": log, "story_world_policy_A": base, "runs": rows}


def main() -> int:
    parser = argparse.ArgumentParser(prog="experiments.ep002")
    step = parser.add_mutually_exclusive_group(required=True)
    step.add_argument("--plan", action="store_true")
    step.add_argument("--run", action="store_true")
    step.add_argument("--continue", dest="go_on", action="store_true", help="only runs that were never started; needs amendment.json")
    step.add_argument("--one", nargs=2, metavar=("POLICY", "SEED"), help="one registered run; used by --run")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--workers", type=int, default=9)
    args = parser.parse_args()
    if args.plan:
        jobs = plan(registration())
        print(json.dumps({"runs": len(jobs), "for_the_verdict": sum(j["verdict"] for j in jobs), "registration_sha256": sha256(REGISTRATION), "approved": APPROVAL.is_file(), "jobs": jobs}, indent=1))
        return 0
    if args.out is None:
        parser.error("--run needs --out")
    if args.one:
        check_approval()
        check_lock()
        rules = registration()
        item = next(j for j in plan(rules) if [j["policy"], str(j["seed"])] == args.one)
        args.out.write_text(json.dumps(one(rules, item)), encoding="utf-8")
        return 0
    try:
        result = run(args.out, args.workers, args.go_on)
    except NotApproved as exc:
        print(f"NOT STARTED: {exc}")
        return 1
    print(json.dumps({k: result[k] for k in ("technical", "technical_story_world", "hypothesis", "material_exists", "usage")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
