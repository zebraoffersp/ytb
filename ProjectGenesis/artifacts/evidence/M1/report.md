# M1 evidence report
Milestone: M1. Date UTC: 2026-12-30. Overall: **PASS**, awaiting user approval. ADR 0004 also needs approval.
Engine `0.1.0-m1`, commit `b26c418aa6d7a37b00eef7792640c71ea344d80c`. Python 3.12.16. Mode `rule`. No LLM or network call exists in the code.
Machine: Windows 11 Pro 10.0.26300, i7-14700KF, 31.8 GB RAM.

## Gates
| Gate | Status | Evidence |
|---|---|---|
| T01 seeded initial state, 30 and 100 NPCs | PASS | pytest_simulation.xml, pytest_unit.xml |
| T02 regeneration and metabolism | PASS | pytest_unit.xml |
| T03 conflict over the last resource | PASS | pytest_unit.xml |
| T04 pathfinding, ties, obstacles, unreachable | PASS | pytest_unit.xml |
| T05 eat, drink, rest, recovery from zero health | PASS | pytest_unit.xml |
| T07, M1 part: gather, consume, regenerate | PASS | pytest_simulation.xml |
| T07, shelter and gift part | NOT_RUN | M2 |
| T10, M1 part: 3 seeds x 720 ticks x 2 runs, all tick hashes | PASS | hashes.json |
| T20 20 seeds x 96 ticks at 100, repeated at 30 | PASS | pytest_t20_pop100.xml, pytest_t20_pop30.xml |
| Resource conservation checked after every tick | PASS | enforced in every run by genesis/invariants.py |
| M0 checks repeated | PASS | logs/package_check.log, schema_check.log, frontend.log |
| Benchmark gates of docs/07 | NOT_RUN | they require the database (M2) and belong to M5 |

All 187 collected tests passed, split into four parallel groups (116 + 31 + 20 + 20).

## Hashes after 720 ticks
Full hashes: hashes.json. "Identical bytes" compares config, initial state, all 720 per-tick rows and the final state of two processes.

| Seed | NPCs | Final state SHA256 | Event head | Repeat |
|---|---|---|---|---|
| 42 | 100 | `da3c96199af1ee19313aa10d3214b4bbe15586619860277d4475fe6ecf6b1985` | `7d1f53e36925163e…` | identical bytes |
| 42 | 30 | `1cfbbe4a334c862aecd7fda534cc9b7a93ac843749ab64b870f7649eca5a0913` | `45d3f0b6b927dbb5…` | identical bytes |
| 7 | 100 | `0f5428f8a6d8bd5fce5bf991522def7c85c51fc4b863dbfad8bfec46fdb015ee` | `bcb63f0c6f0fc5f5…` | identical bytes |
| 7 | 30 | `c185078978135d2d7848846786f3b9b0becea34478dddbc242a8df9a8db9c033` | `ea892c912b62b0b6…` | identical bytes |
| 2026 | 100 | `a46b1c9f4ee8a2bc9b86d634f3e8fd29cd874ba14b24b975115fe3e98763fe58` | `918e6d86dbed8a53…` | identical bytes |
| 2026 | 30 | `08fcec01bf6436e7581729585679adbbe112ee16a1fd8af44bd13ab19ad9734b` | `c58955a22a8f016d…` | identical bytes |
| 0 | 100 | `050def35a911df92916d65dd9b8a6c9b720f63a7152aa6b249dbc7ac7f1dbf3a` | `4f9601866bba9a56…` | single run |
| 1 | 100 | `c6d34f04242162ee87e1071fa66b25ac51e8a9faf925489715442f5418f89cf1` | `82781b2954bf0585…` | single run |
| 2 | 100 | `f1118f770206972988902a65337088119402da95759d522b42aec1559ba31525` | `ae0f38454455d206…` | single run |
| 3 | 100 | `32a96b75b26d73116cf9238556c5f00113a65dffc91182b17ffe92a5a36ad9cb` | `dc62315bd34f4862…` | single run |
| 4 | 100 | `71a3b6f1c950a0248f427ffa54a0ae8e8681c29f52c94fb96768abbef4bff137` | `5d8130e425285d73…` | single run |
| 5 | 100 | `3f2e8ad9c2b63260e90a35ef1c954dea3fca1dc13cb9c5b9d542773c86a5b801` | `e4f3d06ac3956c25…` | single run |
| 43 | 100 | `13362734d747da08deb854498f99fc86c68924319ea442390044fbed7312e90d` | `ee5213948738f024…` | single run |
| 4294967295 | 100 | `669a3aa5adb514c62f5b89a4f398b0a32a4715d8faa71c68157f159eb7ab3875` | `4019ae0f4c8a5249…` | single run |

## Observations, seed 42, 720 ticks
| Measure | 100 NPCs | 30 NPCs |
|---|---|---|
| Lowest number of active NPCs in any tick | 100/100 | 30/30 |
| Final health min/median/max | 100/100/100 | 100/100/100 |
| Final hunger min/median/max | 0/8/36 | 0/8/24 |
| Final thirst min/median/max | 0/15/30 | 0/15/25 |
| Final energy min/median/max | 60/90/100 | 78/92/100 |
| Highest hunger in any tick | 64 | 61 |
| Highest thirst in any tick | 65 | 65 |
| Lowest energy in any tick | 31 | 31 |
| Lowest health in any tick | 100 | 100 |
| Final inventory per NPC min/median/max | food 2/3/4; water 2/3/4; wood 6/6/6; stone 2/2/2 | food 2/3/4; water 2/3/4; wood 6/6/6; stone 2/2/2 |
| Final world stock | food 7090; water 21074; wood 19720; stone 13680 | food 8496; water 21376; wood 19720; stone 13680 |
| Completed actions | DRINK 13378 (18.6%); EAT 13261 (18.4%); GATHER 13627 (18.9%); MOVE 20490 (28.5%); REST 11178 (15.5%) | DRINK 4239 (19.6%); EAT 4204 (19.5%); GATHER 4315 (20.0%); MOVE 5423 (25.1%); REST 3415 (15.8%) |
| Failed actions | GATHER:CONFLICT 66 | GATHER:CONFLICT 4 |

Other seeds: observations.json. Per-tick data: ticks_seed42_pop100.ndjson, ticks_seed42_pop30.ndjson.
Lowest health seen in any tick of all 26 runs, repeats and timing runs included: 100.

## Performance (range over 3 sequential runs, seed 42)
| Measure | 100 NPCs | 30 NPCs |
|---|---|---|
| Median tick, ms | 6.133–6.156 | 4.417–4.447 |
| p95 tick, ms | 13.698–15.949 | 8.766–10.204 |
| Ticks per second | 114.7–119.9 | 184.4–193.3 |
| Peak RAM, MiB | 30.0–30.7 | 29.3–29.4 |

Covers the engine step with invariants and hashing, without a database. It is not a result for the docs/07 benchmark gate.

## Known issues
1. The world is very generous. In these runs no NPC lost health or became incapacitated, and stocks of water, wood and stone ended near their
   caps. Scarcity, and so conflict worth telling, may be weak. Nothing was tuned; docs/02 requires a new config version for that.
2. Wood and stone have no use until shelters exist (M2). NPCs collect their reserve and stop.
3. WAIT is never chosen, a consequence of the specified tie-break (ADR 0004, item 10).
4. `ambition`, `kindness` and `risk` do not influence M1 decisions; the specification uses the first two only in M2 actions and gives no rule for `risk`.
5. Golden hashes come from this engine and detect change, not correctness. The event reducer in the tests is the independent check.
6. Runs are not stored in a database and cannot be resumed yet (M2).
7. During development one new test failed because its expectation contradicted the tie-break in docs/02. The test was corrected, not the engine.
8. Still open from M0: `.ps1` files are blocked by this machine's policy, Starlette deprecates `httpx` in tests, `.venv` relies on `C:\AI\qwen-teacher`.

## Reproduce
Commands, UTC times and exit codes: commands.log and results.json. Setup: README.

## Next
Wait for approval, then M2 per docs/08-ROADMAP.md.
