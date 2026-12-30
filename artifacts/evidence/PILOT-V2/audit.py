"""Independent count of every figure in the Pilot V2 script: reads the stored events and the reducer only, none of the proof code.

Usage, from the repository root: .venv/Scripts/python.exe -X utf8 artifacts/evidence/PILOT-V2/audit.py
"""
import json,collections
from pathlib import Path
from app.persistence.store import RunStore,event_core
from genesis.reducer import Projection
from story import resident_083 as R
from genesis.models import State
from genesis.config import RunConfig
db=Path('data/vs1/balanced-p100-s2026.db')
with RunStore(db) as st:
    row=st.run(R.RUN_ID); init=json.loads(next(st.checkpoints(R.RUN_ID))["state_json"]); cores=[event_core(r) for r in st.events(R.RUN_ID)]
sc=RunConfig.from_dict(json.loads(row["config_json"])).scenario
world=State.from_canonical(init,sc).world
p=Projection(init);size=64;res=[t["resource"] for t in init["tiles"]]
stock=lambda:[t["stock"] for t in p.state["tiles"]]
def dist(a):
    d={a:0};l=[a]
    while l:
        n=[]
        for t in l:
            for k in world.neighbors[t]:
                if k not in d: d[k]=d[t]+1;n.append(k)
        l=n
    return d
goals={};col=[];down={};last={}
ever=collections.defaultdict(lambda:collections.Counter())
gathers=[]
for c in cores:
    k=c["kind"]
    if k in("action_completed","action_rejected"):
        a=c["payload"]["action"]; 
        if a["type"]=="MOVE": goals[c["actor_id"]]=a["target_tile"]
        else: goals.pop(c["actor_id"],None) if a["type"]=="GATHER" else None
    p.apply(c)
    if k=="metabolism_changed":
        s=p.state["tiles"]
        for ch in c["payload"]["changes"]:
            n=p.people[ch["npc_id"]];t=n["y"]*size+n["x"]
            if ch["before"]["health"]>0==ch["after"]["health"]:
                e=dict(npc=n["id"],tick=c["tick"],seq=c["seq"],tile=t,res=res[t],st=s[t]["stock"],h=n["hunger"],th=n["thirst"],inv=dict(n["inventory"]),any=0,first=None,need=0)
                col.append(e);down[n["id"]]=e
        for i,e in list(down.items()):
            n=p.people[i]
            if n["health"]>0: del down[i];continue
            t=n["y"]*size+n["x"]
            if res[t] in("food","water") and s[t]["stock"]>0:
                e["any"]+=1; e["first"]=e["first"] or c["tick"]
                if n["hunger" if res[t]=="food" else "thirst"]>=70: e["need"]+=1
        if c["tick"] in (461,462,464,466,470,474):
            me=p.people["npc-083"];d=dist(me["y"]*size+me["x"])
            w=[t for t,r in enumerate(res) if r=="water" and t in d]
            near=min(d[t] for t in w if s[t]["stock"]>0)
            full=[t for t in w if s[t]["stock"]==20]
            print("tick",c["tick"],"pos",me["x"],me["y"],"nearest",near,[(t%64,t//64,s[t]["stock"]) for t in w if s[t]["stock"]>0 and d[t]==near],
              "full nearest",sorted((d[t],t%64,t//64) for t in full)[:3],">=5:",sorted((d[t],t%64,t//64,s[t]["stock"]) for t in w if s[t]["stock"]>=5)[:3],">=2",sorted((d[t],t%64,t//64,s[t]["stock"]) for t in w if s[t]["stock"]>=2)[:4],"max",max(s[t]["stock"] for t in w),"nfull",len(full))
            for g in (884,754,1266,1398,1462): print("  goal",g%64,g//64,"stock",s[g]["stock"],"heading",[i for i,x in goals.items() if x==g and p.people[i]["health"]>0],"standing",[i for i,n in p.people.items() if n["y"]*size+n["x"]==g])
print(len(col),"events",len({e["npc"] for e in col}),"residents; down at end",sum(n["health"]==0 for n in p.people.values()), "multi",[k for k,v in collections.Counter(e["npc"] for e in col).items() if v>1])
print("stock at collapse moment",sum(e["st"]>0 and e["res"] in("food","water") for e in col),"ever",sum(e["any"]>0 for e in col),"residents ever",len({e["npc"] for e in col if e["any"]}),"ever while needing (>=70)",sum(e["need"]>0 for e in col))
print("at collapse & needing",sum(e["st"]>0 and e["res"]in("food","water") and e["h" if e["res"]=="food" else "th"]>=70 for e in col), "no stock at collapse but later",sum(e["any"]>0 and not(e["st"]>0) for e in col))
print("on a food/water tile at collapse",sum(e["res"]in("food","water") for e in col))
print("083",[ (e["tick"],e["tile"],e["st"],e["any"],e["first"]) for e in col if e["npc"]=="npc-083"])
s=stock();w=[t for t,r in enumerate(res) if r=="water"]
print("end tick",p.state["tick"],"water",sum(s[t] for t in w),"full",sum(s[t]==20 for t in w),"caps",{world.cap[t] for t in w},"springs",len(w),"empty",sum(s[t]==0 for t in w), "carried",sum(n["inventory"]["water"] for n in p.people.values()))
print("collapse days",collections.Counter((e["tick"]-1)//24+1 for e in col))
print("=====")
p=Projection(init);goals={};pos=0
want={76856,77134,77352,77762,78150,78523}
for c in cores:
    if c["seq"] in want:
        a=c["payload"]["action"];tile=a["target_tile"]
        print("before",c["seq"],"tick",c["tick"],c["actor_id"],a["type"],tile, "heading/there:",sorted({i for i,x in goals.items() if x==tile and p.people[i]["health"]>0}|{c["actor_id"]}))
    if c["kind"]=="action_completed":
        a=c["payload"]["action"]
        if a["type"]=="MOVE": goals[c["actor_id"]]=a["target_tile"]
        elif a["type"]=="GATHER" : goals[c["actor_id"]]=a["target_tile"]
        else: goals.pop(c["actor_id"],None)
    p.apply(c)
    if c["kind"]=="metabolism_changed" and c["tick"] in (440,450,455,461,470,478,479,480,494,501,502,503,633,634,720):
        n=p.people["npc-083"];print(c["tick"],{k:n[k] for k in("health","hunger","thirst","energy")},n["inventory"])
