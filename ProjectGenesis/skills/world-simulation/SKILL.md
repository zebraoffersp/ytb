---
name: world-simulation
description: "Implement deterministic island world, tick lifecycle, legal actions and canonical state. Use when working on map, ticks, stages, scenarios or hashes in backend/genesis."
---

# world-simulation
Read docs/02-SIMULATION.md, docs/01-ARCHITECTURE.md before editing; AGENTS.md is binding.
Code: `world.py`, `engine.py`, `reducer.py`, `invariants.py`, `canonical.py`, `scenarios.py` in backend/genesis/.

## Procedure
1. Generate map and NPCs from frozen config and RNG; assert valid spawn and sorted IDs.
2. Implement pure reducer and stages with immutable decision snapshot and rotating resolution.
3. Compute canonical hashes from integers and sorted keys; isolate operational metadata.
4. Test exact tick order, collisions, metabolism, terrain, same-seed runs and replay; never script outcomes.
5. A changed rule means a new engine version by ADR, never new golden hashes for the old one (backend/tests/fixtures/golden_hashes.json). A policy for an experiment enters through `decide=` and records its own rules (ADR 0013); the engine stays as it is.
6. Check: `python -m pytest backend/tests/unit/test_world.py backend/tests/integration/test_simulation.py -q`.

## Exit gate
T01–05,T10,T20.
