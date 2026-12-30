# ADR 0015: one episode, several runs
Status: step 1 **approved by the user** on 2026-12-30 (message "APPROVAL — VS4.3 & VS4.4"), **not implemented** yet. Steps 2 to 4 **proposed**, not approved. Extends step VS4c of ADR 0012.
The same message approves up to 180 s for EP002 only (point 11), asks for a hard change of world instead of a split screen, and allows a technical preview of 20 to 30 s. The text below is as it was proposed.

## Context
EP002 compares three stored runs of one island and figures of twelve other seeds. Manifest, proofs, renderer and gate each know exactly one run (production/episodes/EP002-one-rule/multi_run_renderer_gap_report.md). ADR 0012 point 9 also says that a scene never mixes two runs, so a split screen contradicts it.

## Options
| | Option | For | Against |
|---|---|---|---|
| 1 | Cut between worlds, never both at once | least code; ADR 0012 stays as it is | the comparison has to be remembered by the viewer |
| 2 | **Up to two views in one picture, each bound to one run** | same hour side by side; every view is checked against its own database | renderer, probe and checks work per view |
| 3 | Render each world as a video, join with FFmpeg | renderer nearly unchanged | text and labels across both are not checked; two exact renders per world |

Decision proposed: option 2, with option 1 as the first step, so that EP002 can still be made if step 3 fails.

## Decision
1. **Format `genesis-episode-manifest-v2`.** v1 stays valid and unchanged; EP001 and TEST001 are not converted.
2. **Runs:** 1 to 4 named runs, each with database, checksums, state hash, event head and rules. All runs of one episode that are called the same island must have the same tick 0 state hash; the loader checks it.
3. **Views:** a scene lists 1 or 2 `views`. Each view has a run, a followed resident, camera, time path and overlays. In a scene with two views both show the same hour, or the picture says that they do not.
4. **World label:** with more than one run in the episode, every view shows the name of its world. A missing label fails the gate.
5. **Followed resident per view** instead of one hero for the episode.
6. **Proofs, each with a test:**

| Proof | Says |
|---|---|
| `chose_by_rule` | the goal of a MOVE is what the recorded rule of that run gives, with its values |
| `same_start` | the runs share the state of tick 0 |
| `first_difference` | the first hour in which a resident acts otherwise, and that needs and tile were the same |
| `never_at_zero` | a resident's health is above 0 in every hour of a run |
| `changed_sides` | how many residents collapse in one run only, for two runs |
| `study_figure` | a figure of the experiment, from an allowed file with checksum; its scope is part of the claim |

7. **Scope of a number:** each figure carries `this_island` or `twelve_islands`. A sentence with numbers of both scopes is refused.
8. **Panels:** `seeds` (all seeds, no sorting by result), `changed_sides` (100 cells, four groups), `worlds_timeline` (residents at zero by hour), `fates` (one resident, up to three runs), `rule_sum` (stock minus steps). Each is probed and compared with stored data like today's panels.
9. **Checks 1, 7 and 9** run for every view and every run. A frame that shows a value of another run fails.
10. **Words:** an episode may add forbidden words. EP002 adds those of its evidence inventory.
11. **Length:** the limit of 120 s is written in four places. Proposed: 60 to 180 s for v2, still 120 s for v1. This loosens a gate, so it needs an explicit yes.
12. **Series:** `series.json` gets entries for the B and C runs with role `other`, and the brief needs `other_world_notice`.

## Steps, each with a stop
| Step | Content | Done when |
|---|---|---|
| 1 | v2 manifest, several runs, proofs, scope of numbers, view label; one view per scene | wrong run, wrong world, mixed scope and unproven figure are refused in tests; EP001 stays byte-identical |
| 2 | five panels with checks | each panel fails on a changed value |
| 3 | two views in one picture | both views are checked against their own database; a swapped view fails |
| 4 | silent draft of EP002 | only after the script is approved |

## Limits
Two views at most. Population 100, map 64x64. No comparison of runs with different populations. No new kind of cause: a path between two events that was not tested stays an observation.

## Cost
0 USD. Replay data about 13 MB per run, so about 39 MB for three; its effect on the browser is not measured. Render time of two views is an estimate until step 3.

## Compatibility impact
None on engine, golden hashes, stored runs, experiment files, EP001 or v1 manifests. New schema file. No new dependency.
