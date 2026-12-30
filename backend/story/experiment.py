"""Run the 18 approved experiment runs into fresh databases and verify each one."""
import argparse
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from genesis.scenarios import SCENARIOS

ROOT = Path(__file__).resolve().parents[2]
SEEDS, POPULATIONS, TICKS = (42, 7, 2026), (30, 100), 720


def _cli(*args: object) -> dict:
    result = subprocess.run(
        [sys.executable, "-m", "genesis.cli", *map(str, args)], capture_output=True, text=True, cwd=ROOT, check=False
    )
    if result.returncode != 0:
        raise RuntimeError(f"{args}: exit {result.returncode}: {result.stderr.strip()}")
    return json.loads(result.stdout)


def _one(job: tuple[Path, str, int, int]) -> dict:
    folder, scenario, population, seed = job
    name = f"{scenario.split('-')[1].replace('v1', 'abundant')}-p{population}-s{seed}"
    db = folder / f"{name}.db"
    config = ROOT / "spec/config.default.json"
    run = _cli(
        "run", "--config", config, "--scenario", scenario, "--population", population, "--seed", seed, "--ticks", TICKS, "--db", db
    )
    verified = _cli("verify", "--db", db, "--run-id", run["run_id"])
    return {
        "name": name, "scenario": scenario, "population": population, "seed": seed, "database": db.name,
        "run_id": run["run_id"], "engine_version": run["engine_version"], "hashes": run["hashes"], "events": run["events"],
        "performance_while_parallel": run["performance"], "verification": verified,
    }  # fmt: skip


def main() -> None:
    parser = argparse.ArgumentParser(prog="story.experiment")
    parser.add_argument("--dir", type=Path, required=True, help="new folder for the run databases")
    parser.add_argument("--workers", type=int, default=9)
    args = parser.parse_args()
    folder = args.dir.resolve()
    folder.mkdir(parents=True)
    jobs = [(folder, scenario, p, seed) for p in reversed(POPULATIONS) for scenario in SCENARIOS for seed in SEEDS]
    with ThreadPoolExecutor(args.workers) as pool:
        runs = list(pool.map(_one, jobs))
    order = list(SCENARIOS)
    runs.sort(key=lambda r: (order.index(r["scenario"]), r["population"], SEEDS.index(r["seed"])))
    (folder / "manifest.json").write_text(json.dumps({"ticks": TICKS, "runs": runs}, indent=1), encoding="utf-8")
    print(f"{len(runs)} runs completed and verified in {folder}")


if __name__ == "__main__":
    main()
