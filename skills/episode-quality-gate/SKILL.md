---
name: episode-quality-gate
description: "Judge a finished episode against the stored run: nine checks with PASS, FAIL or BLOCKED. Use before handing over any episode."
---

# episode-quality-gate
Read ADR 0010 items 11 and 12 and skills/quality-gate before judging.

## Checks
1 picture equals data; 2 narration equals evidence; 3 nothing invented; 4 audio clean; 5 subtitles match audio; 6 no broken frames; 7 consistent look; 8 simulation disclosed; 9 can be rendered again (`--check-again`).

## Rules
1. BLOCKED is not PASS. An episode without narration is a preview, whatever the other checks say.
2. Fix the cause of a FAIL. Do not loosen a limit, shorten a list or skip a scene to get a PASS.
3. Prove that the checker can fail: run the tests that damage positions, stocks, numbers and frames.
4. Machines do not judge interest or taste. Watch the video, note what a viewer may misread, and report it.
5. Compare title and thumbnail with the stored state at the cited event.
6. Report files with checksums, commands, known issues and what was not tested. Then stop for approval.

## Exit gate
quality_gate.json, measurements, evidence mapping and report in artifacts/evidence. No upload without a separate instruction.
