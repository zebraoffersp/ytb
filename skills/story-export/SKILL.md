---
name: story-export
description: "Export verified simulation evidence and preserve the future Story Discovery boundary. Use when working on what leaves the database for stories, reports or other tools."
---

# story-export
Read docs/10-STORY-EXPORT.md, docs/05-PERSISTENCE.md before editing; AGENTS.md is binding.

## Procedure
1. Export paused run only with immutable config, ordered events, state and decision journal.
2. Verify path safety, checksums, event chain and state hashes; flag non-replayable hybrid export.
3. Exclude secrets/diagnostic prompts and avoid fake narrative or reconstructed scenes.
4. Provide event-linked candidate chains only if observed.

## State
Built: `python -m story.report --dir <runs> --out <new folder>` (discovery and evidence, ADR 0008) and `python -m story.narrative` (scripts, ADR 0009).
**Not built:** the full bundle `genesis-export-v1` of docs/10-STORY-EXPORT.md. `genesis.cli` has no `export` until M5.

Episodes are planned in skills/editorial-direction and written in skills/storytelling, not here.

## Exit gate
T19 for the full bundle (M5); until then every exported claim resolves to a stored event.
