"""No way around the lock: experiments.lock.start, its gate over the whole repository, and tools/verify_archive.py. Only temporary copies are damaged."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from experiments import lock

from test_experiment_lock import EP002, Record, save

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
import verify_archive  # noqa: E402

RECORD = "artifacts/evidence/EP002-EXPERIMENT"
RUNNER = """from app.services.simulation import Session
from experiments import lock

def run(folder, store, config):
    lock.start(folder)
    return Session.create(store, config, None)
"""


# --- start


def test_only_a_record_of_the_new_format_may_start_runs(tmp_path):
    record = Record(tmp_path)
    assert lock.start(record.folder, record.root)["format"] == lock.PROTOCOL
    with pytest.raises(lock.LockError, match="is closed and starts no more runs"):
        lock.start(EP002)
    with pytest.raises(lock.LockError, match="experiment_protocol.json is missing"):
        lock.start(tmp_path / "nothing")
    save(record.root / "backend/genesis/engine.py", "# changed")
    with pytest.raises(lock.LockError, match="changed after the lock"):
        lock.start(record.folder, record.root)


# --- the gate


@pytest.fixture(scope="module")
def original(tmp_path_factory):
    root = tmp_path_factory.mktemp("gate")
    for part in ("backend", "spec", "production", "tools"):
        shutil.copytree(ROOT / part, root / part, ignore=shutil.ignore_patterns("__pycache__", "*.egg-info", "tests"))
    shutil.copytree(EP002, root / RECORD)
    return root


@pytest.fixture
def copy(original, tmp_path):
    shutil.copytree(original, tmp_path / "repo")
    return tmp_path / "repo"


def new_experiment(root: Path, name: str = "EP900") -> Path:
    """A synthetic record of format 2 that locks real files of the copied repository."""
    folder = root / "artifacts/evidence" / name
    save(folder / "registration.json", {"seeds": [1, 2]})
    save(root / "backend/experiments/ep900.py", RUNNER)
    roles = {
        "backend/genesis/engine.py": "engine", "backend/experiments/water.py": "policy", "backend/experiments/measure.py": "metrics", "backend/experiments/score.py": "threshold",
        "backend/experiments/ep900.py": "supervisor", "backend/experiments/lock.py": "lock", f"artifacts/evidence/{name}/registration.json": "registration",
    }  # fmt: skip
    save(folder / "experiment_protocol.json", {
        "format": lock.PROTOCOL, "experiment": name, "protocol": {"hypothesis": "h", "policies": ["A"], "seeds": [1, 2], "metrics": ["m"], "thresholds": {"m": 1}},
        "files": {n: {"sha256": lock.sha256(root / n), "role": r} for n, r in roles.items()},
    })  # fmt: skip
    save(folder / "approval.json", {"approved_by": "the user", "statement": "synthetic approval of a test", "on": "2026-12-31", "protocol_sha256": lock.sha256(folder / "experiment_protocol.json")})
    return folder


def test_the_repository_passes():
    good, problems = lock.gate()
    assert problems == [] and "EP002-water-policy" in {g["experiment"] for g in good}


def test_a_new_experiment_of_the_new_format_passes(copy):
    new_experiment(copy)
    good, problems = lock.gate(copy)
    assert problems == [] and {g["format"] for g in good} == {lock.FIRST, lock.PROTOCOL}


def legacy(root: Path) -> None:
    """A new experiment that is registered with the first format, as EP002 was."""
    folder = root / "artifacts/evidence/EP901"
    value = json.loads((EP002 / "experiment_protocol.json").read_text(encoding="utf-8")) | {"experiment": "EP901"}
    save(folder / "experiment_protocol.json", value)
    save(folder / "amendment.json", {"files": {}})


def unlocked(root: Path) -> None:
    folder = new_experiment(root)
    save(root / "backend/genesis/engine.py", "# changed")
    assert folder.is_dir()


def code(text: str, name: str = "backend/experiments/ep901.py"):
    return lambda root: save(root / name, text)


@pytest.mark.parametrize(("damage", "reason"), [
    # registering with the old format
    (legacy, "not a known closed record"),
    (lambda r: shutil.copytree(r / RECORD, r / "artifacts/evidence/EP901"), "a copy of a closed record is not a new experiment"),
    (lambda r: save(r / "production/plan.json", {"format": lock.FIRST}), "a protocol under another name"),
    (lambda r: save(r / "artifacts/evidence/EP901/experiment_results.json", {}), "without experiment_protocol.json"),
    # starting without the lock
    (code(RUNNER.replace("    lock.start(folder)\n", "")), "creates runs without experiments.lock.start"),
    (code(RUNNER.replace("lock.start(folder)", "lock.check(folder)")), "creates runs without experiments.lock.start"),
    (code(RUNNER.replace("from experiments import lock", "lock = None")), "creates runs without experiments.lock.start"),
    (code(RUNNER, "backend/app/other.py"), None),
    # using the old check
    (code("from experiments.ep002 import run"), "uses the closed experiment"),
    (code("from . import ep002"), "uses the closed experiment"),
    (code("from .ep002 import supervise"), "uses the closed experiment"),
    (code("import experiments.ep002 as old"), "uses the closed experiment"),
    (code("import importlib\nimportlib.import_module('experiments.ep002')"), "uses the closed experiment"),
    (code("def check_lock():\n    pass"), "has or uses the old check_lock"),
    (code(f"FORMAT = {lock.FIRST!r}"), "names the first protocol format"),
    # records that do not hold
    (unlocked, "changed after the lock"),
    (lambda r: (new_experiment(r) / "approval.json").unlink(), "approval.json is missing"),
    (lambda r: shutil.copytree(new_experiment(r), r / "artifacts/evidence/EP900-again"), "two records have the name EP900"),
    (lambda r: shutil.rmtree(r / RECORD), "the closed record in artifacts/evidence/EP002-EXPERIMENT is missing"),
    (lambda r: save(r / "backend/experiments/ep002.py", "# a new experiment in the old file"), "changed after the lock"),
])  # fmt: skip
def test_the_gate_finds_a_way_around(copy, damage, reason):
    damage(copy)
    problems = lock.gate(copy)[1]
    assert any(reason in p for p in problems) if reason else problems == []


# --- the archive


def verify(copy: Path, **options):
    return verify_archive.verify(copy, ROOT, **options)


def test_the_archive_is_as_committed():
    assert verify_archive.verify()["files"] == verify_archive.FILES


@pytest.mark.parametrize(("damage", "reason"), [
    (lambda r: None, None),
    (lambda r: save(r / RECORD / "summary.json", {}), "not as in commit"),
    (lambda r: (r / RECORD / "tables.py").unlink(), "missing or were added"),
    (lambda r: save(r / RECORD / "amendments/0001.json", {}), "missing or were added"),
    (lambda r: save(r / "backend/experiments/ep002.py", "# repaired"), "not as in commit"),
    (lambda r: save(r / "backend/genesis/policy.py", "# changed"), "not as in commit"),
])  # fmt: skip
def test_a_changed_archive_is_found(copy, damage, reason):
    damage(copy)
    if reason is None:
        assert verify(copy)["files"] == verify_archive.FILES
        return
    with pytest.raises(verify_archive.ArchiveError, match=reason):
        verify(copy)


def test_new_checksums_do_not_help(copy, monkeypatch):
    """Someone changes the policy, the protocol and the checksums in lock.py together: the lock agrees, the commit does not."""
    policy, folder = copy / "backend/experiments/water.py", copy / RECORD
    save(policy, "# another policy")
    protocol = json.loads((folder / "experiment_protocol.json").read_text(encoding="utf-8"))
    protocol["locked_files"]["backend/experiments/water.py"] = lock.sha256(policy)
    save(folder / "experiment_protocol.json", protocol)
    monkeypatch.setattr(lock, "CLOSED", {lock.sha256(folder / "experiment_protocol.json"): next(iter(lock.CLOSED.values()))})
    assert lock.check(folder, copy)["locked_files"] == 31
    with pytest.raises(verify_archive.ArchiveError, match="not as in commit"):
        verify(copy)


def test_without_git_or_the_commit_nothing_passes(copy, tmp_path, monkeypatch):
    with pytest.raises(verify_archive.ArchiveError, match="BLOCKED"):
        verify_archive.verify(copy, tmp_path)
    monkeypatch.setattr(verify_archive, "COMMIT", "0" * 40)
    with pytest.raises(verify_archive.ArchiveError, match="BLOCKED"):
        verify(copy)
    monkeypatch.setenv("PATH", "")
    with pytest.raises(verify_archive.ArchiveError, match="BLOCKED"):
        verify(copy)


def test_the_package_check_includes_both(copy, tmp_path):
    """tools/check_package.py on a copy without Git: the lock gate passes, the archive can not be confirmed, so the whole check fails."""
    for name in ("docs", "skills", "prompts", "examples", "scripts"):
        shutil.copytree(ROOT / name, copy / name)
    for name in ("README.md", "AGENTS.md", "CLAUDE.md"):
        shutil.copy(ROOT / name, copy / name)
    shutil.copytree(ROOT / "artifacts/evidence", copy / "artifacts/evidence", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.png", "__pycache__"))
    shutil.copytree(ROOT / "backend/tests", copy / "backend/tests", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "frontend", copy / "frontend", ignore=shutil.ignore_patterns("node_modules", "dist"))

    def run() -> subprocess.CompletedProcess:
        return subprocess.run([sys.executable, "-X", "utf8", str(copy / "tools/check_package.py")], capture_output=True, text=True, encoding="utf-8")

    result = run()
    assert result.returncode != 0 and "ArchiveError: BLOCKED" in result.stderr
    save(copy / "backend/experiments/ep901.py", "from experiments.ep002 import run")
    result = run()
    assert result.returncode != 0 and "uses the closed experiment" in result.stderr
