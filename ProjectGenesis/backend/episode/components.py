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

WORDS = {"need": get_args(Need), "resource": get_args(Resource), "action": get_args(ActionName)}
PATTERNS = {
    "event": r"@[a-z][a-z0-9_]*",
    "tile": r"@[a-z][a-z0-9_]*",
    "npc": r"npc-\d{3}",
    "slot": r"[a-z][a-z0-9_]*",
    "figure": r"[a-z][a-z0-9_]*",
    "path": r"[a-z][a-z0-9_]*(\.[a-z0-9][a-z0-9_-]*)*",  # keys only: no index, no call, no leading underscore
}
