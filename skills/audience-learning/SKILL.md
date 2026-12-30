---
name: audience-learning
description: "Store real YouTube Studio numbers and turn them into careful suggestions. Use only when a published video has data."
---

# audience-learning
Schema: spec/editorial/audience_data.schema.json; empty form: production/episode_templates/audience_data.json.

## Procedure
1. A person exports the data. Keep the export unchanged and name it in `source_file`, with the period. No YouTube API in this milestone.
2. Leave unknown numbers empty. Never estimate, fill in or invent one.
3. Compare the retention curve with scene times from cut.json: where do viewers leave or return?
4. Suggest one change at a time for hook, pictures, pace, narration or topic, and say how sure it is. A few videos prove little.
5. Data may change how a true story is told, never what happened.

## State
No channel data exists. The structure is ready and unused. **Not built:** anything that reads or draws the data.
