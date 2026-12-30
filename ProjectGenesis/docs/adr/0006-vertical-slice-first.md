# ADR 0006: vertical slice first
Status: accepted by the user on 2026-12-30. VS1 ran 18 worlds (30 and 100 NPCs) at the user's request, wider than the single 30 NPC run below.

## Context
The handoff puts story work in V2, after dashboard and export. The user wants one complete story backed by verifiable simulation data first.

## Decision
Order: M0, M1, M2 (done or in progress), then VS1 and VS2, then the remaining V1 milestones. Each ends with a PASS/FAIL report and waits
for approval.

| Milestone | Scope | Gate |
|---|---|---|
| VS1 Story discovery | One verified run with 30 NPCs in an approved scenario. Export of state, event log and replay verification. Character profiles, relationship timeline, story candidates with 3 to 5 focal characters, evidence table. Rule based, no AI. | Every claim resolves to a stored event. A result of STORY_POTENTIAL_FAIL is a valid, reported outcome. |
| VS2 Narrative | Narration script and storyboard draft from approved VS1 candidates. Template based first; the cloud provider adapter (ADR 0003) for the `narration` task only after separate approval and a budget. | Every sentence is classified and checked; an unsupported OBSERVED or INFERRED sentence fails the build. |
| M3 | Cloud adapter for NPC decisions, journal and replay | T14, T15; T21 optional |
| M4 | API and dashboard | T16 to T18 |
| M5 | Hardening, soak, release export | T19, T22, benchmarks |

M3 no longer precedes VS1, because stories do not need AI-driven NPCs. The population is 30, the allowed value inside the requested 20 to 30.

## Story rules (binding for VS1 and VS2)
1. Every factual statement cites run_id, tick and event_id (`<run_id>:<seq>`).
2. Classes: OBSERVED (stated by an event), INFERRED (derived from cited events, with the rule used), DRAMATIZED (artistic, always labelled).
   They replace the class names in docs/10. An inference or dramatization is never worded as an observation.
3. Causal links use only the bases recorded by the event view (ADR 0005, item 12) or an explicit engine rule whose inputs are cited. Being
   close in time or place is not causation. A score may order candidates but never replaces a causal chain.
4. Focal characters are selected from what happened in the run, by published criteria fixed before the run is inspected.
5. No invented dialogue, motive, emotion or outcome. The simulation has no speech and no emotions; TALK records only that two NPCs talked.
6. No run is altered, tuned or picked silently to obtain a story. All runs tried are listed. If none qualifies: STORY_POTENTIAL_FAIL.

## Scope limits
Debt, betrayal, theft, seasons and conflict do not exist in the specification. Each needs its own specification and ADR first.
Audio, image, video, upload and monetization stay excluded. (Changed by ADR 0010: audio, image and video files are allowed in VS3.)

## Compatibility impact
None on engine or data. AGENTS.md and docs/08 are updated; no acceptance test is removed, only reordered.
