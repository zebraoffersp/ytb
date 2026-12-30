---
name: character-behavior
description: "Implement needs, traits, utility policy, emergency actions and action validation. Use when working on the corresponding Genesis V1 component."
---

# character-behavior
Read docs/02-SIMULATION.md before editing; AGENTS.md is binding.

## Procedure
1. Use integer scores and the specified tie-breaker; enumerate legal candidates sorted before selecting.
2. Apply emergency policy before any model invocation; validate again at resolution.
3. Test need bounds, health zero recovery, cap, movement and deterministic fallback.
4. Log rejected actions instead of silently replanning; do not hardcode heroes or plots.

## Exit gate
T02–05,T14,T20. Record commands and results under artifacts/evidence; stop if mandatory gate fails.
