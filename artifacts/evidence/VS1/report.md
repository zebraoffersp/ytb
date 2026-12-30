# VS1 evidence report
Milestone: VS1. Date: 2026-12-30. Overall: **PASS**, awaiting user approval. Story verdict: **STORY_POTENTIAL_PASS** (16 of 918 candidates qualify).
Engine `0.3.0-vs1`. Criteria and scenario parameters: commit `36ef7fc`, made before any experiment run. Export and tests: commit `fc9b919`.
No AI code or calls, no dashboard work, no video, no dialogue. ADR 0005, 0006 (details) and 0008 need review.

## Gates
| Gate | Status | Evidence |
|---|---|---|
| Phase A: 18 runs, 3 scenarios x 30 and 100 NPCs x seeds 42, 7, 2026, 720 ticks each | PASS | export/scenario_comparison.json |
| Replay: chain, state rebuilt from events, re-execution from tick 0, for all 18 | PASS | export/replay_verification.json |
| Abundant unchanged: 6 runs equal the M2 final state and event head | PASS | logs/audit.log, ../M2/hashes.json |
| Phase B: behaviour and failure analysis | PASS | export/scenario_report.md |
| Phase C: read-only story engine; database SHA256 equal before and after analysis | PASS | export/replay_verification.json, pytest_story.xml |
| Phase D: 608 claims rechecked against stored events | PASS | export/evidence_table.json |
| Second check with plain SQL, without the story code: 786 evidence items, 7137 relationship changes, 17377 profile moments | PASS | audit.py, logs/audit.log |
| Export repeated from `fc9b919`: all 8 files byte-identical | PASS | results_tests.json, logs/reexport.log |
| Full suite | PASS, 307 of 307 collected tests (164+13+15+10+10+20+21+54) | pytest_*.xml |
| M2 suite on the M2 code itself (tag `m2-approved`) | PASS, 276 tests | logs/m2_*.log |
| Package, schema, frontend build and Edge smoke | PASS | logs/ |
| T14-T19, T21, T22, benchmarks | NOT_RUN | later milestones |

## Runs
| Run | run_id | Events | Final state |
|---|---|---|---|
| abundant-p30-s42 | `7039a437-9c30-4408-a96c-ff225a36e094` | 40940 | `e74aa6ed3588f0e8` |
| abundant-p30-s7 | `446c5c70-61eb-4ee5-b2ed-33a012cbad2e` | 41475 | `84261a9b4c29a63f` |
| abundant-p30-s2026 | `e02c1e33-2ea3-4bf3-986f-b838015ad713` | 40476 | `a1ba611db308e324` |
| abundant-p100-s42 | `9526b6e8-4935-4678-aebb-df6005ac8f8f` | 109893 | `9619150aed85f376` |
| abundant-p100-s7 | `58bb66a2-af42-474f-89c0-f2e5fdbd3534` | 106807 | `5e00c65c5dcf6458` |
| abundant-p100-s2026 | `9c85ee84-f923-4bb0-850e-dd3511275b24` | 106618 | `f7372af0be948da4` |
| balanced-p30-s42 | `bed8ad40-996a-434e-a3e0-81096133a0d5` | 40212 | `6826e4b00af81916` |
| balanced-p30-s7 | `6f33ac1c-6b01-434a-bd59-f927a3e10c72` | 41167 | `1edce2fe6f24660a` |
| balanced-p30-s2026 | `335ac31e-b96a-4b97-8126-501ace84e63c` | 40852 | `ef1512ab65df9754` |
| balanced-p100-s42 | `e5a41d5b-b15c-459e-bd93-b85376938bda` | 107634 | `23d4bdef6819d810` |
| balanced-p100-s7 | `54fb6916-aecc-497b-8c48-cbcdf1c678a7` | 110945 | `0136967e3dc5837d` |
| balanced-p100-s2026 | `eaa37ae7-1815-4443-91d0-c501b6c3867a` | 109756 | `edccd107bb16a231` |
| scarcity-p30-s42 | `84e9d2d7-dc21-49a1-805c-7ebe25599d04` | 37716 | `e45f3fc3996d926a` |
| scarcity-p30-s7 | `9afed580-8795-453e-86de-2dff49d5af24` | 38619 | `7a1e96e294ffed11` |
| scarcity-p30-s2026 | `b010ceec-804f-4fd1-ab25-e778a728a39b` | 38128 | `bd60820f33e8d9bf` |
| scarcity-p100-s42 | `9bcd2402-4c89-41d5-8862-46abd745e03f` | 98336 | `604811d66ceec56e` |
| scarcity-p100-s7 | `d290fcf8-d741-4464-bccc-87580218fa83` | 98965 | `be4c81e2edf2e0be` |
| scarcity-p100-s2026 | `22fc0c4d-3dcf-4a6f-8877-f51f0493e475` | 98321 | `d5f615376c459abe` |

All results per run, including the runs without any usable story, are in export/scenario_report.md. Full hashes are in scenario_comparison.json.

## Findings
- Abundant: nobody lost health in any run, no gifts, no qualified candidate.
- Balanced is harsher than its nominal supply of about 1.5 times need: 43 to 53% of NPCs end at zero health at 30 and 45 to 51% at 100.
- Scarcity: 64 to 90% end at zero health.
- Hardship did not create more social life. Talks and trades fell, repeated decisions rose from 6-13% to 32-75%, and communities exist at the end of a run only in Abundant.
- Gifts appear only under hardship (0 in Abundant, 0 to 71 per run elsewhere).
- Total shortage alone does not explain the collapses. In every Balanced and Scarcity run food and water remained on the map at tick 720 (logs/audit.log). Travel and the decision rules are possible reasons; this was not measured further.
- No rejection for negative trust occurred. No social conflict, betrayal or hostility exists in these data. Failed gathers are competition for a resource; failed trades are duplicate or outdated intents.

## Story candidates
The verdict follows the thresholds fixed in ADR 0008. It does not say that an audience will be interested.
- Causal chains are short: 3 links in the best candidates and nowhere longer in 18 runs. The minimum was 3.
- All three have the same pattern: need, gift, relief, partial recovery, collapse. All three focal characters are at zero health at the end.
- "Conflict of interest" counts contests for the last unit of a resource, not hostility.
- npc-083 in candidates 1 and 2 are two different worlds; the shared ID is coincidence.

## Defects fixed after the runs
Criteria, scores, scenario parameters and run databases were not changed by either fix.
1. `dd02e83`: the first export stopped with `KeyError: 'tick'` while drawing a table of the Markdown report. Display only; a test was added.
2. `6aa15e6` (test corrected in `fc9b919`): only the three highest scores per run were exported, qualified or not. 13 of the 16 qualified
   candidates were missing and could have been skipped when choosing the best three, against ADR 0008. All qualified candidates are now
   exported and their claims checked (62 candidates instead of 49, 608 claims instead of 463). Verdict, best three, both Markdown reports,
   scenario_comparison.json and replay_verification.json are identical before and after. Commit `6aa15e6` itself contains one failing test,
   because its setup was wrong.

## Known issues
1. Claims cite random run IDs, so `data/vs1` (1.2 GB, git-ignored) must be kept. Repeating the experiment gives equal hashes but new run IDs.
2. `sole_source` is conservative: a consumed unit is linked to a gift only when no other source is possible. Some real links are not claimed.
3. Scenario supply figures are upper bounds; full tiles do not regenerate.
4. Results at 30 and 100 NPCs differ in density too, so they are not a pure effect of population.
5. The author had seen M2 results for Abundant before fixing the criteria, not those of Balanced or Scarcity.
6. character_profiles.json is 7.3 MB and relationship_timeline.json 2.5 MB.
7. One httpx deprecation warning in the unit tests; no effect on results.
