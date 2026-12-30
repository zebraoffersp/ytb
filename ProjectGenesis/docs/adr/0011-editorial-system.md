# ADR 0011: editorial system V1
Status: approved in full by the user on 2026-12-30, with the first addition. The second and third additions were written afterwards and are not approved yet.

## Context
The project can make a video from a verified run. That alone does not make an episode worth watching, and a series of near-identical episodes would be poor work and a policy risk.
The user gave editorial rules and a task for a registry, an originality check, a second quality gate and new skills.

## Decision
1. **Rules.** docs/EDITORIAL_RULES.md holds the user's text. Four more documents cover gate, YouTube, identity and continuity.
2. **Skills.** Nine new ones; voice-direction and episode-quality-gate are extended instead of duplicated, and three others point to them.
3. **Records.** `production/` holds registry, series file, briefs, assets, compliance, reviews and reports. Models in `backend/editorial/models.py` are the source; spec/editorial/*.schema.json is written from them.
4. **Brief first.** No brief, no proven contribution, no episode: EPISODE_NOT_READY.
5. **QUESTION** joins the claim classes. It claims nothing, cites nothing and must be asked as a question. Script checks of ADR 0009 stay as they are.
6. **Proof of a brief.** Statements cite sentences that were already proven against the database, or a figure in a stored result file, which is read again.
7. **Originality.** Names and numbers are removed before comparing; the order of events is read from the proofs. A retold story without new contribution is rejected, and nobody can approve that away.
   Limits and labels are judgement. The first episode needs a person, because there is nothing to compare with.
8. **Gate V2.** Seven hard gates and points. The nine technical checks of ADR 0010 are one of the hard gates. The five gates the user named are kept; technical and continuity are added.
9. **People decide.** Approvals carry the checksum of what was approved. AI points are separate advice; retention gets none.
10. **Analysis in scripts.** Two proofs are added to `story/proof.py`: `nearest_not_fullest`, and `figure`, which reads a count of the same run from the VS2 diagnosis. Building the approved VS2 script again gives the same files, byte for byte.
11. **Audience data.** Only a structure. Numbers need a stored export. No YouTube API.
12. **Publishing** stays manual. There is no upload code. The registry refuses APPROVED and PUBLISHED without a passed gate; it cannot stop a person from uploading.

## Not built here
Heatmap, relationship graph, before/after view, analysis view, kinetic typography, action sounds, planned silence, music. They wait for an approved script (skills/evidence-visualization, skills/sound-design).

## Addition of 2026-12-30: Pilot V2
The user chose the proposed direction and ordered seven kinds of pictures. Built: spring heatmap, walked route, stock gauge, spotlight, collapse map, value panel, and the comparison of two springs.
They exist only in cuts that ask for them, report through `Stage.probe`, and are compared with the database in `verify.py`. The first pilot keeps its script, staging, pictures and evidence.
Seven new proofs in `story/proof.py` support the new sentences. The originality thresholds are unchanged; three new proof names were given to existing or new event labels.
Still not built: relationship graph, before/after view, kinetic typography, action sounds, planned silence, music.

## Second addition of 2026-12-30: final production of EP001
Pilot V2 was approved; small changes of style were made and proven again.
1. **Lock.** `script_lock.json` holds the checksums of the final script. `cinema.voice` refuses any other storyboard, so the old script can not be recorded by mistake.
2. **Revisions.** The registry names V1 (baseline) and V2 (release candidate) as two revisions of EP001. Exactly one is the candidate, and its text must be the registered one. Thresholds are unchanged.
3. **HUD for phones.** A staging with `HUD = "large"` gets bigger blocks, labels and subtitles. In the collapse map the panel takes the corner of the resident's values.
4. **Sound.** `cinema/sound.py` computes three sounds (drain, gift, fall) tied to stored events, and planned quiet. Kind, event and moment are checked. No music, footsteps or transition sounds.
5. **Narrator.** Default voices of ElevenLabs end on 2026-12-31, so voices of category `premade` are refused. A public library voice may be used by its ID without changing the account.
6. **Pauses.** Planned pauses shrink to no less than 60% when a recording is long; the voice is not sped up to fit.

## Third addition of 2026-12-30: visual polish of EP001
Ordered by the user after the technical approval. Script, recording, events and sounds are the same; `shots_083_v2` and its video stay as the baseline.
1. **Moments by word.** Staging may name a spoken word, `(sentence, "words")`. The moment comes from the letter times of the recording. Values of a panel appear one by one with `rows`.
2. **Contextual HUD.** `HUD = "contextual"` draws only what a scene lists in `show` and `status`. `vitals` and `big` write health and water in large type. The simulation notice is always there.
3. **Labels.** Name labels move aside for each other. The first check also rejects any frame in which two blocks of text cover each other.
4. **Closing card.** `OUTRO` adds a few silent seconds with the name of the series. It makes no claim about the run.

## Compatibility impact
None on engine, database, golden hashes, VS1, VS2 or VS3 evidence. `story.narrative` gains `--script`. tools/check_package.py expects 15 documents and 24 skills. No new dependency.

## Tests
`tests/integration/test_editorial.py` and the full suite.
