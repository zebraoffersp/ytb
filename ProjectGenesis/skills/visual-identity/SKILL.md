---
name: visual-identity
description: "Keep the original look of Civilization Zero consistent: map, residents, colours, HUD and charts. Use when working on art.ts, hud.ts or thumbnails."
---

# visual-identity
Read ADR 0010 items 5 to 8 before editing.

## Rules
1. Draw everything from code in `art.ts`. No asset from a game, a channel or an image model. List anything external, with its licence, in the asset manifest.
2. Looks follow the resident ID through `pick`. The cast has fixed colours: 083 orange, 030 teal, 097 violet, 060 yellow, 086 pink. Never recolour an ID between scenes, and keep cast colours off houses and terrain.
3. No faces, tears, gestures or gender cues. The simulation has no emotions, gender or age. Zero health is a lying figure, never blood, graves or fading away.
4. A tile looks the way its stock is: empty basin, bare furrows, stumps and pebbles mean zero. `level` in art.ts and verify.py must agree.
5. Health green #199e70, hunger amber #c98500, thirst blue #3987e5 on panel #101820, always with name and number. Run the palette validator after a change.
6. Charts use replay values only, one axis from 0 to 100, days on the horizontal axis.
7. Font: Inter (OFL). Keep text clear of the hero, the subtitles and the timeline.

8. Colours of known residents are also in production/series.json; the gate compares both.
9. New episodes use `HUD = "contextual"`: a scene shows only the blocks its sentences need, and a value appears with the word that states it.

## Exit gate
Look at stills from every scene at full size: nothing hides a named resident, no text overlaps, zoomed-out figures stay visible.
