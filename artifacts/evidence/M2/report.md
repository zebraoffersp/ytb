# M2 evidence report
Milestone: M2. Date UTC: 2026-12-30. Overall: **PASS**, awaiting user approval. ADR 0004, 0005, the breakdown in 0006, and 0007 need review.
Engine `0.2.0-m2`, commit `77f6db65434db4339f8cabad6d081eba65a1f6eb`. Python 3.12.16, mode `rule`, scenario `island-v1` with unchanged resources. No AI code or calls.
Machine: Windows 11 Pro 10.0.26300, i7-14700KF, 31.8 GB RAM, project on an NTFS volume; test databases on C:.

## Gates
| Gate | Status | Evidence |
|---|---|---|
| T01-T05 | PASS | pytest_unit.xml, pytest_simulation.xml |
| T06 barter: success, stale intent, distance, trust, balances, cap | PASS | pytest_unit.xml |
| T07 shelter, gather and gift ledger | PASS | pytest_unit.xml, pytest_simulation.xml |
| T08 trust clamp, decay, communities | PASS | pytest_unit.xml |
| T09 memory cap, eviction, duplicates, source events | PASS | pytest_unit.xml |
| T10 seeds 42, 7, 2026, 720 ticks, two fresh databases each, at 100 and 30 | PASS | hashes.json |
| T11 stop at tick 137, resume to 720 | PASS | hashes.json, logs/restart_resume.log |
| T11 extra: process killed at tick 375, resumed to 720 | PASS | hashes.json, logs/killed_resume.log |
| T12 failure after event insert, before commit | PASS | pytest_persistence.xml |
| T13 changed payload, hash, gap and 11 further kinds of damage; forged but self-consistent history | PASS | pytest_t13.xml |
| T20 20 seeds x 96 ticks at 100 and at 30, plus random and illegal intents | PASS | pytest_t20_*.xml, pytest_simulation.xml |
| T23 backup verified, resumed; original unchanged | PASS | hashes.json, logs/backup*.log |
| M0 and M1 regression on the M1 code itself (tag `m1-approved`) | PASS, 187 tests | logs/m1_*.log |
| M0 checks: package, schema, frontend build and Edge smoke | PASS | logs/package_check.log, schema_check.log, frontend.log |
| T14-T19, T21, T22 and the M5 benchmark gate | NOT_RUN | later milestones |

All 276 collected tests passed in seven parallel groups (163 + 10 + 10 + 20 + 37 + 15 + 21).

## Hashes after 720 ticks
`verify` passed for each run: stored data checked, state rebuilt from events, then full re-execution from tick 0. Comparisons cover the run
row, every tick with its metrics, every event and every checkpoint, not only the final hash. Full hashes: hashes.json.

| Run | Events | Final state SHA256 | Event head |
|---|---|---|---|
| seed42_pop100 | 109893 | `9619150aed85f37623fac3ff7993a8bb2290fe715750be7d4c0292cc8bb59cf6` | `e81182f31a75eba4…` |
| seed42_pop30 | 40940 | `e74aa6ed3588f0e8e7aa760ffdc7eac23aab4c7bad98f0d102e33174b2913789` | `36631c6138240e39…` |
| seed7_pop100 | 106807 | `5e00c65c5dcf64580c4006eb3d471f6653b08b7b9f0aca1acd22383c4661c591` | `9f945bee6da3b288…` |
| seed7_pop30 | 41475 | `84261a9b4c29a63f3efb5e63472950f34121b30dbb70642b4a517d814ccaea74` | `bfdee0203149c9b0…` |
| seed2026_pop100 | 106618 | `f7372af0be948da4659b03c815a6ef79c4cd3a91de0a5401bbb7b1c2514ad509` | `7ad59a670c5e0de4…` |
| seed2026_pop30 | 40476 | `a1ba611db308e324df2f984ef0a440f753e9b976e12031a66c9e5c37439c4167` | `ee4ffea17734c85d…` |

The hash at tick 0 equals M1. Later hashes differ from M1 because M2 adds actions.

## Behaviour, 720 ticks
| Measure | seed42_pop100 | seed42_pop30 | seed7_pop100 | seed7_pop30 | seed2026_pop100 | seed2026_pop30 |
|---|---|---|---|---|---|---|
| Trades completed | 564 | 18 | 424 | 1 | 301 | 12 |
| Trades failed | 379 | 17 | 331 | 4 | 204 | 4 |
| Shelters built | 98 | 30 | 99 | 29 | 97 | 29 |
| Gifts (help) | 0 | 0 | 0 | 0 | 0 | 0 |
| Talks | 2858 | 548 | 2191 | 414 | 2360 | 378 |
| Units held, min/median/max | 12/14/16 | 13/14/16 | 9/14/16 | 10/14/16 | 11/14/16 | 8/14/16 |
| Inequality of units held (Gini) | 0.0364 | 0.0351 | 0.0397 | 0.0426 | 0.0365 | 0.0482 |
| Directed trust links | 136 (94 at 10+) | 14 (12 at 10+) | 94 (58 at 10+) | 10 (10 at 10+) | 116 (62 at 10+) | 10 (8 at 10+) |
| Communities, sizes | 5, 4, 4, 6, 5, 5, 3, 4, 3, 4 | none | 5, 3, 3, 3, 3 | none | 5, 3, 6, 3, 6, 3 | 3 |
| Action diversity, bits | 2.5004 | 2.4348 | 2.4492 | 2.3929 | 2.4538 | 2.3941 |
| Action diversity per NPC, min/median/max | 2.1305/2.4656/2.7254 | 2.2559/2.3233/2.5814 | 2.1182/2.3235/2.6734 | 2.1293/2.3216/2.5766 | 2.1358/2.3821/2.7268 | 2.1271/2.3228/2.6119 |
| Events per character (own or as target), median | 1029 | 754 | 937 | 722 | 931 | 722 |
| Lowest health in any tick | 100 | 100 | 100 | 100 | 100 | 100 |

Per character counts, reasons for failed trades, distribution per resource, trust histogram and community members: behavior.json.
Event chain samples: sample_character_npc-001_seed42_pop30.ndjson and sample_trades_seed42_pop30.ndjson.
Gini covers units held (0 = equal); it is not money. Community = 3 or more NPCs linked by mutual trust of at least 10.

## Observed performance (engine, metrics and SQLite commit; 3 trials each, nothing else started by the tests)
| Measure | 100 NPCs | 30 NPCs |
|---|---|---|
| Ticks per second | 27.5–55.8 | 103.0–132.8 |
| Median tick, ms | 15.147–31.739 | 6.651–7.23 |
| p95 tick, ms | 36.515–92.886 | 11.975–16.834 |
| Peak RAM, MiB | 38.8–39.8 | 34.4–35.2 |
| Database after 720 ticks, MB | 104.8 | 41.3 |

The spread at 100 NPCs is large and its cause was not investigated. This is an observation, not the M5 gate (targets there: at least 20
ticks/s, p95 at most 100 ms). Linear estimate for 24000 ticks at 100 NPCs: 3.5 GB against a 5 GB budget; not measured.

## Known issues
1. Story material is thin in the unchanged scenario: no gift, no lost health, almost equal holdings. With 30 NPCs there are few trades and
   one community in three runs. This is not yet a formal STORY_POTENTIAL verdict, which belongs to VS1.
2. Under the specified rules trust can never become negative, so rivalry or betrayal cannot be observed. Trait `risk` has no effect.
3. 701 of 939 failed trades (75%, failed_trades.json) are both partners choosing the same swap in one tick; the second intent is then out
   of date. They are not disputes and must not be told as such. The other 238 were not analysed further.
4. `verify` takes longer than the run itself, since it rebuilds and re-executes everything.
5. A run can only be resumed or verified by the engine version that wrote it. M1 stays available through its tag.
6. During development 7 test cases failed at first and 1 rewritten case after that. All were faults in the tests: wrong scripted situations,
   a missing module path, too rare random trades. The engine was not changed to make them pass.
7. Still open: `.ps1` files blocked by this machine's policy, `httpx` deprecation warning, `.venv` relies on `C:\AI\qwen-teacher`.

## Reproduce
README lists the commands. Exact commands, UTC times and exit codes: results_tests.json, results_timing.json, results_recovery.json.

## Next
Wait for approval. Proposed: approve a scenario from ADR 0007, then VS1 (ADR 0006).
