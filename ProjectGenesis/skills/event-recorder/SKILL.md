---
name: event-recorder
description: "Implement SQLite migration, atomic tick writes, event chain, checkpoints and recovery. Use when working on the database, event chain, checkpoints, recovery or backup."
---

# event-recorder
Read docs/05-PERSISTENCE.md, spec/schema.sql, spec/event.schema.json, spec/PAYLOADS.md before editing; AGENTS.md is binding.
Code: `backend/app/persistence/store.py`, `migrations.py`, `backend/app/services/simulation.py`, `rules.py`; `backend/genesis/event_view.py` for readers.

## Procedure
1. Initialize foreign keys/WAL per connection; use single writer and transaction per tick.
2. Canonicalize event core, hash chain, store state digests and checkpoints; keep event order contiguous.
3. Inject failure mid-transaction and verify no partial rows; restart from checkpoint and re-execute.
4. Verify corruption fails explicitly, use consistent backup, never copy live DB alone.
5. Readers open `RunStore` without `writable`. Stored runs are evidence: never edited, migrated in place or deleted.
6. Check: `python -m genesis.cli verify --db <file> --run-id <id>` and `python -m pytest backend/tests/integration/test_persistence.py backend/tests/integration/test_migrations.py -q`.

## Exit gate
T10–13,T23.
