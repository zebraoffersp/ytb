"""Analyse one stored run without writing to it."""
import json
from pathlib import Path

from app.persistence.store import RunStore, event_core
from app.services.simulation import check_stored
from genesis.behavior import summarize
from genesis.config import RunConfig
from genesis.event_view import event_views
from genesis.models import State

from .analysis import RunAnalysis
from .beats import OBSERVED, BeatFinder
from .candidates import Candidate, StoryFinder, to_export
from .claims import build_claims, check_claim
from .supply import supply

PER_RUN = 3


def _narrow(view: dict, people: set[str]) -> dict | None:
    """The part of a view that concerns the given people, or None."""
    if view["kind"] == "metabolism_changed":
        return view | {side: {p: s for p, s in view[side].items() if p in people} for side in ("before", "after")}
    return view if people & {view["actor_id"], view["target_id"]} else None


def _export_beat(run_id: str, beat) -> dict:
    return {
        "type": beat.type, "people": list(beat.people), "location": beat.location, "statement": beat.text,
        "classification": beat.classification, "run_id": run_id, "tick": beat.tick, "event_seq": beat.seq, "event_id": f"{run_id}:{beat.seq}",
    }  # fmt: skip


def _export_candidate(run_id: str, candidate_id: str, candidate: Candidate, claims: list[dict]) -> dict:
    return {
        "candidate_id": candidate_id,
        "run_id": run_id,
        "qualified": not candidate.failures,
        "not_qualified_because": candidate.failures,
        "total_score": candidate.total,
        "scores": candidate.scores,
        "score_reasons": candidate.reasons,
        "focal_character": candidate.focal,
        "cast": candidate.cast,
        "beats": [_export_beat(run_id, beat) for beat in candidate.beats],
        "main_causal_chain": [beat.seq for beat in candidate.chain],
        "claim_ids": [claim["claim_id"] for claim in claims],
    }


def _profile(run_id: str, npc: str, initial: dict, final: dict, views: list[dict], beats: list, stats: dict) -> dict:
    start = next(p for p in initial["npcs"] if p["id"] == npc)
    end = next(p for p in final["npcs"] if p["id"] == npc)
    own = [v for v in views if npc in (v["actor_id"], v["target_id"])]
    span = [{"run_id": run_id, "tick": v["tick"], "event_seq": v["seq"], "event_id": v["event_id"]} for v in (own[0], own[-1])]
    initial_evidence = [{"run_id": run_id, "tick": 0, "event_seq": 0, "event_id": None, "source": "checkpoint at tick 0"}]
    shelter = next((v for v in own if v["kind"] == "shelter_built"), None)
    return {
        "run_id": run_id,
        "npc_id": npc,
        "name": start["name"],
        "traits": {"value": start["traits"], "classification": OBSERVED, "evidence": initial_evidence,
                   "note": "ambition ảnh hưởng xây nhà và trao đổi, kindness ảnh hưởng tặng và trò chuyện, diligence ảnh hưởng thu thập gỗ/đá; risk không có tác dụng."},
        "start_position": {"value": [start["x"], start["y"]], "classification": OBSERVED, "evidence": initial_evidence},
        "totals": {"value": stats["characters"][npc], "classification": OBSERVED, "evidence": span,
                   "method": "đếm mọi sự kiện của nhân vật giữa hai mốc được dẫn"},
        "end_state": {"value": {k: end[k] for k in ("x", "y", "health", "hunger", "thirst", "energy", "inventory")},
                      "classification": OBSERVED, "evidence": [span[1]]},
        "shelter": None if shelter is None else {
            "value": shelter["location"], "classification": OBSERVED,
            "evidence": [{"run_id": run_id, "tick": shelter["tick"], "event_seq": shelter["seq"], "event_id": shelter["event_id"]}]},
        "significant_moments": [_export_beat(run_id, beat) for beat in beats],
    }  # fmt: skip


def _timeline(run_id: str, cast: list[str], views: list[dict]) -> list[dict]:
    entries = []
    for view in views:
        if view["kind"] == "relation_changed" and {view["actor_id"], view["target_id"]} <= set(cast):
            change = view["relationship_changes"][0]
            cause = next((r["seq"] for r in view["related_events"]), None)
            entries.append(
                {"run_id": run_id, "tick": view["tick"], "event_seq": view["seq"], "event_id": view["event_id"],
                 "classification": OBSERVED, **change, "cause": view["action"]["type"] if view["action"] else "DECAY", "cause_event_seq": cause}
            )  # fmt: skip
    return entries


def analyse(database: Path, run_id: str, name: str) -> dict:
    with RunStore(database) as store:
        check_stored(store, run_id)
        run = store.run(run_id)
        raw_config = json.loads(run["config_json"])
        checkpoints = list(store.checkpoints(run_id))
        initial, final = json.loads(checkpoints[0]["state_json"]), json.loads(checkpoints[-1]["state_json"])
        if final["tick"] != run["last_tick"]:
            raise ValueError(f"{name}: the run must end on a checkpoint")

        def described():
            return event_views(run_id, initial, (event_core(row) for row in store.events(run_id)))

        finder, analysis = BeatFinder(initial), RunAnalysis(initial)
        for view in described():
            finder.feed(view)
            analysis.feed(view)
        stories = StoryFinder(finder, len(initial["npcs"]))
        candidates = stories.candidates()
        chosen = to_export(candidates, PER_RUN)

        drafts = []
        for candidate in chosen:
            candidate_id = f"{name}-{candidate.focal}"
            drafts.append((candidate_id, candidate, build_claims(run_id, candidate_id, candidate, finder.beats)))
        people = {p["npc_id"] for c in chosen for p in c.cast}
        people |= {p for _, c, _ in drafts for beat in c.beats for p in beat.people}
        people |= {p for _, _, claims in drafts for claim in claims if claim["link"] for p in claim["link"]["people"]}
        views = [narrowed for view in described() if (narrowed := _narrow(view, people))]
        by_seq = {view["seq"]: view for view in views}
        for _, _, claims in drafts:
            for claim in claims:
                check_claim(claim, by_seq)
                for item in claim["evidence"]:
                    row = store.db.execute("SELECT event_hash FROM events WHERE run_id=? AND seq=?", (run_id, item["event_seq"]))
                    item["event_hash"] = row.fetchone()[0]

        config = RunConfig.from_dict(raw_config)
        stats = summarize(State.from_canonical(final, config.scenario), (event_core(row) for row in store.events(run_id)))
        cast = sorted({p["npc_id"] for c in chosen for p in c.cast})
        longest = max((len(c.chain) - 1 for c in candidates), default=0)
        return {
            "supply": supply(raw_config),
            "behavior": analysis.result(final),
            "statistics": {k: v for k, v in stats.items() if k != "characters"},
            "resources": {
                "final_world_stock": State.from_canonical(final, config.scenario).world_stock(),
                "regenerated": final["ledger"]["regen"],
                "consumed": final["ledger"]["consumed"],
            },
            "stories": {
                "beats_by_type": {t: sum(b.type == t for b in stories.beats) for t in sorted({b.type for b in stories.beats})},
                "candidates_considered": len(candidates),
                "candidates_qualified": sum(not c.failures for c in candidates),
                "longest_causal_chain_links": longest,
                "failed_criteria_counts": _count(f for c in candidates for f in c.failures),
            },
            "candidates": [_export_candidate(run_id, i, c, claims) for i, c, claims in drafts],
            "claims": [claim for _, _, claims in drafts for claim in claims],
            "profiles": [_profile(run_id, npc, initial, final, views, stories.by_person.get(npc, []), stats) for npc in cast],
            "timelines": [
                {"candidate_id": i, "characters": [p["npc_id"] for p in c.cast], "changes": _timeline(run_id, [p["npc_id"] for p in c.cast], views)}
                for i, c, _ in drafts
            ],
        }  # fmt: skip


def _count(items) -> dict[str, int]:
    counts: dict[str, int] = {}
    for item in items:
        counts[item] = counts.get(item, 0) + 1
    return dict(sorted(counts.items()))
