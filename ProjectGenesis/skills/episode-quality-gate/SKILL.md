---
name: episode-quality-gate
description: "Judge an episode: nine technical checks (ADR 0010), then hard gates, human approvals and points of Gate V2 (ADR 0011). Use before handing over or approving any episode."
---

# episode-quality-gate
Read ADR 0010 items 11 and 12, docs/EPISODE_QUALITY_GATE.md and skills/quality-gate before judging.

## Nine technical checks
1 picture equals data; 2 narration equals evidence; 3 nothing invented; 4 audio clean; 5 subtitles match audio; 6 no broken frames; 7 consistent look; 8 simulation disclosed; 9 can be rendered again (`--check-again`).

## Rules
1. BLOCKED is not PASS. An episode without narration is a preview, whatever the other checks say.
2. Fix the cause of a FAIL. Do not loosen a limit, shorten a list or skip a scene to get a PASS.
3. Prove that the checker can fail: run the tests that damage positions, stocks, numbers and frames.
4. Machines do not judge interest or taste. Watch the video, note what a viewer may misread, and report it.
5. Compare title and thumbnail with the stored state at the cited event.
6. Report files with checksums, commands, known issues and what was not tested. Then stop for approval.

7. Read `reading_time` in measurements.json and its warnings. They change no result; explain each one that stays. Look at frames at 1920x1080, 1280x720, 960x540 and 640x360. That is a check by machine and by the maker, not the phone review of a person, which only the user can record.

## Gate V2
1. Run `python -m editorial.review --episode <folder>`. Hard gates: evidence, technical, copyright, originality, policy, series continuity, human approval.
2. Write AI points only as `ai_review`, with a reason, and none for retention. Never fill in `human` or an approval the user did not give.
3. An approval names the checksum of what was approved. Copy it from `approval_checksums` in the quality report only after the user has decided.
4. Points never outweigh a hard gate. APPROVED and PUBLISHED need a passed gate.

## Exit gate
quality_gate.json, measurements, evidence mapping and report in artifacts/evidence. No upload without a separate instruction.
