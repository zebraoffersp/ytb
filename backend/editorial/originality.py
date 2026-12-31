"""Compares a new episode with the earlier ones (ADR 0011, 0014). A score supports a reviewer; it never proves originality."""
import hashlib
import json
import re
from difflib import SequenceMatcher

from story.narrative import ORDINALS, TENS, UNITS

from . import meaning
from .models import Brief, BriefV2, RegistryEntry, RegistryEntryV2

AnyBrief, AnyEntry = Brief | BriefV2, RegistryEntry | RegistryEntryV2

PASS, REVIEW, REJECTED = "ORIGINALITY_PASS", "REVIEW_REQUIRED", "EPISODE_REJECTED"
# Set by judgement, not measured on real episodes. Revisit them when several episodes exist.
REJECT_AT, REVIEW_AT = 0.8, 0.35
NUMBER = re.compile(rf"\b(\d[\d.,]*|({'|'.join(UNITS + TENS[2:] + ORDINALS[1:])}|hundred|thousand)(-\w+)?)\b", re.I)
BEATS = {"collapse": "collapse", "heals": "recovery", "takes_last": "resource_emptied", "redirected": "goal_lost", "nearest": "rule_nearest", "nearest_not_fullest": "rule_nearest",
         "cannot_walk_or_gather": "rule_down", "rest_blocked_by": "rule_no_healing", "steady": "long_state", "island": "whole_island", "near": "surroundings", "figure": "whole_run", "collapse_count": "whole_run", "full_tiles": "whole_island", "heading_there": "competition", "population": "introduction", "run_ends": "end",
         "same_start": "shared_start", "only_water_goal": "one_rule_changed", "chose_by_rule": "rule_choice", "ignores_stock": "rule_information", "uses_stock": "rule_information", "uses_others": "rule_information", "same_moment": "worlds_compared",
         "first_apart": "worlds_part", "first_difference": "worlds_part", "collapses_of": "worlds_compared", "never_at_zero": "worlds_compared", "changed_sides": "who_changed", "islands": "experiment", "median_affected": "experiment", "seeds_fewer": "experiment",
         "median_fewer": "experiment", "both_fewer_everywhere": "experiment", "share_of_trips": "experiment_mechanism", "share_under_one": "experiment_mechanism", "median_newly": "who_changed_everywhere", "seeds_newly": "who_changed_everywhere", "one_rule_per_run": "limits"}  # fmt: skip


def script(storyboard: dict) -> str:
    """Narration without names and numbers, so another resident or seed does not look like another text."""
    text = " ".join(s["en"] for scene in storyboard["scenes"] for s in scene["narration"]).lower()
    text = re.sub(r"\b(resident )?0\d\d\b", " it ", text)
    text = re.sub(r"(# ?)+", "# ", NUMBER.sub(" # ", text))
    return " ".join(re.findall(r"[a-z']+|#", text))


def beats(storyboard: dict) -> list[str]:
    """Order of what happens, read from the proofs of the sentences and not from their words."""
    found = []
    for scene in storyboard["scenes"]:
        for sentence in scene["narration"]:
            for check in sentence["checks"]:
                name = check["arguments"][2].lower() if check["check"] == "act" else BEATS.get(check["check"])
                if name and (not found or found[-1] != name):
                    found.append(name)
    return found


def events(storyboard: dict) -> set[tuple[str, int]]:
    return {(e["run_id"], e["event_seq"]) for scene in storyboard["scenes"] for s in scene["narration"] for e in s["evidence"]}


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _runs(item) -> set[str]:
    return {w.run_id for w in item.worlds.values()} if hasattr(item, "worlds") else {item.run_id}


def story_signature(brief: AnyBrief, storyboard: dict) -> str:
    return digest([brief.signature.model_dump(), beats(storyboard), sorted(c.kind for c in brief.analytical_value)])


def _shared(a: str, b: str) -> float:
    """Share of the shorter text's three-word groups that the other text has too."""
    x, y = ({tuple(w[i : i + 3]) for i in range(len(w) - 2)} for w in (a.split(), b.split()))
    return len(x & y) / min(len(x), len(y)) if x and y else 0.0


def _plain(contributions) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\d[\d.,]*", "#", " ".join(sorted(c.statement.text.lower() for c in contributions))))


def compare(brief: AnyBrief, storyboard: dict, earlier: AnyEntry, earlier_storyboard: dict) -> dict:
    a, b = brief.signature.model_dump(), earlier.signature.model_dump()
    mine, theirs = events(storyboard), events(earlier_storyboard)
    contribution = _shared(_plain(brief.analytical_value), _plain(earlier.editorial_contribution))
    numbers = {
        "script": _shared(script(storyboard), script(earlier_storyboard)),
        "story_beats": SequenceMatcher(None, beats(storyboard), beats(earlier_storyboard), autojunk=False).ratio(),
        "same_events": len(mine & theirs) / max(1, min(len(mine), len(theirs))),
        "editorial_contribution": contribution,
    }
    same = [k for k in a if a[k] == b[k]]
    reasons, status = [], PASS
    if numbers["script"] >= REVIEW_AT:
        reasons.append("the narration repeats wording once names and numbers are removed")
    if numbers["story_beats"] >= 0.6:
        reasons.append("the events follow each other in nearly the same order")
    if numbers["same_events"] >= REVIEW_AT:
        reasons.append("it tells events that were told before")
    if len(same) >= 3:
        reasons.append(f"same {', '.join(same)}")
    if numbers["editorial_contribution"] >= REVIEW_AT:
        reasons.append("the editorial contribution repeats an earlier one")
    if "other" in a.values():
        reasons.append("a label of the signature is 'other'")
    if reasons:
        status = REVIEW
    retold = numbers["script"] >= REJECT_AT or numbers["same_events"] >= REJECT_AT or (len(same) == len(a) and numbers["story_beats"] >= REJECT_AT)
    if retold and contribution >= REJECT_AT or numbers["script"] >= 0.95:
        status = REJECTED
        reasons.append("only names, seed, numbers or presentation differ; there is no new content")
    return {"episode_id": earlier.episode_id, "status": status, "similarity": {k: round(v, 3) for k, v in numbers.items()}, "same_labels": same, "reasons": reasons}


def advise(brief: AnyBrief, storyboard: dict, others: list[tuple[AnyEntry, dict]], briefs: dict[str, AnyBrief]) -> list[dict]:
    """Meaning, cause and contribution for each earlier episode (ADR 0014). For people only: no verdict reads this."""
    hero = brief.people[0]
    weight = meaning.weights([meaning.claims(storyboard, hero), *(meaning.claims(s, e.people[0]) for e, s in others)])
    found = []
    for e, board in others:
        mine, theirs = events(storyboard), events(board)
        shared = len(mine & theirs) / max(1, min(len(mine), len(theirs)))
        kinds = [{c.kind for c in side} for side in (brief.analytical_value, e.editorial_contribution)]
        again = _runs(brief) & _runs(e) and hero == e.people[0] and shared >= REJECT_AT
        found.append({
            "episode_id": e.episode_id, **meaning.compare((storyboard, hero, brief), (board, e.people[0], briefs.get(e.episode_id)), weight),
            "editorial_contribution": {"wording_similarity": round(_shared(_plain(brief.analytical_value), _plain(e.editorial_contribution)), 3), "kinds": sorted(kinds[0]), "kinds_not_in_the_earlier_episode": sorted(kinds[0] - kinds[1])},
            "label": "POSSIBLE_REVISION" if again else None,
        })  # fmt: skip
    return found


def judge(brief: AnyBrief, storyboard: dict, others: list[tuple[AnyEntry, dict]], briefs: dict[str, AnyBrief] | None = None, revisions: list[tuple[str, str, dict, str]] = ()) -> dict:
    """`briefs`: of earlier episodes, for their causal chains. `revisions`: (episode, revision, storyboard, main resident), reported and never counted as an episode."""
    found = [compare(brief, storyboard, e, s) for e, s in others]
    if not found:
        status, note = REVIEW, "There is no earlier episode, so nothing could be compared. A person has to decide."
    else:
        status = next((s for s in (REJECTED, REVIEW) if any(f["status"] == s for f in found)), PASS)
        note = "Compared with episodes of this series only."
    return {"episode_id": brief.episode_id, "status": status, "note": note + " Videos, books and channels of others are not searched. A low similarity is not proof of originality.",
            "thresholds": {"review": REVIEW_AT, "reject": REJECT_AT, "basis": "judgement, not measured"}, "compared": found,
            "advisory": {
                "note": "Changes no verdict. Built from proven claims and stated causes only. No number here shows that YouTube will accept the channel for monetization.",
                "contribution_of_this_episode": sorted(c.kind for c in brief.analytical_value),
                "earlier_episodes": advise(brief, storyboard, others, briefs or {}),
                "revisions": [{"episode_id": i, "revision": r, **meaning.compare((storyboard, brief.people[0], None), (s, h, None), {})} for i, r, s, h in revisions],
            }}  # fmt: skip
