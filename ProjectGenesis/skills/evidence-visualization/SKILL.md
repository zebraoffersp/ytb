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
| Before/after | two moments of one run, or two runs, clearly named | **not built** |
| Kinetic typography, stressed words in subtitles | one number or word that matters | **not built** |

## Rules
1. A picture must show what the sentence says, at that moment. No filler pictures.
2. Move the camera for a reason in the story, never because some seconds have passed.
3. One idea per picture; at most two numbers to read at once. It is a film, not a dashboard.
4. A heatmap has one hue from low to high and a legend; load the dataviz guidance when it is available.
5. Every new drawing reports its values through `Stage.probe` and is compared in `verify.py`.
6. An untested idea is marked UNTESTED on screen and is never drawn as if it had happened.

## Exit gate
Check 1 of the technical gate covers the new view, and a damaged value makes it fail.
