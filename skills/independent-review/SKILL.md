---
name: independent-review
description: "Audit another agent's technical batch, remediation or episode preview without editing code. Use when the Channel Owner requests an independent technical, documentary or re-review check."
---

# independent-review
Read `AGENTS.md`, `prompts/REVIEW.md`, the active batch report, relevant ADRs and the changed diff before judging.

## Hard rules
1. **Strictly read-only:** Never edit production code, ADRs, specs or simulation databases during a review, and never call paid APIs.
2. **Verify, do not trust:** Treat every reported PASS as unverified until backed by inspected logs, recomputed checksums, watched frames or re-run read-only checks.
3. **Separate evidence types:** State clearly what you directly executed or watched versus what you only read from reports or could not verify in your environment.
4. **Preserve scope:** On a remediation re-review, check only the targeted diff and reported findings; report new defects only if introduced by the fix or severely affecting integrity.

## Review modes
- **Technical or remediation audit:** Check ADR compliance, determinism, experiment lock integrity (ADR 0016), adversarial tests, provenance and baseline preservation. Classify defects as `P0` (critical blocker), `P1` (important), `P2` (improvement) or `UNVERIFIED`. On re-review, mark each finding `VERIFIED_FIXED`, `PARTIALLY_FIXED`, `NOT_FIXED` or `UNVERIFIED`, with overall verdict `PASS`, `PASS_WITH_CONDITIONS` or `FAIL`.
- **Pre-TTS episode review:** Evaluate as a first-time viewer (five-second and fifteen-second hooks, clarity, curiosity, twist, ending), inspect actual video frames and thumbnails with exact timestamps (mobile legibility, chart density, overlap), audit the script for natural documentary English and statistical clarity, and check YouTube packaging for accuracy and policy risks without forecasting CTR, retention or monetization. Conclude `READY_FOR_TTS` or `REQUIRES_REVISION`.

## Exit gate
Every finding cites exact file paths and lines or video timestamps, concrete evidence, impact and a proposed fix; report written and execution stopped for the owner's decision.
