# Genesis V1 — Project agent contract
Read README and docs/08-ROADMAP first. If docs disagree with spec/schema.sql or config, stop and document ADR before changing a contract. Build incrementally, one approved milestone at a time.

## State of the project
Working code, not only a specification. This list says what exists; an ADR or a plan is not proof that something runs.
| State | What |
|---|---|
| Implemented | Simulation, persistence, replay and verification (M0 to M2); story discovery, proven scripts, cinematic replay and video (VS1 to VS3); editorial gate (ADR 0011); one manifest per episode (ADR 0012), with up to four stored runs, one world per scene, charts of an experiment, and brief, registry and series records that keep the canonical timeline apart from comparison worlds (ADR 0015 steps 1 and 2); water policy experiment, 38 runs (ADR 0013); originality by claim and cause, advisory only (ADR 0014) |
| Approved, not implemented | Cloud AI adapter for residents (ADR 0003, M3) |
| In review | EP002: final video with speech (VS4.5 to VS4.8). Drawn again with Visual Identity V2; the user approved the new video, thumbnail 1 and the policy checks. The seven human scores are missing, so it is not ready to publish |
| Proposed, not approved | ADR 0015 step 3: split screen |
| Not started | M3, M4 dashboard, M5 export bundle, publishing |

States by ADR and by skill are in skills/manifest.json. Change them only together with the code and evidence that make them true.

## Hard constraints
- Windows native, Python 3.12, headless, SQLite single writer. UI only through API; rule engine must not import FastAPI, PixiJS, or LLM SDK.
- 100 seeded NPCs in default scenario (30 also allowed, ADR 0002); no predetermined protagonists, leader, scripted crises, hidden plot overrides, fabricated logs or metrics. Test fixtures intentionally scripted and clearly labelled.
- Deterministic rule-only mode; same config/seed/engine version -> same canonical event and state hashes. Hybrid mode records decisions; replay NEVER calls a model. No global random, wall-clock, thread scheduling, float math, unordered collections, or Python hash() influencing world state.
- All world mutations via validated actions during ordered ticks, invariants before atomic commit. User controls pause/step/speed and creation only; no live resource edit or invisible intervention.
- Do not leak API keys, local paths, model prompts in public export; do not expose unauthenticated service outside loopback, or download/run a local model. Cloud AI (ADR 0003) is off by default; no language model call before M3, and none without a user-set budget. Narration requests have their own rule below. API keys only from environment variables.
- Story discovery, narration text and storyboards only in an approved milestone, under the story rules of ADR 0006 and ADR 0009. Pictures, sound and video files only in an approved milestone, under ADR 0010 and ADR 0012. No voice request without a provider and budget approved for that script. No new simulation run for a story without an approved, locked protocol. No upload, publishing or monetization promises. No replacing specs/tests to manufacture PASS.
- Editorial rules (ADR 0011, docs/EDITORIAL_RULES.md) bind every episode: brief first, one proven contribution of its own, classes OBSERVED / INFERRED / DRAMATIZED / QUESTION, originality check, and human approval of brief, hook, value, script, storyboard, video, title and rights. No final render or paid voice for an unapproved script. Never write an approval or human score the user did not give. Residents follow fixed rules: do not call them AI in titles or narration.
- An approval covers what it names: not the next step, other runs, other money or publishing.
- Read relevant skill below on every matching task; use exact documented paths. Skills are repo-local instructions, not assumed auto-discovered. Do not overwrite user files or reset Git; inspect status before edits.

## Operating model (Channel Owner vs Agents)
- **Channel Owner / Executive Producer** owns creative greenlights (brief, hook, script), paid budgets (TTS, Cloud AI), experiment protocol locks and amendments (ADR 0016), ADR/contract approvals, merges into `main`, final watch/listen sign-off, title/thumbnail selection, and YouTube disclosure or manual upload.
- **Agents** self-manage technical work inside an approved batch (`skills/production-orchestrator`): implementation, tests, `tools/check_package.py`, preview renders (0 USD), checksums, packaging drafts and `HUMAN_REVIEW.html` (`skills/executive-review-package`). Stop only at genuine owner decision gates with one consolidated decision list.

## Skill routing
- world-simulation: ticks/map/actions/determinism
- character-behavior: needs/traits/action choice
- economy: resource ledger/trade/conservation
- social-memory: bounded social graph and memory
- hybrid-ai: cloud provider adapter/validation/budget/replay
- event-recorder: SQL/state/hash/recovery/export
- api-dashboard: REST/UI/responsive controls
- quality-gate: tests, benchmark, evidence, scope
- story-export: what leaves the database, provenance
- cinematic-replay: episode manifest, replay bundle, renderer, displayed state against stored state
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
- experiment-design: hypothesis, protocol lock, registered seeds, verdict
- youtube-packaging: title, thumbnail, description, chapters, pinned comment
- windows-dev: native setup/config/dependencies
- production-orchestrator: autonomous batch execution, owner escalation boundary, handoff state
- independent-review: read-only technical, remediation and pre-TTS documentary audit
- executive-review-package: consolidated HUMAN_REVIEW.html, decisions.json and owner checklist

## Task-based skill loading
Load only the skills needed for the active task (two to four at a time) plus `skills/production-orchestrator` when running a multi-step batch:
| Task | Skills to load |
|---|---|
| Run or design an experiment | `experiment-design`, `world-simulation`, `quality-gate` |
| Plan and write an episode script | `editorial-direction`, `storytelling`, `episode-originality`, `audience-retention` |
| Build visuals, charts and preview video | `cinematic-replay`, `evidence-visualization`, `visual-identity`, `video-composer` |
| Record narration and mix sound | `voice-direction`, `sound-design`, `episode-quality-gate` |
| Prepare owner review and YouTube package | `youtube-packaging`, `youtube-compliance`, `executive-review-package` |
| Independent audit or re-review | `independent-review`, `quality-gate`, `episode-quality-gate` |

## Workflow
1. Inventory repo and tools; report actual versions. Establish M0 baseline. Use ADR and small commits if Git available; never claim commit if not made.
2. Implement one milestone with unit/integration tests. Add failing test first for bug fixes. Keep existing public contracts or write reviewed versioned migrations.
3. Run tests on actual environment. Capture command, exit status, stdout/stderr, environment, elapsed time and artifacts; use UTC for evidence metadata only.
4. Write artifacts/evidence/<milestone>/report.md: changed files, PASS/FAIL/BLOCKED/SKIPPED per gate, reproducible commands, known defects, next work. A skipped mandatory gate is not a PASS.
5. Stop at milestone boundary and ask user to review before proceeding. No release-ready label until every mandatory gate passes.
