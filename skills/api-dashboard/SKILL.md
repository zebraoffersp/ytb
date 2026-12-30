---
name: api-dashboard
description: "Build bounded FastAPI endpoints, control serialization and React/PixiJS live dashboard. Use when working on the corresponding Genesis V1 component."
---

# api-dashboard
Read docs/06-API-DASHBOARD.md, docs/01-ARCHITECTURE.md before editing; AGENTS.md is binding.

## Procedure
1. Implement typed contracts, local bind, idempotent commands, one writer/run and read-only projections.
2. Render actual committed tiles and NPCs; poll without stale responses; show offline state.
3. Ensure controls only reflect accepted server actions; test invalid requests and simultaneous commands.
4. Build and e2e test create, play, pause, step, inspector, export and refresh.

## Exit gate
T16–18. Record commands and results under artifacts/evidence; stop if mandatory gate fails.
