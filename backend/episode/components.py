"""The parts an episode manifest may name (ADR 0012). A name that is not listed here does not exist for a manifest.

A new proof, camera, overlay or sound needs code, a check in cinema.verify and a test once; after that every episode may use it.
"""
from typing import get_args, Literal

Need = Literal["health", "hunger", "thirst", "energy"]
Resource = Literal["food", "water", "wood", "stone"]
ActionName = Literal["MOVE", "GATHER", "EAT", "DRINK", "REST", "WAIT", "GIFT", "TRADE", "TALK", "BUILD_SHELTER"]
SoundName = Literal["drain", "gift", "fall"]
HudPart = Literal["clock", "timeline"]
Hud = Literal["large", "contextual"]

# Proofs of story.proof with the type of every argument. "|null" may be null, "?" may also be left out at the end, "*" repeats.
PROOFS: dict[str, tuple[str, ...]] = {
    "fact": ("event", "path", "value"),
    "act": ("event", "npc", "action", "npc?", "resource?"),
    "collapse": ("event", "npc"),
    "takes_last": ("event", "npc", "tile"),
    "stock": ("tile", "event", "int"),
    "at": ("npc", "tick", "tile"),
    "steady": ("npc", "need", "int", "tick", "tick"),
    "before": ("event*",),
    "same_hour": ("event", "event"),
    "nearest": ("event",),
    "nearest_not_fullest": ("event",),
    "redirected": ("event", "event", "event"),
    "cannot_walk_or_gather": ("npc", "tick", "tick"),
    "rest_blocked_by": ("event", "npc", "need"),
    "heals": ("event", "npc"),
    "fixed_rules": (),
    "thirst_drains": ("event", "npc"),
    "drinks_own_water": ("event", "npc"),
    "resident": ("slot", "npc"),
    "value": ("slot", "event", "path"),
    "units": ("slot", "tile", "event"),
    "received": ("slot", "event", "npc"),
    "hours": ("slot", "event", "event"),
    "steps": ("slot", "npc", "tick", "tile", "event"),
    "heading_there": ("slot", "tile", "event", "npcs"),
    "collapse_count": ("slot|null", "slot|null", "slot|null"),
    "full_tiles": ("slot", "resource", "event"),
    "day": ("slot", "event"),
    "hour_of_day": ("slot", "event"),
    "full_days_at": ("slot", "npc", "need", "int"),
    "goal_number": ("slot", "event", "event"),
    "population": ("slot",),
    "island": ("slot", "resource", "event"),
    "near": ("slot", "slot", "npc", "resource", "int", "event"),
    "figure": ("slot", "path", "event", "figure"),
    "run_ends": ("event",),
}

# Only for manifests of several runs (ADR 0015). Each is made in the world of its scene, or in the one that `run` names.
WORLD_PROOFS: dict[str, tuple[str, ...]] = {
    "chose_by_rule": ("event",),
    "never_at_zero": ("npc",),
    "collapses_of": ("slot", "npc"),
    "ignores_stock": ("event",),
    "uses_stock": ("event",),
    "uses_others": ("event",),
    "days_in_run": ("slot",),
    "residents_affected": ("slot",),
    "outweighed_by_others": ("event", "tile"),
}
# These name the worlds or the experiment they speak of themselves.
COMPARISONS: dict[str, tuple[str, ...]] = {
    "same_start": ("slot", "worlds"),
    "first_difference": ("slot", "npc", "world", "world"),
    "changed_sides": ("slot", "slot", "world", "world"),
    "both_and_neither": ("slot", "slot", "world", "world"),
    "seeds_fewer": ("slot", "slot", "dataset", "policy", "policy"),
    "median_fewer": ("slot", "dataset", "policy", "policy"),
    "same_moment": ("anyevent", "anyevent"),
    "first_apart": ("npc", "anyevent", "anyevent"),
    "only_water_goal": ("anyevent", "worlds"),
    "islands": ("slot", "dataset"),
    "rules_tested": ("slot", "dataset"),
    "fewer_affected": ("world", "world"),
    "both_fewer_everywhere": ("slot", "dataset", "policy", "policy", "policy"),
    "median_affected": ("slot", "dataset", "policy"),
    "seeds_newly": ("slot", "slot", "dataset", "policy", "policy"),
    "median_newly": ("slot", "dataset", "policy", "policy"),
    "share_of_trips": ("slot", "dataset", "policy", "trips"),
    "share_under_one": ("dataset", "policy", "trips"),
    "one_rule_per_run": ("dataset",),
}

TripShare = Literal["started_to_little", "changed_before_empty"]
WORDS = {"need": get_args(Need), "resource": get_args(Resource), "action": get_args(ActionName), "trips": get_args(TripShare)}
PATTERNS = {
    "event": r"@[a-z][a-z0-9_]*",
    "anyevent": r"@[a-z][a-z0-9_]*",  # an event of whichever world it belongs to
    "tile": r"@[a-z][a-z0-9_]*",
    "npc": r"npc-\d{3}",
    "slot": r"[a-z][a-z0-9_]*",
    "figure": r"[a-z][a-z0-9_]*",
    "world": r"[a-z][a-z0-9_]*",
    "dataset": r"[a-z][a-z0-9_]*",
    "policy": r"[A-Z]",
    "path": r"[a-z][a-z0-9_]*(\.[a-z0-9][a-z0-9_-]*)*",  # keys only: no index, no call, no leading underscore
}
