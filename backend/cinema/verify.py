"""Compare what the renderer reports as visible with the state rebuilt from the database (not from the replay bundle)."""
import json
import re
from itertools import combinations
from pathlib import Path

from app.persistence.store import RunStore, event_core
from genesis.reducer import Projection

from . import study
from .bundle import NEEDS_PHASE, TICKS_PER_DAY, action_phase
from .cut import sim_time

TERRAIN_WITH_LEVEL = ("forest", "quarry", "fertile", "spring")
GAUGE = {None: 160, "large": 220, "contextual": 220}  # width of a full stock gauge in pixels
COLLAPSE_HOURS = 0.12  # a figure takes this long to lie down; staging
SIGN_HOURS = 0.3  # so long the sign of an action may stay after its event; staging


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
        self.run_id = run_id
        self.states, self.tick_of, self.committed = {}, {}, {}
        self.needs, self.actions = {}, {}  # tick -> event numbers
        self.acted = {}  # event -> (action in small letters, resident, tick), only for actions that succeeded
        self.heard = set()  # (kind, event, resident or None) of everything that may have a sound
        self.collapses = []  # (event, resident, tile, food or water on that tile) each time a health reached zero
        self.choosing = {}  # tick -> (health of everyone, water per spring) after the needs of the hour were counted, which is when residents choose
        self.goals = {0: {}}  # tick -> spring -> residents whose last action was to walk there or to take water there, whatever their health
        with RunStore(database) as store:
            initial = json.loads(next(store.checkpoints(run_id))["state_json"])
            projection = Projection(initial)
            self.size, self.terrain = initial["width"], [t["terrain"] for t in initial["tiles"]]
            self.caps, self._distances = [t["cap"] for t in initial["tiles"]], {}
            self.states[0] = self.committed[0] = self._copy(projection)
            for row in store.events(run_id):
                core = event_core(row)
                projection.apply(core)
                seq = core["seq"]
                if seq in seqs:
                    self.states[seq], self.tick_of[seq] = self._copy(projection), core["tick"]
                if core["kind"] == "metabolism_changed":
                    self.needs[core["tick"]] = seq
                    self.choosing[core["tick"]] = [p["health"] for p in projection.people.values()], {i: projection.state["tiles"][i]["stock"] for i, kind in enumerate(self.terrain) if kind == "spring"}
                    for change in core["payload"]["changes"]:
                        if change["after"]["health"] == 0 != change["before"]["health"]:
                            fallen = projection.people[change["npc_id"]]
                            ground = projection.state["tiles"][fallen["y"] * self.size + fallen["x"]]
                            self.collapses.append((seq, fallen["id"], fallen["y"] * self.size + fallen["x"], ground["terrain"] in ("fertile", "spring") and ground["stock"] > 0))
                            self.heard.add(("fall", seq, fallen["id"]))
                elif core["kind"] in ("action_completed", "action_rejected"):
                    if core["kind"] == "action_completed":
                        self.acted[seq] = core["payload"]["action"]["type"].lower(), int(core["actor_id"][4:]), core["tick"]
                        if core["payload"]["action"]["type"] == "GIFT":
                            self.heard.add(("gift", seq, None))
                        if any(d["location"] == "tile" and d["delta"] < 0 and projection.state["tiles"][int(d["id"])]["stock"] == 0 for d in core["payload"].get("resource_deltas", [])):
                            self.heard.add(("drain", seq, None))
                    self.actions.setdefault(core["tick"], []).append(seq)
                elif core["kind"] == "tick_state":
                    self.committed[core["tick"]] = self.states[seq] = self._copy(projection)
                    goals = self.goals[core["tick"]] = {}
                    for n, p in enumerate(projection.people.values()):
                        last = p["last_action"]
                        if last and last["type"] in ("MOVE", "GATHER") and last["resource"] == "water":
                            goals.setdefault(last["target_tile"], set()).add(n)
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

    def steps(self, start: tuple[int, int], tile: int) -> int:
        """Fewest walking steps from a place to a tile."""
        if (start, tile) not in self._distances:
            self._distances[start, tile] = next(n for n in range(2 * self.size) if tile in _near(self.terrain, self.size, *start, n))
        return self._distances[start, tile]

    @staticmethod
    def _copy(projection: Projection) -> dict:
        people = [(p["x"], p["y"], p["health"], p["hunger"], p["thirst"], p["inventory"]["water"], p["inventory"]["food"]) for p in projection.people.values()]
        return {"seq": projection.state["last_seq"], "people": people, "stock": [t["stock"] for t in projection.state["tiles"]]}


def read_lines(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def of_scene(truth: "Truth | dict[str, Truth]", scene: dict) -> Truth:
    """The stored run a scene has to show. The cut says which, never the picture."""
    return truth[scene["world"]] if isinstance(truth, dict) else truth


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


def check_world(truth: Truth, cut: dict, scene: dict, frame: dict) -> list[str]:
    """With several runs in one video: the picture was drawn from this run and says so, and right after a change nothing of the world before is left."""
    world, name = cut["worlds"][scene["world"]], f"frame {frame['frame']}"
    found, text = [], f"{world['label']} · {world['policy_label']}"
    if frame.get("run_id") != world["run_id"] or world["run_id"] != truth.run_id:
        return [f"{name}: drawn from the run {frame.get('run_id')}, the scene shows {world['run_id']}"]
    seconds, whole = frame["frame"] / cut["fps"], "people" in frame
    if study.fills(scene, seconds):  # figures of an experiment, or of two worlds: nothing may tie them to the world behind
        if frame["hud"].get("world") or {"world", "legend", "clock", "panel"} & frame["hud"].get("boxes", {}).keys() or frame.get("heat"):
            found.append(f"{name}: something of one world is shown with a chart that fills the picture")
    elif cut.get("outro") and seconds >= cut["outro"]["from"] and "world" not in frame["hud"]:
        pass  # the closing card may stand without the name
    elif frame["hud"].get("world") != text or "world" not in frame["hud"].get("boxes", {}):
        found.append(f"{name}: the world is called {frame['hud'].get('world')!r}, not {text!r}")
    if (frame["frame"] == 0 or (frame["frame"] - 1) / cut["fps"] < scene["start"]) and not whole:
        found.append(f"{name}: the first frame of a scene does not report everyone")
    if whole and frame["hud"]["seq"] in truth.states:
        time, stock = sim_time(cut, seconds)[1], truth.states[frame["hud"]["seq"]]["stock"]
        tick = min(max(1, -int(-time // 1)), max(truth.committed))
        before, after = (truth.committed[t]["people"] for t in (tick - 1, tick))
        for i, ((x, y, _), a, b) in enumerate(zip(frame["people"], before, after, strict=True)):
            if not all(min(p, q) - 1e-3 <= v <= max(p, q) + 1e-3 for v, p, q in ((x, a[0], b[0]), (y, a[1], b[1]))):
                found.append(f"{name}: npc-{i:03d} is drawn at {(x, y)}, stored {a[:2]} to {b[:2]}")
        expected = {i: level(t, stock[i], truth.caps[i]) for i, t in enumerate(truth.terrain) if t in TERRAIN_WITH_LEVEL}
        if dict(map(tuple, frame["levels"])) != expected:
            found.append(f"{name}: tiles do not show the stock of this world")
    return found


def check_frame(truth: "Truth | dict[str, Truth]", cut: dict, storyboard: dict, frame: dict, places: dict[int, set]) -> list[str]:
    seconds, hud = frame["frame"] / cut["fps"], frame["hud"]
    scene, time = sim_time(cut, seconds)
    truth = of_scene(truth, scene)
    if wrong := check_world(truth, cut, scene, frame) if "world" in scene else []:
        return wrong
    followed = scene.get("hero", cut["hero"])
    hero, seq = int(followed[4:]), hud["seq"]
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
        found.append(f"frame {frame['frame']}: {followed} is drawn at {frame['hero'][:2]}, stored {a} to {b}")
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
        near = places.setdefault((truth.run_id, x, y, steps), _near(truth.terrain, truth.size, x, y, steps))
        springs = [i for i, t in enumerate(truth.terrain) if t == "spring"]
        totals = [f"{sum(stock[i] for i in springs):,}", f"{sum(stock[i] for i in springs if i in near):,}"]
        expect("water left", [hud["stats"][0], hud["stats"][2]], totals)
    else:
        expect("water left", hud["stats"], None)
    if cut.get("hud") == "contextual":
        found += check_contextual(cut, scene, frame, seconds, health)
    found += check_signs(truth, frame, time, seq, tick)
    return found + check_layers(truth, scene, frame, seconds, time, hero, stock, cut.get("hud")) + study.check(cut, scene, frame, seconds)


def check_signs(truth: Truth, frame: dict, time: float, seq: int, tick: int) -> list[str]:
    """Dust, drops and rings belong to a stored action of that very resident in this hour. Walking shows until the event, everything else only after it."""
    found = []
    for kind, event, npc in frame.get("signs", []):
        name = f"frame {frame['frame']}: the sign '{kind}' of npc-{npc:03d} for event {event}"
        if kind == "walk":
            a, b = (truth.committed[t]["people"][npc][:2] for t in (tick - 1, tick))
            if a == b or truth.acted.get(event) != ("move", npc, tick):
                found.append(f"{name}: the resident does not walk in this hour")
        elif kind not in ("gather", "drink", "eat") or truth.acted.get(event) != (kind, npc, tick):
            found.append(f"{name}: no such action is stored")
        else:
            order = truth.actions[tick]
            since = time - (tick - 1 + action_phase(order.index(event), len(order)))
            if event > seq or not -1e-6 <= since < SIGN_HOURS + 1e-6:
                found.append(f"{name}: shown {since:.2f} hours after it")
    return found


def check_contextual(cut: dict, scene: dict, frame: dict, seconds: float, health: int) -> list[str]:
    """Only what the scene asks for is on screen, the right residents are named, and no text covers another."""
    found, hud, hero = [], frame["hud"], scene.get("hero", cut["hero"])
    closing = bool(cut.get("outro")) and seconds >= cut["outro"]["from"]
    vital = bool(scene.get("vitals")) and scene["vitals"]["from"] <= seconds < scene["vitals"]["to"]
    names = {n for n in scene["names"] if scene.get("names_from", {}).get(n, 0) <= seconds < scene.get("names_to", {}).get(n, float("inf"))}
    expected = {
        "parts": [] if closing else [p for p in ("clock", "status", "timeline") if p in scene["show"]],
        "needs": scene.get("status", []),
        "vital": f"{hero[4:]} health: {health}" if vital else None,
        "outro": cut["outro"]["texts"] if closing else None,
    }
    found += [f"frame {frame['frame']}: {k} shows {hud.get(k)!r}, expected {v!r}" for k, v in expected.items() if hud.get(k) != v]
    boxes = hud["boxes"]
    named = {b[4:] for b in boxes if b.startswith("tag npc-")}
    if named != (set() if closing else names - ({hero} if vital else set())):
        found.append(f"frame {frame['frame']}: names shown {sorted(named)}")
    if "notice" not in boxes:
        found.append(f"frame {frame['frame']}: the notice is missing")
    for (a, p), (b, q) in combinations(boxes.items(), 2):
        if min(p[2], q[2]) - max(p[0], q[0]) > 2 and min(p[3], q[3]) - max(p[1], q[1]) > 2:
            found.append(f"frame {frame['frame']}: {a} and {b} cover each other")
    return found


def check_layers(truth: Truth, scene: dict, frame: dict, seconds: float, time: float, hero: int, stock: list[int], size: str | None = None) -> list[str]:
    """Heatmap, walked route, spotlight, collapse map, gauges and value panel; each must be there exactly when the cut asks for it."""
    found, hud, seq, width = [], frame["hud"], frame["hud"]["seq"], GAUGE[size]

    def on(item: dict | None) -> bool:
        return bool(item) and item["from"] <= seconds < item["to"]

    def expect(name: str, shown, value) -> None:
        if shown != value:
            found.append(f"frame {frame['frame']}: {name} shows {shown!r}, stored {value!r}")

    springs = [i for i, t in enumerate(truth.terrain) if t == "spring"]
    cap = truth.caps
    expect("heatmap", frame.get("heat"), "".join(str(-(-4 * stock[i] // cap[i])) for i in springs) if on(scene.get("heatmap")) else None)
    route = None
    if "trail" in scene:
        places = [truth.committed[t]["people"][hero][:2] for t in range(scene["trail"], int(time) + 1)]
        route = [y * truth.size + x for i, (x, y) in enumerate(places) if not i or places[i - 1] != (x, y)]
    expect("walked route", frame.get("trail"), route)
    if (frame.get("focus") is not None) != on(scene.get("focus")):
        found.append(f"frame {frame['frame']}: the spotlight is missing or not in the cut")
    elif frame.get("focus") and abs(frame["focus"][0] - frame["hero_on_screen"][0]) + abs(frame["focus"][1] - frame["hero_on_screen"][1]) > 15 * frame["zoom"]:
        found.append(f"frame {frame['frame']}: the spotlight is not on the resident")
    fallen, layer = [c for c in truth.collapses if c[0] <= seq], scene.get("collapses")
    marked = bool(layer) and seconds > layer["stocked_from"]
    expect("collapse map", frame.get("fallen"), [[c[2], int(c[3] and marked)] for c in fallen] if on(layer) else None)
    gauges = {str(s["tile"][1] * truth.size + s["tile"][0]) for s in scene["springs"] if s.get("gauge") and s["from"] <= seconds < s["to"]}
    expect("gauges", hud.get("gauges"), {t: width * stock[int(t)] / cap[int(t)] for t in gauges} or None)
    panel, texts = scene.get("panel"), None
    expect("block of resident values", hud.get("resident_values"), False if size == "large" and on(panel) and panel["kind"] == "collapses" else None)
    if on(panel):
        second = "second_from" in panel and seconds >= panel["second_from"]
        if panel["kind"] == "compare":
            home, texts = truth.committed[panel["tick"]]["people"][hero][:2], []
            for i, (x, y) in enumerate(panel["tiles"]):
                tile = y * truth.size + x
                texts += [f"{stock[tile]} of {cap[tile]} units", f"{(steps := truth.steps(home, tile))} step{'' if steps == 1 else 's'} away" + (" · the rule picks this one" if second and not i else "")]
        elif panel["kind"] == "collapses":
            texts = [str(len(fallen)), "collapses so far", str(len({c[1] for c in fallen})), "different residents"]
            texts += [str(sum(c[3] for c in fallen)), "on a tile that held food or water"] if second else []
        elif panel["kind"] == "totals":
            texts = [str(len({c[1] for c in fallen})), "residents collapsed", str(len(fallen)), "collapses in all", str(sum(c[3] for c in fallen)), "with food or water beneath"]
        else:
            texts = [f"{sum(stock[i] for i in springs):,}", "units of water in the springs", f"{sum(stock[i] == cap[i] for i in springs)} of {len(springs)}", "springs are full"]
        if "rows" in panel:  # a value may not be there before it is spoken
            texts = texts[: 2 * sum(seconds >= r for r in panel["rows"])] or None
    expect("value panel", hud.get("panel"), texts)
    legend = None
    if on(scene.get("heatmap")):
        limit = cap[springs[0]]
        legend = ["Water per spring", "empty", *(f"{(n - 1) * limit // 4 + 1}–{n * limit // 4} units" for n in (1, 2, 3, 4))]
    elif on(layer):
        legend = ["Where residents collapsed", *(["no food or water on the tile", "food or water on the tile"] if marked else [])]
    expect("legend", hud.get("legend"), legend)
    return found


def check_sounds(truth: "Truth | dict[str, Truth]", cut: dict, frames: list[dict], levels: list[float]) -> list[str]:
    """Every sound belongs to a stored event of its kind, starts when that event appears, and nothing else is heard. `levels`: the track of sounds, per hundredth of a second."""
    found, allowed = [], set()
    for scene in cut["scenes"]:
        for sound in scene.get("sounds", []):
            name, at = f"sound '{sound['kind']}' for event {sound['seq']}", sound["at"]
            if (sound["kind"], sound["seq"], scene.get("hero", cut["hero"]) if sound["kind"] == "fall" else None) not in of_scene(truth, scene).heard:
                found.append(f"{name}: no such event is stored")
            inside = [f for f in frames if scene["start"] <= f["frame"] / cut["fps"] < scene["end"]]
            shown = next((f["frame"] / cut["fps"] for f in inside if f["hud"]["seq"] >= sound["seq"]), None)
            if shown is None or not -0.001 <= shown - at <= 1.001 / cut["fps"] or inside[0]["hud"]["seq"] >= sound["seq"]:
                found.append(f"{name}: at {at:.2f} s, but the event appears at {shown} s")
            first = round(at * 100)
            if max(levels[first : first + 10], default=-90) < -50:
                found.append(f"{name}: is not in the track")
            allowed |= set(range(first - 1, first + 100))
    if stray := [i for i, v in enumerate(levels) if v > -70 and i not in allowed]:
        found.append(f"a sound without an event at {stray[0] / 100} s")
    return found


CHIP_VALUE = re.compile(r"(Health|Thirst|Hunger|Water) (\d+)(?: → (\d+))?(?: → (\d+))?")


def check_chips(truth: "Truth | dict[str, Truth]", cut: dict, frames: list[dict]) -> list[str]:
    """While an approved text is on screen, the last number it states for the resident must still be the current one."""
    found, runs = [], truth
    column = {"Health": 2, "Hunger": 3, "Thirst": 4, "Water": 5}
    for frame in frames:
        scene = sim_time(cut, frame["frame"] / cut["fps"])[0]
        truth, hero = of_scene(runs, scene), int(scene.get("hero", cut["hero"])[4:])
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
            elsewhere = [e for e in sentence["evidence"] if "run_id" in board and e["run_id"] != board["run_id"]]  # this video shows another run in this scene
            cited = [e["event_seq"] for e in sentence["evidence"] if e not in elsewhere]
            late = [s for s in cited if now < s <= last]
            if late:
                found.append(f"{sentence['sentence_id']} ends before events {late} are shown")
            rows.append({"sentence_id": sentence["sentence_id"], "classification": sentence["classification"], "scene": scene["scene"], "from": round(spoken["from"], 3), "to": round(spoken["to"], 3),
                         "frames": [round(spoken["from"] * cut["fps"]), round(spoken["to"] * cut["fps"])], "events_on_screen": [first, now],
                         "cited_shown_in_scene": [s for s in cited if first <= s <= now], "cited_from_other_scenes_or_not_shown": [s for s in cited if not first <= s <= now],
                         **({"world": scene["world"], "scope": sentence["scope"], "cited_from_other_worlds": elsewhere, "datasets": sentence["datasets"]} if "world" in scene else {})})  # fmt: skip
    return found, rows


def check_frames(truth: "Truth | dict[str, Truth]", cut: dict, storyboard: dict, frames: list[dict]) -> list[str]:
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
