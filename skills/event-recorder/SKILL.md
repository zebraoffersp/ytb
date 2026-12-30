---
name: event-recorder
description: "Implement SQLite migration, atomic tick writes, event chain, checkpoints and recovery. Use when working on the corresponding Genesis V1 component."
---

# event-recorder
Read docs/05-PERSISTENCE.md, spec/schema.sql, spec/event.schema.json, spec/PAYLOADS.md before editing; AGENTS.md is binding.

## Procedure
1. Initialize foreign keys/WAL per connection; use single writer and transaction per tick.
2. Canonicalize event core, hash chain, store state digests and checkpoints; keep event order contiguous.
3. Inject failure mid-transaction and verify no partial rows; restart from checkpoint and re-execute.
4. Verify corruption fails explicitly, use consistent backup, never copy live DB alone.

## Exit gate
T10–13,T23. Record commands and results under artifacts/evidence; stop if mandatory gate fails.
