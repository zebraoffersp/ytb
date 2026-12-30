---
name: world-simulation
description: "Implement deterministic island world, tick lifecycle, legal actions and canonical state. Use when working on the corresponding Genesis V1 component."
---

# world-simulation
Read docs/02-SIMULATION.md, docs/01-ARCHITECTURE.md before editing; AGENTS.md is binding.

## Procedure
1. Generate map and NPCs from frozen config and RNG; assert valid spawn and sorted IDs.
2. Implement pure reducer and stages with immutable decision snapshot and rotating resolution.
3. Compute canonical hashes from integers and sorted keys; isolate operational metadata.
4. Test exact tick order, collisions, metabolism, terrain, same-seed runs and replay; never script outcomes.

## Exit gate
T01–05,T10,T20. Record commands and results under artifacts/evidence; stop if mandatory gate fails.
