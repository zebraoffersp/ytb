---
name: video-composer
description: "Turn storyboard, replay and narration into MP4, SRT and thumbnail with FFmpeg. Use when working on shots, cut.py, compose.py, produce.py or render.mjs."
---

# video-composer
Read ADR 0009 and ADR 0010 before editing.

## Procedure
1. Change staging only in `shots_*.py`: time, camera, overlays. Sentences and scene text come from the approved storyboard; a change there goes back to VS2 checks.
2. Time runs forward inside a scene. An event is on screen before the sentence that cites it ends. Text disappears when its numbers are no longer current.
3. Produce with `python -m cinema.produce --database <db> --storyboard <json> --out <new folder> [--voice <folder>] [--check-again]`. An existing folder is never overwritten.
4. Output: H.264 High, yuv420p, bt709, 1920x1080, 30 fps, 60 to 120 s, AAC 48 kHz, faststart, SRT beside it. Subtitles are drawn into the picture, so do not also switch on the SRT.
5. Ambience is generated noise at about -32 LUFS; narration at -16 LUFS; true peak below -1 dBFS.
6. No debug text, library logo or watermark. Nothing is uploaded.

## Editorial
No final render before the user has approved script and storyboard. Cut for the story, not every so many seconds. See skills/evidence-visualization and skills/sound-design.

## Exit gate
Exit code 0, and watch the finished file from start to end, not only its measurements.
