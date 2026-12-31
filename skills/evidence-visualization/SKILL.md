---
name: evidence-visualization
description: "Choose views, maps, graphs and moving text that show the proof of a story. Use when planning or building analysis pictures for the replay."
---

# evidence-visualization
Read skills/cinematic-replay and skills/visual-identity; their rules apply. Use skills/video-composer for staging.

## Views
| View | Use it for | State |
|---|---|---|
| World View | place, distance, whole island | built |
| Character View | one resident, bars, tracking | built |
| Evidence View | spring labels with stock, path to the goal, event chip | built |
| Timeline, need charts | change over days | built |
| Spring heatmap (`heatmap`) | where water is and is not | built |
| Walked route (`trail`), spotlight (`focus`), stock gauge (`gauge`) | who, where from, how much is left | built |
| Collapse map (`collapses`) | where it happened to everyone | built |
| Value panel (`panel`) | two springs compared, or two or three totals | built |
| Relationship graph | gifts, trades, trust over time | **not built** |
| Before/after | two moments of one run, clearly named | **not built** |
| Several worlds in one episode, one per scene | the same resident or hour under another policy | built (ADR 0015 step 1); the name of the world stays on screen |
| Charts of an experiment (`study_panel`: `seeds`, `trips`, `sides`) | all islands, shares of all trips, who changed sides | built (ADR 0015 step 2); values come from the storyboard and are worked out again by `backend/cinema/study.py` |
| Charts that fill the picture (`medians`, `share`, `newly`, `table`), a small box beside the map (`totals`), the sum behind a choice (`score`) | medians as bars, one share per scene, who changed sides, why a rule picked a spring | built; no island, legend or world tag stands behind or beside the first four |
| Two worlds in one picture | the difference itself | proposed, **not built** (ADR 0015 step 3) |
| Kinetic typography, stressed words in subtitles | one number or word that matters | **not built** |

## Rules
1. A picture must show what the sentence says, at that moment. No filler pictures.
2. Move the camera for a reason in the story, never because some seconds have passed.
3. One idea per picture and one message per chart scene; at most two numbers to read at once. It is a film, not a dashboard.
4. **Comparing runs:** same unit, same scale and axis range, same period, same population. Every picture and every number names its run and policy, in words and not by colour alone. Say what a number covers: one world, or all registered seeds; never both in one sentence. Show all seeds in registered order, not sorted by result. Two results side by side are not a cause.
5. A heatmap has one hue from low to high and a legend; load the dataviz guidance when it is available.
6. Every new drawing reports its values through `Stage.probe` and is compared in `verify.py`.
7. An untested idea is marked UNTESTED on screen and is never drawn as if it had happened.

## Time to read (internal guidance, set by judgement)
YouTube has no such rule, and these figures are not measured on viewers. Three lengths are different: *visible* starts with the box, *fully visible* starts when the last value stands still, *for reading* leaves out half a second to find that value and the fade.
| Picture | Fully visible |
|---|---|
| One number | about 2 s |
| Two numbers compared | 3 to 5 s |
| Three groups in a chart | 5 to 7 s |
| Table of four rows | 6 to 8 s |

Time for animation does not count. A value is on screen before or with the word that states it, never after. `backend/cinema/reading.py` measures all three lengths; use `hold` in the scene or a sentence about the finished chart to fill a gap.

## Exit gate
Check 1 of the technical gate covers the new view, and a damaged value makes it fail.
