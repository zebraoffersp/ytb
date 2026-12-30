# ADR 0004: M1 engine semantics and canonical state freeze
Status: proposed, awaiting user review at the M1 gate. Engine version `0.1.0-m1`.

## Context
spec/STATE.md asks M1 to freeze the canonical layout. docs/02-SIMULATION.md leaves some details open; each choice changes hashes.

## Decision
The layout of spec/STATE.md is implemented unchanged and described by spec/state.schema.json. Open details:
1. RNG draw order: one terrain draw per land tile (row-major, none for water), spawn shuffle over non-spring land, then ambition,
   kindness, risk, diligence per NPC in ID order.
2. A missing forest, quarry or fertile type replaces the land tile nearest the center (Manhattan distance, then index), never the last
   tile of another required type.
3. "Health -3 each": hunger >= 90 and thirst >= 90 each cost 3, so 6 together.
4. MOVE stores the goal in `target_tile` and the resource sought in `resource`. The engine recomputes one step at resolution.
5. GATHER on a matching tile with no stock left is rejected as CONFLICT. A rejected intent sets `last_action` to WAIT; the event keeps
   the original intent.
6. `metabolism_changed` lists every NPC. In `consumed` deltas the id is the consuming NPC.
7. The event hash chain is computed in M1 because `last_seq` is part of the state. SQL storage of events stays in M2.
8. `relations`, `shelters` and `memories` are present and always empty in M1. BUILD_SHELTER, TRADE, GIFT and TALK are M2 and raise an
   error if used, so wood and stone have no sink yet.
9. WAIT and REST events are recorded with empty resource deltas.
10. The specified tie-break sorts REST before WAIT, and metabolism keeps energy below 100 at decision time, so the default policy
    never chooses WAIT in M1. The rule is implemented as written.

## Extension points (nothing implemented)
Future Story Discovery, Character Casting and Cinematic Replay can read the ordered event stream (actor, intent, goal, positions, needs
before and after, causes by sequence) and per-tick results. `step()` takes a policy argument, which M3 uses for the LLM adapter. These
consumers read only; they cannot change the simulation.

## Compatibility impact
M2 adds actions, so it needs a new engine version and new golden hashes. No run is stored yet, so nothing needs migration.

## Tests
T01-T05, T07 (gather, consume, regenerate), T20; tests/fixtures/golden_hashes.json. The golden hashes were produced by this engine and
detect accidental change; they are not an independent proof of correctness. An independent reducer in the tests rebuilds the final
state from events alone.
