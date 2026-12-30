# Genesis V1 — Project agent contract
Read README and docs/08-ROADMAP first. This repository is a specification at handoff, not working code. Build incrementally. If docs disagree with spec/schema.sql or config, stop and document ADR before changing a contract.

## Hard constraints
- Windows native, Python 3.12, headless, SQLite single writer. UI only through API; rule engine must not import FastAPI, PixiJS, or LLM SDK.
- 100 seeded NPCs in default scenario (30 also allowed, ADR 0002); no predetermined protagonists, leader, scripted crises, hidden plot overrides, fabricated logs or metrics. Test fixtures intentionally scripted and clearly labelled.
- Deterministic rule-only mode; same config/seed/engine version -> same canonical event and state hashes. Hybrid mode records decisions; replay NEVER calls a model. No global random, wall-clock, thread scheduling, float math, unordered collections, or Python hash() influencing world state.
- All world mutations via validated actions during ordered ticks, invariants before atomic commit. User controls pause/step/speed and creation only; no live resource edit or invisible intervention.
- Do not leak API keys, local paths, model prompts in public export; do not expose unauthenticated service outside loopback, or download/run a local model. Cloud AI (ADR 0003) is off by default; no provider call before M3, and none without a user-set budget. API keys only from environment variables.
- Story discovery, narration text and storyboard drafts only in milestones VS1 and VS2 under the story rules of ADR 0006. Pictures, sound and video files only in VS3 under ADR 0010. No voice request without an approved provider and budget. No upload, publishing or monetization promises. No replacing specs/tests to manufacture PASS.
- Editorial rules (ADR 0011, docs/EDITORIAL_RULES.md) bind every episode: brief first, one proven contribution of its own, classes OBSERVED / INFERRED / DRAMATIZED / QUESTION, originality check, and human approval of brief, hook, value, script, storyboard, video, title and rights. No final render or paid voice for an unapproved script. Never write an approval or human score the user did not give. Residents follow fixed rules: do not call them AI in titles or narration.
- Read relevant skill below on every matching task; use exact documented paths. Skills are repo-local instructions, not assumed auto-discovered. Do not overwrite user files or reset Git; inspect status before edits.

## Skill routing
- world-simulation: ticks/map/actions/determinism
- character-behavior: needs/traits/action choice
- economy: resource ledger/trade/conservation
- social-memory: bounded social graph and memory
- hybrid-ai: cloud provider adapter/validation/budget/replay
- event-recorder: SQL/state/hash/recovery/export
- api-dashboard: REST/UI/responsive controls
- quality-gate: tests, benchmark, evidence, scope
- story-export: V2 data boundary and provenance
- cinematic-replay: replay bundle, renderer, displayed state against stored state
- visual-identity: original artwork, colours, HUD, charts
- voice-direction: narration recording, provider approval
- video-composer: staging, cut, FFmpeg, subtitles
- episode-quality-gate: nine technical checks and Gate V2
- editorial-direction: is this an episode; episode brief
- storytelling: narration script and its proofs
- episode-originality: registry, comparison with earlier episodes
- evidence-visualization: views, heatmap, graphs, moving text
- sound-design: ambience, action sounds, silence, music
- audience-retention: hook, pace, clarity
- series-continuity: worlds, looks, narrator across episodes
- youtube-compliance: policies, rights, disclosure
- audience-learning: real YouTube Studio data
- windows-dev: native setup/config/dependencies

## Workflow
1. Inventory repo and tools; report actual versions. Establish M0 baseline. Use ADR and small commits if Git available; never claim commit if not made.
2. Implement one milestone with unit/integration tests. Add failing test first for bug fixes. Keep existing public contracts or write reviewed versioned migrations.
3. Run tests on actual environment. Capture command, exit status, stdout/stderr, environment, elapsed time and artifacts; use UTC for evidence metadata only.
4. Write artifacts/evidence/Mx/report.md: changed files, PASS/FAIL/BLOCKED/SKIPPED per gate, reproducible commands, known defects, next work. A skipped mandatory gate is not a PASS.
5. Stop at milestone boundary and ask user to review before proceeding. No release-ready label until every mandatory gate passes.
