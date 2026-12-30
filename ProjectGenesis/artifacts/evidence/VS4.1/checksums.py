"""Checksums of everything VS4.1 must not change. Usage, from the repository root: python artifacts/evidence/VS4.1/checksums.py <new file>"""
import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
MADE = ("episode-01", "pilot-v2", "ep001-v2-novoice", "ep001-v2-final", "ep001-v2-polish", "voice")
TRACKED = ("backend/genesis", "artifacts/evidence", "backend/story/resident_083.py", "backend/story/resident_083_v2.py", "backend/cinema/shots_083.py", "backend/cinema/shots_083_v2.py",
           "backend/cinema/shots_083_polish.py", "spec/schema.sql", "spec/config.default.json", "production/episodes/EP001-resident-083")  # fmt: skip


def digest(path: Path) -> str:
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main(out: Path) -> None:
    tracked = subprocess.run(["git", "ls-files", *TRACKED], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
    files = {ROOT / t for t in tracked if t and not t.startswith("artifacts/evidence/VS4.1/")}
    files |= {p for m in MADE for p in (ROOT / "artifacts/vs3" / m).rglob("*") if p.is_file() and p.suffix != ".mkv"}  # segments are only the raw form of the frames listed in frames.ndjson
    files |= {p for folder in ("data/vs1", "data/backups") for p in (ROOT / folder).rglob("*") if p.is_file()}
    ordered = sorted(files)
    with ThreadPoolExecutor(8) as pool:
        lines = [f"{d}  {p.relative_to(ROOT).as_posix()}" for d, p in zip(pool.map(digest, ordered), ordered)]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(len(lines), "files")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
