---
name: hybrid-ai
description: "Add optional cloud LLM provider adapter, output validation, token budget and journal replay. Use when the user has approved work on M3, never for narration or existing runs."
---

# hybrid-ai
Read ADR 0003, docs/04-HYBRID-AI.md, docs/05-PERSISTENCE.md before editing; AGENTS.md is binding.

## Procedure
1. Start with fake adapter; no model or network required for tests.
2. Build bounded candidate-ID prompt from validated snapshot; use only the configured HTTPS endpoint, enforce timeout, concurrency and token budget; read the key from the environment.
3. Reject malformed/extra/unknown outputs and choose rule fallback; journal exactly one attempt decision.
4. Replay with stored decisions, verify digest and zero live adapter calls; require user approval and a budget before any live call.

## State
M3 is approved in ADR 0003 and **not built**: there is no adapter, journal or model call in the code. Only the settings file spec/llm.default.json exists. Residents follow fixed rules; do not describe them as AI. The narration adapter (skills/voice-direction) is separate.

## Exit gate
T14,T15,T21 optional.
