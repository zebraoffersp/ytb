"""Independent audit of the finished episode. Usage: python artifacts/evidence/VS3/audit.py artifacts/vs3/episode-01

Part 1 uses plain SQL and no project code. Part 2 damages the real frame reports and counts how many damages the checker finds.
"""
import copy
import json
import random
import sqlite3
import sys
from pathlib import Path

RUN = "eaa37ae7-1815-4443-91d0-c501b6c3867a"
DB = "data/vs1/balanced-p100-s2026.db"
out = Path(sys.argv[1])
frames = [json.loads(x) for x in (out / "work/a/frames.ndjson").read_text(encoding="utf-8").splitlines()]
db = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)


def stock(tile: int, seq: int) -> int:
    """Start value plus every stored change of one tile up to an event."""
    state = json.loads(db.execute("SELECT state_json FROM checkpoints WHERE run_id=? AND tick=0", (RUN,)).fetchone()[0])
    value = state["tiles"][tile]["stock"]
    for kind, text in db.execute("SELECT kind,payload_json FROM events WHERE run_id=? AND seq<=? AND kind IN ('resource_regenerated','action_completed')", (RUN, seq)):
        p = json.loads(text)
        if kind == "resource_regenerated":
            value += p["delta"] if p["tile"] == tile else 0
        else:
            value += sum(d["delta"] for d in p["resource_deltas"] if d["location"] == "tile" and int(d["id"]) == tile)
    return value


def needs(seq: int) -> list[int]:
    """Latest needs of npc-083 written by any event up to this one."""
    for kind, actor, text in db.execute("SELECT kind,actor_id,payload_json FROM events WHERE run_id=? AND seq<=? AND (actor_id='npc-083' AND kind='action_completed' OR kind='metabolism_changed') ORDER BY seq DESC", (RUN, seq)):
        p = json.loads(text)
        found = p["needs_after"] if kind == "action_completed" else next((c["after"] for c in p["changes"] if c["npc_id"] == "npc-083"), None)
        if found:
            return [found[k] for k in ("health", "hunger", "thirst")]
    raise LookupError(seq)


checked = 0
seen: dict[tuple, int] = {}
for frame in frames[::15]:  # twice a second
    hud = frame["hud"]
    if hud["seq"]:
        assert needs(hud["seq"]) == hud["bars"], frame["frame"]
        checked += 1
    for tile, text in hud["labels"].items():
        key = (int(tile), hud["seq"])
        seen.setdefault(key, None)
        if seen[key] is None:
            seen[key] = stock(*key)
        assert text.endswith(f": {seen[key]}"), (frame["frame"], text, seen[key])
        checked += 1
final = json.loads(db.execute("SELECT state_json FROM checkpoints WHERE run_id=? AND tick=720", (RUN,)).fetchone()[0])
total = sum(t["stock"] for t in final["tiles"] if t["resource"] == "water")
assert frames[-1]["hud"]["stats"][0] == f"{total:,}" == "5,613"
print(f"plain SQL: {checked} displayed values and spring labels equal the stored events; water on the island {total:,}")

sys.path.insert(0, "backend")
from cinema import verify  # noqa: E402

cut = json.loads((out / "work/cut.json").read_text(encoding="utf-8"))
board = json.loads((out / "storyboard.json").read_text(encoding="utf-8"))
truth = verify.Truth(Path(DB), RUN, {f["hud"]["seq"] for f in frames})
rng = random.Random(83)


def bar(f, i):
    f["hud"]["bars"][i] += rng.choice((-1, 1))


DAMAGE = {
    "health": lambda f: bar(f, 0), "hunger": lambda f: bar(f, 1), "thirst": lambda f: bar(f, 2),
    "bar width": lambda f: f["hud"]["widths"].update(health=f["hud"]["widths"]["health"] + 2),
    "carried": lambda f: f["hud"].update(carried=f["hud"]["carried"].replace("water ", "water 1")),
    "hour": lambda f: f["hud"].update(hour=f["hud"]["hour"] + "0"), "day": lambda f: f["hud"].update(day="Day 31"),
    "other event": lambda f: f["hud"].update(seq=f["hud"]["seq"] + rng.choice((-1, 1))),
    "position": lambda f: f["hero"].__setitem__(0, f["hero"][0] + 1.5),
    "no notice": lambda f: f["hud"].update(disclosure=False),
    "subtitle": lambda f: f["hud"].update(subtitle=["Resident 083 is afraid."]),
    "scene text": lambda f: f["hud"].update(chip="Rescued"),
    "extra label": lambda f: f["hud"]["labels"].update({"1077": "Spring: 7"}),
}
missed = 0
for name, damage in DAMAGE.items():
    found = 0
    for frame in rng.sample(frames, 60):
        wrong = copy.deepcopy(frame)
        damage(wrong)
        found += bool(verify.check_frame(truth, cut, board, wrong, {}))
    missed += 60 - found
    print(f"damaged {name}: {found} of 60 found")
print("AUDIT", "PASS" if missed == 0 else f"FAIL, {missed} missed")
raise SystemExit(missed != 0)
