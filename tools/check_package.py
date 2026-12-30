"""Validate spec packaging, not simulation functionality. Standard library only."""
import hashlib
import json
import re
import sqlite3
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
required = ["README.md","AGENTS.md","CLAUDE.md","spec/schema.sql",
            "spec/config.default.json","spec/event.schema.json","spec/PAYLOADS.md","spec/STATE.md",
            "prompts/START_V1.md","prompts/NEXT_MILESTONE.md","prompts/REVIEW.md"]
for f in required:
    assert (ROOT/f).is_file(), f
assert len(list((ROOT/"docs").glob("*.md"))) == 10
skills = list((ROOT/"skills").glob("*/SKILL.md"))
assert len(skills) == 10
for p in skills:
    data = p.read_text(encoding="utf-8")
    assert re.match(r"^---\nname: "+re.escape(p.parent.name)+r"\ndescription: .+\n---\n",data), p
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
print(f"PACKAGE PASS: {len(skills)} skill frontmatters, config, event hash, SQLite DDL. Engine NOT implemented/tested.")
