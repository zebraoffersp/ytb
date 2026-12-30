# ADR 0008: story discovery criteria
Status: criteria fixed and committed before the experiment runs; full text under user review at the VS2 gate.
The author had already seen M2 results for Abundant, not for Balanced or Scarcity.

## Decision
`backend/story` opens run databases read-only and works on the event view (ADR 0005). No AI is used.

### Beats and causes
A beat is a significant moment taken from one event: need above 75, health decline, incapacitation, recovery, relief, gift, trade that
later mattered, last unit taken or lost, shelter, first contact, bond (mutual trust of 10), community formed.
A cause link exists only with one of these rules, each checked again from raw events by `claims.py`:
need_accumulates, damage_accumulates, gift_requires_need, emergency_policy, sole_source, rest_heals_below_70, last_unit,
trust_accumulates, community_definition.
`sole_source` narrows ADR 0005 item 12: units are interchangeable, but if a holding was zero and exactly one event added units before the
consumption, the consumed unit came from that event. Otherwise nothing is claimed.
Same character, place, time or resource only groups beats; it never creates a cause.

### Casting
Every NPC with at least one beat of weight 3 or more is tried as focal character. Up to four others are added, ranked by the weight of
beats shared with the focal character, then by number of recorded interactions, then ID. Fewer are cast if fewer qualify.

### Chain
The main chain is the causal path with the greatest total beat weight that includes the focal character. Up to 7 beats are shown; the rest
are the focal character's weightiest beats, at most two per type.

### Scores, 0 to 5 each
| Criterion | Measure |
|---|---|
| Surprise | Share of NPCs in the run having the rarest beat type shown: up to 5%, 10%, 20%, 40%, 70% gives 5, 4, 3, 2, 1 |
| Conflict of interest | Last-unit contests lost by or to the focal character inside the cast: 0, 1, 2, 3-4, 5+ gives 0, 2, 3, 4, 5 |
| Consequence | Focal character: still at zero health 5; recovered from zero 4; lowest health below 50, 80, 100 gives 3, 2, 1; joined a community at least 1 |
| Continuity | Longest gap between shown beats: up to 1, 2, 4, 7, 14 days gives 5, 4, 3, 2, 1; 0 with fewer than 3 beats |
| Causal evidence | Links in the main chain, capped at 5 |
| Sequel potential | At the end of the run: someone in the cast is down while another is active 2; someone below full health 1; focal bond of 10 or more 1; focal in a community 1 |

### Qualification
Total of at least 15 of 30, causal evidence at least 3, consequence at least 2, and at least two characters with a recorded interaction.
The best three qualified candidates are presented, at most one per run. If none qualifies the verdict is STORY_POTENTIAL_FAIL.
The thresholds are judgement, not a validated measure of audience interest.

### Language
A failed trade or gather is never called betrayal or hostility. Only a rejection for negative trust would count as social conflict, and
current rules cannot produce it. No motive, emotion or speech is stated.

## Changes after seeing results
Criteria and thresholds stay as committed. A defect fix that changes results must be listed in the report.
