# V1 -> V2 boundary: verified evidence bundle
Paused run export directory/ZIP:
- manifest.json (format genesis-export-v1, run_id, config_hash, engine_version, schema_version, seed, tick range, event head hash, final state hash, files [{path,sha256,bytes}])
- config.json immutable canonical config; initial_state.json canonical tick 0
- events.ndjson exact ordered canonical envelope plus run_id, hashes; no wall timestamps
- ticks.ndjson tick/state_hash/event_head_hash
- final_state.json state at exported tick
- decisions.ndjson optional sanitized replay records; no raw model response or private paths; include_decisions=false is non-replayable hybrid, manifest marks replayable=false
- metrics.ndjson tick summaries; derive from events/states with versioned definition
Manifest excludes itself from file hashes; only relative safe names. Verify every byte, sequence and hash, config and state. Do not mark replay verified unless engine re-execution succeeded.
## Consumer rules (future only; do not implement in V1)
Story Discovery may group related events by actor/target/resource/tick, cite run ID and event seq for each claim. Claim structure {claim_id, assertion, evidence:[{run_id,seq}], classification:"observed"|"inferred"|"fictional_reconstruction", confidence_reason}. Never call a barter ratio "inflation" absent a defined measure. No invented spoken dialogue, emotions or dramatic event presented as observed. Explicitly label fictional re-enactment and simulation, distinguish from real-world research, retain provenance. Examples synthetic, not pilot results.
V1 user manually selects 3 candidate causal chains (e.g. gathering->trade->construction, need->gift->trust, shortage->failed action->new resource movement), if observed. V2 editorial review, V3 video, music, narration, disclosures and platform compliance remain outside V1. Evaluate current YouTube policies before publishing; no guarantee.
