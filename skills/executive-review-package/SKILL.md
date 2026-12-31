---
name: executive-review-package
description: "Assemble a single human-friendly review page and decision pack for the Channel Owner. Use whenever an episode candidate or major milestone is ready for owner sign-off."
---

# executive-review-package
Read `docs/EDITORIAL_RULES.md`, `docs/EPISODE_QUALITY_GATE.md` (ADR 0011) and `skills/youtube-packaging` before building the package.

## Goal
Let the Channel Owner evaluate a candidate episode or milestone in minutes without reading source code, JSON schemas or raw test logs.

## Deliverables
1. **Self-contained review page (`HUMAN_REVIEW.html`):** Embed the compressed 720p preview video, synced local-language subtitles, clickable scene timestamps, side-by-side title and thumbnail candidates, plain-language gate results (`PASS` vs `BLOCKED`), exact estimated voice/API cost, and a short numbered list of open decisions.
2. **Structured decision ledger (`decisions.json`):** Record each decision item and its status. Leave every owner decision pending until the owner explicitly answers.
3. **One-page executive summary (`FINAL_BATCH_REPORT.md`):** Summarize deliverables, gate status, regression results, known weaknesses and the exact choices needed next.

## Framing rules
- Present concrete options with brief trade-offs and one clear recommendation, while keeping final choice with the owner.
- Explicitly call out checks only a human can perform: watching on a phone screen, listening on speakers and headphones, judging story pacing, and setting YouTube's synthetic-content disclosure.
- Never claim retention, CTR or monetization outcomes, and never hide a BLOCKED or unverified check.

## Exit gate
The review page renders cleanly in desktop and mobile viewports, every embedded preview and thumbnail loads locally, zero human approvals are pre-filled, and all owner choices sit in one place.
