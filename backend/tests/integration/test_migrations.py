import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from app.persistence import migrations
from app.persistence.migrations import MigrationError, check_database, migrate

ROOT = Path(__file__).resolve().parents[3]
TABLES = {"runs", "ticks", "events", "checkpoints", "decisions", "commands", "exports", "schema_migrations"}


def tables(path):
    with closing(sqlite3.connect(path)) as db:
        return {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}


def test_initial_migration_is_identical_to_spec():
    assert (migrations.MIGRATIONS_DIR / "001_init.sql").read_bytes() == (ROOT / "spec/schema.sql").read_bytes()


def test_fresh_database_is_migrated_and_verified(tmp_path):
    path = tmp_path / "fresh.db"
    assert migrate(path) == 1
    assert tables(path) == TABLES
    assert check_database(path) == 1
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("PRAGMA journal_mode").fetchone()[0] == "wal"


def test_migrate_twice_is_a_no_op(tmp_path):
    path = tmp_path / "twice.db"
    migrate(path)
    with closing(sqlite3.connect(path)) as db:
        before = db.execute("SELECT * FROM schema_migrations").fetchall()
    assert migrate(path) == 1
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("SELECT * FROM schema_migrations").fetchall() == before


def test_failed_migration_rolls_back_completely(tmp_path, monkeypatch):
    broken = tmp_path / "migrations"
    broken.mkdir()
    sql = (ROOT / "spec/schema.sql").read_text(encoding="utf-8")
    (broken / "001_init.sql").write_text(sql + "\nCREATE TABLE broken(;", encoding="utf-8")
    monkeypatch.setattr(migrations, "MIGRATIONS_DIR", broken)
    path = tmp_path / "broken.db"
    with pytest.raises(MigrationError, match="rolled back"):
        migrate(path)
    assert tables(path) == set()


def test_unknown_newer_version_is_rejected(tmp_path):
    path = tmp_path / "newer.db"
    migrate(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("INSERT INTO schema_migrations VALUES(2, 'fixture')")
    with pytest.raises(MigrationError):
        migrate(path)
    with pytest.raises(MigrationError):
        check_database(path)


def test_foreign_database_is_left_untouched(tmp_path):
    path = tmp_path / "foreign.db"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("CREATE TABLE notes(body TEXT)")
    before = path.read_bytes()
    with pytest.raises(MigrationError, match="refusing"):
        migrate(path)
    assert path.read_bytes() == before


def test_altered_schema_is_detected(tmp_path):
    path = tmp_path / "altered.db"
    migrate(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("DROP INDEX events_run_kind")
    with pytest.raises(MigrationError, match="differ"):
        check_database(path)


def test_foreign_keys_and_hash_length_are_enforced(tmp_path):
    path = tmp_path / "constraints.db"
    migrate(path)
    zero = "0" * 64
    with closing(sqlite3.connect(path)) as db:
        db.execute("PRAGMA foreign_keys=ON")
        with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
            db.execute("INSERT INTO ticks VALUES('missing-run', 0, ?, ?, 0, '{}')", (zero, zero))
        with pytest.raises(sqlite3.IntegrityError, match="CHECK"):
            db.execute(
                "INSERT INTO runs(id,config_json,config_hash,engine_version,schema_version,status,"
                "state_hash,event_head_hash,created_at) VALUES('r','{}','short','x',1,'paused',?,?,'t')",
                (zero, zero),
            )
