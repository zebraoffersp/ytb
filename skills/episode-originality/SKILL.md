---
name: episode-originality
description: "Compare a new episode with earlier ones and keep the registry true. Use before production and whenever an episode or the registry changes."
---

# episode-originality
Read docs/EPISODE_QUALITY_GATE.md, section Originality.

## Procedure
1. `python -m editorial.review --episode <folder> --register` writes the registry entry, the originality report and the quality report. Do not edit fingerprints by hand.
2. ORIGINALITY_PASS: go on. REVIEW_REQUIRED: read both scripts and explain to the user what is new. EPISODE_REJECTED: change the content or drop the episode.
3. New voice, colours, camera, effects, names or seed never settle a finding.
4. Do not change labels or limits to get a better status. A new label needs a reason in ADR 0011.
5. A score is a hint. Say what was not compared: works of other people, and how similar two videos look.

6. `advisory` (ADR 0014) compares proven claims and stated causes. It changes no verdict; report semantic similarity, causal graph similarity and editorial contribution separately. None of them says anything about monetization.

## Exit gate
Registry check prints no line, and the user has decided every REVIEW_REQUIRED.
