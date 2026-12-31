# Next tasks (EP002 final)
The user approved the final video, the policy checks and the merge into main on 2026-12-31. The seven scores in that message were left empty.
1. **Waits for the user:** the seven human scores (`review.json`, `scores.*.human`). They are never filled in by an agent.
2. With them: `editorial.review --register`. If it says READY_FOR_THE_USER_TO_PUBLISH, merge `vs4.5` into `main` and push, no force. If the total is below 85, stop and tell the user.
3. The user uploads by hand and chooses the disclosure setting; the project does not upload.
