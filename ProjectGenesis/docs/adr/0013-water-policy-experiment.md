# ADR 0013: experiment on how residents choose water (EP002)
Status: approved by the user on 2026-12-30, and run on the same day after a separate approval (VS4.2). Both comparisons: hypothesis supported. Results: `artifacts/evidence/EP002-EXPERIMENT/experiment_report.md`. The text below is as it was before the runs.
On approval the rules below are committed first; that commit is the registration. The runs come after it.

## Question
Do fewer residents collapse if they do not simply walk to the nearest spring with water?
The viewer of EP001 was left with this question, marked UNTESTED.

## What was known when this was written
Results of policy A for seeds 42, 7 and 2026 (VS1). Those seeds are therefore not used for the verdict.

| Balanced, 100 residents | Seed 42 | Seed 7 | Seed 2026 |
|---|---|---|---|
| Residents that ever collapsed | 45 | 50 | 51 |
| Collapses with thirst only / hunger only / both at 90 or more | 12 / 20 / 13 | 22 / 19 / 10 | 13 / 28 / 13 |

**Hunger alone explains 37 to 52% of these collapses.** Water choice can not remove those directly. A small effect, or none, is a likely result, and so is harm: longer walks cost hours.

## Policies
They change one thing: which spring is the goal when a resident looks for water. Priorities, needs, food, wood, stone, gifts, trade and all rules stay.
All policies see the same snapshot that policy A sees, including the stock of every spring. Only springs that are reachable and hold water count.
A resident standing on a spring with water gathers there, as under A.

| | Goal |
|---|---|
| A `nearest` | fewest steps; tie: lowest tile index. The present rule |
| B `reserve` | greatest `stock - steps`; ties: fewer steps, then lowest index |
| C `crowd` | greatest `stock - steps - 2 x others`; same ties |

`others` is the number of other residents with health above 0 whose last action was MOVE or GATHER for water at that spring. That is stored state of the previous hour, so nobody reads minds.
Weights: 1 unit per step is the simplest exchange. 2 is the amount one GATHER takes (`GATHER_AMOUNT`). They are judgement, not tuned, and are not changed after a result.
Only integers are used, so runs stay deterministic. In EP001 (2 units at 5 steps, 14 at 9) A picks the first and B the second.

## How runs are made without touching the engine
`backend/genesis` stays byte-identical. The policies live in a new package `backend/experiments/` and enter through the existing `step(..., decide=)`. `genesis` never imports them.
A run records its rules in the field `engine_version`: A as `0.3.0-vs1`, B as `0.3.0-vs1+water-reserve-v1`, C as `0.3.0-vs1+water-crowd-v1`.
`app/services/simulation.py` and `store.py` get a table from version to decision function, for creating, resuming and verifying. An unknown version is refused as today. No SQL or config change.

| Alternative | Why not |
|---|---|
| Raise `ENGINE_VERSION` | all stored runs would fail verification |
| New config field | changes the config contract, the config hash and `backend/genesis` |
| Inject without recording | a stored run would claim the wrong rules |

## Registration
| Item | Value |
|---|---|
| Scenario, residents, ticks | `island-balanced-v1`, 100, 720 |
| Seeds | 201 to 212: twelve consecutive numbers, found in no test, log or stored run of this project |
| Runs | 12 seeds x 3 policies = 36, all reported |
| Same start | tick 0 state hash equal for A, B and C of a seed; otherwise the experiment is invalid |
| Story world | seed 2026 with B and C, two more runs, for pictures beside EP001. **Not part of the verdict** |

### Measures
| Measure | Definition |
|---|---|
| **Residents affected (main)** | residents whose health reaches 0 at least once |
| Collapses | times a health goes from above 0 to 0; split into thirst only, hunger only, both |
| Time at zero | share of resident-hours with health 0 |
| Health | mean over residents and ticks |
| Water gathered | units taken from springs; also units per gather |
| Walking | steps in all; steps with water as the goal |
| Competition | goals emptied by another resident before arrival; rejected gathers for conflict |

### Verdict for B against A, and for C against A
Paired by seed. A tie counts as "not better".
| Verdict | Condition |
|---|---|
| **PASS** | fewer residents affected in at least 10 of 12 seeds, **and** the median reduction is at least 5 residents, **and** the median time at zero is not higher |
| **WORSE** | more residents affected in at least 10 of 12 seeds |
| **FAIL** | everything else: no improvement shown |

By chance alone 10 of 12 or more has probability 79/4096 = 1.9% per comparison, below 2.5%, which allows for two comparisons. Five residents of 100 is judgement: less would not be worth telling.
C against B, the other measures and any other weights are descriptive and get no verdict.
The verdict holds for this scenario, population and length only. FAIL is a valid episode ("hypothesis_not_supported").

### Validity
Every run passes `verify`. Policy A through the new path gives the same hashes as the stored runs of seeds 42, 7 and 2026. A failed or stopped run is repeated from the start with the same seed and reported. No seed is replaced.

### Limits
| | Expected | Stop at |
|---|---|---|
| Money | 0 USD | 0 USD |
| Disk | 38 runs x about 100 MB = 3.8 GB (598 GB free) | 10 GB |
| Time | A: about 13 s per run, measured with nine at once, without verify. B and C search further: not measured | 10 min per run, 90 min in all |

Speed of B and C is measured first on an invented map that is not one of the seeds, and only the time is printed. If a limit is reached, the experiment stops and is reported as BLOCKED; seeds are not dropped to fit.

## Output
`artifacts/evidence/EP002-EXPERIMENT/`: registration, table of all runs, verdicts, hashes, report. Databases in `data/ep002/`, not in Git. Then stop: brief and script of EP002 are a separate approval.

## Tests
Goal of each policy on small hand-made maps, including ties, standing on a spring, unreachable and empty springs, residents at zero health. Same result twice. Unknown version refused. EP001 database verified unchanged.

## Compatibility impact
None on engine, golden hashes, stored runs or EP001. No economic or social rule changes. A resident's choice of spring does change in the new runs, which is the experiment and is recorded in them.
