"""Is an experiment still the one that was registered? Checks the locked files, the amendments and their approvals (ADR 0016). Read-only.

Usage: python -m experiments.lock --check <folder with experiment_protocol.json>

Two kinds of records:
- EP002 was locked with the first format, which had no classes of files and no approval of an amendment. That record is closed: it is accepted
  only with the very bytes listed in CLOSED, and gets no further amendment.
- Protocol format 2 gives every file a role. Only a tool that decides nothing may be amended, one numbered amendment after another, each approved.
"""
import argparse
import json
import re
from pathlib import Path, PurePosixPath

from cinema.bundle import sha256

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL, AMENDMENT = "genesis-experiment-protocol-v2", "genesis-experiment-amendment-v2"
FIRST = "genesis-experiment-protocol-v1"

# What may never change once it is locked, and what may be repaired. A file with code of both kinds counts as immutable.
IMMUTABLE = {"engine", "config", "registration", "policy", "hypothesis", "metrics", "threshold", "seeds", "lock"}
REPAIRABLE = {"supervisor", "report"}
NEEDED = {"engine", "registration", "policy", "metrics", "threshold", "supervisor", "lock"}  # hypothesis and seeds may be part of the registration
# Whatever role a protocol gives them, these stay immutable.
ALWAYS_IMMUTABLE = ("backend/genesis/", "backend/app/", "backend/experiments/lock.py", "spec/")

# Closed records of the first format: checksum of the protocol -> the other files of the record, and the tools its amendment repaired.
CLOSED = {
    "a31ae4d4eb883e5d65f9ddbe5a92f6c61f2537a013134b66e560180465185176": {
        "files": {
            "registration.json": "e850e19bd711d721f4a8c858eb008933679c21c8026bd35118c2ddb82f747a8d",
            "approval.json": "e78a1474289e60e535bda102abf9cb4041f3a4df5da3cb7314f937986d9730cb",
            "amendment.json": "6c2e63445baa6f9b2e4a35dd3b2533a8c3a50a54969bf8a7d31fdfdf1ce4557a",
        },
        "repaired": {"backend/experiments/ep002.py", "backend/experiments/analyse.py"},
    },
}


class LockError(ValueError):
    """The experiment is not the registered one. A change of something immutable needs a new protocol, not an amendment."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise LockError(message)


def _once(pairs: list[tuple]) -> dict:
    need(len(dict(pairs)) == len(pairs), f"a key is there twice: {[k for k, _ in pairs]}")
    return dict(pairs)


def _read(path: Path) -> dict:
    need(path.is_file(), f"{path.name} is missing")
    try:
        value = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_once)
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise LockError(f"{path.name} is not readable: {exc}") from exc
    need(isinstance(value, dict), f"{path.name} is not a record")
    return value


def _fields(name: str, value: dict, wanted: set[str]) -> None:
    need(isinstance(value, dict) and set(value) == wanted, f"{name}: has the fields {sorted(value)}, needs {sorted(wanted)}")


def _digest(name: str, value) -> str:
    need(isinstance(value, str) and re.fullmatch(r"[0-9a-f]{64}", value) is not None, f"{name}: {value!r} is not a SHA-256")
    return value


def _path(name: str, root: Path) -> Path:
    """One spelling per file: relative, forward slashes, exact case, inside the repository, no link that leads elsewhere."""
    need(isinstance(name, str) and re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.\-]*(/[A-Za-z0-9_][A-Za-z0-9_.\-]*)*", name) is not None and str(PurePosixPath(name)) == name, f"{name!r} is not a plain path inside the repository")
    file = root / name
    need(file.is_file(), f"{name} does not exist")
    need(file.resolve().relative_to(root.resolve()).as_posix() == name if file.resolve().is_relative_to(root.resolve()) else False, f"{name} is another file than its name says")
    return file


def _unchanged(state: dict[str, str], root: Path) -> None:
    changed = [name for name, digest in state.items() if sha256(_path(name, root)) != digest]
    need(not changed, f"changed after the lock and in no amendment: {', '.join(changed)}")


def _closed(folder: Path, protocol: dict, digest: str, root: Path) -> list[str]:
    need(digest in CLOSED, "a protocol of the first format that is not a known closed record; new experiments use format 2")
    record = CLOSED[digest]
    for name, wanted in record["files"].items():
        need((folder / name).is_file() and sha256(folder / name) == wanted, f"{name} is not the one of the closed record")
    need(not (folder / "amendments").exists(), "a closed record gets no further amendment")
    state = dict(protocol["locked_files"])
    files = _read(folder / "amendment.json")["files"]
    need(set(files) == record["repaired"], "the amendment repairs other files than the closed record")
    for name, change in files.items():
        need(state.get(name) == change["sha256_before"], f"{name}: sha256_before is not the locked checksum")
        state[name] = change["sha256_after"]
    _unchanged(state, root)
    return ["closed record of the first format: its amendment names no approval, and none was asked for at that time"]


def _roles(protocol: dict, root: Path) -> dict[str, str]:
    need(isinstance(protocol["files"], dict) and bool(protocol["files"]), "the protocol locks no file")
    roles = {}
    for name, entry in protocol["files"].items():
        _path(name, root)
        _fields(name, entry, {"sha256", "role"})
        _digest(name, entry["sha256"])
        need(entry["role"] in IMMUTABLE | REPAIRABLE, f"{name}: unknown role {entry['role']!r}")
        need(entry["role"] in IMMUTABLE or not name.startswith(ALWAYS_IMMUTABLE), f"{name}: may not be called a {entry['role']}")
        roles[name] = entry["role"]
    need(NEEDED <= set(roles.values()), f"no file is locked as {sorted(NEEDED - set(roles.values()))}")
    return roles


def _approved(path: Path, key: str, digest: str) -> None:
    approval = _read(path)
    _fields(path.name, approval, {key, "approved_by", "statement", "on"})
    need(approval[key] == digest, f"{path.name}: approves something else")
    need(all(isinstance(approval[k], str) and approval[k].strip() for k in ("approved_by", "statement")) and re.fullmatch(r"\d{4}-\d\d-\d\d", str(approval["on"])) is not None, f"{path.name}: says not who approved it, when and in which words")


def _amended(folder: Path, protocol: dict, digest: str, root: Path) -> list[str]:
    _fields("experiment_protocol.json", protocol, {"format", "experiment", "files", "protocol"})
    need(not (folder / "amendment.json").exists(), "amendment.json belongs to the first format")
    roles = _roles(protocol, root)
    _approved(folder / "approval.json", "protocol_sha256", digest)
    state = {name: entry["sha256"] for name, entry in protocol["files"].items()}
    there = sorted(p.name for p in (folder / "amendments").iterdir()) if (folder / "amendments").is_dir() else []
    count = sum(re.fullmatch(r"\d{4}\.json", n) is not None for n in there)
    names = [f"{i:04d}" for i in range(1, count + 1)]
    wanted = sorted(f"{n}{end}" for n in names for end in (".json", ".approval.json"))
    need(there == wanted, f"amendments: found {there}, a complete and approved sequence is {wanted}")
    previous = digest
    for i, name in enumerate(names, start=1):
        path = folder / "amendments" / f"{name}.json"
        change = _read(path)
        _fields(path.name, change, {"format", "experiment", "sequence", "previous_sha256", "time", "reason", "known_at_that_time", "not_changed", "scope", "files"})
        need(change["format"] == AMENDMENT and change["experiment"] == protocol["experiment"], f"{path.name}: belongs to another experiment or format")
        need(type(change["sequence"]) is int and change["sequence"] == i, f"{path.name}: has the number {change['sequence']}")
        need(change["previous_sha256"] == previous, f"{path.name}: does not follow the record before it")
        need(all(isinstance(change[k], str) and change[k].strip() for k in ("time", "reason", "known_at_that_time", "not_changed")), f"{path.name}: time, reason, what was known and what stays must be written")
        need(isinstance(change["files"], dict) and bool(change["files"]), f"{path.name}: changes no file")
        for file, digests in change["files"].items():
            need(file in state, f"{path.name}: {file!r} is not a locked file")
            need(roles[file] in REPAIRABLE, f"{path.name}: {file} is locked as {roles[file]} and may not be amended; register a new protocol")
            _fields(file, digests, {"sha256_before", "sha256_after"})
            need(_digest(file, digests["sha256_before"]) == state[file], f"{path.name}: {file}: sha256_before is not the checksum that was valid until then")
            need(_digest(file, digests["sha256_after"]) != state[file], f"{path.name}: {file}: nothing changes")
            state[file] = digests["sha256_after"]
        need(change["scope"] == sorted({roles[f] for f in change["files"]}), f"{path.name}: the scope {change['scope']} is not what its files are")
        previous = sha256(path)
        _approved(folder / "amendments" / f"{name}.approval.json", "amendment_sha256", previous)
    _unchanged(state, root)
    return []


def check(folder: Path, root: Path = ROOT) -> dict:
    """Raises LockError at the first thing that is wrong."""
    path = folder / "experiment_protocol.json"
    protocol, digest = _read(path), sha256(path)
    kind = protocol.get("format")
    need(kind in (FIRST, PROTOCOL), f"unknown protocol format {kind!r}")
    notes = (_closed if kind == FIRST else _amended)(folder, protocol, digest, root)
    amendments = 1 if kind == FIRST else len(list((folder / "amendments").glob("????.json")))
    return {"experiment": protocol["experiment"], "format": kind, "protocol_sha256": digest, "locked_files": len(protocol["locked_files" if kind == FIRST else "files"]), "amendments": amendments, "notes": notes}


def main() -> int:
    parser = argparse.ArgumentParser(prog="experiments.lock")
    parser.add_argument("--check", type=Path, required=True)
    try:
        found = check(parser.parse_args().check)
    except LockError as exc:
        print(f"LOCK FAIL: {exc}")
        return 1
    print("LOCK PASS:", json.dumps(found, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
