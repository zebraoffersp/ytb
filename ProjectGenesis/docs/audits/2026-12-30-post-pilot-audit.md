# Post-pilot audit: what is tied to EP001
Date: 2026-12-30. Read at commit 1a3cd71 plus the EP001 polish. Nothing was changed for this audit.
Result: engine, storage, proofs, replay and most checks are generic. Script and staging are Python modules per episode, and ten smaller places assume EP001.

## A. Episode data kept in Python (move to a manifest)
| # | Where | What is fixed | Lines |
|---|---|---|---|
| A1 | `story/resident_083.py`, `resident_083_v2.py` | database name, run ID, scenario, seed, cast, event numbers, tiles, sentences, screen texts, titles, thumbnail ideas | 290 |
| A2 | `cinema/shots_083.py`, `shots_083_v2.py`, `shots_083_polish.py` | hero, spring tiles, moments, camera, overlays, sounds, HUD, closing card, thumbnail | 402 |

Both are already plain data: tuples and dicts without logic, except small helpers and "take scene n from V1". Proof checks are stored as name plus arguments in storyboard.json today.

## B. Shared code that assumes EP001 (repair)
| # | Where | Assumption | Effect on another episode |
|---|---|---|---|
| B1 | `story/narrative.py:25-26` | only `083` may appear as digits in a sentence | another resident's number is refused as an unproven number |
| B2 | `story/narrative.py` heading, `_narration`, `write` | "Resident 083", "100 NPC", `population: 100`, reading hint for 083 | wrong population and name in files. **Wrong facts, the most serious item** |
| B3 | `cinema/produce.py:111` | thumbnail shows the hero lying on a tile with exactly 1 unit | any other thumbnail fails |
| B4 | `cinema/produce.py:131` | manifest records the EP001 database path in its command | the recorded command would not reproduce the video |
| B5 | `frontend/scripts/render.mjs:85` | 720 ticks | shorter runs break, longer runs are cut |
| B6 | `frontend/src/cinema/art.ts:183` | five cast colours, also in series.json | a new cast has no fixed colours; two sources can disagree |
| B7 | `story/proof.py` `DIAGNOSIS` | one result file of VS2 | figures of another experiment can not be cited |
| B8 | `story/proof.py` `nearest`, `redirected` | the default policy decides | a run with another policy could not be proven |
| B9 | `story/diagnosis.py:152` | 720 when a collapse is still open | wrong for another length |
| B10 | `cinema/voice.py`, `spec/voice.pilot.json` | settings file per pilot | works; moves into the manifest |

## C. Shared by choice (keep)
24 ticks per day; map 64x64; population 30 or 100 (ADR 0002); 60 to 120 s; 8 to 12 scenes; notice COMPUTER SIMULATION; 1080p, 30 fps; needs colours; forbidden words; nine checks and Gate V2.
The manifest may not loosen any of these.

## D. Present limits
- One run per video: `replay.json`, `cut.json`, `Truth` and `Run` hold one run. A comparison of policies needs several.
- One followed resident per video: `cut.hero`.
- Overlays know water springs only: labels, gauge, heatmap, compare panel. Food tiles have no equivalent.
- Panels are five fixed kinds. Each has its own check in `verify.py`; a new kind always needs code and a check.
- `spoken_words` and `originality.script` recognise IDs 000 to 099 only. That covers both allowed populations.

## E. Policy
`genesis.engine.step(..., decide=)` already accepts another decision function, but `Session` never passes one.
A run stores no policy name, and `_check_identity` accepts exactly one engine version. Raising `ENGINE_VERSION` would therefore make every stored run, EP001 included, unverifiable.
ADR 0013 avoids this without touching `backend/genesis`.

## F. Tests
26 lines in `test_cinema.py` and `test_editorial.py` name EP001 material, 5 in `test_narrative.py`. They protect the baseline and stay. No test covers a second episode.
