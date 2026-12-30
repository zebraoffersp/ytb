---
name: sound-design
description: "Plan and build ambience, action sounds, transitions, silence and music. Use when working on sound in compose.py or on scene sound plans."
---

# sound-design
Read ADR 0010 item 14 and docs/EDITORIAL_RULES.md section 8.

## Procedure
1. Write one sound line per scene in the storyboard (`sound`): ambience, action, transition, silence. It is DRAMATIZED.
2. An action sound needs its stored event on screen at that moment. No crowd, cry, weapon or storm that the run does not contain.
3. Plan silence before an answer and after a question.
4. Generate sounds in the project or record licence, source and commercial use in assets.json. Music only when the story needs it.
5. The narrator comes first: ambience at least 15 dB lower under speech, -16 LUFS, true peak below -1 dBFS.

## State
Built: one generated surf and wind track, lowered under speech; three generated event sounds and planned quiet (`backend/cinema/sound.py`; staging keys `sounds` and `quiet`). **Not built:** transitions, music.
Known fault: the lowered track can end up to 0.8 s early, by chance (docs/08-ROADMAP.md, technical debt). It must be fixed, with a test, before sound is made for a new episode.

## Exit gate
Technical check 4 passes and a person has listened to the whole video.
