# Next tasks (EP002 Visual Identity V2)
The approvals of the final video and of thumbnail 1 refer to the earlier look. They are kept as they were recorded and do not hold for the new files.
1. **Waits for the user:** approval of the new video and of the new thumbnail 1, the seven human scores (`review.json`, `scores.*.human`), and permission to merge. None is ever filled in by an agent.
2. With them: `editorial.review --register`. If it says READY_FOR_THE_USER_TO_PUBLISH, merge `vs4.5` into `main` and push, no force. If the total is below 85, stop and tell the user.
3. **Waits for the user:** names (A or B), `island-biomes-v2` and trails for EP003, see `docs/proposals/EP003_VISUAL_AND_NAMING_PROPOSAL.md`. No code before that.
4. The user uploads by hand and chooses the disclosure setting; the project does not upload.
