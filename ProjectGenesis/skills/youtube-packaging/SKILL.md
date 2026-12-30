---
name: youtube-packaging
description: "Write title, thumbnail, description, chapters and pinned comment for a finished episode. Use when a video is approved or nearly so, before a person publishes it by hand."
---

# youtube-packaging
Read docs/YOUTUBE_COMPLIANCE.md (rules, sources and the day they were read) and docs/CHANNEL_IDENTITY.md. skills/youtube-compliance judges policy and rights; this skill writes the texts around the video.

## Procedure
1. **Title.** Offer three to five candidates in `titles` of the episode manifest. Each is a question or contrast that the video answers. For each, name the event or stored figure that makes it true and the scene that keeps the promise. Residents are never called AI, and a result of several worlds is never told as one world's story.
2. **Thumbnail.** One subject, at most four words, one moment that exists in the run. Its claims are in `thumbnail` of the episode manifest and are compared with the database. Look at it at 160 pixels wide and on a phone: subject and words must still be clear, and nothing important lies in the lower right corner, where players may put the length.
3. **Description.** First two lines: what the viewer will see, without giving a false promise. Then: the simulation notice, what the numbers cover (run, seeds), how the narrator was made, credits and licences from assets.json. Different for every episode.
4. **Chapters**, only if they help and the video allows it under the rules in the policy document. Take the times from the scene starts in the final cut.json, never from the plan; the first is 00:00. A title of a chapter must not give away the turning point.
5. **Simulation disclosure.** "COMPUTER SIMULATION" stays in every frame, and the description says so in words. The answer to YouTube's question about altered or AI content is the user's; give the policy text and a recommendation.
6. **Synthetic narrator.** Say in the description that the narration is a synthetic voice, whether or not a rule asks for it.
7. **Pinned comment.** One real question or one correction, true to the evidence. No request for engagement in exchange for something, no claim that is missing in the video.
8. **Evidence.** Keep a table: every fact in title, thumbnail, description, chapters and comment, with the event, figure or file that proves it. A fact without a row is removed.

## Policy
Open the official pages again when the last reading is older than docs/YOUTUBE_COMPLIANCE.md allows, and before publishing. Record address and day there. Quote only what a page says; if it is silent, write "not mentioned". Never promise monetization, reach or acceptance.

## State
Title candidates and thumbnail claims are checked by the manifest and the gate. **Not built:** a tool or schema for description, chapters and pinned comment; they are plain text checked by a person. Uploading does not exist, on purpose.

## Exit gate
Evidence table complete, policy gate PASS, and the user has approved title, thumbnail and all texts. The user publishes by hand. Changing a published title or thumbnail is a new approval.
