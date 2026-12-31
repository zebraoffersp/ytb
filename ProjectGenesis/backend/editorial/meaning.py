"""Similarity by proven meaning and by stated cause (ADR 0014). Advisory: no number of this file changes a verdict.

A claim is a check with roles instead of names: `takes_last(other, place)`. It sees only what has a proof; tone and QUESTION lines are invisible to it.
"""
import math
from itertools import pairwise, product

from episode.components import COMPARISONS, PROOFS, WORLD_PROOFS

from .models import Brief, BriefV2

EVERY = PROOFS | WORLD_PROOFS | COMPARISONS

NUMBERS = ((0, "none"), (2, "one or two"), (9, "a few"), (99, "tens"))
WEIGHTED_FROM = 3  # episodes; below that every claim weighs the same
# Checks that say what happened or which rule acted. The others only place or count something and never stand in a cause.
HAPPENINGS = {"act", "collapse", "takes_last", "nearest", "nearest_not_fullest", "redirected", "cannot_walk_or_gather", "rest_blocked_by", "heals", "thirst_drains", "drinks_own_water", "heading_there",
              "chose_by_rule", "ignores_stock", "uses_stock", "uses_others", "first_apart", "first_difference", "changed_sides", "only_water_goal", "share_of_trips", "share_under_one", "median_newly", "seeds_newly", "median_affected", "both_fewer_everywhere", "never_at_zero"}


def _role(npc: str, hero: str) -> str:
    return "hero" if npc == hero else "other"


def _amount(value: int) -> str:
    return next((name for limit, name in NUMBERS if value <= limit), "hundreds")


def claim(check: dict, hero: str) -> str:
    """`check` as stored in a storyboard. Events, hours and slots are left out: they say when and where in the text, not what."""
    kinds, args, parts = EVERY[check["check"]], check["arguments"], []
    if kinds and kinds[-1].endswith("*"):
        return f"{check['check']}({len(args)})"
    for kind, value in zip(kinds, args):
        kind = kind.removesuffix("?").removesuffix("|null")
        if kind == "npc" and value:
            parts.append(_role(value, hero))
        elif kind == "npcs":
            parts.append(f"{len(value)} others")
        elif kind == "tile":
            parts.append("place")
        elif kind == "path":
            parts.append(".".join(_role(k, hero) if k.startswith("npc-") else k for k in value.split(".")))
        elif kind == "value":
            place = isinstance(value, list) or str(args[1]).endswith("tile")
            parts.append("place" if place else _amount(value) if type(value) is int else _role(value, hero) if str(value).startswith("npc-") else str(value))
        elif kind == "int":
            parts.append(_amount(value))
        elif kind == "worlds":
            parts.append(f"{len(value)} worlds")
        elif kind in ("need", "resource", "action", "trips", "policy") and value:
            parts.append(value)
    return f"{check['check']}({', '.join(parts)})"


def _sentences(storyboard: dict) -> dict[str, list[dict]]:
    return {s["sentence_id"]: s["checks"] for scene in storyboard["scenes"] for s in scene["narration"]}


def claims(storyboard: dict, hero: str) -> set[str]:
    return {claim(c, hero) for checks in _sentences(storyboard).values() for c in checks}


def weights(corpus: list[set[str]]) -> dict[str, float]:
    """Rare claims of the registry weigh more; with few episodes there is nothing to be rare in."""
    every = set().union(*corpus)
    if len(corpus) < WEIGHTED_FROM:
        return dict.fromkeys(every, 1.0)
    return {c: 1 + math.log(len(corpus) / sum(c in s for s in corpus)) for c in every}


def _jaccard(a: set, b: set, weight: dict | None = None) -> float:
    total = lambda items: sum((weight or {}).get(i, 1.0) for i in sorted(items))  # noqa: E731  (sorted: sums of floats depend on the order)
    return total(a & b) / total(a | b) if a | b else 0.0


def _stated(check: dict, hero: str) -> list[tuple[str, str, str]]:
    """Causes that a check itself proves."""
    name, args = check["check"], check["arguments"]
    if name == "redirected":
        return [("goal emptied by other", "goal_emptied", "looks for another goal")]
    if name == "thirst_drains":
        return [(f"thirst of {_role(args[1], hero)}", "drains", f"health of {_role(args[1], hero)} falls")]
    if name == "rest_blocked_by":
        return [(f"{args[2]} of {_role(args[1], hero)}", "blocks", f"rest does not heal {_role(args[1], hero)}")]
    if name == "cannot_walk_or_gather":
        return [(f"health of {_role(args[0], hero)} is zero", "forbids", f"{_role(args[0], hero)} walks or gathers")]
    return []


def causes(storyboard: dict, hero: str, brief: Brief | BriefV2 | None = None) -> set[tuple[str, str, str]]:
    """Labelled edges. With a brief also from each step of its causal chain to the next; the order of events alone never makes one."""
    sentences = _sentences(storyboard)
    edges = {e for checks in sentences.values() for c in checks for e in _stated(c, hero)}
    if brief:
        steps = [{claim(c, hero) for i in s.sentences for c in sentences.get(i, []) if c["check"] in HAPPENINGS} for s in brief.causal_chain]
        edges |= {(a, "leads_to", b) for x, y in pairwise(steps) for a, b in product(x, y) if a != b}
    return edges


def _paths(edges: set[tuple[str, str, str]]) -> set[tuple]:
    return {(*a, *b[1:]) for a in edges for b in edges if a[2] == b[0]}


def compare(mine: tuple[dict, str, Brief | BriefV2 | None], theirs: tuple[dict, str, Brief | BriefV2 | None], weight: dict[str, float]) -> dict:
    """Each side: storyboard, main resident, brief. Without both briefs only the causes that checks prove are compared."""
    a, b = (claims(board, hero) for board, hero, _ in (mine, theirs))
    chained = mine[2] is not None and theirs[2] is not None
    x, y = (causes(board, hero, brief if chained else None) for board, hero, brief in (mine, theirs))
    return {
        "semantic_similarity": round(_jaccard(a, b, weight), 3), "shared_claims": sorted(a & b), "claims": [len(a), len(b)],
        "causal_graph_similarity": round(_jaccard(x | _paths(x), y | _paths(y)), 3), "shared_causes": [" ".join((a_, f"-[{label}]->", b_)) for a_, label, b_ in sorted(x & y)], "causes": [len(x), len(y)],
        "causes_from": "checks and causal chain" if chained else "checks only",
    }  # fmt: skip
