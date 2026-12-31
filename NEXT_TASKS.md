# Next tasks (EP002 Visual Identity V2)
On 2027-01-01 the user approved the new video, the new thumbnail 1, the policy checks and the merge into main. The seven scores in that message were left empty.
1. **Waits for the user:** the seven human scores (`review.json`, `scores.*.human`). They are never filled in by an agent.
2. With them: `editorial.review --register`. If it says READY_FOR_THE_USER_TO_PUBLISH, merge `vs4.5` into `main` and push, no force. If the total is below 85, stop and tell the user.
3. After the merge, EP003 (`docs/proposals/EP003_VISUAL_AND_NAMING_PROPOSAL.md`), as the user chose: names of option B (the user approves the list), trails from `MOVE` first, and a proposed ADR for `island-biomes-v2`. No code or run for that map before the ADR is approved.
4. The user uploads by hand and chooses the disclosure setting; the project does not upload.
