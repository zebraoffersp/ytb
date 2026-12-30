"""Headless run without a database; also the shared summary of measured ticks."""
import hashlib
import json
import platform
import time
from collections import Counter
from pathlib import Path

import psutil

from . import ENGINE_VERSION, SCHEMA_VERSION
from .canonical import GENESIS_HASH, canonical_bytes
from .config import RunConfig
from .engine import initial_state, state_hash, step
from .metrics import initial_metrics, tick_metrics
from .world import RNG_ALGORITHM_ID


def _peak_rss_bytes() -> int:
    memory = psutil.Process().memory_info()
    return getattr(memory, "peak_wset", memory.rss)


def performance(seconds: list[float], scope: str) -> dict:
    """Timing and memory of this process. Diagnostic only; never part of the state."""
    ordered = sorted(seconds)
    return {
        "scope": scope,
        "tick_ms_median": round(ordered[len(ordered) // 2] * 1000, 3),
        "tick_ms_p95": round(ordered[max(0, -(-len(ordered) * 95 // 100) - 1)] * 1000, 3),
        "ticks_per_second": round(len(seconds) / sum(seconds), 1),
        "peak_rss_mib": round(_peak_rss_bytes() / 2**20, 1),
    }


def identity(config: RunConfig) -> dict:
    return {
        "engine_version": ENGINE_VERSION,
        "schema_version": SCHEMA_VERSION,
        "rng_algorithm": RNG_ALGORITHM_ID,
        "python": platform.python_version(),
        "scenario": config.scenario_version,
        "seed": config.seed,
        "population": config.population,
    }


def observed(rows: list[dict]) -> dict:
    completed: Counter[str] = Counter()
    rejected: Counter[str] = Counter()
    for row in rows:
        completed.update(row["action_counts"])
        rejected.update(row["rejected_counts"])
    return {
        "min_active": min(row["alive"] for row in rows),
        "lowest_health": min(row["needs"]["health"]["min"] for row in rows),
        "actions_completed": dict(sorted(completed.items())),
        "actions_rejected": dict(sorted(rejected.items())),
        "final": rows[-1],
    }


def run(raw_config: dict, ticks: int, out: Path | None = None) -> dict:
    """Run from tick 0 and return a summary. `out` must not exist yet; it receives the raw data."""
    config = RunConfig.from_dict(raw_config)
    if not 1 <= ticks <= config.max_ticks:
        raise ValueError(f"ticks must be in 1..{config.max_ticks} (max_ticks)")
    if out is not None:
        out.mkdir(parents=True)

    state = initial_state(config)
    initial_hash, metrics = state_hash(state), initial_metrics(state)
    if out is not None:
        (out / "config.json").write_bytes(canonical_bytes(raw_config))
        (out / "initial_state.json").write_bytes(canonical_bytes(state.to_canonical()))

    head, final_hash = GENESIS_HASH, initial_hash
    trajectory = hashlib.sha256()
    seconds, rows, lines = [], [], []
    for _ in range(ticks):
        started = time.perf_counter()
        result = step(state, head)
        seconds.append(time.perf_counter() - started)
        state, head, final_hash = result.state, result.event_head_hash, result.state_hash
        metrics = tick_metrics(result, metrics)
        rows.append(metrics)
        lines.append(metrics | {"state_hash": final_hash, "event_head_hash": head})
        trajectory.update(bytes.fromhex(final_hash) + bytes.fromhex(head))

    summary = identity(config) | {
        "ticks": ticks,
        "hashes": {
            "config": config.config_hash,
            "initial_state": initial_hash,
            "final_state": final_hash,
            "event_head": head,
            "all_ticks": trajectory.hexdigest(),
        },
        "events": state.last_seq,
        "observed": observed(rows),
        "performance": performance(seconds, "engine step incl. invariants and hashing; no database"),
    }
    if out is not None:
        (out / "ticks.ndjson").write_bytes(b"".join(canonical_bytes(line) + b"\n" for line in lines))
        (out / "final_state.json").write_bytes(canonical_bytes(state.to_canonical()))
        (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8", newline="\n")
    return summary
