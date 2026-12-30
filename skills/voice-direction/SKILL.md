---
name: voice-direction
description: "Record the approved English narration through the voice provider adapter, within a budget the user approved. Use when working on backend/cinema/voice.py or on narration audio."
---

# voice-direction
Read ADR 0003, ADR 0010 item 9, docs/CHANNEL_IDENTITY.md and the approved narration before editing.

## Before any call
1. Run `python -m cinema.voice --settings <file> --storyboard <file> --check`. It sends nothing. BLOCKED means: make the silent preview and report BLOCKED.
2. Give the user provider, model, voice, number of characters and expected cost. Wait for approval. A free allowance needs approval too, and an approval covers one script.
3. Put the key only in the environment variable; never print it or write it to a file.
4. **Look at the provider as it is today**: is the service up, is the model still offered, does the plan allow commercial use of audio made now, may this voice be used, how long will it stay? Read the provider's own pages and record address and day beside the recording. Do not rely on what an earlier episode noted.
5. Run `--account`: it sends no text. The adapter needs an active paid plan for commercial use, enough characters, and a stock voice without a price of its own. It refuses the provider's default voices (category `premade`), which are no basis for a series.
6. Put the voice ID in the settings file of the episode (`voice.settings` in its manifest), run `--sample`, and check the expected length before recording everything with `--out`.
7. Never copy a real or famous person, and never clone a voice without written consent.

## Direction
- Calm documentary voice, close, unhurried. Restrained: the facts carry the weight.
- Pace, planned pauses and the reading of names belong to the episode: the script, the scenes of the manifest and the settings file. The length limit is that of the manifest.
- Resident numbers are read digit by digit. Do not change, add or drop a word.
- Do not act sadness, fear or triumph; the residents have no recorded feelings, and the simulation has no dialogue, so they get no voice.
- Listen to every sentence before using it. Record a sentence again rather than editing words together.
- One narrator for the whole series: `narrator_voice` in production/series.json. Only the user changes it.
- Record only an approved and locked script (`script_lock` in the settings). A later change of words costs characters again.

Example, EP001: 083 is read "zero eight three", about 145 words per minute, a pause after "Emptied."; settings in spec/voice.pilot.json.

## Exit gate
Every sentence of the locked script is recorded, words equal to the storyboard, no clipping, cut-off or overlap, length within the limit. Report characters used and cost from the ledger. Listening is a human step: mark it pending until the user has done it.
