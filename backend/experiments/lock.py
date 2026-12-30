"""Is an experiment still the one that was registered? Checks the locked files, the amendments and their approvals (ADR 0016). Read-only.

Usage: python -m experiments.lock --check <folder with experiment_protocol.json>
       python -m experiments.lock --gate        every record of the repository, and no way around this check; part of tools/check_package.py
A module that starts the runs of a new experiment calls `start(folder)` first. Standard library only.

Two kinds of records:
- EP002 was locked with the first format, which had no classes of files and no approval of an amendment. That record is closed: it is accepted
  only with the very bytes listed in CLOSED, and gets no further amendment.
- Protocol format 2 gives every file a role. Only a tool that decides nothing may be amended, one numbered amendment after another, each approved.
"""
import argparse
import ast
import hashlib
import json
import re
from datetime import date, datetime
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[2]
PROTOCOL, AMENDMENT = "genesis-experiment-protocol-v2", "genesis-experiment-amendment-v2"
FIRST = "genesis-experiment-protocol-v1"

# What may never change once it is locked, and what may be repaired. A file with code of both kinds counts as immutable.
IMMUTABLE = {"engine", "config", "registration", "policy", "hypothesis", "metrics", "threshold", "seeds", "lock"}
REPAIRABLE = {"supervisor", "report"}
NEEDED = {"engine", "registration", "policy", "metrics", "threshold", "supervisor", "lock"}  # hypothesis and seeds may be part of the registration
# Whatever role a protocol gives them, these stay immutable.
ALWAYS_IMMUTABLE = ("backend/genesis/", "backend/app/", "backend/experiments/lock.py", "spec/")

# What the text of a protocol must say, besides the files.
STATED = ("hypothesis", "policies", "seeds", "metrics", "thresholds")
MACHINE = re.compile(r"\b(ai|agent|assistant|bot|claude|gemini|gpt|chatgpt|codex)\b", re.I)  # may not approve; the list finds an honest mistake, not a lie

# The gate. Only these two files belong to the closed experiment and may use its old check; nothing else may.
RECORDS, CODE = ("artifacts/evidence", "production", "spec", "backend"), "backend"
LEGACY = {"backend/experiments/ep002.py", "backend/experiments/analyse.py"}
SELF = "backend/experiments/lock.py"
STARTERS = {"backend/genesis/cli.py"}  # single runs by hand; belongs to no experiment

# Closed records of the first format: checksum of the protocol -> the other files of the record, and the tools its amendment repaired.
CLOSED = {
    "a31ae4d4eb883e5d65f9ddbe5a92f6c61f2537a013134b66e560180465185176": {
        "folder": "artifacts/evidence/EP002-EXPERIMENT",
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


def sha256(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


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


def _approved(path: Path, key: str, digest: str) -> date:
    approval = _read(path)
    _fields(path.name, approval, {key, "approved_by", "statement", "on"})
    need(approval[key] == digest, f"{path.name}: approves something else")
    need(all(isinstance(approval[k], str) and approval[k].strip() for k in ("approved_by", "statement")) , f"{path.name}: says not who approved it, when and in which words")
    need(MACHINE.search(approval["approved_by"]) is None, f"{path.name}: {approval['approved_by']!r} is not a person")
    try:
        return date.fromisoformat(approval["on"])
    except (TypeError, ValueError):
        raise LockError(f"{path.name}: {approval['on']!r} is not a day") from None


def _amended(folder: Path, protocol: dict, digest: str, root: Path) -> list[str]:
    _fields("experiment_protocol.json", protocol, {"format", "experiment", "files", "protocol"})
    need(not (folder / "amendment.json").exists(), "amendment.json belongs to the first format")
    stated = protocol["protocol"]
    need(isinstance(protocol["experiment"], str) and bool(protocol["experiment"].strip()) and isinstance(stated, dict) and all(stated.get(k) for k in STATED), f"the protocol must say its name and {', '.join(STATED)}")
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
        try:
            written = datetime.strptime(change["time"], "%Y-%m-%d %H:%M")
        except ValueError:
            raise LockError(f"{path.name}: the time {change['time']!r} is not of the form 2026-01-31 18:00") from None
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
        need(_approved(folder / "amendments" / f"{name}.approval.json", "amendment_sha256", previous) >= written.date(), f"{name}.approval.json: is older than the amendment")
    _unchanged(state, root)
    return []


def check(folder: Path, root: Path = ROOT) -> dict:
    """Raises LockError at the first thing that is wrong, also when a record has not even the form of one."""
    try:
        return _check(folder, root)
    except LockError:
        raise
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise LockError(f"the record can not be checked: {type(exc).__name__}: {exc}") from exc


def _check(folder: Path, root: Path) -> dict:
    path = folder / "experiment_protocol.json"
    protocol, digest = _read(path), sha256(path)
    kind = protocol.get("format")
    need(kind in (FIRST, PROTOCOL), f"unknown protocol format {kind!r}")
    notes = (_closed if kind == FIRST else _amended)(folder, protocol, digest, root)
    amendments = 1 if kind == FIRST else len(list((folder / "amendments").glob("????.json")))
    return {"experiment": protocol["experiment"], "format": kind, "protocol_sha256": digest, "locked_files": len(protocol["locked_files" if kind == FIRST else "files"]), "amendments": amendments, "notes": notes}


def start(folder: Path, root: Path = ROOT) -> dict:
    """Must be called before the first run and before every continuation. Returns the checked record; a closed or old one starts nothing."""
    found = check(folder, root)
    need(found["format"] == PROTOCOL, f"{found['experiment']} is closed and starts no more runs; a new experiment needs {PROTOCOL}")
    return found


def _code(root: Path) -> list[str]:
    """Modules that go around `start`. Reads names in the source: it finds a forgotten call, not a hidden one."""
    found = []
    for path in sorted((root / CODE).rglob("*.py")):
        name = path.relative_to(root).as_posix()
        if name.startswith(f"{CODE}/tests/") or name in LEGACY | {SELF} or not {".venv", "node_modules"}.isdisjoint(path.parts):
            continue
        nodes = list(ast.walk(ast.parse(path.read_text(encoding="utf-8"), name)))
        imported = {f"{n.module or ''}.{a.name}" for n in nodes if isinstance(n, ast.ImportFrom) for a in n.names} | {a.name for n in nodes if isinstance(n, ast.Import) for a in n.names}
        used = {n.attr for n in nodes if isinstance(n, ast.Attribute)} | {n.id for n in nodes if isinstance(n, ast.Name)}
        words = {n.value for n in nodes if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        if any("ep002" in i.split(".") for i in imported) or any(re.fullmatch(r"(experiments)?\.?ep002", w) for w in words):
            found.append(f"{name}: uses the closed experiment ep002")
        if "check_lock" in used | {n.name for n in nodes if isinstance(n, ast.FunctionDef)}:
            found.append(f"{name}: has or uses the old check_lock")
        if FIRST in words:
            found.append(f"{name}: names the first protocol format")
        makes_runs = any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "create" and isinstance(n.func.value, ast.Name) and n.func.value.id == "Session" for n in nodes)
        starts = any(isinstance(n, ast.Call) and ast.unparse(n.func) == "lock.start" for n in nodes) and any(i in ("experiments.lock", ".lock") for i in imported)
        if makes_runs and name not in STARTERS and not starts:
            found.append(f"{name}: creates runs without experiments.lock.start")
    return found


def gate(root: Path = ROOT) -> tuple[list[dict], list[str]]:
    """(records that hold, problems). No problem means: every experiment is the registered one and nothing goes around the check."""
    good, problems, folders = [], [], set()
    files = [p for part in RECORDS if (root / part).is_dir() for p in sorted((root / part).rglob("*.json")) if not p.relative_to(root).as_posix().startswith("backend/tests/")]
    for path in files:
        name = path.relative_to(root).as_posix()
        if path.name == "experiment_protocol.json":
            folders.add(path.parent)
        elif re.search(rb'"format"\s*:\s*"genesis-experiment-protocol', path.read_bytes()):
            problems.append(f"{name}: a protocol under another name is not checked by anything")
    problems += [f"{p.parent.relative_to(root).as_posix()}: results of an experiment without experiment_protocol.json" for p in files if p.name == "experiment_results.json" and p.parent not in folders]
    for folder in sorted(folders):
        name = folder.relative_to(root).as_posix()
        try:
            found = check(folder, root)
            need(found["format"] == PROTOCOL or name == CLOSED[found["protocol_sha256"]]["folder"], "a copy of a closed record is not a new experiment")
            good.append(found)
        except LockError as exc:
            problems.append(f"{name}: {exc}")
    problems += [f"the closed record in {c['folder']} is missing" for c in CLOSED.values() if root / c["folder"] not in folders]
    names = [g["experiment"] for g in good]
    problems += [f"two records have the name {n}" for n in sorted({n for n in names if names.count(n) > 1})]
    return good, problems + _code(root)


def main() -> int:
    parser = argparse.ArgumentParser(prog="experiments.lock")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--check", type=Path)
    what.add_argument("--gate", action="store_true")
    args = parser.parse_args()
    if args.gate:
        good, problems = gate()
        print("\n".join(problems) or f"LOCK GATE PASS: {len(good)} experiment")
        return 1 if problems else 0
    try:
        found = check(args.check)
    except LockError as exc:
        print(f"LOCK FAIL: {exc}")
        return 1
    print("LOCK PASS:", json.dumps(found, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
