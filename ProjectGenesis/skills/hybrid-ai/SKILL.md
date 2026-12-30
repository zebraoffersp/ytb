---
name: hybrid-ai
description: "Add optional cloud LLM provider adapter, output validation, token budget and journal replay. Use when working on the corresponding Genesis V1 component."
---

# hybrid-ai
Read docs/04-HYBRID-AI.md, docs/05-PERSISTENCE.md before editing; AGENTS.md is binding.

## Procedure
1. Start with fake adapter; no model or network required for tests.
2. Build bounded candidate-ID prompt from validated snapshot; use only the configured HTTPS endpoint, enforce timeout, concurrency and token budget; read the key from the environment.
3. Reject malformed/extra/unknown outputs and choose rule fallback; journal exactly one attempt decision.
4. Replay with stored decisions, verify digest and zero live adapter calls; require user approval and a budget before any live call.

## Exit gate
T14,T15,T21 optional. Record commands and results under artifacts/evidence; stop if mandatory gate fails.
