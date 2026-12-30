# ADR 0009: narration proof and storyboard format
Status: VS2 was approved by the user on 2026-12-30; the full text of this ADR is under review at the VS3 gate. No engine, database, VS1 criteria or VS1 result is changed.

## Context
VS2 turns one VS1 candidate into a narration script and a storyboard. ADR 0006 requires every factual sentence to be traceable. A list of
event numbers beside a sentence is not enough: the sentence itself must be tested against the events.

## Decision
1. Sentences are templates with named slots, in English and Vietnamese (`story/resident_083.py`). No AI writes text.
2. Every sentence lists checks (`story/proof.py`) that run against the stored events. One failed check stops the build.
3. A number or resident name may appear only through a slot filled by a check. The build rejects digits and number words typed into a
   template, and an unused proven number. The short name 083 is the only exception. Both languages use the same slots.
4. Classes: OBSERVED uses only recorded values, including sums and comparisons of them. INFERRED is used exactly when an engine rule is
   needed, and names that rule. DRAMATIZED makes no factual claim and has no evidence. All visual and camera directions are DRAMATIZED
   staging; positions named in them must occur in the events of the scene.
5. New inference rules, used only for narration. They do not enter VS1 scoring:
   - `nearest_stocked_goal`: the goal of a MOVE is recomputed on the state in which the NPC decided.
   - `goal_emptied`: the NPC changed its goal because the old tile was empty. The decision function is run twice on the recorded state. As
     recorded, it must give the recorded action; with one unit put back on the old tile, in memory only, it must choose that tile.
   - `incapacitated_actions` and `rest_heals_below_70` restate engine rules and check the cited events against them.
6. Words for death, rescue, theft, betrayal, hostility, emotion, motive and speech are rejected in both languages. The list helps review;
   it cannot recognise every wording.
7. Length is estimated at 145 spoken words per minute plus one second per scene. An ID such as 083 counts as three words.

## Scope limits
Everything comes from one run. Scenes follow time order, except the opening, which shows an event that scene 10 returns to.
No audio, image or video is produced.

## Compatibility impact
None. `backend/story` gains `proof.py`, `narrative.py`, `resident_083.py` and `diagnosis.py`; all open databases read-only.

## Tests
`tests/integration/test_narrative.py`. The build on the real run is recorded in `artifacts/evidence/VS2`.
