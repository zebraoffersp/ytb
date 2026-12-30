---
name: cinematic-replay
description: "Replay a verified run as moving pictures without simulating. Use when working on backend/cinema/bundle.py or verify.py, or on replay.ts, view.ts, stage.ts, world.ts or viewer.ts."
---

# cinematic-replay
Read ADR 0005 and ADR 0010 before editing; AGENTS.md is binding.

## Procedure
1. Open the database through `RunStore` without `writable`. Export with `python -m cinema.bundle`; it refuses a run whose hashes do not match.
2. Never run or import an engine rule to fill a gap. If the picture needs a value that is not stored, leave it out.
3. Display time T equals the state after tick T. Keep the order of events; only their spacing inside the hour is staging.
4. Interpolate position only between two stored tiles, and let a figure arrive when its own event happens. An effect needs a stored event.
5. Make drawing depend only on the frame number: no clock, no random numbers.
6. A new thing on screen needs a value in `Stage.probe` and a comparison in `verify.py`, which rebuilds it from the database.
7. Free viewing: `npm.cmd --prefix frontend run dev`, then http://127.0.0.1:5173/replay.html (needs replay.json and cut.json in data/vs3).

## Exit gate
All ticks and all frames match the database. The test that damages the data must fail the check. The database checksum is unchanged.
