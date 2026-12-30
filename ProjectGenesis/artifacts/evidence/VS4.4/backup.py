"""Copies the databases of EP002 (and policy A of its world) to another physical disk, compares every byte by checksum and opens the copy.

Usage (repository root): python artifacts/evidence/VS4.4/backup.py --to D:/ProjectGenesis-backup/ep002-2026-12-30 [--check]
Refuses an existing folder unless --check is given; --check only reads.
"""
import argparse
import json
import shutil
import sqlite3
import stat
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
EVIDENCE = ROOT / "artifacts/evidence/EP002-EXPERIMENT"
ARCHIVE = "data/vs1/balanced-p100-s2026.db"


def sha(path: Path) -> str:
    with open(path, "rb") as f:
        return file_digest(f, "sha256").hexdigest()


def query(path: Path) -> dict:
    """The copy is opened as it is: `immutable` writes no side file."""
    db = sqlite3.connect(f"{path.resolve().as_uri()}?mode=ro&immutable=1", uri=True)
    try:
        run = db.execute("SELECT id,state_hash,event_head_hash,engine_version,last_tick,last_seq FROM runs").fetchall()
        return {"integrity": db.execute("PRAGMA integrity_check").fetchone()[0], "runs": run, "events": db.execute("SELECT count(*) FROM events").fetchone()[0], "last_event_hash": db.execute("SELECT event_hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()[0]}
    finally:
        db.close()


def one(name: str, to: Path, check: bool, known: dict[str, dict]) -> dict:
    source, copy = ROOT / name, to / name
    if not check:
        copy.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, copy)
    row = {"path": name, "bytes": copy.stat().st_size, "sha256": sha(copy), "same_as_original": sha(copy) == sha(source)}
    if name.endswith(".db"):
        found, wanted = query(copy), known[Path(name).name]
        row["opened"] = found["integrity"] == "ok" and [list(r)[:4] for r in found["runs"]] == [[wanted[k] for k in ("run_id", "state_hash", "event_head_hash", "rules")]] and found["events"] == found["runs"][0][5] and found["last_event_hash"] == wanted["event_head_hash"]
    return row


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--to", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.check:
        args.to.mkdir(parents=True)
    result = json.loads((EVIDENCE / "experiment_results.json").read_text(encoding="utf-8"))
    known = {r["database"]: r for r in result["runs"]} | {Path(ARCHIVE).name: result["story_world_policy_A"]}
    waiting = [p for p in (ROOT / "data/ep002").glob("*-wal") if p.stat().st_size]
    if waiting:
        raise SystemExit(f"not copied: unfinished writes in {waiting}")
    databases = sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "data/ep002").glob("*.db")) + [ARCHIVE]
    papers = sorted(p.relative_to(ROOT).as_posix() for p in EVIDENCE.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    with ThreadPoolExecutor(6) as pool:
        rows = list(pool.map(lambda n: one(n, args.to, args.check, known), databases + papers))
    recorded = all(r["sha256"] == known[Path(r["path"]).name].get("database_sha256", r["sha256"]) for r in rows if r["path"].endswith(".db"))
    good = recorded and all(r["same_as_original"] and r.get("opened", True) for r in rows)
    out = {"format": "genesis-backup-v1", "folder": args.to.as_posix(), "result": "PASS" if good else "FAIL", "databases": len(databases), "other_files": len(papers), "bytes": sum(r["bytes"] for r in rows), "same_as_the_checksums_of_the_experiment": recorded, "files": rows}
    if not args.check:
        text = json.dumps(out, indent=1) + "\n"
        (args.to / "backup_manifest.json").write_text(text, encoding="utf-8", newline="\n")
        (Path(__file__).parent / "backup_manifest.json").write_text(text, encoding="utf-8", newline="\n")
        if good:  # the originals and the copies may be read, not changed
            for name in databases:
                for path in (args.to / name, *([ROOT / name] if "ep002" in name else [])):
                    path.chmod(stat.S_IREAD)
    print({k: v for k, v in out.items() if k != "files"})
    return 0 if good else 1


if __name__ == "__main__":
    raise SystemExit(main())
