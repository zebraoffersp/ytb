# Next tasks (EP002 final)
Approved by the user on 2026-12-31: script RC2 (locked, `script_lock.json`), voice budget of EP002 (5,000 characters, 0.50 USD, Darian), title 1 with thumbnail 1, similarity with EP001. Merge into main: not yet.
1. **Waits for the user:** a new ElevenLabs key in the environment variable `GENESIS_TTS_API_KEY`. The key that was pasted into the chat is not used.
2. `python -m cinema.voice --settings ../spec/voice.ep002.json --storyboard <storyboard> --store ../artifacts/ep002/voice`: `--account`, `--sample`, then `--out ../artifacts/ep002/voice/final`. This store has its own ledger, apart from EP001.
3. Write the checksum of `voice.json` into the manifest, render in exact mode with `--voice` and `--check-again`.
4. Renew chapters, subtitles, assets, compliance, `HUMAN_REVIEW.html`, `editorial.review`. Then stop: the user watches and listens.
