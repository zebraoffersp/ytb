# Tests and acceptance matrix
Report each gate with evidence path and commands, PASS only observed, FAIL when violated, BLOCKED if dependencies unavailable; optional model gate can be SKIPPED with rationale (rule-only release designation only).
| ID | Scenario | Expected |
|---|---|---|
| T01 | init seed 42 twice; different seed 43 | same seed same state hash, 43 differs; 100 IDs and legal spawn; also at population 30, other values rejected |
| T02 | edge regeneration / metabolism | tick1 skip regen, tick25 regen cap, no negative values |
| T03 | 2 NPC compete for last resource | rotating order winner, loser rejected, conservation |
| T04 | BFS obstacle/nearest/ties, unreachable | deterministic orthogonal legal movement or WAIT |
| T05 | EAT/DRINK/REST health zero | correct bounded deltas and recovery |
| T06 | barter success, invalid balance/trust/distance/cap and stale intent | exact atomic transfers or no change |
| T07 | shelter/gather/gift ledger | per-resource conservation after each tick |
| T08 | relation clamp/decay/components | sorted stable membership and trust limits |
| T09 | 65+ memories, duplicate seq | capped 64, expected eviction, provenance |
| T10 | seed 42/7/2026, each 720 ticks twice in fresh DB | all tick and final state/event hashes identical pairwise |
| T11 | uninterrupted 720 vs restart at tick 137 | state/event heads match, no lost/duplicate seq |
| T12 | inject exception after event insert before commit | rollback entire tick, restart previous head |
| T13 | mutate stored payload/hash/gap | integrity check fails; no silently corrected data |
| T14 | fake model valid ID/malformed/offline/timeout/unknown ID | valid selection and logged fallback; exact budget and emergency bypass |
| T15 | hybrid fixture journal replay | all hashes same, adapter calls zero; missing/mismatched decision fails |
| T16 | concurrency play+step, duplicate commands, conflicting body | one writer, 409 or idempotent result, no extra tick |
| T17 | API invalid config, missing IDs, paging, filters | status, bounded query, stable ordered results |
| T18 | dashboard e2e connected/disconnected/refresh | no fake values, control works, inspect event references |
| T19 | export+verify and compare replay hashes | manifest/checksums/seq/config; no secrets/raw prompts |
| T20 | random/property cases 20 seeds x 96 ticks (at 100; repeated at 30) | all invariants each tick, no exceptions |
| T21 | live cloud provider smoke (optional, needs user approval and budget) | configured budget never exceeded, journal and fallback, measured latency and tokens |
| T22 | 1000 day soak seed42 | no invariant violation, no nondeterministic or fabricated evidence, verify final chain |
| T23 | backup/restore | cloned copy hashes match and can resume without changing original |

## Invariants each tick
Configured number (100 default) of unique NPCs, coordinates land, needs/health/traits bounds, inventories nonnegative and cap<=30, stocks 0..cap, exact resource conservation, integer quantities, no illegal action, trust range & memory cap, monotonic tick/event seq, one intent per NPC, unique shelter per cell/owner. Community count derived only. Test events schema (JSON schema), references valid, event hash and state hash correct.

## Benchmark plan (targets not measured)
Test Windows PC with recorded CPU, RAM, Python/Node versions, engine commit, disk type/free space, power mode, config/seed, model settings and whether UI running. Use perf_counter for measurements only. Run two fresh headless DBs, warm-up 24 ticks in separate DB, run 720 tick timed trials x3; report median/p95 tick ms, ticks/s, RSS peak (psutil), DB+WAL bytes, event count, hash; include setup/teardown status. Record raw JSON per trial. Soak 24000 ticks once separate DB; estimate storage upfront and stop safely if <5GB free or database budget 5GB exceeded.
| Gate | Target |
|---|---|
| 720 ticks engine+DB rule-only | median throughput >=20 ticks/s; p95 <=100 ms |
| peak RSS backend headless | <=512 MiB target |
| soak 24000 ticks | <=30 min; DB+WAL <=5 GB; no errors, verify hashes |
| API world/paged events local | p95 <=200ms for 100 sequential requests during run |
| UI at speed 20 | >=30 fps typical 10s, no main thread freezes >500ms; measure via browser profiling |
| hybrid optional | within configured token/request budget, configured timeout per call, p95 latency observed not guaranteed |

Mandatory release gates T01–20,T22–23; rule-only benchmark and UI gates target PASS or explicit user-approved ADR deviation (record FAIL vs original, never relabel). T21 optional only if user wants model; integration mock gates mandatory. If soak too costly, report blocked, not pass. Performance may differ by hardware. No invented benchmark. Content viability is separate: export 10–30 day pilot, manually inspect 3 distinct meaningful causal chains grounded in events; if none, mark STORY_POTENTIAL_FAIL and tune new scenario not rewrite history. No guarantee of YouTube success.

## Evidence format
artifacts/evidence/Mx/{report.md,commands.log,pytest.xml,benchmarks.json,hashes.json,ui-screenshots/}. Report date/commit/config/model, per-ID status and log reference, known issues, evidence hashes, next action. Use example report as template; no placeholder PASS.
