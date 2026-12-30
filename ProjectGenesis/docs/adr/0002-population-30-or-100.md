# ADR 0002: population may be 30 or 100
Status: accepted by the user on 2026-12-30.

## Context
The handoff fixes population at 100. The user wants a smaller scenario as well.

## Options
1. Any integer population. 2. An explicit allow-list. 3. Keep 100 only.

## Decision
Option 2: `population` must be exactly 30 or 100. The default stays 100 and every original acceptance gate still runs at 100;
population 30 is additional coverage, never a substitute. All rules, stocks and map generation are the same for both.
Spawns are drawn before traits, so for one seed the first 30 residents start identically in both scenarios.

## Compatibility impact
No SQL or default value change. Population is part of the config hash, so runs with different populations have different hashes.

## Tests
T01, T10 subset and T20 run for both populations; other values are rejected.
