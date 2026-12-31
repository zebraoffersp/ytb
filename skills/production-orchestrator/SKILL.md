---
name: production-orchestrator
description: "Run an approved engineering or episode batch autonomously end to end and escalate only Channel Owner decisions. Use when starting, resuming or closing a multi-step batch."
---

# production-orchestrator
Read `AGENTS.md`, `ACTIVE_BATCH.md` and `NEXT_TASKS.md` (when present) before starting.

## Autonomy boundary
- **Agent self-manages without stopping:** implementing approved scope, writing and running unit/integration/Playwright tests, running `tools/check_package.py` and `tools/check_skills.py`, rendering silent or ambient previews (0 USD), collecting checksums and evidence, drafting packaging texts, and building the review page.
- **Stop and escalate to the Channel Owner:** greenlighting an episode brief or script, approving any paid budget (TTS, Cloud AI, external assets), locking or amending an experiment protocol (ADR 0016), approving a new ADR or contract change, merging into `main`, final video watch/listen approval, picking title/thumbnail, and YouTube disclosure or manual upload.

## Batch lifecycle
1. **Anchor state:** Record scope, hard limits and deliverables in `ACTIVE_BATCH.md`, and keep `NEXT_TASKS.md` current so work resumes cleanly after any break.
2. **Load minimally:** Open only the two to four skills needed for the active task from `AGENTS.md`, not the whole skill directory.
3. **Verify before handoff:** Run `python tools/check_package.py`, relevant test suites and episode gates locally. Never report a gate as PASS without real command output.
4. **Consolidate decisions:** Do not interrupt the owner for individual technical details. Bundle all open owner choices into one numbered list (three to seven clear decisions with recommended defaults and exact cost) using `skills/executive-review-package`.
5. **Respect boundaries:** Never fill in human approvals, never auto-merge into `main`, and never trigger paid APIs or publishing actions without explicit owner approval for that exact step.

## Exit gate
All automated checks PASS, `NEXT_TASKS.md` lists only genuine owner decisions, and the consolidated review package is ready for inspection.
