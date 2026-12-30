"""Ordered event cores and their hash chain (spec/event.schema.json, spec/PAYLOADS.md)."""
from dataclasses import dataclass

from .canonical import chain


@dataclass(frozen=True, slots=True)
class Event:
    core: dict  # seq, tick, schema_version, kind, actor_id, target_id, payload
    prev_hash: str
    event_hash: str


class EventLog:
    """Collects the events of one tick with contiguous sequence numbers."""

    def __init__(self, tick: int, last_seq: int, head_hash: str):
        self.tick = tick
        self.last_seq = last_seq
        self.head_hash = head_hash
        self.events: list[Event] = []

    def emit(self, kind: str, payload: dict, actor_id: str | None = None, target_id: str | None = None) -> None:
        self.last_seq += 1
        core = {
            "seq": self.last_seq,
            "tick": self.tick,
            "schema_version": 1,
            "kind": kind,
            "actor_id": actor_id,
            "target_id": target_id,
            "payload": payload,
        }
        event = Event(core, self.head_hash, chain(self.head_hash, core))
        self.head_hash = event.event_hash
        self.events.append(event)
