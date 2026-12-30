"""SQLite storage of runs: one writer, one transaction per tick, append-only events."""
import json
import msvcrt
import sqlite3
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from genesis import ENGINE_VERSION, SCHEMA_VERSION
from genesis.canonical import GENESIS_HASH, canonical_bytes
from genesis.config import RunConfig
from genesis.engine import TickResult

from .migrations import BUSY_TIMEOUT_MS, check_database, migrate

CHECKPOINT_INTERVAL = 24


class StoreError(RuntimeError):
    """The database cannot be used as requested."""


def _text(value: object) -> str:
    return canonical_bytes(value).decode("utf-8")


class RunStore:
    """Use as a context manager. A writable store holds an exclusive lock on `<db>.lock`."""

    def __init__(self, path: Path, writable: bool = False):
        self.path = path
        self._lock = None
        if writable:
            path.parent.mkdir(parents=True, exist_ok=True)
            self._lock = open(f"{path}.lock", "a+b")
            try:
                self._lock.seek(0)
                msvcrt.locking(self._lock.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError as exc:
                self._lock.close()
                raise StoreError(f"another process is writing to {path}") from exc
        try:
            if writable:
                migrate(path)
            check_database(path)
            uri = f"{path.resolve().as_uri()}?mode={'rw' if writable else 'ro'}"
            self.db = sqlite3.connect(uri, uri=True, isolation_level=None)
            self.db.row_factory = sqlite3.Row
            self.db.execute("PRAGMA foreign_keys=ON")
            self.db.execute(f"PRAGMA busy_timeout={BUSY_TIMEOUT_MS}")
        except BaseException:
            self._unlock()
            raise

    def _unlock(self) -> None:
        if self._lock is not None:
            self._lock.close()  # closing releases the lock, as does process death
            self._lock = None

    def close(self) -> None:
        self.db.close()
        self._unlock()

    def __enter__(self) -> "RunStore":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    @contextmanager
    def _transaction(self) -> Iterator[None]:
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    def create_run(self, raw_config: dict, canonical_state: dict, state_hash: str, metrics: dict, rules: str = ENGINE_VERSION) -> str:
        """`rules` is recorded as the engine version, so a run always says how its residents decided (ADR 0013)."""
        run_id = str(uuid.uuid4())
        created = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        with self._transaction():
            self.db.execute(
                "INSERT INTO runs(id,config_json,config_hash,engine_version,schema_version,status,state_hash,"
                "event_head_hash,created_at) VALUES(?,?,?,?,?,'paused',?,?,?)",
                (run_id, _text(raw_config), RunConfig.from_dict(raw_config).config_hash, rules, SCHEMA_VERSION,
                 state_hash, GENESIS_HASH, created),
            )
            self._insert_tick(run_id, 0, state_hash, GENESIS_HASH, 0, metrics)
            self._insert_checkpoint(run_id, 0, canonical_state, state_hash)
        return run_id

    def _insert_tick(self, run_id: str, tick: int, state_hash: str, head: str, last_seq: int, metrics: dict) -> None:
        self.db.execute("INSERT INTO ticks VALUES(?,?,?,?,?,?)", (run_id, tick, state_hash, head, last_seq, _text(metrics)))

    def _insert_checkpoint(self, run_id: str, tick: int, canonical_state: dict, state_hash: str) -> None:
        self.db.execute("INSERT INTO checkpoints VALUES(?,?,?,?)", (run_id, tick, _text(canonical_state), state_hash))

    def commit_tick(self, run_id: str, previous_hash: str, result: TickResult, metrics: dict) -> None:
        """Store a whole tick or nothing."""
        tick, last_seq = result.state.tick, result.state.last_seq
        with self._transaction():
            self._insert_tick(run_id, tick, result.state_hash, result.event_head_hash, last_seq, metrics)
            self.db.executemany(
                "INSERT INTO events VALUES(?,?,?,?,?,?,?,?,?,?)",
                (
                    (run_id, e.core["seq"], e.core["tick"], e.core["schema_version"], e.core["kind"], e.core["actor_id"],
                     e.core["target_id"], _text(e.core["payload"]), e.prev_hash, e.event_hash)
                    for e in result.events
                ),
            )
            if tick % CHECKPOINT_INTERVAL == 0:
                self._insert_checkpoint(run_id, tick, result.state.to_canonical(), result.state_hash)
            self._advance_run(run_id, previous_hash, result)

    def _advance_run(self, run_id: str, previous_hash: str, result: TickResult) -> None:
        state = result.state
        updated = self.db.execute(
            "UPDATE runs SET last_tick=?,last_seq=?,state_hash=?,event_head_hash=? WHERE id=? AND last_tick=? AND state_hash=?",
            (state.tick, state.last_seq, result.state_hash, result.event_head_hash, run_id, state.tick - 1, previous_hash),
        ).rowcount
        if updated != 1:
            raise StoreError(f"run {run_id} is not at the expected previous tick {state.tick - 1}")

    def set_status(self, run_id: str, status: str, error_code: str | None = None) -> None:
        self.db.execute("UPDATE runs SET status=?, error_code=? WHERE id=?", (status, error_code, run_id))

    def pause_interrupted_runs(self) -> None:
        """Holding the lock proves no other writer is alive, so 'running' means it was interrupted."""
        self.db.execute("UPDATE runs SET status='paused' WHERE status='running'")

    def runs(self) -> list[sqlite3.Row]:
        return self.db.execute("SELECT * FROM runs ORDER BY id").fetchall()

    def run(self, run_id: str) -> sqlite3.Row:
        row = self.db.execute("SELECT * FROM runs WHERE id=?", (run_id,)).fetchone()
        if row is None:
            raise StoreError(f"no run {run_id} in {self.path}")
        return row

    def ticks(self, run_id: str, from_tick: int = 0) -> Iterator[sqlite3.Row]:
        return self.db.execute("SELECT * FROM ticks WHERE run_id=? AND tick>=? ORDER BY tick", (run_id, from_tick))

    def checkpoints(self, run_id: str) -> Iterator[sqlite3.Row]:
        return self.db.execute("SELECT * FROM checkpoints WHERE run_id=? ORDER BY tick", (run_id,))

    def events(self, run_id: str, from_tick: int = 1) -> Iterator[sqlite3.Row]:
        return self.db.execute("SELECT * FROM events WHERE run_id=? AND tick>=? ORDER BY seq", (run_id, from_tick))

    def backup(self, target: Path) -> None:
        """Consistent copy through the SQLite backup API; never overwrites."""
        with open(target, "xb"):
            pass
        copy = sqlite3.connect(target)
        try:
            self.db.backup(copy)
        finally:
            copy.close()


def event_core(row: sqlite3.Row) -> dict:
    return {
        "seq": row["seq"],
        "tick": row["tick"],
        "schema_version": row["schema_version"],
        "kind": row["kind"],
        "actor_id": row["actor_id"],
        "target_id": row["target_id"],
        "payload": json.loads(row["payload_json"]),
    }
