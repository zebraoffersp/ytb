# ADR 0010: VS3, cinematic replay and video production
Status: accepted by the user on 2026-12-30.

## Context
VS2 produced a proven script and storyboard. The user now wants a first complete pilot video of Civilization Zero from run
`eaa37ae7-1815-4443-91d0-c501b6c3867a`. ADR 0006, AGENTS.md and docs/10 excluded audio, image and video, so the scope must change first.

## Decision
1. **Order.** M0, M1, M2, VS1, VS2, **VS3**, M3, M4, M5. VS3 may create pictures, sound and video files on this machine. Upload,
   publishing and monetization stay excluded.
2. **Source.** `backend/cinema/bundle.py` opens the database read-only, verifies the hash chain and exports the stored events as a replay
   bundle. No simulation runs. The renderer reduces the bundle; it contains no rule that chooses an action.
3. **Renderer.** The existing PixiJS 8, in the installed Edge, driven frame by frame (frame i always shows second i / 30). It draws
   2,472 land tiles and 100 residents at 1920x1080 at about 50 frames per second on the graphics card, so no other engine is proposed.
   The card rounded one to six pixels per frame differently between two runs. Final files are therefore drawn on the processor
   (SwiftShader, part of Edge), about 5 frames per second, which repeats exactly. `--draft` uses the card.
4. **Time inside an hour.** A tick stores an order, not minutes. The needs change is shown at 0.02 of the hour and the actions, in stored
   order, from 0.70 to 0.95. Display time T is exactly the committed state after tick T.
5. **Interpolation.** Between two hours a figure glides from its stored tile to the next and arrives when its own event happens. Lying
   down, legs, water and light are animation. None of them changes a number, and none is shown for an event that did not happen.
   A drop flying from one resident to another starts before the stored gift, and arrives when the gift is recorded.
6. **Staging.** `shots_083.py` chooses time, camera and overlays for each approved scene. It is DRAMATIZED as a whole and cannot state a
   fact: numbers come from the replay, sentences and scene text from the approved storyboard.
7. **Look.** Isometric low-poly artwork drawn entirely from code (`art.ts`). Colours and hair follow the resident ID; the five cast members
   have fixed colours. Figures have no face, because the simulation has no emotions. Places on a shared tile, light and size are staging.
   The camera is always isometric, so "straight from above" in the VS2 storyboard becomes a close isometric view.
8. **Disclosure.** "COMPUTER SIMULATION" is visible in every frame.
9. **Voice.** `voice.py` defines a `VoiceProvider` with two adapters (ElevenLabs, and any OpenAI-compatible speech service). Off by
   default; `spec/voice.default.json` has no provider and a budget of 0 characters. The key comes only from an environment variable. No
   local voice model, no imitation of a real person's voice, no voices built into Windows. Without a provider the step is BLOCKED.
   - `spec/voice.pilot.json` holds what the user approved: ElevenLabs, `eleven_multilingual_v2`, at most 5,000 characters and 0.50 USD.
   - Every request is written to a ledger before it is sent and counts against both limits, also when it fails. Nothing is retried by
     itself. A stored original is never requested again; it is kept with voice, model, settings, seed and checksum.
   - Before any text is sent, including the sample, the account must report an active paid plan, enough characters left in the plan
     (so no overage), and an American stock voice without a price of its own. A missing answer blocks. The program cannot buy or change a plan.
   - Only the sentence, model, voice, settings and earlier request IDs are sent. The sample is the opening scene and is used in the full recording.
10. **Timing.** Without a recording, sentence lengths are the ADR 0009 estimate. With one, the cut is rebuilt from the measured lengths, and
   a sentence shown in two subtitles is divided at the measured start of the word. The speaking speed setting may not exceed 1.1.
11. **Verification.** `verify.py` rebuilds the state from the database, not from the bundle, and compares it with what the display objects
    report: every resident and resource tile at all 721 ticks, and the HUD, labels, text and focal resident in every video frame.
12. **Quality gate.** Nine checks with PASS, FAIL or BLOCKED. A check that could not be made is BLOCKED, and the milestone is then not a
    full PASS.
13. **Files.** Videos, the bundle and frames are generated and not stored in Git; their checksums are. New dependencies, build time only:
    `@fontsource/inter` 6.0.1 (font, OFL-1.1) and `@types/node` 24.
14. **Mix.** One gain for the whole narration, to -16 LUFS. The ambience is lowered while the narrator speaks. The gate measures clipping, level,
    drop-outs, place of every sentence and distance to the ambience. Tone, pronunciation and feeling need a human listener and are reported
    as pending, never as passed.
15. **Title.** No pronoun with a gender: the simulation stores none.
16. **Visual Identity V2** (user, 2026-12-31; replaces the drawing style of item 7 for videos made from then on). One continuous meadow with rounded
    floors instead of tiles with edges, soft shore, layered cliffs, one direction of light. Residents outside the cast wear neutral cloth, so
    the cast stands out. Dust, ripples, drops and motes are shown only for a stored MOVE, GATHER, DRINK or EAT; `verify.py` compares every
    sign of GATHER, DRINK and EAT with the database. Stock levels, `level` and all rules above are unchanged. EP001 stays as it was rendered.

## Options not taken
- Another engine (Godot, Unity, Three.js): no need shown.
- Screen recording in real time: timing would depend on the machine and could not be repeated.

## Compatibility impact
None on engine, database, VS1 or VS2. `tools/check_package.py` expects 15 skills. ADR 0006 "Scope limits" and AGENTS.md are narrowed as in item 1.

## Tests
`tests/integration/test_cinema.py`, `frontend/tests/cinema.spec.ts`, and the quality gate in `artifacts/evidence/VS3`.
