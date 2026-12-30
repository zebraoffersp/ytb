"""Rebuild canonical state from committed events alone, without any engine rule."""
import copy

from .models import WAIT
from .social import SALIENCE, memory_kind


class ReducerError(ValueError):
    """An event does not fit the state it claims to change."""


def _expect(actual: object, claimed: object, core: dict) -> None:
    if actual != claimed:
        raise ReducerError(f"event {core['seq']} ({core['kind']}) claims {claimed!r}, state has {actual!r}")


class Projection:
    """Mutable canonical state advanced by event cores in sequence order."""

    def __init__(self, canonical: dict):
        self.state = copy.deepcopy(canonical)
        self.people = {npc["id"]: npc for npc in self.state["npcs"]}
        self.trust = {(r["from_id"], r["to_id"]): r["trust"] for r in self.state["relations"]}
        self._sources: dict[int, dict] = {}

    def apply(self, core: dict) -> None:
        state, payload = self.state, core["payload"]
        _expect(state["last_seq"] + 1, core["seq"], core)
        if core["tick"] != state["tick"]:
            _expect(state["tick"] + 1, core["tick"], core)
            self._sources = {}
        state["tick"], state["last_seq"] = core["tick"], core["seq"]
        if memory_kind(core):
            self._sources[core["seq"]] = core
        handler = getattr(self, f"_{core['kind']}", None)
        if handler:
            handler(core, payload)

    def _resource_regenerated(self, core: dict, payload: dict) -> None:
        tile = self.state["tiles"][payload["tile"]]
        _expect(tile["stock"], payload["before"], core)
        tile["stock"] = payload["after"]
        self.state["ledger"]["regen"][payload["resource"]] += payload["delta"]

    def _metabolism_changed(self, core: dict, payload: dict) -> None:
        for change in payload["changes"]:
            npc = self.people[change["npc_id"]]
            _expect({k: npc[k] for k in change["before"]}, change["before"], core)
            npc.update(change["after"])

    def _action_rejected(self, core: dict, payload: dict) -> None:
        self.people[core["actor_id"]]["last_action"] = WAIT.to_dict()

    def _action_completed(self, core: dict, payload: dict) -> None:
        npc = self.people[core["actor_id"]]
        _expect([npc["x"], npc["y"]], payload["position_before"], core)
        _expect({k: npc[k] for k in payload["needs_before"]}, payload["needs_before"], core)
        npc.update(payload["needs_after"], last_action=payload["action"])
        npc["x"], npc["y"] = payload["position_after"]
        for delta in payload["resource_deltas"]:
            resource, amount = delta["resource"], delta["delta"]
            if delta["location"] == "tile":
                self.state["tiles"][int(delta["id"])]["stock"] += amount
            elif delta["location"] == "npc":
                self.people[delta["id"]]["inventory"][resource] += amount
            else:
                self.state["ledger"][delta["location"]][resource] += amount

    def _shelter_built(self, core: dict, payload: dict) -> None:
        self.state["shelters"].append({"owner_id": core["actor_id"], "tile": payload["tile"]})
        self.state["shelters"].sort(key=lambda s: s["owner_id"])

    def _relation_changed(self, core: dict, payload: dict) -> None:
        pair = (core["actor_id"], core["target_id"])
        _expect(self.trust.get(pair, 0), payload["old"], core)
        self.trust[pair] = payload["new"]
        if payload["new"] == 0:
            del self.trust[pair]
        self.state["relations"] = [{"from_id": a, "to_id": b, "trust": t} for (a, b), t in sorted(self.trust.items())]

    def _memory_changed(self, core: dict, payload: dict) -> None:
        npc = self.people[core["actor_id"]]
        kept = [memory for memory in npc["memories"] if memory["seq"] not in payload["evicted"]]
        for seq in payload["added"]:
            source = self._sources[seq]
            kind = memory_kind(source)
            other = source["target_id"] if source["actor_id"] == core["actor_id"] else source["actor_id"]
            kept.append({"seq": seq, "tick": source["tick"], "kind": kind, "other_id": other, "salience": SALIENCE[kind]})
        npc["memories"] = kept
