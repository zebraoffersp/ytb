"""P0-2: shows the weakness of ep002.check_lock on a copy, and what the historical amendment changed. Reads the record, writes only to a temporary folder.

    python artifacts/evidence/REVIEW-REMEDIATION/audit_lock.py
"""
import ast
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from cinema.bundle import sha256
from experiments import ep002

ROOT = Path(__file__).resolve().parents[3]
LOCKED = "c832b40"  # commit of the locked protocol


def parts(source: str) -> dict[str, str]:
    """Top-level functions, classes and assignments without comments and layout."""
    return {getattr(n, "name", None) or ast.unparse(n)[:40]: ast.dump(n) for n in ast.parse(source).body}


def main() -> None:
    record = json.loads(ep002.PROTOCOL.read_text(encoding="utf-8"))
    amended = json.loads(ep002.PROTOCOL.with_name("amendment.json").read_text(encoding="utf-8"))["files"]
    print("Weakness, on a copy: engine and policy changed, false sha256_before")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for name in record["locked_files"]:
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / name, root / name)
        shutil.copy(ep002.PROTOCOL, root / "experiment_protocol.json")
        changes = dict(amended)
        for name in ("backend/experiments/water.py", "backend/genesis/engine.py"):
            with open(root / name, "a", encoding="utf-8") as f:
                f.write("\n# changed\n")
            changes[name] = {"sha256_before": "0" * 64, "sha256_after": sha256(root / name)}
        (root / "amendment.json").write_text(json.dumps({"files": changes}), encoding="utf-8")
        real, ep002.ROOT = ep002.ROOT, root
        try:
            ep002.check_lock(root / "experiment_protocol.json")
            print("  ep002.check_lock: accepted  -> finding CONFIRMED")
        except ep002.NotApproved as exc:
            print("  ep002.check_lock: refused", exc)
        finally:
            ep002.ROOT = real
    print("\nHistorical amendment, part by part, against the locked commit", LOCKED)
    for name, change in amended.items():
        old = subprocess.run(["git", "show", f"{LOCKED}:{name}"], capture_output=True, check=True, cwd=ROOT).stdout.decode("utf-8").replace("\r\n", "\n")
        a, b = parts(old), parts((ROOT / name).read_text(encoding="utf-8"))
        print(f"  {name}: before as locked {change['sha256_before'] == record['locked_files'][name]}, after as on disk {change['sha256_after'] == sha256(ROOT / name)}")
        print("    changed:", ", ".join(sorted(k for k in a | b if a.get(k) != b.get(k))))
        print("    same:   ", ", ".join(sorted(k for k in a if a[k] == b.get(k) and not k.startswith(("import", "from")))))


main()
