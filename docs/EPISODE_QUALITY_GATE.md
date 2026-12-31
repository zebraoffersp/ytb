# Episode Quality Gate V2
Added on top of the nine technical checks of ADR 0010, which stay in force. Run:
`python -m editorial.review --episode production/episodes/<folder> [--register]`. Exit code 0 only when nothing blocks.

## Order
1. **Brief.** `episode_brief.json` (spec/editorial/episode_brief.schema.json) before script work. A missing field, or a factual statement without proof: `EPISODE_NOT_READY`.
2. **Hard gates.** Each is PASS, FAIL or BLOCKED. BLOCKED is not PASS. No score outweighs a hard gate.
3. **Scores.** Human total of at least 85 of 100.

| Hard gate | PASS needs |
|---|---|
| Evidence | Every OBSERVED or INFERRED statement cites proven sentences of the storyboard or stored figures; the class matches; digits and residents named in it occur in the proof |
| Technical | The nine checks pass, for this storyboard and for this video file |
| Copyright | Every asset has origin, licence and a readable licence source; commercial use is "yes" for all |
| Originality | ORIGINALITY_PASS, or REVIEW_REQUIRED accepted by a person. EPISODE_REJECTED cannot be accepted |
| Policy | Seven YouTube items PASS with sources, read at most 30 days ago |
| Series continuity | Registered world, one main world, same colours, database and narrator; another world is announced to viewers |
| Human approval | Eight decisions: brief, hook, editorial value, script, storyboard, final video, title and thumbnail, rights and policy |

An approval stores the checksum of what was approved. If the file changes later, the approval no longer counts.

An episode of several runs uses version 2 of brief, registry and series (ADR 0015). Each factual statement then names its worlds or its group of runs, and the evidence gate also asks:
do its sentences prove something about exactly these worlds, is every resident proven in each world named, and was an aggregate worked out from exactly the runs, rules and files of its group.

## Points
| Criterion | Max |
|---|---|
| Originality | 20 |
| Story | 20 |
| Editorial value | 15 |
| Visual storytelling | 15 |
| Voice and sound | 15 |
| Audience retention | 10 |
| Series continuity | 5 |

AI points are advice, shown apart, and never added to human points. An AI gives no points for retention: without viewers there is nothing to judge.
A person who scores retention gives an opinion, not a forecast.

## Originality
Four similarities are computed: narration without names and numbers, order of events read from the proofs, shared events, and the editorial contribution.
Labels for conflict, cause, turning point and outcome are compared as well. The limits (0.35 review, 0.8 reject) are judgement, not measured. The first episode is REVIEW_REQUIRED, because there is
nothing to compare with. Works of other people are not searched. The video fingerprint recognises the same file only.

## What the gate cannot judge
Whether a contribution is interesting, whether a statement in words (not digits) says more than its proof, taste, pronunciation, and what YouTube or viewers will do.
