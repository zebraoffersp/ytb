"""Phase B: behaviour of one run, measured from its described events."""
from collections import Counter

from genesis.behavior import gini
from genesis.engine import TICKS_PER_DAY

SOCIAL = ("TRADE", "GIFT", "TALK")
FAILURE_CLASSES = {
    "RESOURCE_COMPETITION": "GATHER bị từ chối vì người khác lấy phần cuối trong cùng tick; là cạnh tranh tài nguyên.",
    "SIMULTANEOUS_SAME_SWAP": "Hai bên cùng đề xuất một cuộc đổi trong một tick; cuộc đổi đã thành công, ý định thứ hai thừa. Lỗi kỹ thuật.",
    "OUTDATED_INTENT": "Điều kiện thay đổi giữa lúc chọn và lúc thực hiện (đối tác đi mất, hết dư, hết cần). Lỗi kỹ thuật.",
    "SOCIAL_REFUSAL": "Bị từ chối vì độ tin tưởng âm; là loại duy nhất có thể gọi là mâu thuẫn xã hội.",
}


def _spread(values: list) -> dict:
    ordered = sorted(values)
    return {"min": ordered[0], "median": ordered[len(ordered) // 2], "max": ordered[-1]}


class RunAnalysis:
    def __init__(self, initial_state: dict):
        self.ids = [npc["id"] for npc in initial_state["npcs"]]
        self.failures: Counter = Counter()
        self.failure_classes = Counter(dict.fromkeys(FAILURE_CLASSES, 0))
        self.relation_changes: Counter = Counter()
        self.interactions = {i: Counter() for i in self.ids}
        self.partners = {i: set() for i in self.ids}
        self.last_type: dict[str, str] = {}
        self.repeats = Counter()
        self.decisions = Counter()
        self.down_ticks = Counter()
        self.first_down: dict[str, int] = {}
        self.damaged: set[str] = set()
        self.recoveries = 0
        self.last_tick = 0
        self._swaps: set[tuple] = set()

    def feed(self, view: dict) -> None:
        if view["tick"] != self.last_tick:
            self.last_tick, self._swaps = view["tick"], set()
        kind, npc, target = view["kind"], view["actor_id"], view["target_id"]
        if kind == "metabolism_changed":
            for person, after in view["after"].items():
                if after["needs"]["health"] < view["before"][person]["needs"]["health"]:
                    self.damaged.add(person)
                if after["needs"]["health"] == 0:
                    self.down_ticks[person] += 1
                    self.first_down.setdefault(person, view["tick"])
        elif kind in ("action_completed", "action_rejected"):
            action = view["action"]
            self.decisions[npc] += 1
            self.repeats[npc] += self.last_type.get(npc) == action["type"]
            self.last_type[npc] = action["type"]
            swap = (npc, target, action["give"], action["take"])
            if kind == "action_rejected":
                self._failed(action, view["reason"], (target, npc, action["take"], action["give"]))
            elif action["type"] in SOCIAL:
                self._swaps.add(swap)
                for a, b in ((npc, target), (target, npc)):
                    self.interactions[a][action["type"]] += 1
                    self.partners[a].add(b)
            elif action["type"] == "REST":
                needs = view["before"][npc]["needs"], view["after"][npc]["needs"]
                self.recoveries += needs[0]["health"] == 0 < needs[1]["health"]
        elif kind == "relation_changed":
            change = view["relationship_changes"][0]
            cause = view["action"]["type"].lower() if view["action"] else "decay"
            self.relation_changes[f"{cause}:{'up' if change['new'] > change['old'] else 'down'}"] += 1

    def _failed(self, action: dict, reason: str, mirrored: tuple) -> None:
        self.failures[f"{action['type']}:{reason}"] += 1
        if reason == "TRUST":
            name = "SOCIAL_REFUSAL"
        elif action["type"] == "GATHER" and reason == "CONFLICT":
            name = "RESOURCE_COMPETITION"
        elif action["type"] == "TRADE" and mirrored in self._swaps:
            name = "SIMULTANEOUS_SAME_SWAP"
        else:
            name = "OUTDATED_INTENT"
        self.failure_classes[name] += 1

    def result(self, final_state: dict) -> dict:
        days = self.last_tick / TICKS_PER_DAY
        people = {npc["id"]: npc for npc in final_state["npcs"]}
        down = [i for i in self.ids if people[i]["health"] == 0]
        rate = {i: sum(self.interactions[i].values()) / days for i in self.ids}
        useful = {i: (self.interactions[i]["TRADE"] + self.interactions[i]["GIFT"]) / days for i in self.ids}
        owned = [sum(people[i]["inventory"].values()) for i in self.ids]
        return {
            "survival": {
                "note": "V1 không có cái chết; 'kiệt sức' là máu bằng 0.",
                "active_at_end": len(self.ids) - len(down),
                "incapacitated_at_end": len(down),
                "ever_incapacitated": len(self.first_down),
                "recoveries_from_zero": self.recoveries,
                "ever_lost_health": len(self.damaged),
                "first_incapacitation_tick": min(self.first_down.values(), default=None),
                "incapacitated_npc_ticks_share": round(sum(self.down_ticks.values()) / (len(self.ids) * self.last_tick), 4),
            },
            "failed_actions": {"by_reason": dict(sorted(self.failures.items())), "by_class": dict(self.failure_classes)},
            "relationship_changes": dict(sorted(self.relation_changes.items())),
            "shelter_ownership": {"owners": len(final_state["shelters"]), "share": round(len(final_state["shelters"]) / len(self.ids), 3)},
            "gini_units_held": gini(owned),
            "interactions_per_npc_per_day": {k: round(v, 3) for k, v in _spread(list(rate.values())).items()},
            "trades_and_gifts_per_npc_per_day": {k: round(v, 3) for k, v in _spread(list(useful.values())).items()},
            "npcs_without_any_interaction": sum(not self.partners[i] for i in self.ids),
            "repeated_action_rate": round(sum(self.repeats.values()) / sum(self.decisions.values()), 4),
        }
