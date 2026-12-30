"""Create, advance, recover and verify stored runs."""
import json
import sqlite3
from collections.abc import Callable, Iterator
from itertools import groupby

from app.persistence.store import CHECKPOINT_INTERVAL, RunStore, event_core
from genesis import SCHEMA_VERSION
from genesis.canonical import GENESIS_HASH, canonical_bytes, chain, digest
from genesis.config import ConfigError, RunConfig
from genesis.engine import Policy, State, initial_state, state_hash, step
from genesis.metrics import initial_metrics, tick_metrics
from genesis.reducer import Projection

from .rules import BASE, RULES, decide_of


class IntegrityError(RuntimeError):
    """Stored history is damaged or does not follow from the rules. It is reported, never repaired."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise IntegrityError(message)


class Session:
    """The one advancing run. All state held here is already committed."""

    def __init__(self, store: RunStore, run_id: str, state: State, hash_: str, head: str, metrics: dict, max_ticks: int, rules: str = BASE):
        self.store = store
        self.run_id = run_id
        self.state = state
        self.state_hash = hash_
        self.event_head_hash = head
        self.metrics = metrics
        self.max_ticks = max_ticks
        self.decide = decide_of(rules)

    @classmethod
    def create(cls, store: RunStore, raw_config: dict, rules: str = BASE) -> "Session":
        decide_of(rules)  # unknown rules are refused before anything is stored
        config = RunConfig.from_dict(raw_config)
        state = initial_state(config)
        hash_, metrics = state_hash(state), initial_metrics(state)
        run_id = store.create_run(raw_config, state.to_canonical(), hash_, metrics, rules)
        return cls(store, run_id, state, hash_, GENESIS_HASH, metrics, config.max_ticks, rules)

    @classmethod
    def resume(cls, store: RunStore, run_id: str) -> "Session":
        """Recover from the last checkpoint and re-execute the ticks after it against the stored history."""
        store.pause_interrupted_runs()
        run = store.run(run_id)
        config = _check_identity(run)
        _check_history(store, run)
        checkpoint = list(store.checkpoints(run_id))[-1]
        raw_state = json.loads(checkpoint["state_json"])
        _require(digest(raw_state) == checkpoint["state_hash"], f"checkpoint {checkpoint['tick']} hash mismatch")
        ticks = store.ticks(run_id, checkpoint["tick"])
        start = next(ticks)
        _require(start["state_hash"] == checkpoint["state_hash"], f"checkpoint {checkpoint['tick']} differs from its tick")
        state, head, metrics = _re_execute(
            store, run_id, State.from_canonical(raw_state, config.scenario), start["event_head_hash"], json.loads(start["metrics_json"]), ticks, decide_of(run["engine_version"])
        )  # fmt: skip
        return cls(store, run_id, state, run["state_hash"], head, metrics, config.max_ticks, run["engine_version"])

    def advance(self, ticks: int, on_tick: Callable[[dict], None] = lambda row: None) -> None:
        if not 1 <= ticks <= self.max_ticks - self.state.tick:
            raise ValueError(f"ticks must be in 1..{self.max_ticks - self.state.tick} (max_ticks {self.max_ticks})")
        self.store.set_status(self.run_id, "running")
        try:
            for _ in range(ticks):
                self._tick()
                on_tick(self.metrics)
        except Exception:
            self.store.set_status(self.run_id, "paused", "TICK_FAILED")
            raise
        self.store.set_status(self.run_id, "paused")

    def _tick(self) -> None:
        result = step(self.state, self.event_head_hash, self.decide)
        metrics = tick_metrics(result, self.metrics)
        self.store.commit_tick(self.run_id, self.state_hash, result, metrics)
        # Only reached after COMMIT; a failed tick leaves this session at the last committed state.
        self.state, self.state_hash = result.state, result.state_hash
        self.event_head_hash, self.metrics = result.event_head_hash, metrics


def _check_identity(run: sqlite3.Row) -> RunConfig:
    try:
        config = RunConfig.from_dict(json.loads(run["config_json"]))
    except ConfigError as exc:
        raise IntegrityError(f"stored config is invalid: {exc}") from exc
    _require(config.config_hash == run["config_hash"], "config hash mismatch")
    _require(run["schema_version"] == SCHEMA_VERSION, f"unknown schema version {run['schema_version']}")
    _require(
        run["engine_version"] in RULES,
        f"run was created by engine {run['engine_version']}, this is {BASE}",
    )
    return config


def _events_by_tick(store: RunStore, run_id: str, from_tick: int) -> Iterator[tuple[int, list[sqlite3.Row]]]:
    for tick, rows in groupby(store.events(run_id, from_tick), key=lambda row: row["tick"]):
        yield tick, list(rows)


def _check_history(store: RunStore, run: sqlite3.Row, on_tick: Callable[[int, str, list[dict]], None] | None = None) -> None:
    """Sequence, hash chain, tick rows and run head, recomputed from the stored payloads."""
    ticks = store.ticks(run["id"])
    first = next(ticks, None)
    _require(first is not None and first["tick"] == 0 and first["last_seq"] == 0, "tick 0 is missing")
    _require(first["event_head_hash"] == GENESIS_HASH, "tick 0 has a wrong event head")
    head, seq, last = GENESIS_HASH, 0, first
    groups = _events_by_tick(store, run["id"], 0)
    for row in ticks:
        tick = row["tick"]
        _require(tick == last["tick"] + 1, f"tick {last['tick'] + 1} is missing")
        group_tick, events = next(groups, (None, []))
        _require(group_tick == tick, f"events of tick {tick} are missing or out of order")
        cores = []
        for event in events:
            seq += 1
            _require(event["seq"] == seq, f"event sequence gap: expected {seq}, found {event['seq']}")
            core = event_core(event)
            _require(event["prev_hash"] == head, f"event {seq} does not link to its predecessor")
            head = chain(head, core)
            _require(event["event_hash"] == head, f"event {seq} hash mismatch")
            _require(canonical_bytes(core["payload"]).decode("utf-8") == event["payload_json"], f"event {seq} is not canonical")
            cores.append(core)
        closing = cores[-1]
        _require(
            closing["kind"] == "tick_state" and closing["payload"] == {"state_hash": row["state_hash"]},
            f"tick {tick} does not end with its state hash",
        )
        _require((row["event_head_hash"], row["last_seq"]) == (head, seq), f"tick {tick} head differs from its events")
        if on_tick:
            on_tick(tick, row["state_hash"], cores)
        last = row
    _require(next(groups, None) is None, "events exist after the last tick")
    stored = (run["last_tick"], run["last_seq"], run["state_hash"], run["event_head_hash"])
    _require(stored == (last["tick"], seq, last["state_hash"], head), "run head differs from its last tick")


def _re_execute(
    store: RunStore, run_id: str, state: State, head: str, metrics: dict, ticks: Iterator[sqlite3.Row], decide: Policy
) -> tuple[State, str, dict]:
    """Run the engine again and compare every event, hash and metric with the stored ones."""
    groups = _events_by_tick(store, run_id, state.tick + 1)
    for row in ticks:
        result = step(state, head, decide)
        metrics = tick_metrics(result, metrics)
        tick = result.state.tick
        _, events = next(groups, (None, []))
        _require(
            [e.event_hash for e in result.events] == [e["event_hash"] for e in events],
            f"re-execution produced different events at tick {tick}",
        )
        _require(
            (row["tick"], row["state_hash"], row["event_head_hash"]) == (tick, result.state_hash, result.event_head_hash),
            f"re-execution differs at tick {tick}",
        )
        _require(canonical_bytes(metrics).decode("utf-8") == row["metrics_json"], f"metrics differ at tick {tick}")
        state, head = result.state, result.event_head_hash
    return state, head, metrics


def check_stored(store: RunStore, run_id: str) -> None:
    """Check stored data without engine rules: chain, checkpoints and the state rebuilt from events."""
    run = store.run(run_id)
    _check_identity(run)
    checkpoints = {row["tick"]: row for row in store.checkpoints(run_id)}
    expected = list(range(0, run["last_tick"] + 1, CHECKPOINT_INTERVAL))
    _require(list(checkpoints) == expected, "checkpoints are missing or unexpected")
    initial = json.loads(checkpoints[0]["state_json"])
    _require(digest(initial) == checkpoints[0]["state_hash"], "checkpoint 0 hash mismatch")
    projection = Projection(initial)

    def rebuild(tick: int, expected_hash: str, cores: list[dict]) -> None:
        try:
            for core in cores:
                projection.apply(core)
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise IntegrityError(f"events of tick {tick} do not fit the state: {exc!r}") from exc
        rebuilt = canonical_bytes(projection.state)
        _require(digest(projection.state) == expected_hash, f"state rebuilt from events differs at tick {tick}")
        if tick in checkpoints:
            stored = checkpoints[tick]
            matches = stored["state_json"].encode("utf-8") == rebuilt and stored["state_hash"] == expected_hash
            _require(matches, f"checkpoint {tick} differs from the events")

    first = next(store.ticks(run_id), None)
    _require(first is not None and first["state_hash"] == checkpoints[0]["state_hash"], "tick 0 differs from checkpoint 0")
    _check_history(store, run, rebuild)


def replay(store: RunStore, run_id: str) -> dict:
    """Re-execute the whole run from its config and compare it with the stored history."""
    run = store.run(run_id)
    config = _check_identity(run)
    state = initial_state(config)
    metrics = initial_metrics(state)
    ticks = store.ticks(run_id)
    first = next(ticks, None)
    _require(first is not None and first["state_hash"] == state_hash(state), "tick 0 differs from the config")
    _require(first["metrics_json"] == canonical_bytes(metrics).decode("utf-8"), "metrics differ at tick 0")
    state, head, _ = _re_execute(store, run_id, state, GENESIS_HASH, metrics, ticks, decide_of(run["engine_version"]))
    final = state_hash(state)
    _require(
        (state.tick, final, head) == (run["last_tick"], run["state_hash"], run["event_head_hash"]),
        "replay ends at a different tick or hash than the run",
    )
    return {"run_id": run_id, "ticks": state.tick, "events": state.last_seq, "final_state": final, "event_head": head}


def verify(store: RunStore, run_id: str) -> dict:
    check_stored(store, run_id)
    return replay(store, run_id)
