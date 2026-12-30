# ADR 0007: scenarios Abundant, Balanced and Scarcity
Status: approved by the user on 2026-12-30, with runs at 30 and 100 NPCs. The amendment below was committed before any experiment run.

## Context
In the approved baseline nobody ever lost health, so needs rarely force anyone to depend on others. GIFT requires hunger or thirst >= 75,
which the baseline never reached. The user asked for three scenarios with Abundant unchanged.

## Method
Parameters were chosen by arithmetic before any run. An NPC needs at least 24*4/35 = 2.74 food and 24*5/45 = 2.67 water per day to stay
level. Supply per day = expected tiles x regeneration per tile, on 2472 land tiles. Only food and water change, so differences can be
attributed to them. Freed land becomes plain. Wood, stone, rules, needs, map size and all scoring stay the same.

## Proposal
| Parameter | Abundant (`island-v1`, unchanged) | Balanced (`island-balanced-v1`) | Scarcity (`island-scarcity-v1`) |
|---|---|---|---|
| Fertile land | 15% | 5% | 3% |
| Food per fertile tile: start / cap / per day | 12 / 24 / 4 | 6 / 12 / 1 | 3 / 6 / 1 |
| Spring land | 10% | 5% | 4% |
| Water per spring tile: start / cap / per day | 40 / 80 / 20 | 10 / 20 / 1 | 5 / 10 / 1 |
| Forest, quarry | 20%, 15% | same | same |
| Plain | 40% | 55% | 58% |
| Food supply / minimum need, 30 NPCs | 18.0 | 1.50 | 0.90 |
| Water supply / minimum need, 30 NPCs | 61.8 | 1.55 | 1.24 |
| Starting food on the map, days for 30 NPCs | 54 | 9.0 | 2.7 |

## Reading the numbers
- Real supply is lower than computed: a full tile does not regenerate, and distant tiles cost time. NPCs also eat before it is strictly
  needed. Balanced can therefore still be tight, and Scarcity cannot feed everyone indefinitely.
- An NPC at zero health without food or water recovers only through gifts, so Scarcity may leave NPCs permanently incapacitated.
- The values fit 30 NPCs. At 100 NPCs the food ratio would be 0.45 and 0.27, so both new scenarios are proposed for 30 NPCs only.
- No outcome is promised. More hardship may produce fewer interactions instead of more.

## Rules for the experiment
Seeds 42, 7 and 2026, 720 ticks, fixed now. Every run is reported, including uninteresting ones. Parameters are not changed after seeing
results; another variant needs a new scenario version and ADR. No event is scripted.

## Compatibility impact
`scenario_version` selects a parameter set, so each scenario has its own config hash. `island-v1` must keep its existing golden hashes.

## Tests on approval
Golden hashes of `island-v1` unchanged; T01, T02, T07, T10, T11 and T20 for each new scenario.

## Amendment: population 100 (fixed before running)
The user asked for supply scaled to population. The share of fertile and spring land is multiplied by 100/30 and rounded; stock, cap and
regeneration per tile stay the same. Supply per NPC and tiles per NPC therefore stay close to the 30 NPC values. Abundant is unchanged at
both sizes, so it is far richer per head at 30 than at 100.

| Parameter | Balanced 30 | Balanced 100 | Scarcity 30 | Scarcity 100 |
|---|---|---|---|---|
| Fertile / spring / plain land | 5% / 5% / 55% | 17% / 17% / 31% | 3% / 4% / 58% | 10% / 13% / 42% |
| Food supply / minimum need | 1.50 | 1.53 | 0.90 | 0.90 |
| Water supply / minimum need | 1.55 | 1.58 | 1.24 | 1.20 |
| Starting food, days of need | 9.0 | 9.2 | 2.7 | 2.7 |
| Starting water, days of need | 15.4 | 15.8 | 6.2 | 6.0 |

Values are expectations over the random map; each run reports its real map. Assumptions: every tile regenerates its full daily amount, all
tiles are reachable (the island is one connected land mass), and NPCs consume only what keeps needs level. All three favour supply.
Not equal between the sizes: at 100 NPCs the same map holds more people, so distances to resources and to other NPCs are shorter.
Results at 30 and 100 must not be read as a pure effect of population.
