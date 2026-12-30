"""Command line entry point. M0 implements only schema-check."""
import argparse
import sqlite3
import sys
import tempfile
from pathlib import Path

from app.persistence.migrations import MigrationError, check_database, migrate

EXIT_FAILED = 1
EXIT_NOT_IMPLEMENTED = 3
PLANNED = {"run": "M1", "verify": "M2", "replay": "M3", "export": "M5", "benchmark": "M5"}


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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="genesis.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("schema-check", help="validate the SQLite schema (read-only with --db)")
    check.add_argument("--db", type=Path, help="existing database; default: a fresh temporary one")
    for name, milestone in PLANNED.items():
        sub.add_parser(name, help=f"NOT IMPLEMENTED until {milestone}")

    args = parser.parse_args(argv)
    if args.command == "schema-check":
        return _schema_check(args.db)
    print(f"NOT IMPLEMENTED: '{args.command}' is planned for {PLANNED[args.command]}", file=sys.stderr)
    return EXIT_NOT_IMPLEMENTED


if __name__ == "__main__":
    sys.exit(main())
