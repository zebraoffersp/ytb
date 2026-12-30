# VS3 evidence report
Milestone: VS3. Date: 2026-12-30. Overall: **BLOCKED on narration; everything else PASS**. ADR 0009 and ADR 0010 need review.
Code: commits `2772db8` and `2a74e1b`. Source: run `eaa37ae7-1815-4443-91d0-c501b6c3867a`, opened read-only. Engine unchanged, `0.3.0-vs1`.
No paid or cloud service was called. Nothing was uploaded.

## Gates
| Gate | Status | Evidence |
|---|---|---|
| A. Replay from the stored run: seek, play, pause, speed, tracking, zoom, pan, highlight | PASS | frontend/tests/cinema.spec.ts, logs/smoke.log |
| A. Displayed state equals stored state | PASS, 721 ticks and 3,550 frames | episode-01/quality_gate.json, logs/audit.log |
| B. Original isometric look, resident identity, bars, timeline, overlays, charts from run data | PASS | frontend/src/cinema/art.ts, hud.ts; asset_licenses.json |
| C. Voice provider adapter | PASS with a test provider; never tried live | tests/integration/test_cinema.py |
| C. Narration recording | **BLOCKED**: no provider, model, voice, key or budget | logs/voice_check.log, voice_options.md |
| C. Ambience | PASS, generated noise | episode-01/measurements.json |
| D. MP4, H.264, 1920x1080, 30 fps, 118.3 s, English subtitles, SRT | PASS (silent) | episode-01/measurements.json |
| E. Nine quality checks | 7 PASS, 2 BLOCKED (audio, subtitles against audio) | quality_report.md |
| Five skills, ADR 0010 | PASS | skills/, docs/adr/0010 |
| Tests: 336 backend (322 earlier, 14 new), 7 browser, package, schema, build | PASS | logs/ |
| data/vs1 (19 files), VS1 and VS2 evidence, engine unchanged | PASS | logs/vs1_checksums.log, git diff against vs2-approved |

After the full test run only the renderer and production script changed; the 14 new tests, the 7 browser tests and the build were then repeated and passed.

## Deliverables
In `artifacts/vs3/episode-01` (not in Git, checksums in episode-01/replay_manifest.json): preview_silent.mp4, preview_ambience.mp4, ambience.wav.
In this folder: thumbnail.png, subtitles_en.srt, storyboard.json, replay_manifest.json, render_log.json, evidence_mapping.json, asset_licenses.json, quality_report.md.
Not made: pilot.mp4 with narration, and narration audio.

## Found and fixed during VS3
1. Five sentences ended before their event was on screen. Staging times were changed.
2. The first checker trusted the event number reported by the renderer. It now works the number out from the database.
3. The first full production failed check 9: 1,976 of 3,550 frames differed between two renders. In the 60 frames examined it was 1 to 6 pixels, by at most 5 of 255.
   Drawing on the processor instead of the graphics card repeats exactly.

## Known issues
1. The proposed title "He Collapsed on a Spring That Still Had Water" gives 083 a gender. The run has none and the narration says "it". Suggested: "It Collapsed on a Spring That Still Had Water". No title is shown in the video.
2. 118.3 s is an estimate. Speech slower than about 143 words per minute exceeds 120 s and the build then stops.
3. Subtitles are part of the picture. Switching on the SRT as well would show them twice.
4. A final render takes about 11 minutes, or 22 with the second render. `--draft` takes about 2.
5. The camera is always isometric; the storyboard asked for some views straight from above (ADR 0010, item 7).
6. Audience interest is untested.
7. The VS1 backup is still on the same drive.
