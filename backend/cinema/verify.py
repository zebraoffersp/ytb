"""Compare what the renderer reports as visible with the state rebuilt from the database (not from the replay bundle)."""
import json
import re
from pathlib import Path

from app.persistence.store import RunStore, event_core
from genesis.reducer import Projection

from .bundle import NEEDS_PHASE, TICKS_PER_DAY, action_phase
from .cut import sim_time

TERRAIN_WITH_LEVEL = ("forest", "quarry", "fertile", "spring")
COLLAPSE_HOURS = 0.12  # a figure takes this long to lie down; staging


def level(terrain: str, stock: int, cap: int) -> int:
    """Written again, independently of the renderer's `level` in art.ts."""
    if terrain == "spring":
        return min(stock, 1) if stock <= 1 else 1 - (-4 * stock // cap)
    if terrain == "fertile":
        return -(-6 * stock // cap)
    return int(stock > 0)


class Truth:
    """State after chosen events, straight from the stored event log."""

    def __init__(self, database: Path, run_id: str, seqs: set[int]):
        self.states, self.tick_of, self.committed = {}, {}, {}
        self.needs, self.actions = {}, {}  # tick -> event numbers
        with RunStore(database) as store:
            initial = json.loads(next(store.checkpoints(run_id))["state_json"])
            projection = Projection(initial)
            self.size, self.terrain = initial["width"], [t["terrain"] for t in initial["tiles"]]
            self.states[0] = self.committed[0] = self._copy(projection)
            for row in store.events(run_id):
                core = event_core(row)
                projection.apply(core)
                seq = core["seq"]
                if seq in seqs:
                    self.states[seq], self.tick_of[seq] = self._copy(projection), core["tick"]
                if core["kind"] == "metabolism_changed":
                    self.needs[core["tick"]] = seq
                elif core["kind"] in ("action_completed", "action_rejected"):
                    self.actions.setdefault(core["tick"], []).append(seq)
                elif core["kind"] == "tick_state":
                    self.committed[core["tick"]] = self.states[seq] = self._copy(projection)
                    self.tick_of[seq] = core["tick"]

    def seq_at(self, time: float) -> int:
        """Last event that may be visible at this display time (ADR 0010, item 4), worked out from the stored events."""
        tick = min(max(1, -int(-time // 1)), max(self.committed))
        if time <= 0:
            return 0
        if time >= tick:
            return self.committed[tick]["seq"]
        # Compared as absolute times, like the display does: a frame may fall exactly on an event, and subtracting first would round differently
        if time < tick - 1 + NEEDS_PHASE:
            return self.committed[tick - 1]["seq"]
        done = [s for i, s in enumerate(self.actions[tick]) if tick - 1 + action_phase(i, len(self.actions[tick])) <= time]
        return self.committed[tick]["seq"] if len(done) == len(self.actions[tick]) else done[-1] if done else self.needs[tick]

    @staticmethod
    def _copy(projection: Projection) -> dict:
        people = [(p["x"], p["y"], p["health"], p["hunger"], p["thirst"], p["inventory"]["water"], p["inventory"]["food"]) for p in projection.people.values()]
        return {"seq": projection.state["last_seq"], "people": people, "stock": [t["stock"] for t in projection.state["tiles"]]}


def read_lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def check_states(truth: Truth, bundle: dict, states: list[dict]) -> list[str]:
    """Every resident and every tile, on screen, after every tick."""
    problems = []
    if [s["time"] for s in states] != list(range(bundle["last_tick"] + 1)):
        problems.append("a tick is missing")
    for state in states:
        tick, real = state["time"], truth.committed[state["time"]]
        for i, ((x, y, lying), person) in enumerate(zip(state["people"], real["people"], strict=True)):
            if (x, y, lying) != (person[0], person[1], int(person[2] == 0)):
                problems.append(f"tick {tick}: npc-{i:03d} drawn at {(x, y, lying)}, stored {person[:3]}")
        shown = {tile: value for tile, value in state["levels"]}
        expected = {i: level(t, real["stock"][i], bundle["cap"][i]) for i, t in enumerate(truth.terrain) if t in TERRAIN_WITH_LEVEL}
        problems += [f"tick {tick}: tile {i} drawn at level {shown.get(i)}, expected {expected[i]}" for i in expected if shown.get(i) != expected[i]]
        if shown.keys() != expected.keys():
            problems.append(f"tick {tick}: other tiles are drawn than stored")
    return problems


def _near(terrain: list[str], size: int, x: int, y: int, steps: int) -> set[int]:
    reached = layer = {(x, y)}
    for _ in range(steps):
        layer = {(a + dx, b + dy) for a, b in layer for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0))}
        layer = {(a, b) for a, b in layer if 0 <= a < size and 0 <= b < size and terrain[b * size + a] != "water"} - reached
        reached = reached | layer
    return {b * size + a for a, b in reached}


def check_frame(truth: Truth, cut: dict, storyboard: dict, frame: dict, places: dict[int, set]) -> list[str]:
    seconds, hud = frame["frame"] / cut["fps"], frame["hud"]
    scene, time = sim_time(cut, seconds)
    hero, seq = int(cut["hero"][4:]), hud["seq"]
    if seq != truth.seq_at(time) or seq not in truth.states:
        return [f"frame {frame['frame']}: shows event {seq} at hour {time}, stored order gives {truth.seq_at(time)}"]
    x, y, health, hunger, thirst, water, food = truth.states[seq]["people"][hero]
    stock, found = truth.states[seq]["stock"], []

    def expect(name: str, shown, value) -> None:
        if shown != value:
            found.append(f"frame {frame['frame']}: {name} shows {shown!r}, stored {value!r}")

    tick = min(max(1, -int(-time // 1)), max(truth.committed))
    if abs(frame["time"] - time) > 1e-6:
        found.append(f"frame {frame['frame']}: shows hour {frame['time']}, the cut says {time}")
    expect("bars", hud["bars"], [health, hunger, thirst])
    expect("bar widths", [hud["widths"][k] for k in ("health", "hunger", "thirst")], [2 * health, 2 * hunger, 2 * thirst])
    expect("name", hud["name"], f"Resident {hero:03d}")
    expect("carried", hud["carried"], f"Carries: water {water}, food {food}")
    expect("day", hud["day"], f"Day {(tick - 1) // TICKS_PER_DAY + 1}")
    expect("hour", hud["hour"], f"Hour {(tick - 1) % TICKS_PER_DAY}")
    expect("simulation notice", hud["disclosure"], "COMPUTER SIMULATION")
    a, b = (truth.committed[t]["people"][hero][:2] for t in (tick - 1, tick))
    inside = all(min(a[i], b[i]) - 1e-3 <= frame["hero"][i] <= max(a[i], b[i]) + 1e-3 for i in (0, 1))
    if not inside or (abs(frame["hero"][0] - x) + abs(frame["hero"][1] - y) > 1.001):
        found.append(f"frame {frame['frame']}: {cut['hero']} is drawn at {frame['hero'][:2]}, stored {a} to {b}")
    settled = truth.committed[tick - 1]["people"][hero][2] == 0 if time > tick - 1 else True
    if frame["hero"][2] != int(health == 0) and (settled and health == 0 or time - (tick - 1) > 0.02 + COLLAPSE_HOURS and health == 0):
        found.append(f"frame {frame['frame']}: posture does not match health {health}")
    if health and frame["hero"][2] and settled is False:
        found.append(f"frame {frame['frame']}: lying with health {health}")
    labels = {str(s["tile"][1] * truth.size + s["tile"][0]): s["label"] for s in scene["springs"] if s["from"] <= seconds < s["to"]}
    expect("spring labels", hud["labels"], {t: f"{name}: {stock[int(t)]}" for t, name in labels.items()})
    chip = scene["chip"] if scene["chip"] and scene["chip"]["from"] <= seconds < scene["chip"]["to"] else None
    board = storyboard["scenes"][scene["scene"] - 1]["on_screen_text"]
    expect("on-screen text", hud["chip"], board["en"] if chip else None)
    cue = next((c for c in cut["subtitles"] if c["from"] <= seconds < c["to"]), None)
    expect("subtitle", hud["subtitle"], cue["lines"] if cue else None)
    if scene["water_left"] and seconds >= scene["water_left"]["from"]:
        steps = scene["water_left"]["steps"]
        near = places.setdefault((x, y, steps), _near(truth.terrain, truth.size, x, y, steps))
        springs = [i for i, t in enumerate(truth.terrain) if t == "spring"]
        totals = [f"{sum(stock[i] for i in springs):,}", f"{sum(stock[i] for i in springs if i in near):,}"]
        expect("water left", [hud["stats"][0], hud["stats"][2]], totals)
    else:
        expect("water left", hud["stats"], None)
    return found


CHIP_VALUE = re.compile(r"(Health|Thirst|Hunger|Water) (\d+)(?: → (\d+))?(?: → (\d+))?")


def check_chips(truth: Truth, cut: dict, frames: list[dict]) -> list[str]:
    """While an approved text is on screen, the last number it states for the resident must still be the current one."""
    found, hero = [], int(cut["hero"][4:])
    column = {"Health": 2, "Hunger": 3, "Thirst": 4, "Water": 5}
    for frame in frames:
        for match in CHIP_VALUE.finditer(frame["hud"]["chip"] or ""):
            stated = int([g for g in match.groups()[1:] if g][-1])
            if frame["hud"]["seq"] not in truth.states:
                continue  # reported by check_frame
            actual = truth.states[frame["hud"]["seq"]]["people"][hero][column[match[1]]]
            if stated != actual:
                found.append(f"frame {frame['frame']}: text says {match[0]}, stored {actual}")
    return found


def check_scenes(cut: dict, storyboard: dict, frames: list[dict]) -> tuple[list[str], list[dict]]:
    """The main event of each scene is on screen, and no sentence ends before the events it cites have been shown."""
    found, rows = [], []
    for scene, board in zip(cut["scenes"], storyboard["scenes"], strict=True):
        inside = [f for f in frames if scene["start"] <= f["frame"] / cut["fps"] < scene["end"]]
        first, last = min(f["hud"]["seq"] for f in inside), max(f["hud"]["seq"] for f in inside)
        focus = board["event_seq"]["focus"]
        if not first <= focus <= last:
            found.append(f"scene {scene['scene']}: main event {focus} is not shown (events {first} to {last})")
        for sentence in board["narration"]:
            spoken = next(s for s in cut["speech"] if s["sentence_id"] == sentence["sentence_id"])
            now = max(f["hud"]["seq"] for f in inside if f["frame"] / cut["fps"] <= spoken["to"])
            cited = [e["event_seq"] for e in sentence["evidence"]]
            late = [s for s in cited if now < s <= last]
            if late:
                found.append(f"{sentence['sentence_id']} ends before events {late} are shown")
            rows.append({"sentence_id": sentence["sentence_id"], "classification": sentence["classification"], "scene": scene["scene"], "from": round(spoken["from"], 3), "to": round(spoken["to"], 3),
                         "frames": [round(spoken["from"] * cut["fps"]), round(spoken["to"] * cut["fps"])], "events_on_screen": [first, now],
                         "cited_shown_in_scene": [s for s in cited if first <= s <= now], "cited_from_other_scenes_or_not_shown": [s for s in cited if not first <= s <= now]})  # fmt: skip
    return found, rows


def check_frames(truth: Truth, cut: dict, storyboard: dict, frames: list[dict]) -> list[str]:
    found, places = [], {}
    if [f["frame"] for f in frames] != list(range(cut["frames"])):
        found.append("frames are missing or out of order")
    for frame in frames:
        found += check_frame(truth, cut, storyboard, frame, places)
    for a, b in zip(frames, frames[1:]):
        same_scene = sim_time(cut, a["frame"] / cut["fps"])[0] is sim_time(cut, b["frame"] / cut["fps"])[0]
        if same_scene and b["hud"]["seq"] < a["hud"]["seq"]:
            found.append(f"frame {b['frame']}: events run backwards inside a scene")
    return found + check_chips(truth, cut, frames)
