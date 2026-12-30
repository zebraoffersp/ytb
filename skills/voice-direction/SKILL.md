---
name: voice-direction
description: "Record the approved English narration through the voice provider adapter, within a budget the user approved. Use when working on backend/cinema/voice.py or on narration audio."
---

# voice-direction
Read ADR 0003, ADR 0010 item 9, docs/CHANNEL_IDENTITY.md and the approved narration before editing.

## Before any call
1. Run `python -m cinema.voice --settings <file> --storyboard <file> --check`. It sends nothing. BLOCKED means: make the silent preview and report BLOCKED.
2. Give the user provider, model, voice, number of characters and expected cost. Wait for approval. A free allowance needs approval too.
3. Put the key only in the environment variable; never print it or write it to a file.
4. Run `--account`: it sends no text. It must show an active paid plan (free-plan audio may not be used commercially, also after an upgrade), enough characters, and possible voices.
5. Put the chosen voice ID in `spec/voice.pilot.json`, run `--sample`, and check the expected length before recording everything with `--out`.
6. Use a stock voice whose licence covers the planned use. Never copy a real or famous person, and never clone a voice without written consent.

## Direction
- Calm documentary voice, close, unhurried; about 145 words per minute. Restrained: the facts carry the weight.
- Read 083 as "zero eight three". Do not change, add or drop a word.
- Pause after "Emptied." and before the last sentence. Do not act sadness, fear or triumph; the residents have no recorded feelings.
- Listen to every sentence before using it. Record a sentence again rather than editing words together.

- One narrator for the whole series: write the chosen voice into production/series.json and keep it.
- No voice for residents: the simulation has no dialogue.
- Record only an approved and locked script (`script_lock` in the settings). A later change of words costs characters again.
- Voices of category `premade` are refused: the provider ends them on 2026-12-31.

## Exit gate
All sentences of the locked script (31 in EP001), words equal to the storyboard, no clipping, cut-off or overlap, finished video at most 120 s. Report characters used and cost from the ledger. Listening is a human step: mark it pending until the user has done it.
