---
name: video-composer
description: "Turn storyboard, replay and narration into MP4, SRT and thumbnail with FFmpeg. Use when working on shots, cut.py, compose.py, produce.py or render.mjs."
---

# video-composer
Read ADR 0009, ADR 0010, ADR 0012 and ADR 0015 before editing.

## Procedure
1. A new episode is a `manifest.json`: time, camera, overlays, sounds. Never write a Python module for one episode; `shots_*.py` are frozen. A part missing from `backend/episode/components.py` needs code, a check in `verify.py` and a test once. Sentences and scene text come from the approved storyboard; a change there goes back to VS2 checks.
2. Time runs forward inside a scene. An event is on screen before the sentence that cites it ends. Text disappears when its numbers are no longer current.
3. Produce with `python -m cinema.produce --manifest <json> --storyboard <json> --out <new folder> [--voice <folder>] [--name <file>.mp4] [--check-again] [--draft]`. A release is made without `--draft`; a draft is a preview, is refused by the episode gate and proves nothing about rendering again. An existing folder is never overwritten. The finished video is named after episode and revision unless `--name` says otherwise.
4. Output: H.264 High, yuv420p, bt709, 1920x1080, 30 fps, the length the manifest allows (60 to 120 s in v1), AAC 48 kHz, faststart, SRT beside it. Subtitles are drawn into the picture, so do not also switch on the SRT.
5. Ambience is generated noise at about -32 LUFS; narration at -16 LUFS; true peak below -1 dBFS.
6. No debug text, library logo or watermark. Nothing is uploaded.

## Editorial
No final render before the user has approved script and storyboard. Cut for the story, not every so many seconds. See skills/evidence-visualization and skills/sound-design.

## State
Manifest v1: one run, 60 to 120 s. Manifest v2 (ADR 0015 step 1): up to four runs, one world per scene, up to 180 s when the user has allowed more than 120. A change of world is a cut with a short dip to dark, made by the page; never join worlds in FFmpeg.

## Exit gate
Exit code 0, and watch the finished file from start to end, not only its measurements.
