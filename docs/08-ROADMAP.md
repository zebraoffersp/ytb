# Roadmap (30-day suggested, milestone boundaries mandatory)
| Milestone | Scope | Gate / deliverables |
|---|---|---|
| M0 days 1–2 | inventory Windows, version lock, scaffold, scripts, .gitignore, ADR, initial DB migration | confirmed actual tools, offline default, empty pytest smoke, package checker, baseline logs |
| M1 days 3–7 | pure headless init, map, needs, actions, policy, tick, canonical hash, CLI | T01–05,T07 subset,T20 invariants; show logs actual 24/720 ticks; no LLM/UI |
| M2 days 8–12 | barter, shelters, memory, directed trust, event recorder, checkpoints/recovery | T06–13,T23; repeat/restart hashes, ledger, inspect state |
| VS1 | story discovery and evidence for one 30 NPC world (ADR 0006) | every claim resolves to an event; STORY_POTENTIAL_FAIL is a valid result |
| VS2 | narration script and storyboard draft (ADR 0006) | every sentence classified and checked |
| VS3 | cinematic replay and pilot video from the VS2 storyboard (ADR 0010) | nine quality checks; no upload; narration only with an approved voice provider |
| Editorial V1 | rules, skills, registry, originality check, Gate V2, review of the pilot (ADR 0011); no engine change, no upload | tests; pilot reviewed; user decides on the proposed script |
| Pilot V2 | new script, seven evidence pictures, preview without speech | script, evidence and preview reviewed; user approves the final script before any voice |
| EP001 final | locked script, narrator voice, phone HUD, event sounds, finished video | all quality gates run; user watches and listens before anything is published |
| EP001 polish | clearer opening, contextual HUD, values timed to words, closing card | same script and voice; all gates run; user watches and listens |
| VS4 (ADR 0012 to 0014 approved; VS4.1 built, VS4.2 experiment run, VS4.3 brief of EP002 approved; VS4.4, step 1 of ADR 0015, approved; paused after its backup for the independent review) | one pipeline for every episode, water policy experiment, originality by meaning and cause | audit and ADRs approved before any code or run |
| M3 days 13–16 | optional cloud LLM provider adapter, budget and replay (ADR 0003) | T14–15 always with fake provider, T21 only with user approval and budget; default no calls |
| M4 days 17–22 | FastAPI & React/PixiJS | T16–18, end-to-end, local-only controls, build |
| M5 days 23–30 | export, soak, verification, user review | T19,T22, benchmark gates, story potential check, clean start docs |

Strict dependency M0 -> M1 -> M2 -> VS1 -> VS2 -> VS3 -> M3 -> M4 -> M5 (ADR 0006, ADR 0010). M0 can include test scaffolds but not implement simulation. At each gate stop; ask user whether to proceed. If failed, fix only current scope. No hardware purchase required by default.
## Technical debt
| Level | Fault | Rule |
|---|---|---|
| P1 | `ambience_ducked.wav` ends early by chance (FFmpeg `sidechaincompress`): up to 37,184 samples, 0.77 s, in 40 repeats. The last part of the finished video then differs too, after the narration has ended. The approved EP001 is not affected (`artifacts/evidence/REVIEW-REMEDIATION/ducked_effect.txt`) | Before any sound of EP002: fixed length and number of samples, with a regression test. EP001 is not made again |

## Definition of done
A fresh operator can bootstrap on Windows, execute headless seeded run, reproduce final hashes with evidence, recover and inspect individual events, launch dashboard, export verified bundle. No paid keys needed. Hybrid optional but validated fake adapter/replay. No V2 features. Do not claim YouTube results.
## ADR template
ID/title; context; options; decision; compatibility impact; tests; actual result; user approval if deviation/cost. Freeze engine/config per run. Change rules => new engine version and run, no patch of prior state.
