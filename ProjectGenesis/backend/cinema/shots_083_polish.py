"""Second staging of the locked EP001 script: same words, same recording, same events as shots_083_v2.py; that file stays as the baseline.

What is new: a moment may be the spoken word itself, (sentence, "words"), so a value appears when it is said; HUD = "contextual"
draws only what `show` and `status` ask for; `vitals` writes the health of the resident in large type; a `big` spring label;
`rows` lets the values of a panel appear one by one; `names_from` and `names_to` limit when a resident is named, `name_below` puts the name under the feet; OUTRO is the closing card.
"""
from .shots_083 import END, HERO, ISLAND, SPRINGS, START, THUMBNAIL, at, between, npc  # noqa: F401  (read by cinema.cut and cinema.produce)
from .shots_083_v2 import FULLER, SEARCH, spring

HUD = "contextual"
OUTRO, OUTRO_TEXTS = 2.8, ("CIVILIZATION ZERO", "True stories from a simulated island")
CARD = ("outro",)
ALWAYS = {"from": START, "to": END}


def big(begin=START) -> dict:
    """The spring under the resident, as large as the health above."""
    return spring((53, 16), "Spring water", begin) | {"big": True, "gauge": False}


SCENES = [
    {  # 1: health 0 above, water 1 below, nothing else. The permanent notice already says that this is a simulation.
        "time": [(START, 502.2), (END, 502.45)],
        "camera": [(START, npc("083"), 5.4), (END, npc("083"), 6.0)],
        "names": ["083"],
        "vitals": ALWAYS,
        "springs": [big()],
        "focus": ALWAYS,
        "light_hour": 17.5,
        "quiet": {"from": (2, 1.0), "to": END},
        "show": [],
    },
    {
        "time": [(START, 0), ((0, 1.0), 20), ((1, 1.0), 300), ((2, "thirty-four"), SEARCH + 0.1), (END, SEARCH + 0.3)],
        "camera": [(START, ISLAND, 0.45), ((0, 1.0), ISLAND, 0.48), ((1, 1.0), npc("083"), 0.95), (END, npc("083"), 2.3)],
        "names": ["083"],
        "names_from": {"083": (2, "thirty-four")},  # in a time-lapse a name would only flicker
        "chart": {"fields": ["health"], "from_tick": 0, "to_tick": 480, "title": "Health of Resident 083", "from": (1, 0.0), "to": END},
        "chip": (2, "thirty-four"),
        "light_hour": 10,
        "show": ["clock", "timeline"],
    },
    {
        "time": [(START, SEARCH + 0.3), ((0, 1.0), SEARCH + 0.6), ((1, 0.9), 461), ((2, 0.9), ("seq", 77118)), ((3, "empties"), ("seq", 77134)), ((3, 1.0), 463), (END, 463)],
        "camera": [(START, at(53.6, 20.4), 1.08), ((0, 0.25), at(53.6, 20.4), 1.12), ((1, 0.6), at(53.6, 20.4), 1.15), ((2, 0.8), between("083", 52, 13), 2.4), (END, at(52.4, 13.4), 2.8)],
        "names": ["083", "051", "035"],
        "names_from": {"051": (2, 0.0), "035": (2, 0.0)},
        "name_below": {"083": (1, 1.0)},
        "sounds": [("drain", 77134)],
        "springs": [spring(SPRINGS[1], "Nearest", START, (1, 1.0), beside=True), spring(FULLER, "Fuller", (0, "Another"), (1, 0.75)), spring(SPRINGS[1], "Spring 1", (1, 1.0), beside=True)],
        "heatmap": {"from": START, "to": (1, 0.75)},
        "panel": {"kind": "compare", "tiles": [SPRINGS[1], FULLER], "tick": SEARCH, "from": (0, 0.0), "rows": [(0, 0.0), (0, "Another")], "second_from": (1, "nearest"), "to": (1, 1.0)},
        "trail": SEARCH,
        "goal": True,
        "light_hour": 10,
        "show": [],
    },
    {
        "time": [(START, 463), ((0, "Emptied"), ("seq", 77352)), ((1, "Emptied"), ("seq", 77762)), ((2, "Emptied"), ("seq", 78150)), ((2, 1.0), 473), (END, 473)],
        "camera": [(START, at(52.0, 13.0), 2.4), ((0, 1.0), between("083", 50, 11), 2.4), ((1, 0.35), between("083", 50, 19), 2.3), ((1, 1.0), between("083", 50, 19), 2.3), ((2, 0.4), between("083", 54, 21), 2.4), (END, at(54, 20.6), 3.2)],
        "names": ["083", "030"],
        "names_from": {"030": (2, 0.0)},
        "sounds": [("drain", 77352), ("drain", 77762), ("drain", 78150)],
        "springs": [spring(SPRINGS[2], "Spring 2", START, (1, 0.0), beside=True), spring(SPRINGS[3], "Spring 3", (1, 0.4), (2, 0.0), beside=True), spring(SPRINGS[4], "Spring 4", (2, 0.4))],
        "trail": SEARCH,
        "goal": True,
        "show": ["clock", "status"],
        "status": ["health", "thirst"],
    },
    {
        "time": [(START, 473), ((0, 0.97), ("seq", 78509)), ((1, "drains"), ("seq", 78523)), ((1, 1.0), 477), (END, 477)],
        "camera": [(START, at(54, 20.6), 3.0), ((0, 1.0), at(54, 21.8), 3.8), (END, at(54, 21.9), 4.1)],
        "names": ["083", "097"],
        "sounds": [("drain", 78523)],
        "springs": [spring(SPRINGS[5], "Spring 5")],
        "trail": SEARCH,
        "goal": True,
        "show": ["clock", "status"],
        "status": ["health", "thirst"],
    },
    {
        "time": [(START, 477), ((0, 0.8), 478), ((1, "zero"), ("seq", 78810)), ((1, 1.0), 479.5), (END, 481.9)],
        "camera": [(START, at(54, 21.9), 3.8), ((1, 1.0), npc("083"), 4.3), (END, npc("083"), 4.4)],
        "names": ["083"],
        "focus": {"from": (1, 0.5), "to": END},
        "chart": {"fields": ["health", "thirst"], "from_tick": 432, "to_tick": 504, "title": "Resident 083 since day 19", "from": START, "to": END},
        "abilities": {"from": (2, 0.0), "to": END},
        "sounds": [("fall", 78810)],
        "chip": (1, "zero"),
        "show": ["clock"],
    },
    {
        "time": [(START, 484), ((0, "gives"), ("seq", 80312)), ((0, 0.99), 485), ((1, "gets up,"), ("seq", 80574)), ((1, "collapses"), ("seq", 81203)), ((1, "gets up again"), ("seq", 81395)), (END, 495.3)],
        "camera": [(START, at(53.6, 23), 3.8), ((0, 1.0), at(53.5, 23), 4.4), ((1, 0.15), npc("083"), 3.6), (END, npc("083"), 3.6)],
        "names": ["083", "030"],
        "names_to": {"030": (1, 0.0)},
        "gift": 80312,
        "sounds": [("gift", 80312)],
        "chip": ("seq", 80312),
        "chip_to": (1, 0.0),
        "light_hour": 9,
        "show": ["clock", "status"],
        "status": ["health"],
    },
    {  # 8: back to the picture of the opening, now with its explanation
        "time": [(START, 495.3), ((0, "reaches"), 501.0), ((0, 1.0), 502), ((1, "zero"), ("seq", 82140)), ((2, 0.1), 502.2), ((2, 1.0), 502.5), ((3, "takes"), ("seq", 82199)), (END, 503)],
        "camera": [(START, npc("083"), 2.8), ((0, 1.0), npc("083"), 4.6), (END, npc("083"), 5.6)],
        "names": ["083", "060"],
        "names_from": {"060": (3, 0.0)},
        "vitals": {"from": (0, "reaches"), "to": END},
        "sounds": [("fall", 82140), ("drain", 82199)],
        "quiet": {"from": (1, 1.0), "to": (3, 0.0)},
        "springs": [big((0, "spring"))],
        "focus": {"from": (1, 0.5), "to": (3, 0.2)},
        "light_hour": 17.5,
        "show": [],
    },
    {
        "time": [(START, 503), ((0, 0.45), 632.0), ((0, "gives"), ("seq", 99256)), ((1, "drinks"), ("seq", 99363)), ((1, 0.2), 634), ((1, 0.66), 634), (END, 636.9)],
        "camera": [(START, npc("083"), 3.0), ((0, 0.6), npc("083"), 3.6), ((0, 1.0), npc("083"), 4.4), (END, npc("083"), 4.8)],
        "names": ["083", "086"],
        "names_from": {"083": (0, 0.45), "086": (0, 0.45)},
        "names_to": {"086": (1, "drinks")},
        "gift": 99256,
        "sounds": [("gift", 99256)],
        "chart": {"fields": ["health", "hunger", "thirst"], "from_tick": 456, "to_tick": 648, "title": "Resident 083 since day 20", "from": START, "to": END},
        "light_hour": 21,
        "show": ["clock", "timeline"],
    },
    {  # 10: the count is final before the first number is spoken; each number appears with its word
        "time": [(START, 192), ((0, "fifty-one"), 720), (END, 720)],
        "camera": [(START, ISLAND, 0.43), (END, ISLAND, 0.45)],
        "names": ["083"],
        "names_from": {"083": (0, "fifty-one")},
        "collapses": {"from": START, "stocked_from": (1, "Eighteen"), "to": END},
        "panel": {"kind": "totals", "from": START, "rows": [(0, "fifty-one"), (0, "fifty-four"), (1, "Eighteen")], "to": END},
        "light_hour": 10,
        "show": ["clock", "timeline"],
    },
    {
        "time": [(START, 718), ((0, 0.9), 720), (END, 720)],
        "camera": [(START, npc("083"), 3.6), ((0, 1.0), npc("083"), 3.0), ((1, 0.35), ISLAND, 0.44), (END, ISLAND, 0.46)],
        "names": ["083"],
        "heatmap": {"from": (0, 1.0), "to": CARD},
        "panel": {"kind": "springs", "from": (1, 0.0), "rows": [(1, "five thousand"), (1, "two hundred seventeen")], "to": CARD},
        "quiet": {"from": (2, 1.0), "to": CARD},
        "chip": (2, 0.0),
        "chip_to": CARD,
        "light_hour": 10,
        "fade_out": 0.7,
        "show": ["clock"],
    },
]  # fmt: skip
