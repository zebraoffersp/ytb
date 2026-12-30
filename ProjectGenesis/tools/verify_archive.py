"""Is the closed record of experiment EP002 still what was committed? Independent of experiments/ep002.py and experiments/lock.py. Read-only.

Usage: python tools/verify_archive.py [--repository <another clone>] [--databases] [--write-manifest <new file>]

The reference is one Git commit. Its ID is the hash of all its content, so the commit and every tree on the way to the files are hashed
again here, and the files on disk must have the listed IDs. A copy of the repository that is kept elsewhere can be used as the reference.
What a PASS means depends on that: with the repository itself it shows that nothing changed by mistake; whoever can edit this file can also
edit the ID below. Independent confirmation needs --repository with a clone from GitHub or from the stored bundle, and an ID known from there.
Exit code 0 only when everything was compared. Without Git or without the commit the result is BLOCKED, never PASS. Standard library only.
"""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COMMIT = "9c7876234ed43c53194af592da4ad7f2ad97c4f0"  # "VS4.2: 38 runs of the spring experiment, all completed"
RECORD = "artifacts/evidence/EP002-EXPERIMENT"
FILES = 142  # 112 of the record and 31 locked ones, one of which is in both
NOT_PART = {"__pycache__"}


class ArchiveError(ValueError):
    pass


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ArchiveError(message)


def _object(repository: Path, kind: str, name: str) -> bytes:
    """The object, only if its content has the hash it is named by."""
    try:
        run = subprocess.run(["git", "-C", str(repository), "cat-file", kind, name], capture_output=True, env=os.environ | {"GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1"})
    except OSError as exc:
        raise ArchiveError(f"BLOCKED: Git can not be started: {exc}") from exc
    need(run.returncode == 0, f"BLOCKED: {repository} does not have the {kind} {name[:12]}")
    need(_id(kind, run.stdout) == name, f"the {kind} {name[:12]} in {repository} has another content than its name says")
    return run.stdout


def _id(kind: str, content: bytes) -> str:
    return hashlib.sha1(b"%s %d\0" % (kind.encode(), len(content)) + content).hexdigest()


def _tree(repository: Path, name: str) -> dict[str, tuple[str, str]]:
    raw, entries = _object(repository, "tree", name), {}
    while raw:
        head, raw = raw.split(b"\0", 1)
        mode, _, file = head.partition(b" ")
        entries[file.decode()] = (mode.decode(), raw[:20].hex())
        raw = raw[20:]
    return entries


def committed(repository: Path, commit: str, folder: str) -> dict[str, str]:
    """path -> ID of every file below `folder` in the commit."""
    first = _object(repository, "commit", commit).split(b"\n", 1)[0].decode()
    need(first.startswith("tree "), "the commit names no tree")
    entries = _tree(repository, first[5:])
    for part in folder.split("/"):
        need(part in entries, f"{folder} is not in the commit")
        entries = _tree(repository, entries[part][1])

    def walk(items: dict, above: str) -> dict[str, str]:
        found = {}
        for name, (mode, digest) in items.items():
            found |= walk(_tree(repository, digest), f"{above}/{name}") if mode == "40000" else {f"{above}/{name}": digest}
        return found

    return walk(entries, folder)


def verify(root: Path = ROOT, repository: Path | None = None, databases: bool = False) -> dict:
    repository = repository or root
    record = committed(repository, COMMIT, RECORD)
    there = {p.relative_to(root).as_posix() for p in (root / RECORD).rglob("*") if p.is_file() and NOT_PART.isdisjoint(p.parts)}
    need(there == set(record), f"files of the record that are missing or were added: {sorted(there ^ set(record))}")
    protocol = json.loads((root / RECORD / "experiment_protocol.json").read_bytes())
    code = {}
    for top in sorted({n.rsplit("/", 1)[0] for n in protocol["locked_files"]}):
        code |= committed(repository, COMMIT, top)
    wanted = record | {n: code.get(n, "") for n in protocol["locked_files"]}
    changed = [n for n, digest in sorted(wanted.items()) if not (root / n).is_file() or _id("blob", (root / n).read_bytes()) != digest]
    need(not changed, f"not as in commit {COMMIT[:12]}: {', '.join(changed)}")
    need(len(wanted) == FILES, f"{len(wanted)} files, expected {FILES}")
    found = {"commit": COMMIT, "repository": str(repository), "files": len(wanted), "databases": "not read"}
    if databases:
        rows = [line.split(" *", 1) for line in (root / RECORD / "checksums.sha256").read_text(encoding="utf-8").splitlines() if line.endswith(".db")]
        need(len(rows) == 38, f"{len(rows)} databases listed, expected 38")
        for digest, name in rows:
            path = (root / RECORD / name).resolve()
            need(path.is_file(), f"BLOCKED: {name} is missing")
            with path.open("rb") as f:
                need(hashlib.file_digest(f, "sha256").hexdigest() == digest, f"{name} was changed")
        found["databases"] = len(rows)
    return found | {"paths": sorted(wanted)}


def main() -> int:
    parser = argparse.ArgumentParser(prog="verify_archive")
    parser.add_argument("--repository", type=Path, default=ROOT, help="where the commit is read from; default: this repository")
    parser.add_argument("--databases", action="store_true", help="also read the 38 databases, 3.8 GB")
    parser.add_argument("--write-manifest", type=Path, help="SHA-256 of every file, to be kept elsewhere")
    args = parser.parse_args()
    try:
        found = verify(ROOT, args.repository, args.databases)
    except (ArchiveError, OSError, ValueError, KeyError) as exc:
        print(f"ARCHIVE {'BLOCKED' if 'BLOCKED: ' in str(exc) else 'FAIL'}: {str(exc).removeprefix('BLOCKED: ')}")
        return 1
    paths = found.pop("paths")
    if args.write_manifest:
        with args.write_manifest.open("x", encoding="utf-8", newline="\n") as f:
            f.write("".join(f"{hashlib.sha256((ROOT / n).read_bytes()).hexdigest()}  {n}\n" for n in paths))
    print("ARCHIVE PASS:", json.dumps(found))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
