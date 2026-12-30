"""Turn candidates into cited claims, and check every claim again directly against the stored events."""
from .beats import INFERRED, NEEDS, RULES, Beat
from .candidates import Candidate


class ClaimError(ValueError):
    """A claim is not supported by the events it cites."""


def _evidence(run_id: str, seq: int, tick: int) -> dict:
    return {"run_id": run_id, "tick": tick, "event_seq": seq, "event_id": f"{run_id}:{seq}"}


def build_claims(run_id: str, candidate_id: str, candidate: Candidate, all_beats: dict[tuple, Beat]) -> list[dict]:
    claims = []

    def add(text: str, classification: str, rule: str | None, evidence: list[dict], facts: list, link: dict | None) -> None:
        claims.append(
            {
                "claim_id": f"{candidate_id}-c{len(claims) + 1:02d}",
                "candidate_id": candidate_id,
                "statement": text,
                "classification": classification,
                "rule": rule,
                "rule_text": RULES.get(rule, "Không có sự kiện cùng loại giữa hai nhân vật trước đó trong run.") if rule else None,
                "evidence": evidence,
                "facts": [{"event_seq": seq, "path": list(path), "value": value} for seq, path, value in facts],
                "link": link,
            }
        )

    selected = {beat.key for beat in candidate.beats}
    for beat in candidate.beats:
        seqs = dict.fromkeys([beat.seq, *(f[0] for f in beat.facts)])
        add(beat.text, beat.classification, beat.rule, [_evidence(run_id, s, beat.tick) for s in seqs], beat.facts, None)
        for key, rule in beat.causes:
            if key in selected:
                cause = all_beats[key]
                link = {"rule": rule, "people": sorted({*cause.people, *beat.people}), "subject": beat.subject}
                link |= {"cause_seq": cause.seq, "effect_seq": beat.seq, "cause_type": cause.type, "effect_type": beat.type}
                link["detail"] = cause.key[3]
                if cause.type == "GIFT":
                    link["detail"] = next(path[-1] for _, path, _ in cause.facts if "inventory" in path)
                evidence = [_evidence(run_id, cause.seq, cause.tick), _evidence(run_id, beat.seq, beat.tick)]
                text = f"Tick {cause.tick} ({cause.type}) dẫn tới tick {beat.tick} ({beat.type}): {RULES[rule]}"
                add(text, INFERRED, rule, evidence, [], link)
    return claims


def check_claim(claim: dict, views: dict[int, dict]) -> None:
    """`views` holds, by seq, all events involving any person of the claim and all metabolism events."""
    for item in claim["evidence"]:
        view = views.get(item["event_seq"])
        if view is None or view["tick"] != item["tick"] or view["event_id"] != item["event_id"]:
            raise ClaimError(f"{claim['claim_id']}: evidence {item['event_id']} does not match a stored event")
    for item in claim["facts"]:
        value = views[item["event_seq"]]
        for step in item["path"]:
            value = value[step]
        if value != item["value"]:
            raise ClaimError(f"{claim['claim_id']}: {item['path']} is {value!r}, claim says {item['value']!r}")
    if claim["link"]:
        link = claim["link"]
        if link["cause_seq"] > link["effect_seq"] or not CHECKS[link["rule"]](link, views):
            raise ClaimError(f"{claim['claim_id']}: rule {link['rule']} does not hold")
    elif claim["classification"] == INFERRED and claim["rule"] not in {*RULES, "first_in_sequence"}:
        raise ClaimError(f"{claim['claim_id']}: inferred without a known rule")


def _between(link: dict, views: dict[int, dict]) -> list[dict]:
    return [views[s] for s in sorted(views) if link["cause_seq"] <= s <= link["effect_seq"]]


def _levels(link: dict, views: dict[int, dict], npc: str, need: str) -> list[int]:
    """All recorded values of a need from just after the cause to just before the effect."""
    values = []
    for view in _between(link, views):
        states = [(side, (view[side] or {}).get(npc)) for side in ("before", "after")] if isinstance(view["before"], dict) else []
        for side, state in states:
            skip = (view["seq"] == link["cause_seq"] and side == "before") or (
                view["seq"] == link["effect_seq"] and side == "after" and view["kind"] != "metabolism_changed"
            )
            if isinstance(state, dict) and "needs" in state and not skip:
                values.append(state["needs"][need])
    return values


def _need_stays_critical(link: dict, views: dict[int, dict]) -> bool:
    npc = views[link["effect_seq"]]["target_id"] if link["effect_type"] == "GIFT" else link["subject"]
    levels = _levels(link, views, npc, link["detail"])
    minimum = 90 if link["effect_type"] == "DECLINE" else 75
    return min(levels) >= 75 and levels[-1] >= minimum


def _health_only_falls(link: dict, views: dict[int, dict]) -> bool:
    levels = _levels(link, views, link["subject"], "health")
    return levels == sorted(levels, reverse=True) and levels[-1] == 0


def _only_source(link: dict, views: dict[int, dict]) -> bool:
    npc = link["subject"]
    effect = views[link["effect_seq"]]
    resource = {"EAT": "food", "DRINK": "water"}[effect["action"]["type"]]
    held_before = views[link["cause_seq"]]["before"][npc]["inventory"][resource]
    gains = [
        view["seq"]
        for view in _between(link, views)
        if view["duplicates_seq"] is None
        for change in view["resource_changes"]
        if change["location"] == "npc" and change["id"] == npc and change["resource"] == resource and change["delta"] > 0
    ]
    return held_before == 0 and gains == [link["cause_seq"]]


def _healing_was_unblocked(link: dict, views: dict[int, dict]) -> bool:
    npc, cause, effect = link["subject"], views[link["cause_seq"]], views[link["effect_seq"]]
    need = {"EAT": "hunger", "DRINK": "thirst"}[cause["action"]["type"]]
    fell = cause["before"][npc]["needs"][need] >= 70 > cause["after"][npc]["needs"][need]
    now = all(effect["before"][npc]["needs"][n] < 70 for n in NEEDS)
    healed = effect["after"][npc]["needs"]["health"] > effect["before"][npc]["needs"]["health"]
    return fell and now and healed and max(_levels(link, views, npc, need)) < 70


def _took_last_unit(link: dict, views: dict[int, dict]) -> bool:
    lost, taken = views[link["effect_seq"]], views[link["cause_seq"]]
    recorded = {"seq": taken["seq"], "basis": "same_tick_gather_from_same_tile"} in lost["related_events"]
    return recorded and lost["reason"] == "CONFLICT" and lost["location"] == taken["location"]


def _trust_until(views: dict[int, dict], last_seq: int, people: list[str]) -> dict[tuple[str, str], int]:
    trust = {}
    for seq in sorted(views):
        view = views[seq]
        if seq <= last_seq and view["kind"] == "relation_changed":
            change = view["relationship_changes"][0]
            if change["from_id"] in people and change["to_id"] in people:
                if trust.get((change["from_id"], change["to_id"]), 0) != change["old"]:
                    return {}
                trust[change["from_id"], change["to_id"]] = change["new"]
    return trust


def _trust_was_built(link: dict, views: dict[int, dict]) -> bool:
    a, b = views[link["effect_seq"]]["actor_id"], views[link["effect_seq"]]["target_id"]
    trust = _trust_until(views, link["effect_seq"], [a, b])
    earlier = _trust_until(views, link["cause_seq"], [a, b])
    return not earlier and min(trust.get((a, b), 0), trust.get((b, a), 0)) >= 10


def _is_community(link: dict, views: dict[int, dict]) -> bool:
    trust = _trust_until(views, link["effect_seq"], link["people"])
    reached, stack = {link["subject"]}, [link["subject"]]
    while stack:
        a = stack.pop()
        for b in link["people"]:
            if b not in reached and min(trust.get((a, b), 0), trust.get((b, a), 0)) >= 10:
                reached.add(b)
                stack.append(b)
    return len(reached) >= 3 and reached == set(link["people"])


CHECKS = {
    "need_accumulates": _need_stays_critical,
    "gift_requires_need": _need_stays_critical,
    "emergency_policy": _need_stays_critical,
    "damage_accumulates": _health_only_falls,
    "sole_source": _only_source,
    "rest_heals_below_70": _healing_was_unblocked,
    "last_unit": _took_last_unit,
    "trust_accumulates": _trust_was_built,
    "community_definition": _is_community,
}
