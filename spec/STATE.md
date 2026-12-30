# Canonical state V1
M1 implements and freezes this exact layout (spec/state.schema.json, ADR 0004); deviations require ADR, engine version bump and regenerated independently computed fixture. All arrays in order indicated; avoid float and dynamic IDs. Strings UTF-8. Every hash uses canonical JSON in docs/02. State contains no run ID, model raw output or operational status.

```text
{
  schema_version: 1,
  config_hash: hex64,
  tick: int,
  width: 64, height: 64,
  tiles: [{index:int,terrain:"water"|"forest"|"quarry"|"fertile"|"plain"|"spring",
           resource:null|"wood"|"stone"|"food"|"water",stock:int,cap:int}],
  npcs: [{id:string,name:string,x:int,y:int,health:int,hunger:int,thirst:int,energy:int,
          traits:{ambition:int,kindness:int,risk:int,diligence:int},
          inventory:{food:int,water:int,wood:int,stone:int},
          last_action:null|action,
          memories:[{seq:int,tick:int,kind:string,other_id:null|string,salience:int}]}],
  relations: [{from_id:string,to_id:string,trust:int}],
  shelters: [{owner_id:string,tile:int}],
  ledger: {initial_world_stock:ResourceMap,initial_inventory:ResourceMap,
           regen:ResourceMap,consumed:ResourceMap,construction:ResourceMap},
  last_seq: int
}
```
ResourceMap = {food,water,wood,stone} integer keys/values. World arrays: tiles row-major with index 0..4095, NPCs sorted IDs, relations sorted (from_id,to_id) excluding zeros, shelters sorted by owner_id, memories ascending seq. Non-resource terrain stock=cap=0, resource=null. NPC name defaults to "Resident 000" etc, no externally generated name. last_action is resolved action, WAIT on rejected intent. Shelter owner ID unique and tile unique. Ledger counters cumulative. last_seq includes final tick_state seq; allocate it before state hash computation, no event_head_hash inside state (would create circular hash). Tick0: last_seq=0, no memory/shelter/relations, last_action=null. Event head all-zero hash; first event seq=1. Every successful event's participant ID must exist; source refs precede referring event except checkpoint. Canonical state hash must include all state needed for subsequent decisions. Metrics are derived outside canonical state. Human-readable memory summaries computed at view/export time from event refs; never stored as unsupported claims.
