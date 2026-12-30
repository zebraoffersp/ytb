import json,sqlite3
from collections import Counter,defaultdict
from pathlib import Path
X=Path("artifacts/evidence/VS1/export"); L=lambda f:json.loads((X/f).read_text(encoding="utf-8"))
runs=L("scenario_comparison.json")["runs"]; db={r["run_id"]:sqlite3.connect(f"file:data/vs1/{r['database']}?mode=ro",uri=True) for r in runs}; name={r["run_id"]:r["name"] for r in runs}
def ev(run,seq): return db[run].execute("select tick,event_hash,kind,actor_id,target_id,payload_json from events where run_id=? and seq=?",(run,seq)).fetchone()
n=0
for c in L("evidence_table.json")["claims"]:
    for e in c["evidence"]:
        t,h,*_=ev(e["run_id"],e["event_seq"]); assert (t,h)==(e["tick"],e["event_hash"]); n+=1
m=0
for t in L("relationship_timeline.json")["timelines"]:
    for c in t["changes"]:
        r=ev(c["run_id"],c["event_seq"]); p=json.loads(r[5]); assert (r[0],r[3],r[4],p["old"],p["new"],p["cause_seq"])==(c["tick"],c["from_id"],c["to_id"],c["old"],c["new"],c["cause_event_seq"]); m+=1
k=0
for p in L("character_profiles.json")["profiles"]:
    for b in p["significant_moments"]: assert ev(b["run_id"],b["event_seq"])[0]==b["tick"]; k+=1
print("raw SQL check ok: evidence",n,"timeline",m,"moments",k)
m2={r["run"]:r["hashes"] for r in json.loads(Path("artifacts/evidence/M2/hashes.json").read_text())["runs"]}
for r in runs:
    if r["name"].startswith("abundant"):
        o=m2[f"seed{r['seed']}_pop{r['population']}"]; assert all(o[k]==r["hashes"][k] for k in("final_state","event_head"))
print("abundant equals M2")
for r in runs:
    if r["name"].startswith("abundant"): continue
    d=db[r["run_id"]]; cause=Counter(); lastfood=[]
    for (p,) in d.execute("select payload_json from events where kind='metabolism_changed'"):
        for c in json.loads(p)["changes"]:
            if c["before"]["health"]>0==c["after"]["health"]:
                a=c["after"]; cause[("đói+khát" if min(a["hunger"],a["thirst"])>=90 else "đói" if a["hunger"]>=90 else "khát")]+=1
    w=r["resources"]
    print(r["name"],dict(cause),"final food/water",w["final_world_stock"]["food"],w["final_world_stock"]["water"],"regen",w["regenerated"]["food"],w["regenerated"]["water"],"eaten",w["consumed"]["food"],w["consumed"]["water"])
    g=r["stories"]["beats_by_type"]
C=L("story_candidates.json"); 
for c in sorted(C["candidates"],key=lambda c:-c["total_score"]):
    if c["qualified"]: print(c["candidate_id"],c["total_score"],list(c["scores"].values()),[p["npc_id"] for p in c["cast"]])
