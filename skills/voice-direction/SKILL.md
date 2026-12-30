---
name: voice-direction
description: "Record the approved English narration through the voice provider adapter, within a budget the user approved. Use when working on backend/cinema/voice.py or on narration audio."
---

# voice-direction
Read ADR 0003, ADR 0010 item 9 and the approved narration before editing.

## Before any call
1. Run `python -m cinema.voice --settings <file> --storyboard <file> --check`. It sends nothing. BLOCKED means: make the silent preview and report BLOCKED.
2. Give the user provider, model, voice, number of characters and expected cost. Wait for approval. A free allowance needs approval too.
3. Keep the settings file outside Git. Put the key only in the environment variable; never print it.
4. Use a stock voice whose licence covers the planned use. Never copy a real or famous person, and never clone a voice without written consent.

## Direction
- Calm documentary voice, close, unhurried; about 145 words per minute. Restrained: the facts carry the weight.
- Read 083 as "zero eight three". Do not change, add or drop a word.
- Pause after "Emptied." and before the last sentence. Do not act sadness, fear or triumph; the residents have no recorded feelings.
- Listen to every sentence before using it. Record a sentence again rather than editing words together.

## Exit gate
28 sentences, words equal to the storyboard, no clipping, cut-off or overlap, finished video at most 120 s. Report characters used and cost.
