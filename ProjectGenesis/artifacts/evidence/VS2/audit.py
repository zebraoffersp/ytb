"""Independent check of the narration and the diagnosis totals: plain SQL and JSON, no project code. Run from the repository root."""
import json, sqlite3
from collections import Counter
from pathlib import Path
R = "eaa37ae7-1815-4443-91d0-c501b6c3867a"
def db(name): return sqlite3.connect(f"file:data/vs1/{name}.db?mode=ro", uri=True)
d = db("balanced-p100-s2026")
ev = {s: (t, k, a, g, json.loads(p), h) for s, t, k, a, g, p, h in d.execute("select seq,tick,kind,actor_id,target_id,payload_json,event_hash from events where run_id=? order by seq", (R,))}
state = lambda t: json.loads(d.execute("select state_json from checkpoints where run_id=? and tick=?", (R, t)).fetchone()[0])
s0, s720 = state(0), state(720)
H = "npc-083"
health = {}; stock = {t["index"]: t["stock"] for t in s0["tiles"]}; stock_at = {}; hp = {}
watch = {884, 754, 1266, 1398, 1462, 1077, 1336}
for s, (t, k, a, g, p, _) in ev.items():
    if k == "metabolism_changed":
        for c in p["changes"]:
            if c["npc_id"] == H: health[t] = c["after"]["health"]; hp[s] = (c["before"], c["after"])
    elif k == "action_completed":
        if a == H: health[t] = p["needs_after"]["health"]
        for c in p["resource_deltas"]:
            if c["location"] == "tile": stock[int(c["id"])] += c["delta"]
    elif k == "resource_regenerated": stock[p["tile"]] = p["after"]
    stock_at[s] = {w: stock[w] for w in watch}
act = lambda s: (ev[s][2], ev[s][4]["action"]["type"], ev[s][4]["action"]["target_tile"], ev[s][3], ev[s][4]["action"]["resource"])
own = [s for s, e in ev.items() if e[2] == H and e[1] == "action_completed"]
n = 0
def ok(c, m):
    global n
    assert c, m; n += 1
# 1, 10: collapse on a spring that holds one unit
ok(hp[82140][0]["health"] == 1 and hp[82140][1]["health"] == 0 and ev[82140][0] == 503, "collapse 503")
ok(ev[82121][4]["position_after"] == [53, 16] and stock_at[82140][1077] == 1 and s0["tiles"][1077]["terrain"] == "spring", "on spring")
ok(act(82199) == ("npc-060", "GATHER", 1077, None, "water") and stock_at[82199][1077] == 0 and ev[82199][0] == 503, "060 takes it")
# 2
ok(len(s0["npcs"]) == 100, "100"); ok(all(health[t] == 100 for t in range(1, 367)) and health[367] < 100 and 366 // 24 == 15, "15 days")
ok(ev[76856][0] == 461 and 460 // 24 + 1 == 20 and ev[76856][4]["needs_before"]["health"] == 34, "day 20, 34")
inv = Counter({r: q for x in s0["npcs"] if x["id"] == H for r, q in x["inventory"].items()})
for s, e in ev.items():
    if s < 76856 and e[1] == "action_completed":
        for c in e[4]["resource_deltas"]:
            if c["location"] == "npc" and c["id"] == H: inv[c["resource"]] += c["delta"]
ok(inv["water"] == 0, "no water")
# 3-5: five goals in order, each emptied by another NPC, nothing gathered
goals = list(dict.fromkeys(act(s)[2] for s in own if 76856 <= s <= 78509 and act(s)[1] == "MOVE"))
ok(goals == [884, 754, 1266, 1398, 1462], f"goals {goals}"); ok(not [s for s in own if 76856 <= s <= 78713 and act(s)[1] == "GATHER"], "nothing gathered")
for seq, who, tile in ((77134, "npc-051", 884), (77352, "npc-063", 754), (77762, "npc-060", 1266), (78150, "npc-030", 1398), (78523, "npc-097", 1462)):
    ok(act(seq)[:3] == (who, "GATHER", tile) and stock_at[seq][tile] == 0 and s0["tiles"][tile]["terrain"] == "spring", who)
ok(ev[78509][4]["position_after"] == [54, 22] and ev[78509][0] == ev[78523][0] == 477, "reaches fifth, same hour")
# 6-9
ok(ev[78810][0] == 480 and hp[78810][1]["health"] == 0, "zero at 480")
ok(act(80312) == ("npc-030", "GIFT", None, H, "water") and ev[80312][0] == 485 and [c["delta"] for c in ev[80312][4]["resource_deltas"] if c["id"] == H] == [1], "gift")
ok([act(s)[1] for s in (80472, 80574, 80677)] == ["DRINK", "REST", "MOVE"] and (ev[80574][4]["needs_before"]["health"], ev[80574][4]["needs_after"]["health"]) == (0, 4), "0 to 4, walks")
ok([act(s)[1] for s in (81184, 81294, 81395)] == ["GATHER", "DRINK", "REST"] and stock_at[81183][1336] == 1 and hp[81203][1]["health"] == 0 and ev[81395][4]["needs_after"]["health"] == 4, "scene 9")
ok(not [s for s in own if 82121 < s and act(s)[1] == "GATHER"], "gathers nothing after arriving")
# 11, 12
ok(ev[99256][0] - 503 == 130 and act(99256) == ("npc-086", "GIFT", None, H, "water") and all(health[t] == 0 for t in range(503, 721)), "130 hours")
ok(act(99363)[1] == "DRINK" and ev[99464][4]["needs_before"]["hunger"] == 100 and ev[99464][4]["needs_before"]["thirst"] == 60 and ev[99464][4]["needs_after"]["health"] == 0, "rest does not heal")
end = next(x for x in s720["npcs"] if x["id"] == H); ok((end["x"], end["y"], end["health"]) == (53, 16, 0) and 719 // 24 + 1 == 30, "end")
ok(sum(t["stock"] for t in s720["tiles"] if t["resource"] == "water") == 5613, "5613")
land = {t["index"] for t in s720["tiles"] if t["terrain"] != "water"}; seen = edge = {1077}
for _ in range(10):
    edge = {m for i in edge for m in (i - 1, i + 1, i - 64, i + 64) if m in land and abs(m % 64 - i % 64) <= 1} - seen; seen = seen | edge
ok(sum(t["stock"] for t in s720["tiles"] if t["index"] in seen and t["resource"] == "water") == 20, "20 within ten steps")
print("narration facts confirmed with SQL:", n)
m = json.loads(Path("artifacts/evidence/VS2/story/evidence_map.json").read_text(encoding="utf8")); items = [e for s in m["sentences"] for e in s["evidence"]]
assert all(ev[e["event_seq"]][0] == e["tick"] and e["run_id"] == R for e in items); print("evidence items that match a stored event:", len(items))
tot = Counter()
for r in json.loads(Path("data/vs1/manifest.json").read_text(encoding="utf8"))["runs"]:
    c = db(r["name"]); h = {}
    for k, a, g, p in c.execute("select kind,actor_id,target_id,payload_json from events where run_id=? and kind in('metabolism_changed','action_completed') order by seq", (r["run_id"],)):
        p = json.loads(p)
        if k == "metabolism_changed":
            for x in p["changes"]:
                tot["collapses"] += x["before"]["health"] > 0 == x["after"]["health"]; h[x["npc_id"]] = dict(x["after"])
        else:
            if p["action"]["type"] == "GIFT" and h[g]["health"] == 0:
                tot["gifts_while_down"] += 1; tot["gifts_other_need_70"] += h[g]["thirst" if p["action"]["resource"] == "food" else "hunger"] >= 70
            tot["recovered"] += p["needs_before"]["health"] == 0 < p["needs_after"]["health"]; h[a] = dict(p["needs_after"])
    tot["down_at_end"] += sum(v["health"] == 0 for v in h.values())
print("all 18 runs:", dict(tot))
q = [r["summary"] for r in json.loads(Path("artifacts/evidence/VS2/diagnosis/collapse_diagnosis.json").read_text(encoding="utf8"))["runs"]]
assert dict(tot) == {"collapses": sum(x["collapses"] for x in q), "gifts_while_down": sum(x["gifts_while_down"] for x in q), "gifts_other_need_70": sum(x["gifts_with_other_need_70_or_more"] for x in q), "recovered": sum(x["recovered"] for x in q), "down_at_end": sum(x["down_at_end"] for x in q)}
print("diagnosis totals equal SQL")
