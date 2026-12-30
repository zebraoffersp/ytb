# ADR 0003: Cloud AI through a provider adapter replaces local Qwen
Status: accepted by the user on 2026-12-30. Implementation belongs to M3; M1 and M2 contain no adapter code and make no calls.

## Context
The handoff specified an optional local Qwen server, a loopback-only endpoint and hard limits of 4 calls/day and 120 calls/run.
The user cancelled local models and asked for cloud AI with configurable budgets.

## Decision
- No local model is downloaded or run. A provider-neutral `LLMProvider` interface is used; the first implementation targets
  OpenAI-compatible APIs and other vendors are added as further adapters.
- Settings are split in two. `spec/config.default.json` keeps only what shapes the simulation (eligibility interval, candidate
  limit, prompt version) and is part of the config hash. `spec/llm.default.json` holds operational settings: provider, endpoint,
  timeout, concurrency, token budget and one model per task. Changing vendor therefore does not change the config hash; the
  journal's `model_config_digest` records which settings were used.
- Task classes: `npc_decision`, `event_analysis`, `narration`, `moderation`. V1 only ever calls `npc_decision`. The others reserve
  configuration names for V2 and have no implementation.
- The API key is read from the environment variable named by `api_key_env`. It is never stored in config, database, log, journal,
  export or Git.
- The hard request limits are removed. Budgets are configurable: `max_total_tokens` and `max_requests` (null = no request limit).
- Every response is validated against the legal candidate list. Any error, timeout, exhausted quota or budget falls back to
  Utility AI for that decision.
- Token usage, latency, request count and errors are recorded as diagnostics, outside canonical state.
- Decisions are journaled; replay never calls a provider.

## Safety defaults
`enabled` is false, `max_total_tokens` is 0 and no endpoint or model is set. Nothing can be billed until the user sets all of them.
This keeps "no paid calls" true by default; live use needs the user's explicit approval at M3.

## Compatibility impact
- The `hybrid` block of the default config changes shape, so its config hash differs from the handoff. No run existed before this change.
- With concurrency above 1, responses may arrive in any order, but are applied in ascending actor ID.
- `decisions` in spec/schema.sql is unchanged. If aggregate usage needs its own table, M3 adds a numbered migration.

## Tests
T14 and T15 stay mandatory with a fake provider. T21 becomes an optional live cloud smoke test, only with approval and a budget.
