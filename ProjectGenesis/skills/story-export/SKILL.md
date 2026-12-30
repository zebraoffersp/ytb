---
name: story-export
description: "Export verified simulation evidence and preserve the future Story Discovery boundary. Use when working on the corresponding Genesis V1 component."
---

# story-export
Read docs/10-STORY-EXPORT.md, docs/05-PERSISTENCE.md before editing; AGENTS.md is binding.

## Procedure
1. Export paused run only with immutable config, ordered events, state and decision journal.
2. Verify path safety, checksums, event chain and state hashes; flag non-replayable hybrid export.
3. Exclude secrets/diagnostic prompts and avoid fake narrative or reconstructed scenes.
4. Provide event-linked candidate chains only if observed; no V2 implementation.

Episodes are planned in skills/editorial-direction and written in skills/storytelling, not here.

## Exit gate
T19. Record commands and results under artifacts/evidence; stop if mandatory gate fails.
