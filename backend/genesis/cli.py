"""Command line entry point. Commands of later milestones fail explicitly."""
import argparse
import json
import sqlite3
import sys
import tempfile
from pathlib import Path

from app.persistence.migrations import MigrationError, check_database, migrate

from .config import ConfigError
from .runner import run

EXIT_FAILED = 1
EXIT_NOT_IMPLEMENTED = 3
PLANNED = {"verify": "M2", "replay": "M3", "export": "M5", "benchmark": "M5"}


def _schema_check(db: Path | None) -> int:
    try:
        if db is not None:
            version = check_database(db)
            print(f"SCHEMA OK: version {version} ({db})")
        else:
            with tempfile.TemporaryDirectory(prefix="genesis-schema-") as tmp:
                path = Path(tmp) / "check.db"
                migrate(path)
                version = check_database(path)
            print(f"SCHEMA OK: version {version} (fresh temporary database)")
    except (MigrationError, sqlite3.Error, OSError) as exc:
        print(f"SCHEMA FAIL: {exc}", file=sys.stderr)
        return EXIT_FAILED
    return 0


def _run(args: argparse.Namespace) -> int:
    try:
        raw = json.loads(args.config.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            overrides = {"seed": args.seed, "population": args.population}
            raw = raw | {key: value for key, value in overrides.items() if value is not None}
        summary = run(raw, args.ticks, args.out)
    except (ConfigError, ValueError, OSError) as exc:
        print(f"RUN FAIL: {exc}", file=sys.stderr)
        return EXIT_FAILED
    print(json.dumps(summary, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="genesis.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("schema-check", help="validate the SQLite schema (read-only with --db)")
    check.add_argument("--db", type=Path, help="existing database; default: a fresh temporary one")
    runner = sub.add_parser("run", help="run the simulation headless and print hashes and observations")
    runner.add_argument("--config", type=Path, required=True)
    runner.add_argument("--ticks", type=int, required=True)
    runner.add_argument("--seed", type=int, help="override the config seed")
    runner.add_argument("--population", type=int, help="override the config population (30 or 100)")
    runner.add_argument("--out", type=Path, help="new directory for per-tick data; never overwritten")
    for name, milestone in PLANNED.items():
        sub.add_parser(name, help=f"NOT IMPLEMENTED until {milestone}")

    args = parser.parse_args(argv)
    if args.command == "schema-check":
        return _schema_check(args.db)
    if args.command == "run":
        return _run(args)
    print(f"NOT IMPLEMENTED: '{args.command}' is planned for {PLANNED[args.command]}", file=sys.stderr)
    return EXIT_NOT_IMPLEMENTED


if __name__ == "__main__":
    sys.exit(main())
