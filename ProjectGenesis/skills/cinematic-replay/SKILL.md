---
name: cinematic-replay
description: "Replay verified runs as moving pictures without simulating. Use when working on backend/cinema/bundle.py or verify.py, or on replay.ts, view.ts, stage.ts, world.ts or viewer.ts."
---

# cinematic-replay
Read ADR 0005, ADR 0010, ADR 0012 and ADR 0015 before editing; AGENTS.md is binding.

## Procedure
1. An episode is a manifest (spec/episode/episode_manifest.schema.json): runs with checksums, scenes, camera, overlays, sounds. Check it with `python -m episode.manifest --check <file>`. No episode data in shared code; a test looks for it.
2. Open the database through `RunStore` without `writable`. Export with `python -m cinema.bundle`; it refuses a run whose hashes do not match.
3. Never run or import an engine rule to fill a gap. If the picture needs a value that is not stored, leave it out.
4. Display time T equals the state after tick T. Keep the order of events; only their spacing inside the hour is staging.
5. Interpolate position only between two stored tiles of one run, and let a figure arrive when its own event happens. An effect needs a stored event.
6. Make drawing depend only on the frame number: no clock, no random numbers.
7. A new thing on screen needs a value in `Stage.probe` and a comparison in `verify.py`, which rebuilds it from the database.
8. Free viewing: `npm.cmd --prefix frontend run dev`, then http://127.0.0.1:5173/replay.html (needs replay.json and cut.json in data/vs3).

9. `hold` keeps a scene on screen after the speech. A slower voice may shorten pauses, never a `hold`.

## State
Built: one run per episode (manifest v1), and up to four runs with one world per scene (manifest v2, spec/episode/episode_manifest_v2.schema.json, ADR 0015 step 1). Charts of an experiment are built (step 2). Split screen (step 3) is proposed and **not built**.
With several runs, every scene has its own replay, `Truth` and drawing objects. Never keep a value of one world where another can read it, and never let a frame hold two worlds. Never fake a comparison by joining videos or typing numbers of another run into a label.

## Exit gate
All ticks and all frames match the database. The test that damages the data must fail the check. The database checksum is unchanged.
