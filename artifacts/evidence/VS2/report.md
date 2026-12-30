# VS2 evidence report
Milestone: VS2. Date: 2026-12-30. Overall: **PASS**, awaiting user approval. ADR 0008 and ADR 0009 need review.
Code: commit `5faa98c`. Source: run `eaa37ae7-1815-4443-91d0-c501b6c3867a` only (Balanced, 100 NPCs, seed 2026). Engine unchanged, `0.3.0-vs1`.
No AI calls, audio, image or video. VS1 criteria, results and databases unchanged. User's product rating of VS1: STORY_POTENTIAL_WEAK_PASS.

## Gates
| Gate | Status | Evidence |
|---|---|---|
| Backup of data/vs1: 18 databases and the manifest; source, copy and VS1 checksums equal, also after all work | PASS | vs1_backup_manifest.json, logs/checksums_after.log |
| English narration, 60-120 s | PASS, 118 s at 145 words per minute | story/narration_en.md, narrative_measures.json |
| Vietnamese translation from the same checks | PASS | story/narration_vi.md |
| Storyboard, 8-12 scenes, with tick, actors, location, event_seq, narration, visual, camera and class | PASS, 12 scenes | story/storyboard.md, storyboard.json |
| Event timeline, casting | PASS | story/event_timeline.*, character_casting.* |
| Every factual sentence is proven | PASS, 27 of 27; 1 further line is DRAMATIZED | story/evidence_map.json |
| Independent check in plain SQL, without project code | PASS, 25 checks, 66 evidence items | audit.py, logs/audit.log |
| Changed checks are rejected | 125 of 144; the other 19 are statements that are also true | logs/changed_checks.log |
| Titles, thumbnails, quality report | PASS | story/title_thumbnail.md, narrative_quality_report.md |
| Collapse diagnosis, totals confirmed in SQL | PASS | diagnosis/ |
| Second build byte-identical | PASS | compared during the run |
| Full suite | PASS, 322 of 322 (164+13+15+15+10+10+20+21+54) | pytest_*.xml, results_tests.json |
| VS1 export repeated: 8 files byte-identical | PASS | logs/reexport.log |
| Package, schema, frontend build and Edge smoke | PASS | logs/ |

## Known issues
1. The backup is on the same drive as the original (`data/backups/vs1-2026-12-30`, 1.2 GB, git-ignored). It does not protect against a failed drive.
2. Length is an estimate. Below about 143 words per minute the narration exceeds 120 seconds.
3. The forbidden word list cannot recognise every wording. Titles, thumbnails, visual and camera directions were reviewed by hand; only coordinates in the directions are checked automatically.
4. The diagnosis shows associations. No rule was changed, so no cause is quantified.
5. Audience interest is untested.
