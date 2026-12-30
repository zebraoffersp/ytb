PRAGMA foreign_keys=ON;
PRAGMA journal_mode=WAL;
CREATE TABLE schema_migrations(version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL);
INSERT INTO schema_migrations VALUES(1, strftime('%Y-%m-%dT%H:%M:%SZ','now'));
CREATE TABLE runs(
 id TEXT PRIMARY KEY, config_json TEXT NOT NULL CHECK(json_valid(config_json)),
 config_hash TEXT NOT NULL CHECK(length(config_hash)=64),
 engine_version TEXT NOT NULL, schema_version INTEGER NOT NULL CHECK(schema_version=1),
 status TEXT NOT NULL CHECK(status IN ('paused','running','failed')),
 speed INTEGER NOT NULL DEFAULT 1 CHECK(speed IN (1,5,20,100)), last_tick INTEGER NOT NULL DEFAULT 0 CHECK(last_tick>=0),
 last_seq INTEGER NOT NULL DEFAULT 0 CHECK(last_seq>=0),
 state_hash TEXT NOT NULL CHECK(length(state_hash)=64), event_head_hash TEXT NOT NULL CHECK(length(event_head_hash)=64),
 error_code TEXT, created_at TEXT NOT NULL
);
CREATE TABLE ticks(
 run_id TEXT NOT NULL REFERENCES runs(id), tick INTEGER NOT NULL CHECK(tick>=0),
 state_hash TEXT NOT NULL CHECK(length(state_hash)=64),
 event_head_hash TEXT NOT NULL CHECK(length(event_head_hash)=64),
 last_seq INTEGER NOT NULL CHECK(last_seq>=0),
 metrics_json TEXT NOT NULL CHECK(json_valid(metrics_json)),
 PRIMARY KEY(run_id,tick)
);
CREATE TABLE events(
 run_id TEXT NOT NULL, seq INTEGER NOT NULL CHECK(seq>0), tick INTEGER NOT NULL CHECK(tick>0),
 schema_version INTEGER NOT NULL CHECK(schema_version=1), kind TEXT NOT NULL,
 actor_id TEXT, target_id TEXT, payload_json TEXT NOT NULL CHECK(json_valid(payload_json)),
 prev_hash TEXT NOT NULL CHECK(length(prev_hash)=64), event_hash TEXT NOT NULL CHECK(length(event_hash)=64),
 PRIMARY KEY(run_id,seq), FOREIGN KEY(run_id,tick) REFERENCES ticks(run_id,tick)
);
CREATE INDEX events_run_tick ON events(run_id,tick,seq);
CREATE INDEX events_run_kind ON events(run_id,kind,seq);
CREATE TABLE checkpoints(
 run_id TEXT NOT NULL,tick INTEGER NOT NULL, state_json TEXT NOT NULL CHECK(json_valid(state_json)),
 state_hash TEXT NOT NULL CHECK(length(state_hash)=64),
 PRIMARY KEY(run_id,tick), FOREIGN KEY(run_id,tick) REFERENCES ticks(run_id,tick)
);
CREATE TABLE decisions(
 run_id TEXT NOT NULL,tick INTEGER NOT NULL,actor_id TEXT NOT NULL,
 input_digest TEXT NOT NULL CHECK(length(input_digest)=64),
 candidate_digest TEXT NOT NULL CHECK(length(candidate_digest)=64),
 status TEXT NOT NULL CHECK(status IN ('selected','invalid','timeout','offline','budget','error')),
 selected_id TEXT, chosen_json TEXT NOT NULL CHECK(json_valid(chosen_json)),
 fallback_json TEXT NOT NULL CHECK(json_valid(fallback_json)), model_config_digest TEXT NOT NULL CHECK(length(model_config_digest)=64),
 diagnostics_json TEXT CHECK(diagnostics_json IS NULL OR json_valid(diagnostics_json)),
 PRIMARY KEY(run_id,tick,actor_id), FOREIGN KEY(run_id,tick) REFERENCES ticks(run_id,tick)
);
CREATE TABLE commands(
 run_id TEXT NOT NULL REFERENCES runs(id), endpoint TEXT NOT NULL, command_id TEXT NOT NULL,
 body_hash TEXT NOT NULL CHECK(length(body_hash)=64), status TEXT NOT NULL CHECK(status IN ('pending','done','interrupted','failed')),
 ticks_completed INTEGER NOT NULL DEFAULT 0 CHECK(ticks_completed>=0),
 result_json TEXT CHECK(result_json IS NULL OR json_valid(result_json)),
 PRIMARY KEY(run_id,endpoint,command_id)
);
CREATE TABLE exports(
 run_id TEXT NOT NULL REFERENCES runs(id), id TEXT NOT NULL, tick INTEGER NOT NULL,
 relative_path TEXT NOT NULL, manifest_json TEXT NOT NULL CHECK(json_valid(manifest_json)),
 PRIMARY KEY(run_id,id), FOREIGN KEY(run_id,tick) REFERENCES ticks(run_id,tick)
);
