---
name: editorial-direction
description: "Decide whether a story deserves an episode and write its brief. Use before any script, storyboard or production work."
---

# editorial-direction
Read docs/EDITORIAL_RULES.md sections 1 to 5, docs/CHANNEL_IDENTITY.md and production/episode_registry.json first.

## Procedure
1. Start from the question a viewer would ask, not from the data or a drama score.
2. Look at the evidence before writing a hook. If the answer is not in the run, the question changes, not the run.
3. Copy production/episode_templates/episode_brief.json to `production/episodes/EPnnn-name/` and fill every field. One to five focal residents.
4. Name at least one contribution that carries proof: a mechanism, a decision, a comparison, a community, a tested hypothesis or a new perspective. A general remark or a question to the audience is not one.
5. State the difference from earlier episodes in content, not in names, seed, colours or camera.
6. Run `python -m editorial.review --episode <folder> --register`. `EPISODE_NOT_READY` means stop. New data alone is no reason to go on.
7. If the question needs runs that do not exist, stop here and use skills/experiment-design first.

## Exit gate
Evidence gate PASS, and the user has approved brief, hook and editorial value.
