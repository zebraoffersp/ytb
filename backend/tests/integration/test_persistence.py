"""T10 to T13 and T23 on real SQLite files, plus the event view."""
import json
import os
import sqlite3
import subprocess
import sys
import time
from collections import Counter
from contextlib import closing
from pathlib import Path

import pytest

from app.persistence.store import RunStore, StoreError, event_core
from app.services.simulation import IntegrityError, Session, check_stored, replay, verify
from genesis.behavior import diversity, gini, summarize
from genesis.canonical import GENESIS_HASH, canonical_bytes, chain, digest
from genesis.engine import step
from genesis.event_view import event_views, involving
from genesis.models import Action, State
from genesis.reducer import Projection
from genesis.runner import run as run_headless
from genesis.scenarios import ABUNDANT

ROOT = Path(__file__).resolve().parents[3]


def new_run(path, raw, ticks):
    with RunStore(path, writable=True) as store:
        session = Session.create(store, raw)
        session.advance(ticks)
        return session.run_id


def history(path, run_id):
    """Everything stored about a run except its random ID and creation time."""
    with RunStore(path) as store:
        run = {k: v for k, v in dict(store.run(run_id)).items() if k not in ("id", "created_at")}
        strip = lambda rows: [tuple(row)[1:] for row in rows]  # noqa: E731
        return run, strip(store.ticks(run_id)), strip(store.events(run_id)), strip(store.checkpoints(run_id))


@pytest.fixture(scope="module")
def finished(tmp_path_factory):
    """One uninterrupted 60 tick run, treated as read-only by the tests."""
    raw = json.loads((ROOT / "spec/config.default.json").read_text(encoding="utf-8")) | {"population": 30}
    path = tmp_path_factory.mktemp("finished") / "run.db"
    return path, new_run(path, raw, 60), raw


@pytest.fixture
def damaged(finished, tmp_path):
    """A private copy that a test may corrupt, with foreign keys off as an attacker would."""
    path, run_id, _ = finished
    with RunStore(path) as store:
        store.backup(tmp_path / "copy.db")

    def change(sql, *args):
        with closing(sqlite3.connect(tmp_path / "copy.db")) as db, db:
            assert db.execute(sql, args).rowcount > 0

    return tmp_path / "copy.db", run_id, change


def test_t10_two_fresh_databases_are_identical(finished, tmp_path):
    path, run_id, raw = finished
    again = new_run(tmp_path / "again.db", raw, 60)
    assert again != run_id
    assert history(tmp_path / "again.db", again) == history(path, run_id)


def test_database_run_equals_headless_run(finished):
    path, run_id, raw = finished
    headless = run_headless(raw, 60)["hashes"]
    run = history(path, run_id)[0]
    assert (run["state_hash"], run["event_head_hash"]) == (headless["final_state"], headless["event_head"])


def test_verify_and_replay_pass_without_changing_the_database(finished):
    path, run_id, _ = finished
    before = history(path, run_id)
    with RunStore(path) as store:
        assert verify(store, run_id) == replay(store, run_id)
        assert replay(store, run_id)["ticks"] == 60
    assert history(path, run_id) == before


@pytest.mark.parametrize("stop", [1, 23, 24, 25, 37])
def test_t11_restart_continues_exactly(finished, tmp_path, stop):
    path, run_id, raw = finished
    split = new_run(tmp_path / "split.db", raw, stop)
    with RunStore(tmp_path / "split.db", writable=True) as store:
        session = Session.resume(store, split)
        assert session.state.tick == stop
        session.advance(60 - stop)
    assert history(tmp_path / "split.db", split) == history(path, run_id)


def test_t11_killed_process_recovers(finished, tmp_path):
    path, run_id, raw = finished
    db = tmp_path / "killed.db"
    config = tmp_path / "config.json"
    config.write_text(json.dumps(raw), encoding="utf-8")
    # The venv python.exe is a launcher; killing it would leave the real interpreter running.
    process = subprocess.Popen(
        [sys._base_executable, "-m", "genesis.cli", "run", "--config", config, "--ticks", "720", "--db", db],
        env=os.environ | {"PYTHONPATH": os.pathsep.join([str(ROOT / "backend"), *sys.path])},
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        deadline, tick = time.monotonic() + 30, 0
        while tick < 10 and time.monotonic() < deadline:
            time.sleep(0.05)
            if db.exists():
                try:
                    with closing(sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True)) as reader:
                        tick = (reader.execute("SELECT max(last_tick) FROM runs").fetchone() or [0])[0] or 0
                except sqlite3.OperationalError:
                    pass
        assert process.poll() is None, "the run ended before it could be killed"
    finally:
        process.kill()
        process.wait(10)
    with RunStore(db, writable=True) as store:
        (row,) = store.runs()
        assert row["status"] == "running" and 10 <= row["last_tick"] < 60
        session = Session.resume(store, row["id"])
        assert session.state.tick == row["last_tick"]
        session.advance(60 - session.state.tick)
    assert history(db, row["id"]) == history(path, run_id)


@pytest.mark.parametrize(("tick", "moment"), [(5, "_advance_run"), (24, "_insert_checkpoint"), (24, "_advance_run")])
def test_t12_failure_before_commit_rolls_back_the_whole_tick(finished, tmp_path, monkeypatch, tick, moment):
    path, run_id, raw = finished
    db = tmp_path / "failing.db"
    with RunStore(db, writable=True) as store:
        session = Session.create(store, raw)
        session.advance(tick - 1)
        head = session.state_hash

        def explode(*_):
            count = store.db.execute("SELECT count(*) FROM events WHERE tick=?", (tick,)).fetchone()[0]
            assert count > 0, "the failure must come after events were inserted"
            raise RuntimeError("injected")

        with monkeypatch.context() as patch:
            patch.setattr(store, moment, explode)
            with pytest.raises(RuntimeError, match="injected"):
                session.advance(1)
        row = store.run(session.run_id)
        assert (row["last_tick"], row["state_hash"], row["status"], row["error_code"]) == (tick - 1, head, "paused", "TICK_FAILED")
        for table in ("ticks", "events", "checkpoints"):
            assert store.db.execute(f"SELECT max(tick) FROM {table}").fetchone()[0] < tick
        assert session.state.tick == tick - 1
        session.advance(60 - session.state.tick)
    assert history(db, session.run_id) == history(path, run_id)


CORRUPTIONS = {
    "payload": ("UPDATE events SET payload_json=replace(payload_json,'\"energy\":','\"energy\":1') WHERE seq=200",),
    "event hash": ("UPDATE events SET event_hash=? WHERE seq=50", "f" * 64),
    "previous hash": ("UPDATE events SET prev_hash=? WHERE seq=50", "f" * 64),
    "actor": ("UPDATE events SET actor_id='npc-029' WHERE seq=(SELECT min(seq) FROM events WHERE actor_id='npc-000')",),
    "sequence gap": ("DELETE FROM events WHERE seq=100",),
    "missing tail": ("DELETE FROM events WHERE tick=60",),
    "tick state hash": ("UPDATE ticks SET state_hash=? WHERE tick=30", "0" * 64),
    "run head": ("UPDATE runs SET last_tick=59",),
    "config": ("UPDATE runs SET config_json=replace(config_json,'\"seed\":42','\"seed\":43')",),
    "engine version": ("UPDATE runs SET engine_version='0.0.1'",),
    "last checkpoint": ("UPDATE checkpoints SET state_json=replace(state_json,'\"thirst\":','\"thirst\":1') WHERE tick=48",),
}


@pytest.mark.parametrize("name", CORRUPTIONS)
def test_t13_corruption_is_detected_and_never_repaired(damaged, name):
    path, run_id, change = damaged
    change(*CORRUPTIONS[name])
    dump = lambda: list(sqlite3.connect(path).iterdump())  # noqa: E731
    before = dump()
    with RunStore(path) as store, pytest.raises(IntegrityError):
        verify(store, run_id)
    with RunStore(path, writable=True) as store, pytest.raises(IntegrityError):
        Session.resume(store, run_id)
    assert dump() == before


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM checkpoints WHERE tick=24",
        "UPDATE checkpoints SET state_hash=printf('%064d',0) WHERE tick=24",
        "UPDATE ticks SET metrics_json='{}' WHERE tick=10",
    ],
)
def test_t13_verify_also_covers_old_checkpoints_and_metrics(damaged, sql):
    path, run_id, change = damaged
    change(sql)
    with RunStore(path) as store, pytest.raises(IntegrityError):
        verify(store, run_id)


def test_t13_forged_history_with_valid_hashes_is_caught_by_replay(damaged):
    """Change one recorded intent and recompute every later hash: only the rules can tell."""
    path, run_id, change = damaged
    with RunStore(path) as store:
        rows = [row for row in store.events(run_id, 60)]
    head, forged = rows[0]["prev_hash"], False
    for row in rows:
        core = event_core(row)
        if not forged and core["kind"] == "action_completed" and core["payload"]["action"]["type"] == "MOVE":
            core["payload"]["action"]["resource"] = None  # still a legal looking action
            forged = True
        if core["kind"] == "tick_state":
            continue
        previous, head = head, chain(head, core)
        change(
            "UPDATE events SET payload_json=?, prev_hash=?, event_hash=? WHERE seq=?",
            canonical_bytes(core["payload"]).decode(), previous, head, core["seq"],
        )
    assert forged

    with RunStore(path) as store:
        projection = Projection(json.loads(next(iter(store.checkpoints(run_id)))["state_json"]))
        cores = [event_core(row) for row in store.events(run_id)]
    for core in cores:
        projection.apply(core)
    closing_core = cores[-1] | {"payload": {"state_hash": digest(projection.state)}}
    previous, head = head, chain(head, closing_core)
    change(
        "UPDATE events SET payload_json=?, prev_hash=?, event_hash=? WHERE seq=?",
        canonical_bytes(closing_core["payload"]).decode(), previous, head, closing_core["seq"],
    )
    change("UPDATE ticks SET state_hash=?, event_head_hash=? WHERE tick=60", digest(projection.state), head)
    change("UPDATE runs SET state_hash=?, event_head_hash=?", digest(projection.state), head)
    with RunStore(path) as store:
        check_stored(store, run_id)  # internally consistent
        with pytest.raises(IntegrityError, match="re-execution"):
            replay(store, run_id)


def test_t23_backup_can_resume_without_touching_the_original(finished, tmp_path):
    path, run_id, _ = finished
    before = history(path, run_id)
    copy = tmp_path / "backup.db"
    with RunStore(path) as store:
        store.backup(copy)
        with pytest.raises(FileExistsError):
            store.backup(copy)
    assert history(copy, run_id) == before
    with RunStore(copy, writable=True) as store:
        verify(store, run_id)
        session = Session.resume(store, run_id)
        session.advance(5)
        assert store.run(run_id)["last_tick"] == 65
    assert history(path, run_id) == before


def test_only_one_process_may_write(finished, tmp_path):
    db = tmp_path / "locked.db"
    with RunStore(db, writable=True), pytest.raises(StoreError, match="another process"):
        RunStore(db, writable=True)
    RunStore(db, writable=True).close()


def test_advance_stops_at_max_ticks(raw_config, tmp_path):
    with RunStore(tmp_path / "short.db", writable=True) as store:
        session = Session.create(store, raw_config(population=30, max_ticks=3))
        session.advance(3)
        for ticks in (1, 0, -1):
            with pytest.raises(ValueError, match="max_ticks"):
                session.advance(ticks)


FIELDS = {
    "event_id", "seq", "tick", "kind", "actor_id", "target_id", "action", "reason", "location", "before", "after",
    "resource_changes", "relationship_changes", "related_events", "duplicates_seq",
}  # fmt: skip


@pytest.fixture(scope="module")
def views(finished):
    path, run_id, _ = finished
    with RunStore(path) as store:
        initial = json.loads(next(iter(store.checkpoints(run_id)))["state_json"])
        final = store.run(run_id)
        cores = [event_core(row) for row in store.events(run_id)]
    return run_id, initial, final, cores, list(event_views(run_id, initial, cores))


def test_every_event_is_described_completely(views):
    run_id, _, _, cores, described = views
    assert [v["seq"] for v in described] == [c["seq"] for c in cores]
    by_seq = {v["seq"]: v for v in described}
    for view in described:
        assert set(view) == FIELDS
        assert view["event_id"] == f"{run_id}:{view['seq']}"
        for related in view["related_events"]:
            assert related["seq"] < view["seq"] and related["seq"] in by_seq
        if view["kind"] in ("action_completed", "action_rejected"):
            assert view["location"] == view["before"][view["actor_id"]]["position"]
            assert set(view["before"]) == set(view["after"]) == {view["actor_id"], view["target_id"]} - {None}
            assert view["action"]
        if view["kind"] == "action_rejected":
            assert view["before"] == view["after"] and view["reason"] and view["resource_changes"] == []


def test_view_totals_match_the_ledger_and_final_trust(views):
    _, initial, _, cores, described = views
    held = {r: sum(npc["inventory"][r] for npc in initial["npcs"]) for r in ("food", "water", "wood", "stone")}
    trust = {}
    for view in described:
        if view["duplicates_seq"] is not None:
            continue
        for change in view["resource_changes"]:
            if change["location"] == "npc":
                held[change["resource"]] += change["delta"]
        for change in view["relationship_changes"]:
            pair = (change["from_id"], change["to_id"])
            assert trust.get(pair, 0) == change["old"]
            trust[pair] = change["new"]

    projection = Projection(initial)
    for core in cores:
        projection.apply(core)
    assert held == {r: sum(npc["inventory"][r] for npc in projection.state["npcs"]) for r in held}
    assert {k: v for k, v in trust.items() if v} == projection.trust


def test_conflict_is_linked_only_to_gathers_that_took_from_that_tile(scripted_state):

    state = scripted_state(["f.f"], [{"at": (0, 0)}, {"at": (0, 0)}, {"at": (2, 0)}], stocks={0: 1})
    result = step(state, GENESIS_HASH, lambda _, npc: Action("GATHER", target_tile=npc.tile, resource="wood"))
    described = list(event_views("run", state.to_canonical(), [e.core for e in result.events]))
    winner = next(v for v in described if v["kind"] == "action_completed" and v["actor_id"] == "npc-000")
    loser = next(v for v in described if v["kind"] == "action_rejected")
    assert loser["related_events"] == [{"seq": winner["seq"], "basis": "same_tick_gather_from_same_tile"}]


def test_events_of_one_character(views):
    _, _, _, _, described = views
    own = [v for v in (involving("npc-007", v) for v in described) if v]
    assert sum(v["kind"] in ("action_completed", "action_rejected") and v["actor_id"] == "npc-007" for v in own) == 60
    assert all("npc-007" in (v["actor_id"], v["target_id"]) for v in own if v["kind"] != "metabolism_changed")


def test_statistics_match_independent_counts(views):
    _, initial, final, cores, _ = views

    projection = Projection(initial)
    for core in cores:
        projection.apply(core)
    stats = summarize(State.from_canonical(projection.state, ABUNDANT), cores)
    count = lambda kind: sum(core["kind"] == kind for core in cores)  # noqa: E731
    assert stats["trades"]["completed"] == count("trade_completed")
    assert stats["shelters_built"] == count("shelter_built") == len(projection.state["shelters"])
    assert stats["gifts"]["completed"] == count("gift_completed")
    assert sum(stats["actions_completed"].values()) + sum(stats["actions_rejected"].values()) == 30 * 60
    assert stats["trust"]["directed_edges"] == len(projection.trust)


def test_gini_and_diversity_on_known_values():
    assert gini([5, 5, 5]) == 0
    assert gini([0, 0, 0, 12]) == 0.75
    assert gini([0, 0]) == 0
    assert diversity(Counter(a=1, b=1, c=1, d=1)) == 2
    assert diversity(Counter(a=9)) == 0
