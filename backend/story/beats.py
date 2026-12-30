"""Find significant moments ("beats") in described events and link them by provable causes only."""
from collections import Counter
from dataclasses import dataclass, field

from genesis.social import COMMUNITY_TRUST, communities

OBSERVED, INFERRED = "OBSERVED", "INFERRED"
CRITICAL_NEED, HEALING_LIMIT = 75, 70
NEEDS = {"hunger": "food", "thirst": "water"}
CONSUMPTION = {"EAT": ("hunger", "food"), "DRINK": ("thirst", "water")}
SOCIAL = ("TRADE", "GIFT", "TALK")

# How a cause is proven. Each rule is checked again from the events in claims.py.
RULES = {
    "need_accumulates": "Nhu cầu chỉ tăng từ lúc vượt 75 mà không được đáp ứng; từ 90 trở lên thì mất máu.",
    "damage_accumulates": "Máu giảm liên tục, không lần nào hồi, từ lần mất máu đầu tiên đến khi về 0.",
    "gift_requires_need": "Luật chỉ cho phép tặng khi nhu cầu của người nhận từ 75 trở lên.",
    "emergency_policy": "Luật khẩn cấp: nhu cầu từ 75 trở lên và có sẵn vật phẩm thì phải dùng.",
    "sole_source": "Kho của nhân vật từng bằng 0 và chỉ có một lần nhận vật phẩm trước khi dùng.",
    "rest_heals_below_70": "Nghỉ chỉ hồi máu khi cả đói và khát dưới 70; lần ăn/uống này đưa nhu cầu xuống dưới 70.",
    "last_unit": "Sự kiện thất bại dẫn chiếu tới lần thu thập cùng ô, cùng tick đã lấy phần còn lại.",
    "trust_accumulates": "Độ tin tưởng là tổng các thay đổi được ghi từ lần tiếp xúc đầu tiên.",
    "community_definition": "Cộng đồng: từ 3 NPC nối với nhau bằng độ tin tưởng hai chiều từ 10.",
}
WEIGHT = {
    "INCAPACITATED": 5, "RECOVERED": 5, "GIFT": 5, "COMMUNITY_FORMED": 4, "DECLINE": 3, "LAST_UNIT_LOST": 3,
    "HEALING": 2, "BOND": 2, "TRADE": 2, "RELIEF": 2, "LAST_UNIT_TAKEN": 2,
    "SHELTER": 1, "NEED_CRITICAL": 1, "FIRST_CONTACT": 1, "GATHERED": 1,
}  # fmt: skip


@dataclass(slots=True)
class Beat:
    key: tuple
    type: str
    seq: int
    tick: int
    people: tuple[str, ...]  # subject first
    location: list[int] | None
    text: str
    classification: str
    facts: list[tuple[int, tuple, object]]  # (event seq, path inside the event view, value)
    rule: str | None = None
    causes: list[tuple[tuple, str]] = field(default_factory=list)  # (beat key, rule)

    @property
    def subject(self) -> str:
        return self.people[0]


def fact(view: dict, *path) -> tuple[int, tuple, object]:
    value = view
    for step in path:
        value = value[step]
    return (view["seq"], path, value)


class BeatFinder:
    """Feed every event view of a run in order; read `beats` afterwards."""

    def __init__(self, initial_state: dict):
        ids = [npc["id"] for npc in initial_state["npcs"]]
        self.beats: dict[tuple, Beat] = {}
        self.interactions: Counter = Counter()  # frozenset pair -> completed trades, gifts and talks
        self.trust: dict[tuple[str, str], int] = {}
        self.health = {npc["id"]: npc["health"] for npc in initial_state["npcs"]}
        self.lowest_health = dict(self.health)
        # Events that added a resource since the holding was last zero; None = held from the start.
        self._sources = {
            npc["id"]: {r: [None] if amount else [] for r, amount in npc["inventory"].items()}
            for npc in initial_state["npcs"]
        }
        self._critical = {i: {} for i in ids}  # need -> beat key of the latest rise above 75
        self._unblocked = {i: {} for i in ids}  # need -> beat key of the latest fall below 70
        self._decline: dict[str, tuple] = {}
        self._contact: dict[frozenset, tuple] = {}
        self._bonds: dict[frozenset, tuple] = {}
        self._community_members: set[str] = set()
        self._gathers: dict[int, dict] = {}
        self._tick = 0

    def feed(self, view: dict) -> None:
        if view["tick"] != self._tick:
            self._tick, self._gathers = view["tick"], {}
        if view["kind"] == "metabolism_changed":
            self._metabolism(view)
        elif view["kind"] == "action_completed":
            self._completed(view)
        elif view["kind"] == "action_rejected":
            self._rejected(view)
        elif view["kind"] == "relation_changed":
            self._relation(view)

    def _add(self, view, type_, people, text, facts, classification=OBSERVED, rule=None, causes=(), detail="") -> tuple:
        key = (view["seq"], type_, people[0], detail)
        if key not in self.beats:
            self.beats[key] = Beat(
                key, type_, view["seq"], view["tick"], tuple(people), view["location"], text, classification, facts, rule, list(causes)
            )
        return key

    def _need_cause(self, npc: str, need: str, rule: str) -> list[tuple[tuple, str]]:
        """Empty only if the need was already critical at tick 0, so its rise was never recorded."""
        key = self._critical[npc].get(need)
        return [(key, rule)] if key else []

    def _metabolism(self, view: dict) -> None:
        for npc, before in view["before"].items():
            old, new = before["needs"], view["after"][npc]["needs"]
            for need in NEEDS:
                if old[need] < CRITICAL_NEED <= new[need]:
                    label = "đói" if need == "hunger" else "khát"
                    self._critical[npc][need] = self._add(
                        view, "NEED_CRITICAL", [npc], f"{npc}: mức {label} tăng từ {old[need]} lên {new[need]}.",
                        [fact(view, "before", npc, "needs", need), fact(view, "after", npc, "needs", need)], detail=need,
                    )
            if new["health"] >= old["health"]:
                continue
            self.health[npc] = new["health"]
            self.lowest_health[npc] = min(self.lowest_health[npc], new["health"])
            facts = [fact(view, "before", npc, "needs", "health"), fact(view, "after", npc, "needs", "health")]
            facts += [fact(view, "after", npc, "needs", need) for need in NEEDS]
            if npc not in self._decline:
                high = [need for need in NEEDS if new[need] >= 90]
                causes = [c for need in high for c in self._need_cause(npc, need, "need_accumulates")]
                text = f"{npc} bắt đầu mất máu ({old['health']} xuống {new['health']}) khi đói {new['hunger']}, khát {new['thirst']}."
                self._decline[npc] = self._add(view, "DECLINE", [npc], text, facts, causes=causes)
            if new["health"] == 0:
                text = f"{npc} kiệt sức: máu về 0 khi đói {new['hunger']}, khát {new['thirst']}."
                self._add(view, "INCAPACITATED", [npc], text, facts, causes=[(self._decline[npc], "damage_accumulates")])

    def _source_beat(self, source: dict, resource: str) -> tuple:
        """The beat of an earlier event that turned out to matter."""
        actor, target, kind = source["actor_id"], source["target_id"], source["action"]["type"]
        if kind == "GATHER":
            amount = next(c["delta"] for c in source["resource_changes"] if c["location"] == "npc")
            facts = [fact(source, "before", actor, "inventory", resource), fact(source, "after", actor, "inventory", resource)]
            return self._add(source, "GATHERED", [actor], f"{actor} thu thập {amount} {resource}.", facts, detail=resource)
        if kind == "TRADE":
            return self._trade_beat(source)
        return self._gift_beat(source)

    def _trade_beat(self, view: dict) -> tuple:
        a, b, action = view["actor_id"], view["target_id"], view["action"]
        facts = [fact(view, "action", "give"), fact(view, "action", "take")]
        facts += [fact(view, side, p, "inventory", action[k]) for side in ("before", "after") for p in (a, b) for k in ("give", "take")]
        return self._add(view, "TRADE", [a, b], f"{a} đổi 1 {action['give']} lấy 1 {action['take']} của {b}.", facts)

    def _gift_beat(self, view: dict) -> tuple:
        a, b, resource = view["actor_id"], view["target_id"], view["action"]["resource"]
        need = next(n for n, r in NEEDS.items() if r == resource)
        level, health = view["before"][b]["needs"][need], view["before"][b]["needs"]["health"]
        facts = [fact(view, side, p, "inventory", resource) for side in ("before", "after") for p in (a, b)]
        facts += [fact(view, "before", b, "needs", need), fact(view, "before", b, "needs", "health")]
        label = "đói" if need == "hunger" else "khát"
        text = f"{a} tặng 1 {resource} cho {b}, lúc đó {b} có mức {label} {level} và máu {health}."
        return self._add(view, "GIFT", [a, b], text, facts, causes=self._need_cause(b, need, "gift_requires_need"))

    def _completed(self, view: dict) -> None:
        npc, target, kind = view["actor_id"], view["target_id"], view["action"]["type"]
        if kind in CONSUMPTION:
            self._consume(view, npc, *CONSUMPTION[kind])
        elif kind == "GATHER":
            self._gathers[view["seq"]] = view
        elif kind == "REST":
            self._rest(view, npc)
        elif kind == "BUILD_SHELTER":
            x, y = view["location"]
            facts = [fact(view, "action", "type"), fact(view, "location"), fact(view, "actor_id")]
            self._add(view, "SHELTER", [npc], f"{npc} dựng nhà tại ({x},{y}).", facts)
        elif kind in SOCIAL:
            pair = frozenset((npc, target))
            self.interactions[pair] += 1
            if kind == "GIFT":
                key = self._gift_beat(view)
            if pair not in self._contact:
                if kind != "GIFT":
                    verb = "trao đổi" if kind == "TRADE" else "trò chuyện"
                    text = f"{npc} và {target} {verb}; đây là lần tương tác đầu tiên được ghi giữa hai người."
                    facts = [fact(view, "action", "type"), fact(view, "actor_id"), fact(view, "target_id")]
                    key = self._add(view, "FIRST_CONTACT", [npc, target], text, facts, INFERRED, "first_in_sequence")
                self._contact[pair] = key
        for change in view["resource_changes"]:
            if change["location"] == "npc" and change["delta"] > 0:
                self._sources[change["id"]][change["resource"]].append(view)
        for person, after in view["after"].items():
            for resource, amount in after["inventory"].items():
                if amount == 0:
                    self._sources[person][resource].clear()

    def _consume(self, view: dict, npc: str, need: str, resource: str) -> None:
        old, new = view["before"][npc]["needs"][need], view["after"][npc]["needs"][need]
        if old < HEALING_LIMIT:
            return
        causes = self._need_cause(npc, need, "emergency_policy") if old >= CRITICAL_NEED else []
        sources = self._sources[npc][resource]
        if len(sources) == 1 and sources[0] is not None:
            causes.append((self._source_beat(sources[0], resource), "sole_source"))
        verb, label = ("ăn", "đói") if need == "hunger" else ("uống", "khát")
        facts = [fact(view, "before", npc, "needs", need), fact(view, "after", npc, "needs", need), fact(view, "action", "type")]
        key = self._add(view, "RELIEF", [npc], f"{npc} {verb}: mức {label} giảm từ {old} xuống {new}.", facts, causes=causes)
        if new < HEALING_LIMIT:
            self._unblocked[npc][need] = key

    def _rest(self, view: dict, npc: str) -> None:
        old, new = view["before"][npc]["needs"]["health"], view["after"][npc]["needs"]["health"]
        if new <= old:
            return
        self.health[npc] = new
        decline = self._decline.pop(npc, None)
        if decline is None:
            return
        causes = [(key, "rest_heals_below_70") for key in self._unblocked[npc].values() if key[0] > decline[0]]
        facts = [fact(view, side, npc, "needs", "health") for side in ("before", "after")]
        facts += [fact(view, "before", npc, "needs", need) for need in NEEDS]
        if old == 0:
            self._add(view, "RECOVERED", [npc], f"{npc} hồi phục từ trạng thái kiệt sức: máu từ 0 lên {new}.", facts, causes=causes)
        else:
            self._add(view, "HEALING", [npc], f"{npc} ngừng suy yếu và bắt đầu hồi máu: {old} lên {new}.", facts, causes=causes)

    def _rejected(self, view: dict) -> None:
        if view["action"]["type"] != "GATHER" or view["reason"] != "CONFLICT" or not view["related_events"]:
            return
        npc, resource = view["actor_id"], view["action"]["resource"]
        taken = self._gathers[view["related_events"][-1]["seq"]]
        winner, (x, y) = taken["actor_id"], taken["location"]
        facts = [fact(taken, "location"), fact(taken, "action", "resource"), fact(taken, "actor_id")]
        text = f"{winner} lấy phần {resource} cuối cùng tại ô ({x},{y})."
        cause = self._add(taken, "LAST_UNIT_TAKEN", [winner], text, facts, INFERRED, "last_unit")
        facts = [fact(view, "reason"), fact(view, "location"), fact(view, "action", "resource")]
        text = f"{npc} không thu thập được {resource} tại ô ({x},{y}) vì {winner} đã lấy phần cuối trong cùng tick."
        self._add(view, "LAST_UNIT_LOST", [npc, winner], text, facts, causes=[(cause, "last_unit")])

    def _mutual(self, a: str, b: str) -> bool:
        return min(self.trust.get((a, b), 0), self.trust.get((b, a), 0)) >= COMMUNITY_TRUST

    def _relation(self, view: dict) -> None:
        change = view["relationship_changes"][0]
        a, b = change["from_id"], change["to_id"]
        before = self._mutual(a, b)
        self.trust[a, b] = change["new"]
        if before or not self._mutual(a, b):
            return
        pair = frozenset((a, b))
        if pair not in self._bonds:
            text = f"Độ tin tưởng hai chiều giữa {a} và {b} lần đầu đạt từ {COMMUNITY_TRUST} trở lên."
            facts = [(view["seq"], ("relationship_changes", 0, "new"), change["new"])]
            causes = [(self._contact[pair], "trust_accumulates")]
            self._bonds[pair] = self._add(view, "BOND", [a, b], text, facts, INFERRED, "trust_accumulates", causes)
        for group in communities(self.trust):
            if a in group and not self._community_members & set(group):
                text = f"Một cộng đồng {len(group)} người hình thành: {', '.join(group)}."
                bonds = [self._bonds[p] for p in self._bonds if p <= set(group) and self._mutual(*p)]
                people = [a, *(m for m in group if m != a)]
                facts = [(view["seq"], ("relationship_changes", 0, "new"), change["new"])]
                causes = [(key, "community_definition") for key in bonds]
                self._add(view, "COMMUNITY_FORMED", people, text, facts, INFERRED, "community_definition", causes)
        self._community_members |= {m for group in communities(self.trust) for m in group}
