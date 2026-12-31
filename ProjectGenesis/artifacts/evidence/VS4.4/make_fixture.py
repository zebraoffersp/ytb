import json,hashlib
E=json.load(open("artifacts/evidence/EP002-EXPERIMENT/experiment_results.json",encoding="utf-8"))
rows={r["policy"]:r for r in E["runs"] if r["seed"]==2026}; a=E["story_world_policy_A"]
sha=lambda p: hashlib.sha256(open(p,"rb").read()).hexdigest()
START=rows["B"]["start_state_hash"]
def w(r,db,pol,label,text): return {"run_id":r["run_id"],"policy_id":pol,"engine_version":"0.3.0-vs1","seed":2026,"island":"island_one","database":db,"database_sha256":sha(db),"state_hash":r["state_hash"],"event_head_hash":r["event_head_hash"],"start_state_hash":START,"ticks":[0,720],"label":label,"policy_label":text}
runs={"a":w(a,"data/vs1/balanced-p100-s2026.db","base","World A","nearest spring"),"b":w(rows["B"],"data/ep002/B-s2026.db","water-reserve-v1","World B","most water minus steps"),"c":w(rows["C"],"data/ep002/C-s2026.db","water-crowd-v1","World C","as B, minus others heading there")}
def c(n,*args,run=None): return {"check":n,"args":list(args)}|({"run":run} if run else {})
def t(en,vi,k,*ch): return {"en":en,"vi":vi,"class":k,"checks":list(ch)}
S,X={"at":"start"},{"at":"end"}
def scene(run,title,focus,sent,screen,visual,time,zoom,over,show=("clock","timeline"),target=None):
    return {"run":run,"follow":"npc-083","title":title,"focus":focus,"sentences":sent,"screen":screen,"direction":{"visual":visual,"camera":"Theo 083, đẩy chậm vào."},"time":[[S,time[0]],[X,time[1]]],
     "camera":[{"preset":"push_in","from":S,"to":X,"target":target or {"npc":"npc-083"},"zoom":zoom[0],"zoom_to":zoom[1]}],"names":[{"npc":"npc-083"}],"show":list(show),"overlays":over+[{"kind":"chip","from":{"sentence":0,"part":0.3},"to":X}],"light_hour":10}
def spring(tile): return {"kind":"spring_label","tile":tile,"label":"Water","from":S,"to":X,"gauge":True,"beside":True}
card={"kind":"status_card","fields":["health","thirst"]}
m={"format":"genesis-episode-manifest-v2","episode_id":"TEST002","revision":"V1","brief":None,"runs":runs,"hero":"npc-083",
 "cast":[{"npc":"npc-083","role":"Cư dân được so sánh giữa các thế giới","note":"Mọi cảnh.","evidence":["@a_first","@b_first","@c_drinks","@a_collapse"],"colour":"#ff7a45"}],
 "events":{"a_first":{"run":"a","seq":8655,"tick":50},"a_collapse":{"run":"a","seq":78810,"tick":480},"b_first":{"run":"b","seq":8638,"tick":50},"c_drinks":{"run":"c","seq":78898,"tick":480}},
 "tiles":{"near_spring":[20,31],"other_spring":[22,32],"last_tile":[54,23]},
 "datasets":{"study":{"file":"artifacts/evidence/EP002-EXPERIMENT/experiment_results.json","sha256":sha("artifacts/evidence/EP002-EXPERIMENT/experiment_results.json"),"seeds":list(range(201,213)),"policies":{"A":"0.3.0-vs1","B":"0.3.0-vs1+water-reserve-v1","C":"0.3.0-vs1+water-crowd-v1"},"unit":"residents"}},
 "words_not_to_use":["survive","survives","solution"],"hud":"contextual",
 "scenes":[
  scene("a","Thế giới A, giờ 50","@a_first",[t("{n} worlds start from the same state.","{n} thế giới bắt đầu từ cùng một trạng thái.","OBSERVED",c("same_start","n",["a","b","c"])),
    t("In World A, 083 walks to the nearest spring.","Trong World A, 083 đi tới suối gần nhất.","INFERRED",c("nearest","@a_first"),c("chose_by_rule","@a_first"))],
    t("Hour {h} · {n} units","Giờ {h} · {n} đơn vị","OBSERVED",c("value","h","@a_first","tick"),c("units","n","@near_spring","@a_first")),"083 đi tới suối gần nhất còn nước.",(49.1,50.6),(3.0,3.5),[spring("@near_spring"),card,{"kind":"goal_line"}]),
  scene("b","Thế giới B, cùng giờ","@b_first",[t("At hour {h}, its spring in World B differs from World A.","Ở giờ {h}, suối của nó trong World B khác với World A.","OBSERVED",c("first_difference","h","npc-083","a","b"))],
    t("Hour {h} · {n} units","Giờ {h} · {n} đơn vị","OBSERVED",c("value","h","@b_first","tick"),c("units","n","@other_spring","@b_first")),"Cùng ô, cùng giờ; 083 đi về một suối khác.",(49.1,50.6),(3.0,3.5),[spring("@other_spring"),card,{"kind":"goal_line"}]),
  scene("c","Thế giới C, giờ 480","@c_drinks",[t("Fewer residents collapse on {m} of {all} other islands with this rule than with World A's.","Với luật này, ít cư dân gục hơn so với luật của World A ở {m} trên {all} hòn đảo khác.","OBSERVED",c("seeds_fewer","m","all","study","C","A"))],
    t("Median: {n} fewer residents per island, {n2} islands","Trung vị: ít hơn {n} cư dân mỗi hòn đảo, {n2} hòn đảo","OBSERVED",c("median_fewer","n","study","C","A"),c("seeds_fewer","m","n2","study","C","A")),"083 bên suối, vẫn đủ máu.",(478.2,481.0),(2.4,2.9),[card]),
  scene("a","Trở lại thế giới A, cùng giờ","@a_collapse",[t("083 collapses {a} times in World A, and {b} times in World B.","083 gục {a} lần trong World A, và {b} lần trong World B.","OBSERVED",c("collapses_of","a","npc-083",run="a"),c("collapses_of","b","npc-083",run="b"),c("never_at_zero","npc-083",run="b"))],
    t("World A: {a} collapses · World B: {b}","World A: {a} lần gục · World B: {b}","OBSERVED",c("collapses_of","a","npc-083",run="a"),c("collapses_of","b","npc-083",run="b")),"083 gục lần đầu ở giờ 480.",(478.2,480.6),(3.0,3.8),[card]),
 ],
 "titles":[{"en":"Technical preview: three worlds","vi":"Bản thử kỹ thuật: ba thế giới","note":"Không dùng để đăng.","evidence":["@a_collapse"]}],
 "thumbnail":{"run":"a","time":480,"target":{"npc":"npc-083"},"zoom":4.0,"text":"TECHNICAL TEST","tile":"@last_tile","claims":[{"claim":"health","value":0},{"claim":"on_tile"}]},
 "gate":{"min_seconds":20,"max_seconds":30}}
m["scenes"][2]["screen"]=t("Median: {n} fewer residents on other islands","Trung vị: ít hơn {n} cư dân ở các hòn đảo khác","OBSERVED",c("median_fewer","n","study","C","A"))
json.dump(m,open("backend/tests/fixtures/episodes/test002_three_worlds.json","w",encoding="utf-8",newline="\n"),ensure_ascii=False,indent=1)
