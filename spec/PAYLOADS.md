# Payload keys (all integers unless noted)
All types are version 1; actor_id/target_id envelope null if not applicable. Action object {type:string,target_tile:int|null,target_npc:string|null,resource:string|null,give:string|null,take:string|null}. Typed payload required:
- resource_regenerated: {tile:int,resource:string,before,after,delta}
- metabolism_changed: {changes:[{npc_id,before:{health,hunger,thirst,energy},after:{...}}]} sorted ID
- action_completed: {action,resource_deltas:[{location:"tile"|"npc"|"consumed"|"construction",id:string,resource,delta}],needs_before:{...},needs_after:{...},position_before:[x,y],position_after:[x,y]}
- action_rejected: {action,reason:string}; stable enum INVALID_TARGET, INSUFFICIENT_RESOURCE, INVENTORY_CAP, ENERGY, INCAPACITATED, CONFLICT, TRUST, RESERVE, SHELTER_EXISTS.
- trade_completed: {action_seq,give:string,take:string,quantity:1}
- gift_completed: {action_seq,resource,quantity:1}
- shelter_built: {action_seq,tile}
- relation_changed: {old,new,cause_seq:int|null,reason:"talk"|"trade"|"gift"|"decay"}
- memory_changed: {added:[event_seq],evicted:[event_seq]} actor identifies owner
- decision_resolved: {input_digest,candidate_digest,status,selected_id:string|null,chosen:action,fallback:action,model_config_digest}
- tick_state: {state_hash}
No extra free text in canonical records. Detailed facts anchored to action_completed and causal seq; dedicated derived events not double-counted. Canonical state layout is specified in spec/STATE.md; freeze in M1 ADR, add JSON schema and golden fixture from real deterministic execution. Maintain consistent metrics shapes and document exact definitions as testable code; alive = health>0 (operational label meaning active, not death; UI must display Active), incapacitated = health==0, counters cumulative except per-tick action_counts.
