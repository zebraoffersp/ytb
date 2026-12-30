# VS3 audio step: status on 2026-12-30
**BLOCKED: `GENESIS_TTS_API_KEY` is not set** (process, user and machine level). 0 of 5,000 characters used, 0 USD. No voice is chosen, no narration exists.

Ready and tested with a fake provider: budget ledger, licence and voice check, sample, reuse of originals, measured subtitles, lowered ambience, sound checks.
A complete draft production with **test tones instead of speech** ran through. It is not a deliverable. It found one fault, now fixed: when a frame
fell exactly on an event, the checker rounded differently from the display (one frame of 3,561). After the fix both that draft and the
approved 3,550 frames have no differences. The approved pictures did not change.

Tests: backend 340/340, browser 7/7, package and build PASS. The live provider has never been called.
