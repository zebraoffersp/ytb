# Editorial System V1: evidence report
Date: 2026-12-30. System: **PASS**. Pilot episode: **BLOCKED** (no narration, no human review). VS3 is not complete. ADR 0011 needs review.
No paid or cloud service was called, nothing was rendered or uploaded. TTS characters used: 0 of 5,000.

| Deliverable | Status | Evidence |
|---|---|---|
| AGENTS.md, CLAUDE.md, five documents | PASS | docs/, logs/package.txt |
| Nine new skills, five extended | PASS | skills/ |
| Brief, registry and five more schemas | PASS | spec/editorial, backend/editorial/models.py |
| Originality checker | PASS; limits are judgement, tried on one real and invented episodes only | backend/editorial/originality.py |
| Quality Gate V2 | PASS | backend/editorial/review.py |
| Future-episode consistency and difference | PASS with test episodes; no second real episode exists | production/series.json, episode_registry.json |
| Review of the pilot | PASS (review made); the episode itself is BLOCKED | production/episodes/EP001-resident-083/editorial_review.md, production/quality_reports |
| Commentary with evidence | PASS: 27 factual sentences proven, 2 questions; not approved, not staged | production/episodes/EP001-resident-083/proposal_v2 |
| Tests: 358 backend (340 earlier, 18 new), 7 browser, build | PASS | logs/ |
| Engine, golden hashes, data/vs1, VS1 and VS2 evidence unchanged | PASS | git diff against vs2-approved, logs/vs1_checksums.txt |

The 18 new tests cover every topic of the task: registry validation, duplicates, similarity, evidence mapping, licences, missing contribution, publishing without approval, continuity, blocking gates.
Building the approved VS2 script again gave the same files, byte for byte.

## Found while building
- The first brief of the pilot failed its own evidence check: one statement gave a health value without citing a sentence for it. The brief was corrected.
- The VS2 word filter refused two Vietnamese questions. The sentences were rewritten; the filter was not changed.

## Not built
Heatmap, relationship graph, before/after, analysis view, kinetic typography, sounds per scene, music, YouTube API.

## Risks
1. Similarity limits are not measured. They can miss a repeated story or flag a new one.
2. The checker sees digits and resident numbers, not every claim made in words. A person must read the statements.
3. Works of other people are not searched. The video fingerprint finds the same file only.
4. An approval is a line in a file. It shows changes afterwards but does not prove who wrote it.
5. YouTube's advertiser page was read in part, and synthetic narrators are not mentioned on the disclosure page.
6. The main world ends on day 30. More episodes from one run may soon repeat the same conflict.
