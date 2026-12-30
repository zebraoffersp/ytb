"""Validate spec packaging, not simulation functionality. Standard library only."""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

import check_skills
import verify_archive

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"backend"))
from experiments import lock  # noqa: E402
required = ["README.md","AGENTS.md","CLAUDE.md","spec/schema.sql",
            "spec/config.default.json","spec/event.schema.json","spec/PAYLOADS.md","spec/STATE.md",
            "prompts/START_V1.md","prompts/NEXT_MILESTONE.md","prompts/REVIEW.md"]
for f in required:
    assert (ROOT/f).is_file(), f
assert len(list((ROOT/"docs").glob("*.md"))) == 15
skills = list((ROOT/"skills").glob("*/SKILL.md"))
problems = check_skills.structure(ROOT) + check_skills.content(ROOT)  # the number of skills comes from skills/manifest.json
assert not problems, "\n".join(problems)
experiments, problems = lock.gate(ROOT)
assert not problems, "\n".join(problems)
archive = verify_archive.verify(ROOT)  # raises when the record differs or Git can not confirm it
config=json.loads((ROOT/"spec/config.default.json").read_text())
assert config["population"]==100 and config["mode"]=="rule"
schema=json.loads((ROOT/"spec/event.schema.json").read_text())
e=json.loads((ROOT/"examples/synthetic-event.json").read_text())
assert set(e)==set(schema["required"])
assert e["kind"] in schema["properties"]["kind"]["enum"]
core={k:v for k,v in e.items() if k not in ("run_id","prev_hash","event_hash")}
canonical=json.dumps(core,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
assert hashlib.sha256(bytes.fromhex(e["prev_hash"])+canonical.encode()).hexdigest()==e["event_hash"]
with sqlite3.connect(":memory:") as db:
    db.executescript((ROOT/"spec/schema.sql").read_text())
    assert db.execute("PRAGMA foreign_keys").fetchone()[0]==1
    assert db.execute("PRAGMA integrity_check").fetchone()[0]=="ok"
    tables={r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert {"runs","ticks","events","checkpoints","decisions","commands","exports","schema_migrations"}==tables
    assert db.execute("SELECT version FROM schema_migrations").fetchone()[0]==1
print(f"PACKAGE PASS: {len(skills)} skill frontmatters, skill contract, {len(experiments)} experiment lock, {archive['files']} archived files equal to commit {archive['commit'][:7]}, config, event hash, SQLite DDL. The engine is not tested here.")
