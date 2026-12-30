---
name: storytelling
description: "Write narration scripts with proof for every fact and without stock AI phrasing. Use when working on the sentences of an episode manifest or any narration text."
---

# storytelling
Read ADR 0009, docs/EDITORIAL_RULES.md section 4 and the approved brief before writing.

## Procedure
1. Write sentences as templates with checks and build with `python -m story.narrative --manifest <file>` (ADR 0012). The modules story/resident_*.py are frozen. A failed check means the sentence is wrong.
2. Classes: OBSERVED recorded; INFERRED needs an engine rule and names it; DRAMATIZED claims nothing; QUESTION is open or untested, ends with a question mark and cites nothing.
3. The hook raises the central question; the video must answer it, or say that the run cannot.
4. Show cause and consequence only where a rule or a check proves them. Two events after each other are not a cause.
5. No dialogue, motive or emotion of residents. No "little did it know", "in a world where", "but everything changed" or summary of what was just seen.
6. Choose the structure for the story: question and answer, two lives side by side, backwards, one place over time, test of an idea. Do not copy the last episode.
7. Cut every sentence the viewer does not need. Do not fill time.

## Exit gate
Build passes, length fits, and someone has read it aloud. A changed script goes back to the user before pictures or voice.
