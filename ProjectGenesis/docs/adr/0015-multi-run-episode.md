# ADR 0015: one episode, several runs
Status: step 1 **approved by the user** on 2026-12-30 (message "APPROVAL — VS4.3 & VS4.4") and **built** on 2026-12-31 (artifacts/evidence/VS4.4/report.md). Steps 2 to 4 **proposed**, not approved. Extends step VS4c of ADR 0012.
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

## Step 1 as built
- `backend/episode/manifest.py` holds v2 beside v1; `backend/episode/registry.py` compares every world with its database: run, seed, policy and engine version, first and last tick, hashes of the start, the end and the event chain. All worlds of an episode have the same size, scenario, residents and length.
- An event names its run and tick. A scene, or a check that names another run, finds only events of that run.
- `backend/story/worlds.py`: a sentence has the scope `one_world`, `worlds` or `seed_set`. It must name every world it speaks of, must say "islands" and "residents" for a figure of an experiment, and may not claim a cause or a general rule. The aggregates of a result file are worked out again from its rows; one that differs stops the script.
- `study_figure` became `seeds_fewer` and `median_fewer`, so that no free path into a result file exists. The name of a number (`one_world`, `seed_set`) replaces `this_island` and `twelve_islands`.
- The page draws each world with objects of its own. Between two worlds the picture darkens for 0.3 s on each side; no frame holds two worlds. The name of the world stays on screen and is large for 1.6 s after a change.
- The first frame of every scene reports all residents and tiles, and they are compared with the database of its world.
- More than 120 s needs `longer_approved` in the manifest: which message of the user allows it.

**Not built, because it belongs to EP002 itself:** point 12 (worlds B and C in `series.json`, `other_world_notice`), and a brief that names several runs. Until then the editorial gate refuses such an episode.

## Addition of VS4.5 to VS4.7 (approved by the user on 2026-12-31)
Points 8 and 12 and the brief for several runs. Step 3 (two views in one picture) is not built; the user decided against split-screen for EP002.

**Editorial records, version 2.** Version 1 is unchanged and stays in use for an episode of one run.
| Record | New in version 2 |
|---|---|
| `genesis-episode-brief-v2` | `worlds` with one `canonical` timeline and `experimental` branches; `run_groups` for aggregates; every factual statement names its worlds or its group, never both; `analytical_question`; a resident is listed with the worlds in which something is said of them |
| `genesis-episode-registry-v2` | holds entries of version 1 unchanged beside entries with worlds and groups |
| `genesis-series-v2` | role `experiment` with `branch_of`, `changed` and the hash of the first state; it must start like its timeline and follow other rules |

`backend/editorial/branches.py` compares a brief with the storyboard: worlds and run IDs, sentences behind each statement, residents proven in each named world, seeds, rules and checksums of a group. A statement about a few worlds may not sound like a sample.

**Charts.** One overlay `study_panel` with three forms, for each of which the picture is probed and `backend/cinema/study.py` works the values out again from the result file or the stored runs:
`seeds` (every island in its order, one axis from zero, medians), `trips` (two shares of all trips), `sides` (each resident once, in four groups). `worlds_timeline`, `fates` and `rule_sum` were not needed and do not exist.
A world has one colour, by its order in the cut, in its name tag and in every chart.

**Proofs.** `ignores_stock`, `uses_stock`, `uses_others`, `days_in_run`, `same_moment`, `first_apart`, `only_water_goal`, `islands`, `both_fewer_everywhere`, `median_affected`, `seeds_newly`, `median_newly`, `share_of_trips`, `share_under_one`, `one_rule_per_run`.
Trips are counted from the stored events by `story.trips`, which reads only. Hours in narration and on screen come from `day` and `hour_of_day`; ticks stay in the evidence.

**Also:** Vietnamese subtitles in the time of the English sentences; up to four more thumbnails, each compared with the database; `episode.package` writes scripts, evidence, timing and the text for a voice.

**Compatibility impact.** Schemas of version 1, the registry entry of EP001 and its reports are unchanged, and a test compares the entry with the one before. A program that reads `series.json` or the registry must accept version 2; `backend/experiments/ep002.py` reads the first world with its seed, which is still the timeline. No engine, golden hash, stored run or result changed. No new dependency.

## Addition of VS4.8 (revision after the independent review, directive of the user of 2026-12-31)
The review found four faults of the first release candidate: a table that was complete for 0.96 s, stiff wording, a sum with one term missing, and shares of twelve islands over the heatmap of one world. Schema `genesis-episode-manifest-v2` changes as follows.

| Change | Reason |
|---|---|
| Up to 16 scenes instead of 12 | Every change of world needs a scene, and one message per chart needs more of them. Manifests of version 1 keep 12 |
| `hold` in a scene, 0 to 6 s | Time to read after the speech. It is kept when a slow voice shortens the pauses |
| `study_panel`: `medians`, `share`, `newly`, `table` | Fill the picture on a neutral ground; world tag, legend and clock are hidden, and `verify.check_world` refuses them there |
| `study_panel`: `totals`, `score` | A small box beside the map; the sum behind one choice, term by term |
| A chart of a dataset together with `heatmap`, `collapse_map`, `trail` or `goal_line` is refused | Two scopes in one picture |

`seeds`, `trips` and `sides` still work. For the new forms `backend/cinema/study.py` holds every text a second time, so a wrong title or scope is found, not only a wrong number. The sum of a `score` is worked out again for every spring from the stored state in which the resident chose.

**Proofs.** `residents_affected`, `both_and_neither`, `fewer_affected`, `rules_tested`, `outweighed_by_others`. A sentence may name a rule by its letter when it proves something about that rule; it may say "another world" for exactly one other world; the number of a resident needs a check about that resident in the same sentence.

**Reading time.** `backend/cinema/reading.py` measures how long a chart is visible, complete and left for reading, and warns. Its least values are guidance of this project. No threshold of the quality gate changed.

**Compatibility impact.** Cuts and manifests of version 1 and the pictures of EP001 are unchanged. Of the version 2 manifests one is no longer accepted: the first release candidate of the episode, whose ninth scene has the fault described above. Its documents are kept in `rc1/` of the episode, and commit 7a32103 still makes it. No engine, stored run, result, golden hash, similarity limit or dependency changed.

## Addition with the recorded voice of the second episode (2026-12-31)
- **A fast voice takes no reading time away.** The voice was 11 s faster than planned, and the table of the 100 residents would have stood for 5.3 s instead of 7.3 s. A cut of several runs with a recording now keeps every chart complete for at least as long as in the silent cut that was approved. The storyboard does not change.
- **The last cue of a scene ends with its sentence.** The short gap only keeps two cues apart. The limits for cues did not change.
- **A sentence may be recorded again with its own seed** (`seeds` in the voice settings). Words, voice and speed stay the same; the characters count against the same budget.

Silent cuts, and cuts of a single run, are the same as before.

## Limits
Two views at most. Population 100, map 64x64. No comparison of runs with different populations. No new kind of cause: a path between two events that was not tested stays an observation.

## Cost
0 USD. Replay data about 13 MB per run, so about 39 MB for three; its effect on the browser is not measured. Render time of two views is an estimate until step 3.

## Compatibility impact
None on engine, golden hashes, stored runs, experiment files, EP001 or v1 manifests. New schema file. No new dependency.
