---
name: api-dashboard
description: "Build bounded FastAPI endpoints, control serialization and React/PixiJS live dashboard. Use when working on backend/app/api or the live pages of the frontend."
---

# api-dashboard
Read docs/06-API-DASHBOARD.md, docs/01-ARCHITECTURE.md before editing; AGENTS.md is binding.

## Procedure
1. Implement typed contracts, local bind, idempotent commands, one writer/run and read-only projections.
2. Render actual committed tiles and NPCs; poll without stale responses; show offline state.
3. Ensure controls only reflect accepted server actions; test invalid requests and simultaneous commands.
4. Build and e2e test create, play, pause, step, inspector, export and refresh.

## State
Built: `GET /api/v1/health` and a page that shows the connection. **Not built** (M4, needs approval): run control, data endpoints, inspector, dashboard. The replay viewer is a separate tool, see skills/cinematic-replay.

## Exit gate
T16–18.
