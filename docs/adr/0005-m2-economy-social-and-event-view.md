# ADR 0005: M2 economy, social rules, persistence and the event view
Status: scope accepted by the user on 2026-12-30; remaining details under review at the VS1 gate. Engine version `0.2.0-m2`. M1 stays available at Git tag `m1-approved`.

## Context
M2 adds BUILD_SHELTER, TRADE, GIFT, TALK, trust, memory and SQLite storage. docs/03 leaves details open that change hashes. The user also
asked that every event offer: ID, tick, actor, target, action, location, before/after state, resource changes, relationship changes and
grounded references to related events. Resource parameters are unchanged from M1.

## Decision: rules
1. Neighbour means Manhattan distance 0 or 1. Trade, gift and talk need trust >= 0 in both directions (missing = 0).
2. Trade: the giver of each resource must hold a surplus and the receiver must be below its reserve, as in docs/03, checked for both
   resources when intents are chosen and again at resolution.
3. An incapacitated NPC can receive a gift or be a trade partner, because the target acts passively. TALK needs an active target; this is
   the reading of "compatible neighbor".
4. Rejection reasons: INVALID_TARGET (missing, self, too far, inactive for TALK, malformed), TRUST, INSUFFICIENT_RESOURCE (holds none),
   RESERVE (holds some but no surplus), CONFLICT (the other side no longer needs it), INVENTORY_CAP, ENERGY, SHELTER_EXISTS.
5. Trust changes are applied after all actions, in action order, then daily decay, then memory. An event is written only if trust changed.
6. Memory refers to the most specific event (trade_completed, gift_completed, shelter_built, otherwise the action event). Both partners
   remember a trade, gift or talk; only the actor remembers a rejection. `memory_changed` lists records that were kept or dropped by the
   tick; a record dropped in the tick that created it is not listed.
7. Shelters may stand on any land tile, including resource tiles. The rest bonus applies only on the owner's shelter tile.

## Decision: persistence
8. One transaction per tick. An operating system lock on `<db>.lock` admits one writing process; the run update also checks the previous
   tick and hash.
9. `verify` first checks stored data without engine rules (chain, sequence, checkpoints, state rebuilt from events), then re-executes from
   tick 0. `replay` does the re-execution alone. `resume` checks the chain and re-executes from the last checkpoint. Nothing is repaired.
10. A run can only be resumed or replayed by the engine version that created it.

## Decision: event view
11. Stored payloads keep the spec/PAYLOADS.md contract. The requested fields are produced by a read-only view (`genesis.cli events`) that
    rebuilds state from the events. Storing full before/after snapshots in every event would multiply database size for data that is
    already implied. The event ID is `<run_id>:<seq>`.
12. `related_events` names its basis and is filled only from: `action_seq`, `cause_seq`, memory sources, and, for a gather rejected as
    CONFLICT, the gathers that took from the same tile earlier in the same tick. Nothing is inferred from proximity in time or place.
    Units of a resource are interchangeable, so the view never claims which gathered unit was later eaten, traded or built with.
13. Dedicated events repeat the values of their action and set `duplicates_seq`, so totals count only events where it is null.

## Compatibility impact
New engine version and golden hashes. Tick 0 is unchanged from M1. spec/schema.sql, PAYLOADS.md and state.schema.json are unchanged.

## Tests
T06-T13, T20, T23, plus the M0 and M1 tests.
