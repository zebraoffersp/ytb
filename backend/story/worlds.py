"""Sentences about several stored runs, and about an experiment over many seeds (ADR 0015, step 1).

Every sentence has one scope: `one_world`, `worlds` (two or more runs of this episode) or `seed_set` (all seeds of an experiment).
What the picture shows is always one world; a sentence that speaks of another one has to name it.
"""
import json
import math
import re
from pathlib import Path
from statistics import median

from app.services.rules import decide_of
from experiments import water as spring_rules
from genesis import policy
from genesis.engine import TICKS_PER_DAY

from . import trips
from .beats import INFERRED, OBSERVED
from .narrative import DRAMATIZED, QUESTION, build_scene, check_wording, render, spoken_words
from .proof import ROOT, RULES, Proof, ProofError, Run, need

MAX_SCENES = 16  # an episode of several runs needs a scene for every change of world; one of a single run keeps the limit of story.narrative
ONE, SEVERAL, SEEDS = "one_world", "worlds", "seed_set"
RESULTS = "genesis-experiment-result-v1"
WORLD_RULES = RULES | {"rule_choice": "Đã chạy lại hàm quyết định mà run ghi nhận, trên trạng thái lúc NPC quyết định; kết quả đúng là hành động đã lưu.",
                       "stock_ignored": "Đã chạy lại hàm quyết định của run với mọi suối còn nước chỉ còn một đơn vị, rồi với mọi suối đó đầy; lựa chọn của mọi cư dân đang đi lấy nước không đổi.",
                       "stock_used": "Đã chạy lại hàm quyết định của run với mọi suối còn nước chỉ còn một đơn vị; lựa chọn đổi.",
                       "others_used": "Đã chạy lại hàm quyết định của run như thể không ai khác vừa đi lấy nước; lựa chọn đổi.",
                       "water_goal_only": "Đã chạy các hàm quyết định của những run này trên cùng một trạng thái, cho mọi cư dân; khác biệt chỉ đến từ suối được chọn, kể cả khi đi lấy nước và một việc khác có điểm bằng nhau."}
WATER = "water"

# Runs next to each other show what differs, not by which path one thing led to another. One world is not a sample.
CAUSAL = re.compile(r"\b(caus\w*|leads? to|led to|due to|therefore|thus|hence|thanks to|results? in|resulted in|makes?|made|prov(?:e|es|ed|en)|"
                    r"gây ra|dẫn đến|dẫn tới|khiến|nhờ|do đó|vì vậy|vì thế|cho nên|chứng minh)\b", re.I)  # fmt: skip
GENERAL = re.compile(r"\b(typical\w*|usual\w*|in general|generally|always|normally|on average|everywhere|most islands|every island|any island|real (?:world|life|people|society)|"
                     r"thường|luôn|nói chung|trung bình|mọi hòn đảo|ngoài đời|xã hội thật)\b", re.I)  # fmt: skip
MANY = {"en": re.compile(r"\b(islands|seeds)\b", re.I), "vi": re.compile(r"\b(hòn đảo|seed)\b", re.I)}
UNITS = {"residents": {"en": "residents", "vi": "cư dân"}, "trips": {"en": "trips", "vi": "chuyến"}}
ELSEWHERE = re.compile(r"\b(another world|thế giới khác)\b", re.I)  # the picture before and the picture now; both carry the name of their world
RULE = re.compile(r"\b(?:Rule|Luật) ([A-Z])\b")  # by its letter in the experiment
CLOCK = {"day": re.compile(r"\b(?:day|ngày)\s+\{(\w+)\}", re.I), "hour_of_day": re.compile(r"\b(?:hour|giờ)\s+\{(\w+)\}", re.I)}  # "in 30 days" is a length and has the number first


def check_claims(text: str, words: list[str]) -> None:
    for pattern, what in ((CAUSAL, "a cause"), (GENERAL, "more than was measured")):
        found = pattern.search(text)
        need(not found, f"{found and found.group()!r} claims {what}: {text}")
    for word in words:
        need(not re.search(rf"\b{re.escape(word)}\b", text, re.I), f"{word!r} is not used in this episode: {text}")


def fewer(rows: dict[tuple[str, int], dict], seeds: list[int], policy: str, base: str) -> dict:
    """The paired comparison, worked out from the rows: how many fewer residents are affected under `policy`, seed by seed."""
    reduction = {s: rows[base, s]["residents_affected"] - rows[policy, s]["residents_affected"] for s in seeds}
    values = list(reduction.values())
    return {"reduction_by_seed": {str(s): v for s, v in reduction.items()}, "seeds_better": sum(v > 0 for v in values), "seeds_worse": sum(v < 0 for v in values), "seeds_equal": sum(v == 0 for v in values),
            "median_reduction": float(median(values))}  # fmt: skip


class Study:
    """Result file of an experiment, refused unless its pairs are complete and its aggregates follow from its rows."""

    def __init__(self, name: str, file: Path, stated, worlds: dict):
        """`stated` is the entry of the manifest."""
        data = json.loads(file.read_text(encoding="utf-8"))
        self.name, self.stated, self.sha256 = name, stated, stated.sha256
        self.file = file.relative_to(ROOT).as_posix() if file.is_relative_to(ROOT) else file.name
        need(data.get("format") == RESULTS, f"{name}: is not a result file of an experiment")
        need(data["technical"]["status"] == "TECHNICAL_PASS", f"{name}: the experiment is technically not valid")
        self.seeds, policies = stated.seeds, stated.policies
        need(self.seeds == sorted(set(self.seeds)), f"{name}: the seeds are not in order, or one is there twice")
        here, self.rows, unlisted = {w.stored.run_id: w for w in worlds.values()}, {}, []
        for row in data["runs"]:
            key = (row["policy"], row["seed"])
            need(row["residents_affected"] == len(set(row["affected"])), f"{name}: {key} counts {row['residents_affected']} residents and lists {len(set(row['affected']))}")
            if world := here.get(row["run_id"]):
                found = (row["state_hash"], row["event_head_hash"], row["start_state_hash"], row["seed"], row["rules"])
                need(found == (world.stored.state_hash, world.stored.event_head_hash, world.start_state_hash, world.seed, world.stored.rules), f"{name}: {key} is not the run that the world {world.key} shows")
            if row["seed"] not in self.seeds:
                unlisted += [] if world else [key]
                continue
            need(key not in self.rows, f"{name}: {key} is there twice")
            need(row["rules"] == policies.get(row["policy"]), f"{name}: {key} was made with {row['rules']}, the manifest says {policies.get(row['policy'])}")
            self.rows[key] = row
        need(not unlisted, f"{name}: rows that belong neither to the seeds nor to a world of the episode: {unlisted}")
        need(self.rows.keys() == {(p, s) for p in policies for s in self.seeds}, f"{name}: not every seed has a run of every policy")
        for seed in self.seeds:
            need(len({self.rows[p, seed]["start_state_hash"] for p in policies}) == 1, f"{name}: the runs of seed {seed} do not start from the same state")
        self.results = {}
        for title, stored in data["hypothesis"].items():
            policy, _, base = title.partition(" against ")
            need({policy, base} <= policies.keys(), f"{name}: {title} speaks of a policy that the manifest does not list")
            found = self.results[policy, base] = fewer(self.rows, self.seeds, policy, base)
            wrong = [k for k in found if stored.get(k) != found[k]]
            need(not wrong, f"{name}: {title}: {', '.join(wrong)} does not follow from the rows")

    def medians(self, policies: list[str]) -> dict[str, float]:
        return {p: median(self.rows[p, s]["residents_affected"] for s in self.seeds) for p in policies}

    def newly(self, policy: str, base: str) -> list[int]:
        """Per seed: residents who collapse under `policy` and never under `base`."""
        return [len(set(self.rows[policy, s]["affected"]) - set(self.rows[base, s]["affected"])) for s in self.seeds]

    def result(self, policy: str, base: str) -> dict:
        need((policy, base) in self.results, f"{self.name}: {policy} against {base} is not a comparison of this experiment")
        return self.results[policy, base]


class Trips:
    """Counts of story.trips, refused unless they are those of the same runs. Shares are worked out from the rows."""

    results: dict = {}

    def __init__(self, name: str, file: Path, stated, studies: list[Study]):
        data = json.loads(file.read_text(encoding="utf-8"))
        self.name, self.stated, self.sha256, self.seeds = name, stated, stated.sha256, stated.seeds
        self.file = file.relative_to(ROOT).as_posix() if file.is_relative_to(ROOT) else file.name
        need(data.get("format") == trips.FORMAT, f"{name}: does not hold counted trips")
        self.rows = {(r["policy"], r["seed"]): r for r in data["runs"] if r["seed"] in self.seeds}
        need(self.rows.keys() == {(p, s) for p in stated.policies for s in self.seeds}, f"{name}: not every seed has a run of every policy")
        twin = next((s for s in studies if s.seeds == self.seeds and s.stated.policies == stated.policies), None)
        need(twin is not None, f"{name}: there is no result file of the same experiment to compare with")
        for key, r in self.rows.items():
            need((r["run_id"], r["event_head_hash"], r["rules"]) == tuple(twin.rows[key][k] for k in ("run_id", "event_head_hash", "rules")), f"{name}: {key} counts another run than the experiment has")
            need(r["finished"] == r["took_water"] + r["refused"] + r["found_empty"] + r["changed_before_empty"] <= r["started"] and r["started_to_little"] <= r["started"], f"{name}: the counts of {key} do not add up")

    def share(self, policy: str, field: str) -> float:
        """Percent of all trips of all seeds: those that begin towards little water, or that end by a change of goal."""
        whole = {"started_to_little": "started", "changed_before_empty": "finished"}[field]
        rows = [self.rows[policy, s] for s in self.seeds]
        return 100 * sum(r[field] for r in rows) / sum(r[whole] for r in rows)


class WorldProof(Proof):
    """The checks of one run that only a manifest of several runs may use."""

    def _chose_by_rule(self, seq: int) -> None:
        """The stored action is what the decision function recorded in this run gives, whichever it is."""
        view = self.run.view(seq)
        state = self.run.decisions[view["tick"]]
        chosen = decide_of(self.run.rules)(state, state.find(view["actor_id"])).to_dict()
        need(chosen == view["action"], f"event {seq}: the rule gives {chosen}")
        self.cite(seq)
        self.rules.append("rule_choice")

    def _whole_run(self, npc: str) -> None:
        own = self.run.actions[npc]
        self.cite(own[0]["seq"], own[-1]["seq"])

    def _never_at_zero(self, npc: str) -> None:
        low = [t for t, s in self.run.history[npc].items() if s["health"] == 0]
        need(not low and not self.collapses(npc), f"{npc}: health is zero after tick {low[:1]}")
        self._whole_run(npc)
        self.methods.append(f"Máu của {npc} trên 0 sau mọi tick từ 1 đến {self.run.last_tick}; hai sự kiện được dẫn là hành động đầu và cuối.")

    def _days_in_run(self, slot: str) -> None:
        events = [s for s, v in self.run.views.items() if v["kind"] == "metabolism_changed"]
        self.cite(events[0], events[-1])
        need(self.run.last_tick % TICKS_PER_DAY == 0, "the run does not end with a day")
        self.methods.append("Số tick của run chia cho 24.")
        self.slots[slot] = ("number", self.run.last_tick // TICKS_PER_DAY)

    # --- which information a rule uses: the same decision again, with one thing changed. No simulation step is made.
    def _again(self, seq: int, change) -> tuple[dict, dict]:
        """(decision as recorded, decision after `change`) of the resident of a MOVE to water."""
        self._chose_by_rule(seq)
        action = self.run.view(seq)["action"]
        need((action["type"], action["resource"]) == ("MOVE", WATER), f"event {seq} is not a walk to water")
        return action, self._choice(self.run.view(seq), change)

    def _choice(self, view: dict, change) -> dict:
        state = self.run.decisions[view["tick"]].copy()
        change(state)
        return decide_of(self.run.rules)(state, state.find(view["actor_id"])).to_dict()

    def _fill(self, full: bool):
        def change(state) -> None:
            for tile, resource in self.run.resources.items():
                if resource == WATER and state.stocks[tile] > 0:
                    state.stocks[tile] = state.world.cap[tile] if full else 1

        return change

    def _ignores_stock(self, seq: int) -> None:
        """For everyone who walks to water in that hour, not only the resident of the event."""
        for full in (False, True):
            action, other = self._again(seq, self._fill(full))
            need(action == other, f"event {seq}: with other amounts of water the choice is {other}")
            state, changed = self.run.decisions[self.run.view(seq)["tick"]], self.run.decisions[self.run.view(seq)["tick"]].copy()
            self._fill(full)(changed)
            decide = decide_of(self.run.rules)
            for npc in state.npcs:
                first = decide(state, npc).to_dict()
                if (first["type"], first["resource"]) == ("MOVE", WATER):
                    need(decide(changed, changed.find(npc.id)).to_dict() == first, f"event {seq}: {npc.id} would choose otherwise with other amounts")
        self.rules.append("stock_ignored")

    def _uses_stock(self, seq: int) -> None:
        action, other = self._again(seq, self._fill(False))
        need(action != other, f"event {seq}: the amounts of water make no difference to this choice")
        self.rules.append("stock_used")

    def _uses_others(self, seq: int) -> int:
        def alone(state) -> None:
            for npc in state.npcs:
                if npc.id != self.run.view(seq)["actor_id"]:
                    npc.last_action = None

        action, other = self._again(seq, alone)
        need(action != other, f"event {seq}: the others make no difference to this choice")
        self.rules.append("others_used")
        return other["target_tile"]

    def _outweighed_by_others(self, seq: int, tile: int) -> None:
        """This spring, and no other, would have been the goal if nobody else had been on the way."""
        found = self._uses_others(seq)
        need(found == tile, f"event {seq}: without the others the goal is tile {found}, not {tile}")

    def _residents_affected(self, slot: str) -> None:
        events = self.run.collapses
        self.cite(events[0][0], events[-1][0])
        self.methods.append("Đếm cư dân có ít nhất một lần gục trong cả run; hai sự kiện được dẫn là lần gục đầu và cuối.")
        self.slots[slot] = ("number", len({who for _, who, _ in events}))

    def collapses(self, npc: str) -> list[int]:
        return [seq for seq, who, _ in self.run.collapses if who == npc]

    def _collapses_of(self, slot: str, npc: str) -> None:
        fallen = self.collapses(npc)
        if fallen:
            self.cite(*fallen)
        else:
            self._whole_run(npc)
        self.methods.append(f"Đếm số lần máu của {npc} đi từ trên 0 về 0 trong cả run.")
        self.slots[slot] = ("number", len(fallen))


class Telling:
    """All checks of one sentence, made in as many worlds as it speaks of. Offers what story.narrative reads from a Proof."""

    def __init__(self, book: "Book", home: str):
        self.book, self.home, self.proofs, self.studies = book, home, {}, []
        self.slots, self.rules, self.methods, self.filled_by = {}, [], [], {}

    def proof(self, world: str) -> WorldProof:
        return self.proofs.setdefault(world, WorldProof(self.book.runs[world]))

    def check(self, name: str, world: str, *args) -> None:
        if across := getattr(self, f"_{name}", None):
            before = dict(self.slots)
            try:
                across(*args)
            except (LookupError, TypeError, AttributeError, StopIteration) as exc:
                raise ProofError(f"check {name}{args} does not fit the runs: {exc!r}") from exc
            need(all(self.slots[k] == v for k, v in before.items()), f"{name}: a slot is filled twice")
            self.filled_by |= {k: name for k in self.slots.keys() - before.keys()}
            return
        proof = self.proof(world)
        have = len(proof.rules), len(proof.methods), dict(proof.slots)
        proof.check(name, *args)
        fresh = {k: v for k, v in proof.slots.items() if k not in have[2]}
        need(not fresh.keys() & self.slots.keys() and all(proof.slots[k] == v for k, v in have[2].items()), f"{name}: a slot is filled twice")
        self.slots |= fresh
        self.filled_by |= dict.fromkeys(fresh, name)
        self.rules += proof.rules[have[0] :]
        self.methods += proof.methods[have[1] :]

    # --- comparisons
    def _same_start(self, slot: str, keys: tuple[str, ...]) -> None:
        need(len(keys) > 1 and len({self.book.worlds[k].start_state_hash for k in keys}) == 1, f"{keys} do not start from the same state")
        for key in keys:
            self.proof(key).cite(next(s for s, v in self.book.runs[key].views.items() if v["kind"] == "metabolism_changed"))
        self.methods.append("Hash trạng thái tick 0 của các run bằng nhau; sự kiện được dẫn là sự kiện đầu tiên có mọi cư dân trong từng run.")
        self.slots[slot] = ("number", len(keys))

    def _first_difference(self, slot: str, npc: str, a: str, b: str) -> None:
        """First tick in which a resident does something else, from the same tile and with the same needs."""
        need(a != b, "a world is not compared with itself")
        for one, other in zip(self.book.runs[a].actions[npc], self.book.runs[b].actions[npc], strict=False):
            need(one["tick"] == other["tick"], f"{npc}: the actions do not belong to the same ticks")
            if one["action"] != other["action"]:
                before = [v["before"][npc] for v in (one, other)]
                need(before[0]["needs"] == before[1]["needs"] and before[0]["position"] == before[1]["position"], f"{npc}: needs or tile already differ at tick {one['tick']}")
                self.proof(a).cite(one["seq"])
                self.proof(b).cite(other["seq"])
                self.methods.append(f"Tick đầu tiên mà {npc} có hành động khác nhau giữa hai run; ô đứng và các nhu cầu ngay trước đó giống nhau.")
                self.slots[slot] = ("number", one["tick"])
                return
        raise ProofError(f"{npc} does the same in {a} and {b}")

    def _changed_sides(self, only_a: str, only_b: str, a: str, b: str) -> None:
        """Residents who collapse at least once in one of the two worlds and never in the other."""
        need(a != b, "a world is not compared with itself")
        fallen = {k: {who for _, who, _ in self.book.runs[k].collapses} for k in (a, b)}
        for key in (a, b):
            events = self.book.runs[key].collapses
            self.proof(key).cite(events[0][0], events[-1][0])
        self.methods.append("Một cư dân được tính khi có ít nhất một lần gục trong run này và không lần nào trong run kia; sự kiện được dẫn là lần gục đầu và cuối của mỗi run.")
        self.slots[only_a], self.slots[only_b] = ("number", len(fallen[a] - fallen[b])), ("number", len(fallen[b] - fallen[a]))

    def _both_and_neither(self, both: str, neither: str, a: str, b: str) -> None:
        """Residents who collapse at least once in each of the two worlds, and those who never do in either."""
        need(a != b, "a world is not compared with itself")
        fallen = {k: {who for _, who, _ in self.book.runs[k].collapses} for k in (a, b)}
        for key in (a, b):
            events = self.book.runs[key].collapses
            self.proof(key).cite(events[0][0], events[-1][0])
        self.methods.append("So danh sách cư dân từng gục của hai run; cư dân còn lại là số dân trừ đi mọi cư dân có trong một trong hai danh sách.")
        self.slots[both] = ("number", len(fallen[a] & fallen[b]))
        self.slots[neither] = ("number", self.book.runs[a].population - len(fallen[a] | fallen[b]))

    def _same_moment(self, a: tuple[str, int], b: tuple[str, int]) -> None:
        need(a[0] != b[0], "a world is not compared with itself")
        ticks = {self.book.runs[world].view(seq)["tick"] for world, seq in (a, b)}
        need(len(ticks) == 1, f"the events belong to the ticks {sorted(ticks)}")
        for world, seq in (a, b):
            self.proof(world).cite(seq)

    def _first_apart(self, npc: str, a: tuple[str, int], b: tuple[str, int]) -> None:
        """These two events are the first in which the resident does something else, from the same tile and with the same needs."""
        self._same_moment(a, b)
        kept, self.slots = self.slots, {}
        self._first_difference("tick", npc, a[0], b[0])
        found, self.slots = self.slots["tick"][1], kept
        need(all(self.book.runs[w].view(s)["actor_id"] == npc and self.book.runs[w].view(s)["tick"] == found for w, s in (a, b)), f"{npc} acts otherwise for the first time at tick {found}")

    def _only_water_goal(self, event: tuple[str, int], keys: tuple[str, ...]) -> None:
        """The rules of these worlds, given the same state, differ in nothing but the spring somebody walks to. Tried for every resident."""
        world, seq = event
        state = self.book.runs[world].decisions[self.book.runs[world].view(seq)["tick"]]
        rules, different = [decide_of(self.book.runs[k].rules) for k in keys], 0
        for npc in state.npcs:
            found = [decide(state, npc).to_dict() for decide in rules]
            if any(f != found[0] for f in found):
                # What a resident may do and how much each thing counts is the same for all rules. When walking to water counts exactly as much
                # as something else, the engine takes the lower tile number, so another spring can also turn that draw.
                worth = {}
                for score, option in policy.candidates(state, npc):
                    worth.setdefault("water" if (option.type, option.resource) == ("MOVE", WATER) else json.dumps(option.to_dict(), sort_keys=True), score)
                named = ["water" if (f["type"], f["resource"]) == ("MOVE", WATER) else json.dumps(f, sort_keys=True) for f in found]
                need("water" in named and set(named) <= worth.keys() and len({worth[n] for n in named}) == 1, f"{npc.id}: the rules differ in more than the spring: {found}")
                different += 1
        need(different > 0, "the rules give the same everywhere in this state")
        for key in keys:
            self.proof(key).cite(next(s for s, v in self.book.runs[key].views.items() if v["kind"] == "metabolism_changed"))
        self.proof(world).cite(seq)
        self.rules.append("water_goal_only")

    def _seeds(self, name: str, policies: list[str], measure: str, unit: str, value) -> Study | Trips:
        """Notes from which runs a figure over all seeds was worked out."""
        study = self.book.studies[name]
        self.studies.append({"dataset": name, "file": study.file, "sha256": study.sha256, "path": "worked out from the rows", "value": value, "unit": unit, "measure": measure, "policy": study.stated.policies[policies[0]],
                             "against": study.stated.policies[policies[-1]], "seeds": study.seeds, "run_ids": [study.rows[p, s]["run_id"] for s in study.seeds for p in dict.fromkeys(reversed(policies))], "recomputed_from_rows": True})  # fmt: skip
        return study

    def _median(self, slot: str, value: float) -> None:
        self.slots[slot] = ("number", int(value)) if value == int(value) else ("decimal", value)

    def _islands(self, slot: str, name: str) -> None:
        study = self._seeds(name, list(self.book.studies[name].stated.policies), "islands with a run of every rule", "seeds", len(self.book.studies[name].seeds))
        self.methods.append("Đếm seed; mỗi seed có một run cho mỗi luật và cùng một trạng thái đầu.")
        self.slots[slot] = ("number", len(study.seeds))

    def _rules_tested(self, slot: str, name: str) -> None:
        study = self.book.studies[name]
        self._seeds(name, list(study.stated.policies), "rules with a run on every island", "rules", len(study.stated.policies))
        self.methods.append("Đếm luật; mỗi luật có một run cho mỗi seed.")
        self.slots[slot] = ("number", len(study.stated.policies))

    def _fewer_affected(self, better: str, other: str) -> None:
        """Fewer residents collapse at least once in the first of two worlds. Says nothing about who they are."""
        counts = {}
        for key in (better, other):
            events = self.book.runs[key].collapses
            counts[key] = len({who for _, who, _ in events})
            self.proof(key).cite(events[0][0], events[-1][0])
        need(better != other and counts[better] < counts[other], f"the worlds have {counts} residents who collapse")
        self.methods.append("Đếm cư dân có ít nhất một lần gục trong từng run rồi so hai số.")

    def _both_fewer_everywhere(self, slot: str, name: str, first: str, second: str, base: str) -> None:
        """Two rules, each compared with the third by itself: fewer residents collapse on every single seed."""
        need(len({first, second, base}) == 3, "three different policies are compared")
        for policy in (first, second):
            result = self._study(name, policy, base, "seeds_better")
            need(result["seeds_better"] == len(self.book.studies[name].seeds), f"{policy} is better on {result['seeds_better']} seeds only")
        self.slots[slot] = ("number", len(self.book.studies[name].seeds))

    def _median_affected(self, slot: str, name: str, policy: str) -> None:
        value = self.book.studies[name].medians([policy])[policy]
        self._seeds(name, [policy], "residents affected, median of the seeds", "residents", value)
        self.methods.append(f"Trung vị trên {len(self.book.studies[name].seeds)} seed của số cư dân gục ít nhất một lần.")
        self._median(slot, value)

    def _seeds_newly(self, slot: str, every: str, name: str, policy: str, base: str) -> None:
        """Seeds in which somebody collapses under the first policy who never does under the second."""
        newly = self.book.studies[name].newly(policy, base)
        self._seeds(name, [policy, base], "seeds with a resident affected only under the first policy", "seeds", sum(n > 0 for n in newly))
        self.methods.append("So danh sách cư dân từng gục của hai run cùng seed.")
        self.slots[slot], self.slots[every] = ("number", sum(n > 0 for n in newly)), ("number", len(newly))

    def _median_newly(self, slot: str, name: str, policy: str, base: str) -> None:
        value = median(self.book.studies[name].newly(policy, base))
        self._seeds(name, [policy, base], "residents affected only under the first policy, median of the seeds", "residents", value)
        self.methods.append("So danh sách cư dân từng gục của hai run cùng seed; lấy trung vị.")
        self._median(slot, value)

    def _share_of_trips(self, slot: str, name: str, policy: str, field: str) -> None:
        value = self.book.studies[name].share(policy, field)
        need(value >= 1, f"{value:.2f} percent rounds to a misleading number; use share_under_one")
        self._seeds(name, [policy], f"percent of trips: {field}", "trips", round(value, 2))
        self.methods.append("Cộng số chuyến của mọi seed rồi chia; làm tròn tới phần trăm.")
        self.slots[slot] = ("number", round(value))

    def _share_under_one(self, name: str, policy: str, field: str) -> None:
        value = self.book.studies[name].share(policy, field)
        need(0 < value < 1, f"{value:.2f} percent is not between zero and one")
        self._seeds(name, [policy], f"percent of trips: {field}", "trips", round(value, 2))
        self.methods.append("Cộng số chuyến của mọi seed rồi chia; kết quả dưới một phần trăm.")

    def _one_rule_per_run(self, name: str) -> None:
        """No run of the experiment gives some residents another rule than the others, so none shows what a single choice did."""
        study = self.book.studies[name]
        need({r["rules"] for r in study.rows.values()} == set(study.stated.policies.values()), f"{name}: a run has another rule")
        self._seeds(name, list(study.stated.policies), "runs in which all residents have the same rule", "runs", len(study.rows))
        self.methods.append("Mỗi run ghi đúng một phiên bản luật cho mọi cư dân.")

    def _study(self, name: str, policy: str, base: str, field: str) -> dict:
        study = self.book.studies[name]
        result = study.result(policy, base)
        self.studies.append({"dataset": name, "file": study.file, "sha256": study.sha256, "path": f"hypothesis.{policy} against {base}.{field}", "value": result[field], "unit": "seeds" if field == "seeds_better" else study.stated.unit, "measure": f"{study.stated.unit} affected",
                             "policy": study.stated.policies[policy], "against": study.stated.policies[base], "seeds": study.seeds,
                             "run_ids": [study.rows[p, s]["run_id"] for s in study.seeds for p in (base, policy)], "recomputed_from_rows": True})  # fmt: skip
        self.methods.append(f"So từng cặp run cùng seed và cùng trạng thái đầu, trên {len(study.seeds)} seed; đã tính lại từ từng dòng của {Path(study.file).name}.")
        return result

    def _seeds_fewer(self, slot: str, every: str, name: str, policy: str, base: str) -> None:
        """In how many of all seeds fewer residents collapsed under the first policy; paired by seed, ties do not count."""
        result = self._study(name, policy, base, "seeds_better")
        self.slots[slot], self.slots[every] = ("number", result["seeds_better"]), ("number", len(self.book.studies[name].seeds))

    def _median_fewer(self, slot: str, name: str, policy: str, base: str) -> None:
        value = self._study(name, policy, base, "median_reduction")["median_reduction"]
        self.slots[slot] = ("number", int(value)) if value == int(value) else ("decimal", value)

    # --- result
    @property
    def scope(self) -> str | None:
        """None when nothing is claimed."""
        if self.studies:
            need(not self.proofs, "a sentence speaks either of worlds of this episode or of the seeds of an experiment, not of both")
            return SEEDS
        return (ONE if len(self.proofs) == 1 else SEVERAL) if self.proofs else None

    @property
    def evidence(self) -> list[int]:
        """Events of the world on screen."""
        return sorted(self.proofs[self.home].evidence) if self.home in self.proofs else []

    def rows(self) -> list[dict]:
        order = sorted(self.proofs, key=lambda k: (k != self.home, k))
        return [{"world": k} | self.proofs[k].evidence[s] for k in order for s in sorted(self.proofs[k].evidence)]


class Book:
    """All runs and experiments an episode may speak of."""

    def __init__(self, story):
        self.worlds, self.words = story.WORLDS, story.WORDS
        people = {story.HERO, *story.MINOR, *(c[0] for c in story.CAST)}
        checks = [c for scene in story.SCENES for s in (*(x[3] for x in scene["sentences"]), scene["screen"][2]) for c in s]
        recomputed = {"nearest": 2, "nearest_not_fullest": 2, "chose_by_rule": 2, "ignores_stock": 2, "uses_stock": 2, "uses_others": 2, "redirected": 4}  # place of the event whose decision is made again
        decided = {(c[1], c[recomputed[c[0]]]) for c in checks if c[0] in recomputed} | {c[2] for c in checks if c[0] == "only_water_goal"}
        self.runs = {k: Run(w.database, w.stored.run_id, people, {seq for key, seq in decided if key == k}, story.FIGURES) for k, w in self.worlds.items()}
        for (key, seq), tick in story.EVENTS.items():
            need(self.runs[key].view(seq)["tick"] == tick, f"event {seq} of {key} belongs to tick {self.runs[key].view(seq)['tick']}, not {tick}")
        self.studies = {k: Study(k, file, stated, self.worlds) for k, (file, stated) in story.DATASETS.items() if stated.unit != "trips"}
        self.studies |= {k: Trips(k, file, stated, list(self.studies.values())) for k, (file, stated) in story.DATASETS.items() if stated.unit == "trips"}
        self.day_and_hour = getattr(story, "DAY_AND_HOUR", False)

    def label(self, key: str) -> str:
        return self.worlds[key].stored.label

    def prove(self, home: str, checks: list[tuple]) -> Telling:
        telling = Telling(self, home)
        for name, world, *args in checks:
            telling.check(name, world, *args)
        return telling

    def check_clock(self, telling: Telling, templates: tuple[str, str]) -> None:
        """Hours are those of the clock in the picture: a day, and an hour from 0 to 23. The number of a tick stays in the evidence."""
        for text in templates if self.day_and_hour else ():
            need(not re.search(r"\btick", text, re.I), f"a tick is not told to viewers: {text}")
            for proof, pattern in CLOCK.items():
                for slot in pattern.findall(text):
                    need(telling.filled_by.get(slot) == proof, f"{{{slot}}} is not what the clock in the picture shows; it needs the check {proof}: {text}")

    def score(self, home: str, seq: int, other: int) -> dict:
        """What the rule of a world counts for the spring it chose and for one it did not: water, steps, and residents on the way when it looks at them."""
        run = self.runs[home]
        view = run.view(seq)
        state = run.decisions[view["tick"]]
        npc = state.find(view["actor_id"])
        costs = {spring_rules.reserve: 0, spring_rules.crowd: spring_rules.CROWD_COST}
        decide = decide_of(run.rules)
        need(decide in costs, f"{home}: this rule does not weigh springs against each other")
        crowd_cost, goal = costs[decide], view["action"]["target_tile"]
        need(goal == spring_rules.goal(state, npc, crowd_cost) != other, f"event {seq}: the rule chooses tile {spring_rules.goal(state, npc, crowd_cost)}")
        tiles, on_the_way, steps, reached = [goal, other], spring_rules.heading_for(state, npc), {}, {npc.tile}
        need(all(run.resources.get(t) == WATER for t in tiles), "only springs are compared")
        layer, n = {npc.tile}, 0
        while not steps.keys() >= set(tiles):
            steps |= {t: n for t in tiles if t in layer}
            layer = {k for t in layer for k in run.world.neighbors[t]} - reached
            reached, n = reached | layer, n + 1
        found = {"water": [state.stocks[t] for t in tiles], "steps": [steps[t] for t in tiles], **({"others": [on_the_way.get(t, 0) for t in tiles]} if crowd_cost else {})}
        scores = [found["water"][i] - spring_rules.STEP_COST * found["steps"][i] - crowd_cost * found.get("others", [0, 0])[i] for i in (0, 1)]
        need(scores[0] > scores[1], f"event {seq}: the scores {scores} do not show why this spring is chosen")
        return {"kind": "score", "world": home, "npc": npc.id, "tick": view["tick"], "tiles": tiles, **found, "step_cost": spring_rules.STEP_COST, "crowd_cost": crowd_cost, "scores": scores}

    def chart(self, spec: dict, home: str = "") -> dict:
        """The values of a chart, worked out from the rows of the experiment or from two stored runs."""
        kind = spec["kind"]
        if kind == "score":
            return self.score(home, spec["event"], spec["other"])
        if kind == "totals":
            fallen = [len({who for _, who, _ in self.runs[k].collapses}) for k in spec["worlds"]]
            return {"kind": kind, "worlds": list(spec["worlds"]), "counts": fallen, "population": self.runs[spec["worlds"][0]].population}
        if kind in ("sides", "table"):
            a, b = spec["worlds"]
            fallen = [{who for _, who, _ in self.runs[k].collapses} for k in (a, b)]
            return {"kind": kind, "worlds": [a, b], "only_first": len(fallen[0] - fallen[1]), "only_second": len(fallen[1] - fallen[0]), "both": len(fallen[0] & fallen[1]), "population": self.runs[a].population}
        study = self.studies[spec["dataset"]]
        need(isinstance(study, Trips) == (kind in ("trips", "share")), f"{kind}: {spec['dataset']} holds other figures")
        shown = {p: next((k for k, w in self.worlds.items() if w.stored.rules == study.stated.policies[p]), None) for p in spec["policies"]}
        need(None not in shown.values() and len(set(shown.values())) == len(shown), f"{kind}: a rule of the chart is not that of a world of the episode")
        head = {"kind": kind, "dataset": spec["dataset"], "file": study.file, "sha256": study.sha256, "policies": shown, "seeds": study.seeds}
        need(kind in ("seeds", "trips") or not set(study.seeds) & {w.seed for w in self.worlds.values()}, f"{kind}: an island of the episode is one of those called other islands")
        if kind == "share":
            return head | {"measure": spec["measure"], "shares": {p: round(study.share(p, spec["measure"]), 2) for p in shown}, "little": trips.LITTLE}
        if kind == "newly":
            newly = study.newly(*shown)
            return head | {"newly": newly, "median": float(median(newly))}
        if kind == "medians":
            first, *rest = shown
            lower = [study.result(p, first)["seeds_better"] for p in rest]
            return head | {"medians": [float(m) for m in study.medians(list(shown)).values()], "lower_on": lower, "population": self.runs[next(iter(self.runs))].population}
        if kind == "trips":
            return head | {"shares": {f: {p: round(study.share(p, f), 2) for p in shown} for f in ("started_to_little", "changed_before_empty")}, "little": trips.LITTLE}
        return head | {"rows": [[study.rows[p, s]["residents_affected"] for p in shown] for s in study.seeds], "medians": list(study.medians(list(shown)).values()), "population": self.runs[next(iter(self.runs))].population}

    def check_scope(self, telling: Telling, texts: dict[str, str]) -> None:
        """The text has to say of what it speaks: other worlds by name, an experiment as many islands, and never the one for the other."""
        scope, used = telling.scope, set(telling.proofs)
        for language, text in texts.items():
            check_claims(text, self.words)
            named = {k for k in self.worlds if re.search(rf"\b{re.escape(self.label(k))}\b", text)}
            self.check_rules(telling, scope, set(RULE.findall(text)), text)
            if scope == SEEDS:
                need(bool(MANY[language].search(text)), f"the figure covers many islands, and the sentence does not say so: {text}")
                rules = {r for s in telling.studies for r in (s["policy"], s["against"])}
                need(all(self.worlds[k].stored.rules in rules for k in named), f"a world with other rules than those compared is named: {text}")
                for s in telling.studies:
                    need(UNITS[self.studies[s["dataset"]].stated.unit][language] in text.lower(), f"the sentence does not say what is counted: {text}")
                if any(s["path"].endswith("median_reduction") or "median" in s["measure"] for s in telling.studies):
                    need("median" in text.lower() or "trung vị" in text.lower(), f"a median has to be called one: {text}")
                if re.search(r"\bother\b|\bkhác\b", text, re.I):
                    seeds = {s for study in telling.studies for s in study["seeds"]}
                    need(not seeds & {w.seed for w in self.worlds.values()}, f"the island on screen is one of those counted: {text}")
                continue
            need(not (scope and MANY["en"].search(text)), f"worlds of one episode are no sample of islands: {text}")
            everyone = used == set(self.worlds) and re.search(r"\bworlds\b|\bthế giới\b", text, re.I)
            letters = {study.stated.policies.get(x) for study in self.studies.values() for x in RULE.findall(text)}
            by_rule = {k for k in self.worlds if self.worlds[k].stored.rules in letters and sum(w.stored.rules == self.worlds[k].stored.rules for w in self.worlds.values()) == 1}
            missing = used - named - by_rule - ({telling.home} if scope == ONE else set())  # a rule that only one world has names that world
            if not named and len(used) == 2 and telling.home in used and ELSEWHERE.search(text):
                missing = set()  # "in another world": the one on screen, against the one before
            need(not missing or bool(everyone), f"the sentence speaks of {sorted(self.label(k) for k in missing)} without naming it: {text}")
            need(scope is None or named <= used, f"{sorted(self.label(k) for k in named - used)} is named, and nothing about it is proven: {text}")

    def check_rules(self, telling: Telling, scope: str | None, letters: set[str], text: str) -> None:
        """A rule named by its letter is one of those the sentence proves something about."""
        if not letters or not scope:
            return
        if scope == SEEDS:
            compared = {r for s in telling.studies for r in (s["policy"], s["against"])}
        else:
            compared = {self.worlds[k].stored.rules for k in telling.proofs}
        for letter in letters:
            stated = {s.stated.policies.get(letter) for s in self.studies.values()}
            need(len(stated) == 1 and stated <= compared, f"Rule {letter} is named, and nothing about it is proven: {text}")

    def sentence(self, home: str, sentence_id: str, sentence: tuple, hero: str) -> dict:
        en, vi, classification, checks = sentence
        proven = {n for _, _, *args in checks for a in args for n in re.findall(r"^npc-(\d{3})$", str(a))}
        check_wording(en, vi, "(?:" + "|".join(sorted({hero, *proven})) + ")")  # the followed resident, and those this very sentence proves something about
        told = self.prove(home, checks)
        if classification in (DRAMATIZED, QUESTION):
            need(not checks, f"{sentence_id}: a {classification} line does not claim proof")
            need((classification == QUESTION) <= (en.endswith("?") and vi.endswith("?")), f"{sentence_id}: a QUESTION must be asked as one")
        else:
            need(told.scope is not None, f"{sentence_id}: no evidence")
            need((classification == INFERRED) == bool(told.rules), f"{sentence_id}: a line is INFERRED exactly when it uses an engine rule")
        begun = lambda text: re.sub(r"(?<=[.?!] )[a-z]", lambda m: m[0].upper(), text)  # noqa: E731  a number may begin the next sentence
        texts = {"en": begun(render(en, told.slots, "en")), "vi": render(vi, told.slots, "vi")}
        self.check_scope(told, texts)
        self.check_clock(told, (en, vi))
        return {"sentence_id": sentence_id, **texts, "classification": classification, "scope": told.scope, "worlds": sorted(told.proofs), "rules": [{"rule": r, "text": WORLD_RULES[r]} for r in dict.fromkeys(told.rules)],
                "methods": told.methods, "evidence": told.rows(), "datasets": told.studies, "checks": [{"check": name, "world": world, "arguments": args} for name, world, *args in checks]}  # fmt: skip

    def scene(self, number: int, scene: dict) -> dict:
        home, hero = scene["world"], scene["hero"]
        built = build_scene(self.runs[home], number, scene, hero, lambda _, name, s, main: self.sentence(home, name, s, main), lambda _, checks: self.prove(home, checks))
        screen = self.prove(home, scene["screen"][2])
        self.check_scope(screen, {k: built["on_screen_text"][k] for k in ("en", "vi")})
        built["on_screen_text"] |= {"scope": screen.scope, "worlds": sorted(screen.proofs), "evidence": screen.rows(), "datasets": screen.studies}
        self.check_clock(screen, scene["screen"][:2])
        if about := scene.get("about"):
            first, last = (self.runs[home].view(t[1])["tick"] if isinstance(t, tuple) else t for t in (about["from"], about["to"]))
            place = lambda t: {"day": (max(1, math.ceil(t)) - 1) // TICKS_PER_DAY + 1, "hour": (max(1, math.ceil(t)) - 1) % TICKS_PER_DAY}  # noqa: E731
            built = {"scene_id": f"S{number:02d}"} | built | {"tick_range": [first, last], "clock_range": [place(first), place(last)], **{k: about[k] for k in ("camera_presets", "overlays", "visualization", "editorial_purpose")}}
        if chart := scene.get("chart"):
            built["chart"] = self.chart(chart, home)
        if hold := scene.get("hold"):
            built["hold"], built["seconds"] = hold, round(built["seconds"] + hold, 1)
        return {"scene": number, "world": home, "run_id": self.runs[home].run_id, "follow": hero} | built


def build(story, _folder: Path | None = None) -> dict:
    """The storyboard of a manifest of several runs. `story` is the script part of the episode."""
    book, (least, most) = Book(story), story.SECONDS
    for _, _, _, cited in [*story.CAST, *story.TITLES, *((None, None, None, e) for _, _, e in story.MINOR_ROLES)]:
        for world, seq in cited:
            book.runs[world].view(seq)
    scenes = [book.scene(n, s) for n, s in enumerate(story.SCENES, start=1)]
    seconds = round(sum(s["seconds"] for s in scenes), 1)
    need(len(scenes) <= MAX_SCENES and least <= seconds <= most, f"{len(scenes)} scenes, {seconds} s: outside the target length")
    ends = [{"npc_id": npc, "role": role, "note": note, "state_at_end": {k: r.history[npc][r.last_tick] for k, r in book.runs.items()}} for npc, role, note, _ in story.CAST]
    head = {"format": "genesis-storyboard-v2", "worlds": {k: w.head() for k, w in book.worlds.items()}}
    return {"head": head, "scenes": scenes, "cast": ends, "seconds": seconds}


def storyboard(result: dict) -> dict:
    return result["head"] | {"total_seconds": result["seconds"], "cast": result["cast"], "scenes": result["scenes"]}


def write(result: dict, out: Path) -> None:
    out.mkdir(parents=True)

    def save(name: str, value) -> None:
        (out / name).write_text(value if isinstance(value, str) else json.dumps(value, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    worlds, scenes = result["head"]["worlds"], result["scenes"]
    save("storyboard.json", storyboard(result))
    save("evidence_map.json", result["head"] | {"sentences": [{"scene": s["scene"], "shown_world": s["world"]} | x for s in scenes for x in s["narration"]]})
    for language in ("en", "vi"):
        body = "\n\n".join(f"**{s['scene']}. {worlds[s['world']]['label']}** " + " ".join(x[language] for x in s["narration"]) for s in scenes)
        runs = "\n".join(f"- {w['label']}: {w['policy_label']}, run `{w['run_id']}`" for w in worlds.values())
        save(f"narration_{language}.md", f"# {'Narration' if language == 'en' else 'Lời kể (bản dịch)'}\n\nComputer simulation.\n{runs}\n\n{body}\n")
    spoken = sum(spoken_words(x["en"]) for s in scenes for x in s["narration"])
    kinds = [x["classification"] for s in scenes for x in s["narration"]]
    save("narrative_measures.json", {"scenes": len(scenes), "sentences": len(kinds), "spoken_words": spoken, "seconds_at_145_wpm_with_pauses": result["seconds"],
                                     "by_classification": {k: kinds.count(k) for k in (OBSERVED, INFERRED, DRAMATIZED, QUESTION)}})  # fmt: skip
