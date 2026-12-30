"""experiments.lock (ADR 0016) against damaged records. Everything is written to temporary folders; the real record of EP002 is only read or copied."""
import json
import shutil
from pathlib import Path

import pytest

from experiments import lock
from experiments.lock import sha256

ROOT = Path(__file__).resolve().parents[3]
EP002 = ROOT / "artifacts/evidence/EP002-EXPERIMENT"
ROLES = {
    "backend/genesis/engine.py": "engine", "backend/experiments/lock.py": "lock", "backend/experiments/choice.py": "policy", "backend/experiments/count.py": "metrics",
    "backend/experiments/verdict.py": "threshold", "backend/experiments/supervise.py": "supervisor", "backend/experiments/tables.py": "report", "record/registration.json": "registration",
}  # fmt: skip
APPROVAL = {"approved_by": "the user", "statement": "synthetic approval of a test", "on": "2026-12-30"}
STATED = {"hypothesis": "fewer", "policies": ["A", "B"], "seeds": [1, 2], "metrics": ["m"], "thresholds": {"m": 8}}


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value), encoding="utf-8")


class Record:
    """A small synthetic experiment with two approved amendments of its supervisor."""

    def __init__(self, root: Path):
        self.root, self.folder = root, root / "record"
        for name in ROLES:
            save(root / name, f"# {name}\n")
        save(self.folder / "experiment_protocol.json", {"format": lock.PROTOCOL, "experiment": "X", "protocol": STATED, "files": {n: {"sha256": sha256(root / n), "role": r} for n, r in ROLES.items()}})
        self.approve_protocol()
        self.amend("backend/experiments/supervise.py")
        self.amend("backend/experiments/supervise.py")

    def approve_protocol(self) -> None:
        save(self.folder / "approval.json", APPROVAL | {"protocol_sha256": sha256(self.folder / "experiment_protocol.json")})

    def path(self, number: int, end: str = ".json") -> Path:
        return self.folder / "amendments" / f"{number:04d}{end}"

    def amend(self, file: str, **other) -> int:
        """Changes the file and writes a correct, approved record of it; `other` replaces fields."""
        number = len(list((self.folder / "amendments").glob("????.json"))) + 1 if (self.folder / "amendments").exists() else 1
        before = sha256(self.root / file)
        save(self.root / file, (self.root / file).read_text(encoding="utf-8") + f"# repair {number}\n")
        change = {
            "format": lock.AMENDMENT, "experiment": "X", "sequence": number, "previous_sha256": sha256(self.path(number - 1) if number > 1 else self.folder / "experiment_protocol.json"),
            "time": "2026-12-30 20:00", "reason": "a file vanished", "known_at_that_time": "no result", "not_changed": "all else", "scope": [ROLES.get(file, "supervisor")],
            "files": {file: {"sha256_before": before, "sha256_after": sha256(self.root / file)}},
        }  # fmt: skip
        self.write(number, change | other)
        return number

    def write(self, number: int, change: dict, approve: bool = True) -> None:
        save(self.path(number), change)
        if approve:
            save(self.path(number, ".approval.json"), APPROVAL | {"amendment_sha256": sha256(self.path(number))})

    def edit(self, number: int, edit, approve: bool = True) -> None:
        """Changes a written amendment, by default with a fresh approval, so that only the damage itself can be found."""
        change = json.loads(self.path(number).read_text(encoding="utf-8"))
        edit(change)
        self.write(number, change, approve)

    def digests(self, number: int, **new) -> None:
        self.edit(number, lambda c: next(iter(c["files"].values())).update(new))


@pytest.fixture
def record(tmp_path):
    return Record(tmp_path)


def test_a_repair_of_the_supervisor_is_accepted(record):
    found = lock.check(record.folder, record.root)
    assert found["amendments"] == 2 and found["locked_files"] == len(ROLES)
    record.amend("backend/experiments/tables.py")
    assert lock.check(record.folder, record.root)["amendments"] == 3


def rename(file, name):
    """The amendment names another path for the same change."""
    def damage(r):
        r.edit(2, lambda c: c.update(files={name: c["files"].pop(file)}))
    return damage


def protocol(edit):
    """A protocol that was locked wrongly from the start, with a matching approval."""
    def damage(r):
        shutil.rmtree(r.folder / "amendments")
        path = r.folder / "experiment_protocol.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["files"]["backend/experiments/supervise.py"]["sha256"] = sha256(r.root / "backend/experiments/supervise.py")
        edit(value)
        save(path, value)
        r.approve_protocol()
    return damage


SUPERVISE = "backend/experiments/supervise.py"


@pytest.mark.parametrize(("damage", "reason"), [
    # checksums
    (lambda r: r.digests(2, sha256_before="0" * 64), "sha256_before is not the checksum"),
    (lambda r: r.digests(2, sha256_after="0" * 64), "changed after the lock"),
    (lambda r: r.digests(2, sha256_after="later"), "is not a SHA-256"),
    (lambda r: r.edit(2, lambda c: c["files"][SUPERVISE].update(sha256_after=c["files"][SUPERVISE]["sha256_before"])), "nothing changes"),
    # approval
    (lambda r: r.path(2, ".approval.json").unlink(), "complete and approved sequence"),
    (lambda r: r.edit(2, lambda c: c.update(reason="another reason"), approve=False), "approves something else"),
    (lambda r: save(r.path(2, ".approval.json"), APPROVAL | {"approved_by": " ", "amendment_sha256": sha256(r.path(2))}), "says not who approved"),
    (lambda r: (r.folder / "approval.json").unlink(), "approval.json is missing"),
    (lambda r: save(r.path(2, ".approval.json"), APPROVAL | {"approved_by": "Claude", "amendment_sha256": sha256(r.path(2))}), "is not a person"),
    (lambda r: save(r.path(2, ".approval.json"), APPROVAL | {"on": "2026-13-45", "amendment_sha256": sha256(r.path(2))}), "is not a day"),
    (lambda r: save(r.path(2, ".approval.json"), APPROVAL | {"on": "2026-12-29", "amendment_sha256": sha256(r.path(2))}), "is older than the amendment"),
    (lambda r: r.edit(2, lambda c: c.update(time="yesterday")), "is not of the form"),
    # data that is needed for the check is missing or has no form
    (protocol(lambda p: p["protocol"].pop("hypothesis")), "the protocol must say"),
    (protocol(lambda p: p["protocol"].update(seeds=[])), "the protocol must say"),
    (protocol(lambda p: p["protocol"].pop("metrics")), "the protocol must say"),
    (protocol(lambda p: p["protocol"].pop("thresholds")), "the protocol must say"),
    (protocol(lambda p: p.update(protocol=None)), "the protocol must say"),
    (protocol(lambda p: p.update(files=[])), "locks no file"),
    (lambda r: save(r.folder / "experiment_protocol.json", "[]"), "is not a record"),
    (lambda r: save(r.folder / "experiment_protocol.json", "{"), "is not readable"),
    (lambda r: r.edit(2, lambda c: c.update(files={SUPERVISE: None})), "can not be checked"),
    # forged and immutable
    (lambda r: save(r.folder / "amendment.json", {"files": {}}), "belongs to the first format"),
    (lambda r: r.edit(2, lambda c: c.update(experiment="Y")), "belongs to another experiment"),
    (lambda r: r.edit(2, lambda c: c.update(allow_everything=True)), "has the fields"),
    (lambda r: r.amend("backend/experiments/choice.py"), "locked as policy and may not be amended"),
    (lambda r: r.amend("backend/genesis/engine.py"), "locked as engine and may not be amended"),
    (lambda r: r.amend("backend/experiments/verdict.py"), "locked as threshold and may not be amended"),
    (lambda r: r.amend("backend/experiments/count.py"), "locked as metrics and may not be amended"),
    (lambda r: r.amend("record/registration.json"), "locked as registration and may not be amended"),
    (lambda r: r.amend("backend/experiments/lock.py"), "locked as lock and may not be amended"),
    (lambda r: r.amend("backend/genesis/engine.py", scope=["supervisor"]), "locked as engine and may not be amended"),
    (lambda r: r.edit(2, lambda c: c.update(scope=["report"])), "is not what its files are"),
    (protocol(lambda p: p["files"]["backend/genesis/engine.py"].update(role="supervisor")), "may not be called a supervisor"),
    (protocol(lambda p: p["files"].pop("backend/experiments/verdict.py")), "no file is locked as ['threshold']"),
    (protocol(lambda p: p["protocol"]["seeds"].append(3)), None),
    # sequence
    (lambda r: [r.path(1, e).unlink() for e in (".json", ".approval.json")], "complete and approved sequence"),
    (lambda r: r.edit(1, lambda c: c.update(reason="rewritten later")), "does not follow the record before it"),
    (lambda r: r.edit(2, lambda c: c.update(sequence=3)), "has the number 3"),
    (lambda r: r.edit(2, lambda c: c.update(sequence=True)), "has the number True"),
    (lambda r: save(r.folder / "amendments" / "note.txt", "x"), "complete and approved sequence"),
    # paths
    (rename(SUPERVISE, "backend/experiments/other.py"), "is not a locked file"),
    (rename(SUPERVISE, "backend/experiments/../experiments/supervise.py"), "is not a locked file"),
    (rename(SUPERVISE, "backend\\experiments\\supervise.py"), "is not a locked file"),
    (rename(SUPERVISE, "Backend/Experiments/supervise.py"), "is not a locked file"),
    (protocol(lambda p: p["files"].update({"../outside.py": {"sha256": "0" * 64, "role": "policy"}})), "is not a plain path"),
    (protocol(lambda p: p["files"].update({"C:/outside.py": {"sha256": "0" * 64, "role": "policy"}})), "is not a plain path"),
    (protocol(lambda p: p["files"].update({"backend/experiments/gone.py": {"sha256": "0" * 64, "role": "policy"}})), "does not exist"),
    # files
    (lambda r: save(r.root / "backend/experiments/choice.py", "# other"), "changed after the lock and in no amendment: backend/experiments/choice.py"),
    (lambda r: save(r.root / SUPERVISE, "# other"), "changed after the lock and in no amendment"),
    (lambda r: (r.root / SUPERVISE).unlink(), "does not exist"),
    (lambda r: save(r.path(2), r.path(2).read_text(encoding="utf-8").replace("{", '{"sequence": 9, ', 1)), "a key is there twice"),
])  # fmt: skip
def test_a_damaged_record_is_refused(record, damage, reason):
    damage(record)
    if reason is None:  # not damage: another protocol with its own approval is another experiment
        assert lock.check(record.folder, record.root)["amendments"] == 0
        return
    with pytest.raises(lock.LockError) as caught:
        lock.check(record.folder, record.root)
    assert reason in str(caught.value)


@pytest.mark.parametrize("what", lock.STATED)
def test_a_changed_protocol_loses_its_approval_and_its_amendments(record, what):
    path = record.folder / "experiment_protocol.json"
    save(path, json.loads(path.read_text(encoding="utf-8")) | {"protocol": STATED | {what: "another"}})
    with pytest.raises(lock.LockError, match="approves something else"):
        lock.check(record.folder, record.root)
    record.approve_protocol()
    with pytest.raises(lock.LockError, match="does not follow the record before it"):
        lock.check(record.folder, record.root)


# --- the closed record of EP002


def test_ep002_is_still_the_registered_experiment():
    assert lock.check(EP002) | {"notes": None} == {"experiment": "EP002-water-policy", "format": lock.FIRST, "protocol_sha256": next(iter(lock.CLOSED)), "locked_files": 31, "amendments": 1, "notes": None}


@pytest.fixture
def ep002(tmp_path):
    folder = tmp_path / "record"
    folder.mkdir()
    for name in ("experiment_protocol.json", "registration.json", "approval.json", "amendment.json"):
        shutil.copy(EP002 / name, folder / name)
    for name in json.loads((EP002 / "experiment_protocol.json").read_text(encoding="utf-8"))["locked_files"]:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    return tmp_path, folder


def allow(folder: Path, root: Path, name: str) -> None:
    """What the first check of EP002 let through: a changed file with a made-up entry in amendment.json."""
    save(root / name, "# changed")
    value = json.loads((folder / "amendment.json").read_text(encoding="utf-8"))
    value["files"][name] = {"sha256_before": "0" * 64, "sha256_after": sha256(root / name)}
    save(folder / "amendment.json", value)


@pytest.mark.parametrize(("damage", "reason"), [
    (lambda root, folder: None, None),
    (lambda root, folder: allow(folder, root, "backend/experiments/water.py"), "amendment.json is not the one of the closed record"),
    (lambda root, folder: allow(folder, root, "backend/genesis/engine.py"), "amendment.json is not the one of the closed record"),
    (lambda root, folder: save(root / "backend/genesis/policy.py", "# changed"), "changed after the lock and in no amendment: backend/genesis/policy.py"),
    (lambda root, folder: save(folder / "registration.json", {}), "registration.json is not the one"),
    (lambda root, folder: save(folder / "experiment_protocol.json", {"format": lock.FIRST, "locked_files": {}}), "not a known closed record"),
    (lambda root, folder: (folder / "amendments").mkdir(), "gets no further amendment"),
])  # fmt: skip
def test_the_closed_record_accepts_no_change(ep002, damage, reason):
    root, folder = ep002
    damage(root, folder)
    if reason is None:
        assert lock.check(folder, root)["locked_files"] == 31
        return
    with pytest.raises(lock.LockError, match=reason):
        lock.check(folder, root)
