"""Checks behind every narration sentence (ADR 0009). A failed check raises ProofError, so no script is written."""
import copy
import json
from pathlib import Path

from app.persistence.store import RunStore, event_core
from app.services.rules import BASE, decide_of
from app.services.simulation import check_stored
from genesis.actions import INCAPACITATED_ACTIONS
from genesis.config import RunConfig
from genesis.engine import TICKS_PER_DAY
from genesis.event_view import event_views
from genesis.models import State
from genesis.reducer import Projection


ROOT = Path(__file__).resolve().parents[2]


class ProofError(ValueError):
    """The stored run does not support a sentence."""


def need(condition: bool, message: str) -> None:
    if not condition:
        raise ProofError(message)


class Run:
    """Everything the checks need from one stored run, read once and never written."""

    def __init__(self, database: Path, run_id: str, people: set[str], decision_seqs: set[int], figures: dict[str, Path] | None = None):
        """`figures`: result files of this run that a sentence may quote, by name."""
        self.figures = figures or {}
        with RunStore(database) as store:
            check_stored(store, run_id)
            row = store.run(run_id)
            self.run_id, self.last_tick = run_id, row["last_tick"]
            config = json.loads(row["config_json"])
            self.mode, scenario = config["mode"], RunConfig.from_dict(config).scenario
            self.scenario, self.seed, self.rules = config["scenario_version"], config["seed"], row["engine_version"]
            initial = json.loads(next(store.checkpoints(run_id))["state_json"])
            cores = [event_core(r) for r in store.events(run_id)]
        decision_ticks = {core["tick"] for core in cores if core["seq"] in decision_seqs}
        self.size, self.population = initial["width"], len(initial["npcs"])
        self.views: dict[int, dict] = {}
        self.history = {npc: {} for npc in people}  # npc -> tick -> state after that tick
        self.levels = {t["index"]: [(0, t["stock"])] for t in initial["tiles"] if t["resource"]}
        self.actions = {npc: [] for npc in people}
        for view in event_views(run_id, initial, cores):
            for change in view["resource_changes"] if view["duplicates_seq"] is None else []:
                if change["location"] == "tile":
                    level = self.levels[int(change["id"])]
                    level.append((view["seq"], level[-1][1] + change["delta"]))
            if view["kind"] == "metabolism_changed":
                view = view | {side: {p: view[side][p] for p in people} for side in ("before", "after")}
                self.views[view["seq"]] = view
            elif people & {view["actor_id"], view["target_id"]}:
                self.views[view["seq"]] = view
                if view["kind"] in ("action_completed", "action_rejected") and view["actor_id"] in people:
                    self.actions[view["actor_id"]].append(view)
        projection, self.decisions = Projection(initial), {}
        self.collapses: list[tuple[int, str, int]] = []  # event, resident, tile; everyone in the run
        for core in cores:
            projection.apply(core)
            if core["kind"] == "metabolism_changed":
                for change in core["payload"]["changes"]:
                    if change["before"]["health"] > 0 == change["after"]["health"]:
                        fallen = projection.people[change["npc_id"]]
                        self.collapses.append((core["seq"], fallen["id"], fallen["y"] * self.size + fallen["x"]))
            if core["kind"] == "metabolism_changed" and core["tick"] in decision_ticks:
                self.decisions[core["tick"]] = State.from_canonical(copy.deepcopy(projection.state), scenario)
            elif core["kind"] == "tick_state":
                for npc in people:
                    p = projection.people[npc]
                    self.history[npc][core["tick"]] = {k: p[k] for k in ("x", "y", "health", "hunger", "thirst", "energy")}
        self.world = State.from_canonical(initial, scenario).world
        self.resources = {t["index"]: t["resource"] for t in initial["tiles"]}

    def view(self, seq: int) -> dict:
        need(seq in self.views, f"event {seq} is not in the run or concerns nobody in the cast")
        return self.views[seq]

    def stock(self, tile: int, seq: int) -> int:
        """Units on a tile right after event `seq`."""
        return [value for at, value in self.levels[tile] if at <= seq][-1]


def _path(value, path: str):
    for key in path.split("."):
        value = value[key]
    return value


class Proof:
    """Runs the checks of one sentence and collects its evidence and the numbers it may state."""

    def __init__(self, run: Run):
        self.run, self.evidence, self.slots, self.rules, self.methods = run, {}, {}, [], []

    def cite(self, *seqs: int) -> None:
        for seq in seqs:
            view = self.run.view(seq)
            self.evidence[seq] = {"run_id": self.run.run_id, "tick": view["tick"], "event_seq": seq, "event_id": view["event_id"]}

    def check(self, name: str, *args) -> None:
        try:
            getattr(self, f"_{name}")(*args)
        except (LookupError, TypeError, AttributeError, StopIteration) as exc:  # the data do not have what the sentence speaks of
            raise ProofError(f"check {name}{args} does not fit the run: {exc!r}") from exc

    # --- facts stated by events
    def _fact(self, seq: int, path: str, value) -> None:
        self.cite(seq)
        actual = _path(self.run.view(seq), path)
        need(actual == value, f"event {seq}: {path} is {actual!r}, not {value!r}")

    def _act(self, seq: int, actor: str, action: str, target: str | None = None, resource: str | None = None) -> None:
        view = self.run.view(seq)
        self.cite(seq)
        found = (view["kind"], view["actor_id"], view["action"]["type"], view["target_id"], view["action"]["resource"])
        need(found == ("action_completed", actor, action, target, resource), f"event {seq} is {found}")

    def _collapse(self, seq: int, npc: str) -> None:
        self._fact(seq, "kind", "metabolism_changed")
        levels = [self.run.view(seq)[side][npc]["needs"]["health"] for side in ("before", "after")]
        need(levels[0] > 0 == levels[1], f"event {seq}: health of {npc} goes {levels}")

    def _takes_last(self, seq: int, actor: str, tile: int) -> None:
        self._act(seq, actor, "GATHER", None, self.run.resources[tile])
        need(self.run.view(seq)["action"]["target_tile"] == tile and self.run.stock(tile, seq) == 0, f"event {seq} does not empty tile {tile}")

    def _stock(self, tile: int, seq: int, value: int) -> None:
        self.cite(seq)
        need(self.run.stock(tile, seq) == value, f"tile {tile} holds {self.run.stock(tile, seq)} after event {seq}")

    def _at(self, npc: str, tick: int, tile: int) -> None:
        state = self.run.history[npc][tick]
        need(state["y"] * self.run.size + state["x"] == tile, f"{npc} is not on tile {tile} at tick {tick}")
        self.cite([v["seq"] for v in self.run.actions[npc] if v["tick"] == tick][-1])

    def _steady(self, npc: str, field: str, value: int, first: int, last: int) -> None:
        """The value held after every tick of a period; the first and last own events are cited."""
        need(all(self.run.history[npc][t][field] == value for t in range(first, last + 1)), f"{npc}: {field} is not always {value}")
        own = [v["seq"] for v in self.run.actions[npc] if first <= v["tick"] <= last]
        self.cite(own[0], own[-1])

    def _before(self, *seqs: int) -> None:
        need(list(seqs) == sorted(set(seqs)), f"events {seqs} are not in this order")
        self.cite(*seqs)

    def _same_hour(self, a: int, b: int) -> None:
        self.cite(a, b)
        need(self.run.view(a)["tick"] == self.run.view(b)["tick"], f"events {a} and {b} are in different ticks")

    # --- facts derived with an engine rule
    def _nearest(self, seq: int) -> None:
        """The goal of a MOVE is the nearest tile that had stock when the NPC decided."""
        view = self.run.view(seq)
        need(self.run.rules == BASE, f"the run follows other rules ({self.run.rules}), so the nearest tile is not what was looked for")
        state, action = self.run.decisions[view["tick"]], view["action"]
        npc = state.find(view["actor_id"])
        found = state.world.nearest_stocked(npc.tile, {action["resource"]}, state.stocks)
        need(found[action["resource"]] == action["target_tile"], f"event {seq}: the goal is not the nearest stocked tile")
        self.cite(seq)
        self.rules.append("nearest_stocked_goal")

    def _nearest_not_fullest(self, seq: int) -> None:
        """When the NPC chose the nearest stocked tile, another tile of that resource held more."""
        self._nearest(seq)
        view = self.run.view(seq)
        state, action = self.run.decisions[view["tick"]], view["action"]
        most = max(state.stocks[t] for t, r in self.run.resources.items() if r == action["resource"])
        need(state.stocks[action["target_tile"]] < most, f"event {seq}: the goal is the fullest tile as well")

    def _redirected(self, old_move: int, taken: int, new_action: int) -> None:
        """The NPC gave up a goal because it was empty: with one unit left there, the policy would have kept it."""
        old, last, new = (self.run.view(s) for s in (old_move, taken, new_action))
        tile, npc_id = old["action"]["target_tile"], old["actor_id"]
        self._before(old_move, taken, new_action)
        self._takes_last(taken, last["actor_id"], tile)
        need(new["actor_id"] == npc_id != last["actor_id"], "the redirected NPC differs or emptied the tile itself")
        state = self.run.decisions[new["tick"]]
        need(state.stocks[tile] == 0, f"tile {tile} had stock again at tick {new['tick']}")
        decide = decide_of(self.run.rules)
        need(decide(state, state.find(npc_id)).to_dict() == new["action"], f"event {new_action} is not the policy's choice")
        state = state.copy()
        state.stocks[tile] = 1
        kept = decide(state, state.find(npc_id))
        need(kept.target_tile == tile, f"with one unit on tile {tile} the choice would be {kept}")
        self.rules.append("goal_emptied")

    def _cannot_walk_or_gather(self, npc: str, first: int, last: int) -> None:
        need(not {"MOVE", "GATHER"} & set(INCAPACITATED_ACTIONS), "the engine rule changed")
        own = [v for v in self.run.actions[npc] if first <= v["tick"] <= last]
        need(all(v["action"]["type"] in INCAPACITATED_ACTIONS for v in own), f"{npc} did something else while down")
        self.cite(own[0]["seq"], own[-1]["seq"])
        self.rules.append("incapacitated_actions")

    def _rest_blocked_by(self, seq: int, npc: str, field: str) -> None:
        """A REST that did not heal, with only this need at 70 or more."""
        self._act(seq, npc, "REST")
        before, after = (self.run.view(seq)[side][npc]["needs"] for side in ("before", "after"))
        other = {"hunger": "thirst", "thirst": "hunger"}[field]
        need(before["health"] == after["health"] < 100 and before[field] >= 70 > before[other], f"event {seq}: {field} alone does not block healing")
        self.rules.append("rest_heals_below_70")

    def _heals(self, seq: int, npc: str) -> None:
        self._act(seq, npc, "REST")
        view = self.run.view(seq)
        need(view["before"][npc]["needs"]["health"] < view["after"][npc]["needs"]["health"], f"event {seq} does not heal")

    def _fixed_rules(self) -> None:
        need(self.run.mode == "rule", "the run is not rule-only")
        self.rules.append("fixed_rules")

    def _thirst_drains(self, seq: int, npc: str) -> None:
        """Health fell in an hour in which only thirst was at 90 or more."""
        self._fact(seq, "kind", "metabolism_changed")
        before, after = (self.run.view(seq)[side][npc]["needs"] for side in ("before", "after"))
        need(after["thirst"] >= 90 > after["hunger"] and after["health"] == max(0, before["health"] - 3) < before["health"], f"event {seq}: thirst alone does not explain {before} to {after}")
        self.rules.append("needs_drain_health")

    def _drinks_own_water(self, seq: int, npc: str) -> None:
        """The water that was drunk came from what the resident carried, not from the ground."""
        self._act(seq, npc, "DRINK")
        taken = [(c["location"], c["id"], c["resource"]) for c in self.run.view(seq)["resource_changes"] if c["delta"] < 0]
        need(taken == [("npc", npc, "water")], f"event {seq} takes water from {taken}")

    # --- numbers; a template can only state a number through one of these
    def _resident(self, slot: str, npc: str) -> None:
        need(npc in self.run.history, f"{npc} is not in the cast")
        self.slots[slot] = ("name", npc.removeprefix("npc-"))

    def _value(self, slot: str, seq: int, path: str) -> None:
        self.cite(seq)
        self.slots[slot] = ("number", _path(self.run.view(seq), path))

    def _units(self, slot: str, tile: int, seq: int) -> None:
        self.cite(seq)
        self.slots[slot] = ("number", self.run.stock(tile, seq))

    def _received(self, slot: str, seq: int, npc: str) -> None:
        self.cite(seq)
        self.slots[slot] = ("number", sum(c["delta"] for c in self.run.view(seq)["resource_changes"] if c["id"] == npc))

    def _hours(self, slot: str, a: int, b: int) -> None:
        self._before(a, b)
        self.slots[slot] = ("number", self.run.view(b)["tick"] - self.run.view(a)["tick"])

    def _steps(self, slot: str, npc: str, tick: int, tile: int, seq: int) -> None:
        """Walking distance from where the resident stood after `tick`; `seq` is a later event of the same hour of decision."""
        self.cite(seq)
        state = self.run.history[npc][tick]
        reached = layer = {state["y"] * self.run.size + state["x"]}
        steps = 0
        while tile not in reached:
            layer = {n for t in layer for n in self.run.world.neighbors[t]} - reached
            need(bool(layer), f"tile {tile} cannot be reached")
            reached, steps = reached | layer, steps + 1
        self.methods.append(f"Số bước đi ngắn nhất từ vị trí của {npc} sau tick {tick} tới ô {tile}.")
        self.slots[slot] = ("number", steps)

    def _heading_there(self, slot: str, tile: int, before: int, others: tuple[str, ...]) -> None:
        """Residents whose latest action before event `before` was a MOVE towards this tile."""
        for npc in others:
            latest = [v for v in self.run.actions[npc] if v["seq"] < before][-1]
            need(latest["action"]["type"] == "MOVE" and latest["action"]["target_tile"] == tile, f"{npc} was not heading for tile {tile}")
            self.cite(latest["seq"])
        self.slots[slot] = ("number", len(others))

    def _collapse_count(self, times: str | None, people: str | None, stocked: str | None) -> None:
        """Collapses of everyone in the run. `stocked`: food or water was on the tile at the very moment of the collapse."""
        fallen = self.run.collapses
        on_stock = [c for c in fallen if self.run.resources[c[2]] in ("food", "water") and self.run.stock(c[2], c[0]) > 0]
        self.cite(fallen[0][0], fallen[-1][0])
        self.methods.append("Mỗi lần gục là một lần máu của một cư dân đi từ trên 0 về 0; đếm mọi cư dân trong cả run. Tồn kho của ô lấy ngay sau chính sự kiện đó. Hai sự kiện được dẫn là lần đầu và lần cuối.")
        for slot, value in ((times, len(fallen)), (people, len({c[1] for c in fallen})), (stocked, len(on_stock))):
            if slot:
                self.slots[slot] = ("number", value)

    def _full_tiles(self, slot: str, resource: str, seq: int) -> None:
        """Tiles whose stock equals their limit after the last event of the run."""
        self._run_ends(seq)
        self.methods.append("Ô đầy: tồn kho bằng đúng giới hạn của ô, sau sự kiện cuối cùng của run.")
        self.slots[slot] = ("number", sum(level[-1][1] == self.run.world.cap[t] for t, level in self.run.levels.items() if self.run.resources[t] == resource))

    def _day(self, slot: str, seq: int) -> None:
        self.cite(seq)
        self.slots[slot] = ("number", (self.run.view(seq)["tick"] - 1) // TICKS_PER_DAY + 1)

    def _hour_of_day(self, slot: str, seq: int) -> None:
        self.cite(seq)
        self.slots[slot] = ("number", (self.run.view(seq)["tick"] - 1) % TICKS_PER_DAY)

    def _full_days_at(self, slot: str, npc: str, field: str, value: int) -> None:
        """Whole days from the start during which the value never changed."""
        history = self.run.history[npc]
        first = next((t for t in sorted(history) if history[t][field] != value), self.run.last_tick + 1)
        self._steady(npc, field, value, 1, first - 1)
        self.methods.append(f"{field} của {npc} bằng {value} sau mọi tick từ 1 đến {first - 1}; hai sự kiện được dẫn là đầu và cuối đoạn.")
        self.slots[slot] = ("number", (first - 1) // TICKS_PER_DAY)

    def _goal_number(self, slot: str, first_move: int, seq: int) -> None:
        """Position of this goal among the different tiles the NPC headed for, in order, since `first_move`."""
        view = self.run.view(seq)
        npc, resource = view["actor_id"], view["action"]["resource"]
        moves = [v for v in self.run.actions[npc] if first_move <= v["seq"] <= seq and v["action"]["type"] == "MOVE"]
        need(all(v["action"]["resource"] == resource for v in moves), "another resource was sought in between")
        goals = list(dict.fromkeys(v["action"]["target_tile"] for v in moves))
        need(goals[-1] == view["action"]["target_tile"], "the NPC returned to an earlier goal")
        gathered = [v["seq"] for v in self.run.actions[npc] if first_move <= v["seq"] <= seq and v["action"]["type"] == "GATHER"]
        need(not gathered, "something was gathered in between")
        self.cite(first_move, seq)
        self.slots[slot] = ("ordinal", len(goals))

    def _population(self, slot: str) -> None:
        self.cite(next(s for s, v in self.run.views.items() if v["kind"] == "metabolism_changed"))
        self.methods.append("Đếm NPC trong checkpoint tick 0; sự kiện được dẫn liệt kê đủ mọi NPC.")
        self.slots[slot] = ("number", self.run.population)

    def _island(self, slot: str, resource: str, seq: int) -> None:
        """Units left on the whole map after the last event of the run."""
        self._run_ends(seq)
        self.methods.append("Cộng tồn kho mọi ô sau sự kiện cuối cùng của run (checkpoint tick cuối).")
        self.slots[slot] = ("number", sum(level[-1][1] for t, level in self.run.levels.items() if self.run.resources[t] == resource))

    def _near(self, steps_slot: str, units_slot: str, npc: str, resource: str, steps: int, seq: int) -> None:
        """Units left at the end of the run on tiles within this walking distance of an NPC."""
        self._run_ends(seq)
        state = self.run.history[npc][self.run.last_tick]
        reached = layer = {state["y"] * self.run.size + state["x"]}
        for _ in range(steps):
            layer = {n for tile in layer for n in self.run.world.neighbors[tile]} - reached
            reached = reached | layer
        self.slots[steps_slot] = ("number", steps)
        self.slots[units_slot] = ("number", sum(level[-1][1] for t, level in self.run.levels.items() if t in reached and self.run.resources[t] == resource))
        self.methods.append(f"Cộng tồn kho {resource} trên các ô cách {npc} tối đa {steps} bước đi, sau sự kiện cuối cùng của run.")

    def _figure(self, slot: str, path: str, seq: int, name: str) -> None:
        """A count over all residents of this run, from a stored result file that covers the same run (ADR 0011, 0012)."""
        self._run_ends(seq)
        need(name in self.run.figures, f"{name} is not a result file of this episode")
        file = self.run.figures[name]
        found = next((r for r in json.loads(file.read_text(encoding="utf-8"))["runs"] if r["run_id"] == self.run.run_id), None)
        need(found is not None, f"{file.name} does not cover this run")
        self.methods.append(f"{path} trong {file.relative_to(ROOT).as_posix()}, cùng run_id.")
        self.slots[slot] = ("number", _path(found, path))

    def _run_ends(self, seq: int) -> None:
        self._fact(seq, "tick", self.run.last_tick)


RULES = {
    "nearest_stocked_goal": "Luật chọn mục tiêu: đi tới ô gần nhất còn tài nguyên. Đã tính lại trên trạng thái lúc NPC quyết định.",
    "goal_emptied": "NPC đổi mục tiêu vì ô cũ đã cạn. Đã chạy lại hàm quyết định: nếu ô cũ còn 1 đơn vị thì NPC vẫn chọn ô đó.",
    "incapacitated_actions": "Luật engine: khi máu bằng 0, chỉ được DRINK, EAT, REST, WAIT.",
    "fixed_rules": "Run ở chế độ rule: mọi hành động do hàm quyết định cố định chọn, không có mô hình AI.",
    "needs_drain_health": "Luật engine: mỗi giờ mất 3 máu khi khát từ 90, và thêm 3 khi đói từ 90.",
    "rest_heals_below_70": "Luật engine: REST chỉ hồi máu khi cả đói và khát đều dưới 70.",
}
