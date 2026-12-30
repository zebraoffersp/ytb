"""Command line entry point. Commands of later milestones fail explicitly."""
import argparse
import json
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

from app.persistence.migrations import MigrationError, check_database, migrate
from app.persistence.store import RunStore, StoreError, event_core
from app.services.simulation import IntegrityError, Session, check_stored, replay, verify

from .behavior import summarize
from .config import RunConfig
from .engine import State
from .event_view import event_views, involving
from .reducer import Projection
from .runner import identity, observed, performance
from .runner import run as run_headless

EXIT_FAILED = 1
EXIT_NOT_IMPLEMENTED = 3
PLANNED = {"export": "M5", "benchmark": "M5"}


def _print(value: object) -> None:
    print(json.dumps(value, indent=2))


def _schema_check(args: argparse.Namespace) -> None:
    if args.db is not None:
        print(f"SCHEMA OK: version {check_database(args.db)} ({args.db})")
        return
    with tempfile.TemporaryDirectory(prefix="genesis-schema-") as tmp:
        path = Path(tmp) / "check.db"
        migrate(path)
        print(f"SCHEMA OK: version {check_database(path)} (fresh temporary database)")


def _advance(store: RunStore, session: Session, ticks: int, first: dict) -> None:
    rows, seconds, started = [], [], time.perf_counter()

    def on_tick(row: dict) -> None:
        nonlocal started
        now = time.perf_counter()
        seconds.append(now - started)
        rows.append(row)
        started = time.perf_counter()

    print(json.dumps({"run_id": session.run_id, "from_tick": session.state.tick}), file=sys.stderr, flush=True)
    session.advance(ticks, on_tick)
    config = RunConfig.from_dict(json.loads(store.run(session.run_id)["config_json"]))
    _print(
        {"run_id": session.run_id}
        | identity(config)
        | first
        | {
            "ticks": len(rows),
            "last_tick": session.state.tick,
            "hashes": {
                "config": config.config_hash,
                "final_state": session.state_hash,
                "event_head": session.event_head_hash,
            },
            "events": session.state.last_seq,
            "observed": observed(rows),
            "performance": performance(seconds, "engine step, metrics and SQLite commit"),
        }
    )


def _run(args: argparse.Namespace) -> None:
    raw = json.loads(args.config.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        overrides = {"seed": args.seed, "population": args.population, "scenario_version": args.scenario}
        raw = raw | {key: value for key, value in overrides.items() if value is not None}
    if args.db is None:
        _print(run_headless(raw, args.ticks, args.out))
        return
    config = RunConfig.from_dict(raw)
    if not 1 <= args.ticks <= config.max_ticks:
        raise ValueError(f"ticks must be in 1..{config.max_ticks} (max_ticks)")
    with RunStore(args.db, writable=True) as store:
        store.pause_interrupted_runs()
        _advance(store, Session.create(store, raw), args.ticks, {})


def _resume(args: argparse.Namespace) -> None:
    with RunStore(args.db, writable=True) as store:
        session = Session.resume(store, args.run_id)
        _advance(store, session, args.ticks, {"resumed_from_tick": session.state.tick})


def _verify(args: argparse.Namespace) -> None:
    with RunStore(args.db) as store:
        _print({"result": "VERIFY PASS"} | verify(store, args.run_id))


def _replay(args: argparse.Namespace) -> None:
    with RunStore(args.db) as store:
        _print({"result": "REPLAY PASS"} | replay(store, args.run_id))


def _runs(args: argparse.Namespace) -> None:
    fields = ("id", "status", "error_code", "last_tick", "last_seq", "state_hash", "event_head_hash", "config_hash", "engine_version")
    with RunStore(args.db) as store:
        _print([{field: row[field] for field in fields} for row in store.runs()])


def _cores(store: RunStore, run_id: str):
    return (event_core(row) for row in store.events(run_id))


def _stats(args: argparse.Namespace) -> None:
    with RunStore(args.db) as store:
        check_stored(store, args.run_id)
        scenario = RunConfig.from_dict(json.loads(store.run(args.run_id)["config_json"])).scenario
        projection = Projection(json.loads(next(iter(store.checkpoints(args.run_id)))["state_json"]))
        for core in _cores(store, args.run_id):
            projection.apply(core)
        _print({"run_id": args.run_id} | summarize(State.from_canonical(projection.state, scenario), _cores(store, args.run_id)))


def _events(args: argparse.Namespace) -> None:
    with RunStore(args.db) as store:
        store.run(args.run_id)
        initial = json.loads(next(iter(store.checkpoints(args.run_id)))["state_json"])
        printed = 0
        for view in event_views(args.run_id, initial, _cores(store, args.run_id)):
            if args.actor:
                view = involving(args.actor, view)
            if view is None or view["tick"] < args.from_tick or (args.kind and view["kind"] != args.kind):
                continue
            sys.stdout.write(json.dumps(view, separators=(",", ":")) + "\n")
            printed += 1
            if printed == args.limit:
                return


def _backup(args: argparse.Namespace) -> None:
    with RunStore(args.db, writable=True) as store:
        store.backup(args.to)
    with RunStore(args.to) as copy:
        for row in copy.runs():
            verify(copy, row["id"])
        print(f"BACKUP OK: {len(copy.runs())} run(s) copied and verified in {args.to}")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="genesis.cli")
    sub = parser.add_subparsers(dest="command", required=True)

    def add(name: str, handler, help_: str, stored_run: bool = False) -> argparse.ArgumentParser:
        command = sub.add_parser(name, help=help_)
        command.set_defaults(handler=handler)
        if stored_run:
            command.add_argument("--db", type=Path, required=True)
            command.add_argument("--run-id", required=True)
        return command

    check = add("schema-check", _schema_check, "validate the SQLite schema (read-only with --db)")
    check.add_argument("--db", type=Path, help="existing database; default: a fresh temporary one")

    runner = add("run", _run, "start a new headless run and print hashes and observations")
    runner.add_argument("--config", type=Path, required=True)
    runner.add_argument("--ticks", type=int, required=True)
    runner.add_argument("--seed", type=int, help="override the config seed")
    runner.add_argument("--population", type=int, help="override the config population (30 or 100)")
    runner.add_argument("--scenario", help="override the config scenario_version, e.g. island-balanced-v1")
    target = runner.add_mutually_exclusive_group()
    target.add_argument("--db", type=Path, help="store the run in this SQLite database (created if missing)")
    target.add_argument("--out", type=Path, help="without a database: new directory for per-tick data")

    add("resume", _resume, "recover a stored run and continue it", True).add_argument("--ticks", type=int, required=True)
    add("verify", _verify, "check stored data, rebuild state from events, then re-execute from tick 0", True)
    add("replay", _replay, "re-execute from tick 0 and compare every event and hash", True)
    add("stats", _stats, "behavioural statistics of a stored run", True)
    events = add("events", _events, "fully described events as NDJSON", True)
    events.add_argument("--actor", help="only events involving this NPC, e.g. npc-007")
    events.add_argument("--kind")
    events.add_argument("--from-tick", type=int, default=1)
    events.add_argument("--limit", type=int, default=0, help="0 = no limit")
    add("runs", _runs, "list stored runs").add_argument("--db", type=Path, required=True)
    backup = add("backup", _backup, "copy the database consistently and verify the copy")
    backup.add_argument("--db", type=Path, required=True)
    backup.add_argument("--to", type=Path, required=True, help="new file; never overwritten")

    for name, milestone in PLANNED.items():
        sub.add_parser(name, help=f"NOT IMPLEMENTED until {milestone}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    if args.command in PLANNED:
        print(f"NOT IMPLEMENTED: '{args.command}' is planned for {PLANNED[args.command]}", file=sys.stderr)
        return EXIT_NOT_IMPLEMENTED
    label = args.command.split("-")[0].upper()
    try:
        args.handler(args)
    except (IntegrityError, StoreError, MigrationError, ValueError, OSError, sqlite3.Error) as exc:
        print(f"{label} FAIL: {exc}", file=sys.stderr)
        return EXIT_FAILED
    return 0


if __name__ == "__main__":
    sys.exit(main())
