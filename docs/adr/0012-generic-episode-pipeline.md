# ADR 0012: one pipeline for every episode
Status: approved by the user on 2026-12-30.

## Context
EP001 works, but its script and staging are Python modules (docs/audits/2026-12-30-post-pilot-audit.md). A second episode would need new modules and would meet ten assumptions about EP001.

## Options
| | Option | For | Against |
|---|---|---|---|
| 1 | One Python module per episode, as today | no work | code per episode; what the user reviews is code; mistakes run |
| 2 | **One JSON manifest per episode, read by shared code** | data only, schema, one checksum to approve | a new kind of picture or proof still needs code once |
| 3 | A free scene language with expressions | most flexible | a second programming language to test and secure |

Decision proposed: option 2.

## Decision
1. **Manifest.** `production/episodes/<ID>/manifest.json`, format `genesis-episode-manifest-v1`. A Pydantic model is the source; the JSON Schema is written from it, as for the other records. Unknown fields are refused. Draft: `docs/adr/0012-draft/`.
2. **Fields.** The brief stays its own file, because it is approved first; the manifest names it with a checksum.

| Asked for | In the manifest |
|---|---|
| Episode ID | `episode_id`, `revision` |
| Run and checksum | `runs[]`: key, run_id, database, database_sha256, state_hash, event_head_hash, policy |
| Experiment question, editorial contribution | `brief` {path, sha256}; both are fields of the brief and are not written twice |
| Cast | `cast[]`: resident, role, colour, spoken name; `hero` |
| Evidence references | `events` and `tiles`: names for event numbers and places, for example `spring_1_empty: 77134` |
| Narration claims | `scenes[].sentences[]`: en, vi, class, `checks[]` as name plus arguments |
| Scene | `scenes[]`: run, focus event, time path, `show`, `status` |
| Camera presets | `camera[]`: preset plus target, or key frames |
| Overlays | `overlays[]`: kind plus span |
| Sound cues | `sounds[]`: kind plus event; `quiet` |
| Voice | `voice`: settings file and checksum of the recording |
| Quality gate | `gate`: may add checks or raise limits; loosening is refused |

3. **References.** `"@name"` stands for a named event or tile, `"$slot"` for a proven number. No expressions, conditions, loops or file access. A name that is unused or unknown is an error.
4. **Moments.** `{"at": "start"}`, `{"sentence": 0, "part": 0.5}`, `{"sentence": 0, "word": "zero"}`, `{"event": "@spring_1_empty"}`. This is what staging already uses.
5. **Parts.** Camera: `island`, `follow`, `push_in`, `pull_back`, `hold`, `between`. Overlays: `spring_label`, `gauge`, `vitals`, `status_card`, `chart`, `heatmap`, `trail`, `spotlight`, `collapse_map`, `abilities`, `panel`, `chip`. They become the key frames and spans that the renderer already reads, so its checks still apply.
6. **Generic loader.** `story.narrative --manifest` and `cinema.produce --manifest`. `story/` and `cinema/` gain one loader each; the existing `--script` and `--staging` stay for EP001.
7. **Repairs** B1 to B9 of the audit. Values come from the run or the manifest. Colours come from the manifest through the cut and must agree with series.json.
8. **Thumbnail.** The manifest lists claims about the picture (`health = 0`, `units = 1`), checked against the database. EP001 keeps its present check in this form.
9. **Several runs.** Each scene names its run; a scene never mixes two. The replay bundle, `Truth` and `Run` are loaded per run. A new panel `compare_runs` shows figures from a stored result file (point 10).
10. **Figures.** `figure` gets a list of allowed result files with checksums, instead of the one VS2 file. The run IDs in the file must include the run of the scene.
11. **Unchanged.** Every sentence is proven or the build stops. A person reads the meaning. Approvals carry checksums. A changed manifest makes its approvals invalid.

## EP001 stays
Its modules, storyboard, videos, evidence and script lock are frozen. The registry entry is not moved to a manifest.
For the test only, EP001 is also written as a manifest in `backend/tests/fixtures/`. It must give the same storyboard and the same three cuts, byte for byte.

## As built in VS4.1
- Schema in use: `spec/episode/episode_manifest.schema.json`. The draft folder stays as the record of what was approved.
- EP001 has its own `manifest.json` beside its brief, because the user asked for its data to move out of Python. The registry entry and the frozen modules are unchanged. V1 and the first V2 staging are manifests in `backend/tests/fixtures/episodes/`.
- `gauge` is an option of `spring_label`, not an overlay of its own. `water_left`, `goal_line` and `gift` were added, because EP001 uses them. `gate.extra_checks` was dropped: a list of free words checks nothing.
- One run per manifest for now; more than one is refused until step VS4c.
- Colours reach the cut only when they differ from series.json. Otherwise the approved cuts of EP001 could not stay byte-identical.

## Steps, each ending with a stop
| Step | Content | Proof that it is done |
|---|---|---|
| VS4a | model, schema, loader, repairs B1 to B9 | EP001 from a manifest is byte-identical; all present tests pass |
| VS4b | second episode as a **technical test**: another resident, population 30, stored run `balanced-p30-s7` | script proven, silent draft made, nine checks run without a new Python module; marked TEST, never published |
| VS4c | several runs and `compare_runs` | wrong run, wrong figure and mixed scene are refused in tests |
| EP002 | needs ADR 0013, its results, a brief and the user's approval | |

## Limits
- "No new module" holds for the listed parts. A new proof, overlay, panel or sound needs code, a check and a test once; later episodes use it freely.
- Population 30 or 100, map 64x64, English narration, one followed resident per scene.
- Finding a good story stays editorial work. The pipeline does not make an episode interesting.

## Cost and scale
No money: no API, voice or model. Measured on this computer for EP001 (112 s): draft with checks 3 min 41 s; one exact render 15 min, two are needed; raw frames about 1.6 GB per render; replay data 13 MB per run.
Three runs in one video mean about 39 MB of replay data. Render time depends on frames, not on runs. The effect of 39 MB on the browser is not measured.

## Tests
Schema refuses unknown fields, loosened limits, unknown and unused names. A digit that belongs to no cast member is refused. The five EP001 outputs are byte-identical. Damaged states are found in a run of 30 residents. The renderer follows the tick count of the run.

## Compatibility impact
None on engine, databases, golden hashes, or evidence of VS1 to VS3 and EP001. New schema file, new optional arguments. No new dependency.
