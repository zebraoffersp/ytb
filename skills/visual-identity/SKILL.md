---
name: visual-identity
description: "Keep the original look of Civilization Zero consistent: map, residents, colours, HUD and charts. Use when working on art.ts, hud.ts or thumbnails."
---

# visual-identity
Read ADR 0010 items 5 to 8 before editing. Sources of truth: production/series.json for the series, the episode manifest for its cast, `art.ts` and `hud.ts` for drawing. Do not copy their values into rules or scripts.

## Rules
1. Draw everything from code in `art.ts`. No asset from a game, a channel or an image model. List anything external, with its licence, in the asset manifest.
2. Looks follow the resident ID through `pick`. Known residents have fixed colours in `cast_colours` of production/series.json; the renderer reads them there. A new focal resident gets `colour` in the manifest, and enters series.json when the episode is approved. The loader and the gate refuse a different colour for a known resident and one colour for two residents.
3. Never recolour an ID between scenes or worlds, and keep cast colours off houses and terrain.
4. No faces, tears, gestures or gender cues. The simulation has no emotions, gender or age. Zero health is a lying figure, never blood, graves or fading away.
5. A tile looks the way its stock is: empty basin, bare furrows, stumps and pebbles mean zero. `level` in `art.ts` and `verify.py` must agree.
6. Needs keep the colours of `FIELD` in `hud.ts`, always with name and number. Run the palette validator after a change.
7. Charts use replay values only, one axis from 0 to 100, days on the horizontal axis.
8. Font: Inter (OFL). Keep text clear of the followed resident, the subtitles and the timeline.
9. New episodes use the contextual HUD (`"hud": "contextual"`): a scene shows only the blocks its sentences need, and a value appears with the word that states it.

10. The look is Visual Identity V2 (ADR 0010 item 16): seamless ground, neutral cloth for everybody outside the cast, one light. An effect beside a resident needs its stored event, and `check_signs` in verify.py must find it.
11. Charts about many islands stand on the neutral ground of `study.ts`, with the scope as their title. Text in them is at least 36 px of 1080, so that it survives a phone.

## Exit gate
Look at stills from every scene at full size: nothing hides a named resident, no text overlaps, zoomed-out figures stay visible.
