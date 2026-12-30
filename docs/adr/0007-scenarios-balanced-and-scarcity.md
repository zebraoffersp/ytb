# ADR 0007: scenarios Abundant, Balanced and Scarcity
Status: proposed. **Not implemented and not run.** Waits for user approval.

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
