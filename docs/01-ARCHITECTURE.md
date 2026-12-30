# Architecture
## Components and dependencies
```
CLI / FastAPI -> RunManager -> SimulationService (one writer/run)
                                 |-- pure engine: World, NPC, rules, reducer
                                 |-- ActionPolicy -> rule / optional cloud LLM adapter
                                 |-- Persistence -> SQLite
                                 |-- Export -> versioned NDJSON/JSON
React + PixiJS <- HTTP localhost polling <- read-only queries
```
Headless engine uses dataclasses and integer state. FastAPI Pydantic validates external DTOs. SQL migrations are numbered, executed before opening a run. Use one worker (uvicorn --workers 1). RunManager serializes step/play/pause commands; no background writer when manually stepping. One active advancing run globally V1; other runs read-only until owner releases lock. DB file per project, one SQLite write connection owned by worker thread, separate short-lived readers. WAL, foreign_keys=ON, busy_timeout=5000; never write SQLite over SMB.

## Proposed implementation layout
```
backend/
  app/{main.py,api/,services/,persistence/,adapters/}
  genesis/{models.py,rng.py,world.py,engine.py,actions.py,policy.py,economy.py,social.py,events.py,canonical.py}
  migrations/001_init.sql
  tests/{unit,integration,replay,fixtures}/
  pyproject.toml
frontend/{src/{api,components,views,world},package.json,package-lock.json}
scripts/{bootstrap.ps1,dev.ps1,test.ps1,benchmark.ps1}
data/  # ignored, backups separate
artifacts/evidence/
```
Use Python lock file and npm lockfile, pin verified compatible versions as part of M0. No claims about latest version. Dev UI via Vite localhost:5173; API 127.0.0.1:8765; exact CORS origin, no wildcard. Production optional static local build served from FastAPI. Server timestamps for diagnostic metadata only.

## Runtime boundaries
- RunConfig immutable after create. Engine version identifies exact rules/canonicalization; schema version identifies storage; config hash and scenario generation version recorded.
- Each tick returns next state, ordered events and optional decision artifacts. Persist all or none. Only committed snapshots readable. Engine ticks in worker not API event loop.
- Persist full canonical state each 24 ticks and at tick 0, retain event stream and one hash per tick; recover via reducer/replay, not wall clock. At end tick emit tick_state event containing canonical state hash only; complete state stored at checkpoints every 24 ticks. Re-execute engine from checkpoint with recorded decisions for quick restore; independent full replay starts at tick 0. Avoid repeating 4096 tiles at every tick.
- Control metadata (speed/pause/run ID) excluded from hash. No arbitrary commands from model or UI.
- Engine has no internet dependencies. The LLM provider adapter (ADR 0003) lives outside the engine and uses only the user-configured endpoint. All assets original simple geometric primitives (2D), local fonts.
- Threat model: trusted local operator, untrusted model output, malicious input/oversize JSON, duplicate commands, DB failure. Reject paths from API; safe export under configured data directory only.
