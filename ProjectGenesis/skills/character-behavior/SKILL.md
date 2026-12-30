---
name: character-behavior
description: "Implement needs, traits, utility policy, emergency actions and action validation. Use when working on how a resident decides or what an action needs."
---

# character-behavior
Read docs/02-SIMULATION.md before editing; AGENTS.md is binding.
Code: `behavior.py`, `policy.py`, `actions.py` in backend/genesis/; variants for experiments in `backend/experiments/water.py`.

## Procedure
1. Use integer scores and the specified tie-breaker; enumerate legal candidates sorted before selecting.
2. Apply emergency policy before any model invocation; validate again at resolution.
3. Test need bounds, health zero recovery, cap, movement and deterministic fallback.
4. Log rejected actions instead of silently replanning; do not hardcode heroes or plots.
5. Zero health is exhaustion, not death; a resident can recover. Which actions stay possible is in `INCAPACITATED_ACTIONS`.
6. Check: `python -m pytest backend/tests/unit/test_policy.py backend/tests/unit/test_actions.py -q`.

## Exit gate
T02–05,T20. T14 belongs to M3.
