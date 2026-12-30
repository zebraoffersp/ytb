"""Numbered SQL migrations, applied before any run is opened."""
import sqlite3
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).resolve().parents[2] / "migrations"
BUSY_TIMEOUT_MS = 5000


class MigrationError(RuntimeError):
    """The database cannot be migrated or does not match the known schema."""


def _available() -> dict[int, Path]:
    found = {int(p.name.split("_", 1)[0]): p for p in MIGRATIONS_DIR.glob("[0-9]*_*.sql")}
    if sorted(found) != list(range(1, len(found) + 1)):
        raise MigrationError(f"migration files are not contiguous from 1: {sorted(found)}")
    return found


def _configure(db: sqlite3.Connection) -> None:
    db.execute("PRAGMA foreign_keys=ON")
    db.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")


def _objects(db: sqlite3.Connection) -> dict[tuple[str, str], str]:
    rows = db.execute("SELECT type, name, sql FROM sqlite_master WHERE sql IS NOT NULL")
    return {(kind, name): sql for kind, name, sql in rows}


def _applied(db: sqlite3.Connection) -> list[int]:
    objects = _objects(db)
    if not objects:
        return []
    if ("table", "schema_migrations") not in objects:
        raise MigrationError("database has tables but no schema_migrations; refusing to touch it")
    return [row[0] for row in db.execute("SELECT version FROM schema_migrations ORDER BY version")]


def _apply_pending(db: sqlite3.Connection) -> int:
    available = _available()
    applied = _applied(db)
    if applied != list(range(1, len(applied) + 1)) or len(applied) > len(available):
        raise MigrationError(f"unknown schema versions in database: {applied}")
    # journal_mode cannot change inside a transaction, so set it first; the same
    # PRAGMA inside 001_init.sql is then a no-op.
    db.execute("PRAGMA journal_mode=WAL")
    for version in range(len(applied) + 1, len(available) + 1):
        sql = available[version].read_text(encoding="utf-8")
        try:
            db.executescript(f"BEGIN IMMEDIATE;\n{sql}\nCOMMIT;")
        except sqlite3.Error as exc:
            if db.in_transaction:
                db.rollback()
            raise MigrationError(f"migration {version} failed and was rolled back: {exc}") from exc
    return len(available)


def migrate(path: Path) -> int:
    """Apply pending migrations to the database at path; return its schema version."""
    db = sqlite3.connect(path, isolation_level=None)
    try:
        _configure(db)
        return _apply_pending(db)
    finally:
        db.close()


def check_database(path: Path) -> int:
    """Verify an existing database read-only; return its schema version."""
    if not path.is_file():
        raise MigrationError(f"database not found: {path}")
    expected_db = sqlite3.connect(":memory:", isolation_level=None)
    db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro", uri=True, isolation_level=None)
    try:
        _configure(db)
        version = _apply_pending(expected_db)
        applied = _applied(db)
        if applied != list(range(1, version + 1)):
            raise MigrationError(f"schema versions {applied}, expected 1..{version}")
        if _objects(db) != _objects(expected_db):
            raise MigrationError("schema objects differ from the migrations")
        integrity = db.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise MigrationError(f"integrity_check: {integrity}")
        if db.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise MigrationError("foreign_key_check reported violations")
        return version
    finally:
        db.close()
        expected_db.close()
