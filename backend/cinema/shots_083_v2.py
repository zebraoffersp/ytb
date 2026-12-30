"""Staging of the Pilot V2 storyboard (story/resident_083_v2.py). Same rules as shots_083.py: it selects what is shown, never what happened.

Extra keys: `heatmap`, `focus`, `collapses` and `panel` are layers with a start and an end; `trail` is the tick from which the
walked route is drawn; `gauge` adds a bar of the stock to a spring label. `sounds` ties a generated sound to a stored event;
`quiet` lowers the ambience. HUD = "large" asks for sizes that can be read on a phone.
"""
from .shots_083 import END, HERO, ISLAND, SPRINGS, START, THUMBNAIL, at, between, npc  # noqa: F401  (read by cinema.cut and cinema.produce)

FULLER = (54, 25)
HUD = "large"
SEARCH = 460  # the hour after which 083 starts looking for water


def spring(tile: tuple[int, int], label: str, begin=START, end=END, beside: bool = False) -> dict:
    """`beside`: the label stands to the right of the tile, clear of the residents on it."""
    return {"tile": tile, "label": label, "from": begin, "to": end, "gauge": True, "beside": beside}


SCENES = [
    {  # 1: the frozen moment, as in the first pilot
        "time": [(START, 502.2), (END, 502.45)],
        "camera": [(START, npc("083"), 4.6), ((1, 1.0), npc("083"), 5.2), (END, npc("083"), 5.4)],
        "names": ["083"],
        "springs": [spring((53, 16), "Spring", (1, 0.0))],
        "focus": {"from": (0, 0.2), "to": END},
        "chip": START,
        "quiet": {"from": (2, 1.0), "to": END},
    },
    {  # 2: from the first hour to the hour in which the search begins
        "time": [(START, 0), ((0, 1.0), 20), ((1, 1.0), 300), ((2, 0.3), SEARCH + 0.1), (END, SEARCH + 0.3)],
        "camera": [(START, ISLAND, 0.45), ((0, 1.0), ISLAND, 0.48), ((1, 1.0), npc("083"), 0.95), (END, npc("083"), 2.3)],
        "names": ["083"],
        "chart": {"fields": ["health"], "from_tick": 0, "to_tick": 480, "title": "Health of Resident 083", "from": (1, 0.0), "to": END},
        "chip": (2, 0.35),
        "light_hour": 10,  # a time-lapse with real day and night would flicker
    },
    {  # 3: the choice, then the way to the spring
        "time": [(START, SEARCH + 0.3), ((0, 1.0), SEARCH + 0.6), ((1, 0.9), 461), ((2, 0.9), ("seq", 77118)), ((3, 0.85), 463), (END, 463)],
        "camera": [(START, at(47, 15), 0.95), ((0, 0.25), at(53.6, 20.4), 1.12), ((1, 0.6), at(53.6, 20.4), 1.15), ((2, 0.8), between("083", 52, 13), 2.4), (END, at(52.4, 13.4), 2.8)],
        "names": ["083", "051", "035"],
        "sounds": [("drain", 77134)],
        "springs": [spring(SPRINGS[1], "Nearest", START, (1, 1.0), beside=True), spring(FULLER, "Fuller", (0, 0.45), (1, 1.0)), spring(SPRINGS[1], "Spring 1", (1, 1.0), beside=True)],
        "heatmap": {"from": START, "to": (1, 0.75)},
        "panel": {"kind": "compare", "tiles": [SPRINGS[1], FULLER], "tick": SEARCH, "from": (0, 0.1), "second_from": (1, 0.1), "to": (1, 1.0)},
        "trail": SEARCH,
        "goal": True,
        "light_hour": 10,  # night light would change the colours of the heatmap
    },
    {
        "time": [(START, 463), ((0, 1.0), 465), ((1, 0.95), 469), ((2, 0.9), 473), (END, 473)],
        "camera": [(START, at(52.0, 13.0), 2.4), ((0, 1.0), between("083", 50, 11), 2.4), ((1, 0.35), between("083", 50, 19), 2.3), ((1, 1.0), between("083", 50, 19), 2.3), ((2, 0.4), between("083", 54, 21), 2.4), (END, at(54, 20.6), 3.2)],
        "names": ["083", "030"],
        "sounds": [("drain", 77352), ("drain", 77762), ("drain", 78150)],
        "springs": [spring(SPRINGS[2], "Spring 2", START, (1, 0.3), beside=True), spring(SPRINGS[3], "Spring 3", (1, 0.0), (2, 0.3)), spring(SPRINGS[4], "Spring 4", (2, 0.0))],
        "trail": SEARCH,
        "goal": True,
    },
    {
        "time": [(START, 473), ((0, 0.97), ("seq", 78509)), ((1, 0.8), ("seq", 78523)), ((1, 1.0), 477), (END, 477)],
        "camera": [(START, at(54, 20.6), 3.0), ((0, 1.0), at(54, 21.8), 3.8), (END, at(54, 21.9), 4.1)],
        "names": ["083", "097"],
        "sounds": [("drain", 78523)],
        "springs": [spring(SPRINGS[5], "Spring 5")],
        "trail": SEARCH,
        "goal": True,
    },
    {
        "time": [(START, 477), ((0, 0.8), 478), ((1, 0.75), ("seq", 78810)), ((1, 1.0), 479.5), (END, 481.9)],
        "camera": [(START, at(54, 21.9), 3.8), ((1, 1.0), npc("083"), 4.6), (END, npc("083"), 5.0)],
        "names": ["083"],
        "focus": {"from": (1, 0.5), "to": END},
        "chart": {"fields": ["health", "thirst"], "from_tick": 432, "to_tick": 504, "title": "Resident 083 since day 19", "from": START, "to": END},
        "abilities": {"from": (2, 0.0), "to": END},
        "sounds": [("fall", 78810)],
        "chip": (1, 0.8),
    },
    {
        "time": [(START, 484), ((0, 0.75), ("seq", 80312)), ((0, 0.99), 485), ((1, 0.35), ("seq", 80574)), ((1, 0.65), ("seq", 81203)), ((1, 0.95), ("seq", 81395)), (END, 495.3)],
        "camera": [(START, at(53.6, 23), 3.8), ((0, 1.0), at(53.5, 23), 4.4), ((1, 0.4), npc("083"), 3.6), (END, npc("083"), 3.6)],
        "names": ["083", "030"],
        "gift": 80312,
        "sounds": [("gift", 80312)],
        "chip": ("seq", 80312),
        "chip_to": (1, 0.1),
        "light_hour": 9,
    },
    {
        "time": [(START, 495.3), ((0, 1.0), 502), ((1, 0.8), ("seq", 82140)), ((2, 0.1), 502.2), ((2, 1.0), 502.5), ((3, 0.6), ("seq", 82199)), (END, 503)],
        "camera": [(START, npc("083"), 2.8), ((0, 1.0), npc("083"), 4.4), (END, npc("083"), 5.2)],
        "names": ["083", "060"],
        "sounds": [("fall", 82140), ("drain", 82199)],
        "quiet": {"from": (1, 1.0), "to": (3, 0.0)},
        "springs": [spring((53, 16), "Spring", (0, 0.4))],
        "focus": {"from": (1, 0.5), "to": (3, 0.2)},
        "chip": ("seq", 82199),
    },
    {
        "time": [(START, 503), ((0, 0.6), 632.0), ((0, 0.9), ("seq", 99256)), ((1, 0.12), ("seq", 99363)), ((1, 0.2), 634), ((1, 0.66), 634), (END, 636.9)],
        "camera": [(START, npc("083"), 3.0), ((0, 0.6), npc("083"), 3.6), ((0, 1.0), npc("083"), 4.4), (END, npc("083"), 4.8)],
        "names": ["083", "086"],
        "gift": 99256,
        "sounds": [("gift", 99256)],
        "chart": {"fields": ["health", "hunger", "thirst"], "from_tick": 456, "to_tick": 648, "title": "Resident 083 since day 20", "from": START, "to": END},
        "chip": ("seq", 99363),
        "chip_to": (1, 0.66),
        "light_hour": 21,
    },
    {  # 10: every collapse of the run. The counts are in the panel, so there is no other text on screen.
        "time": [(START, 0), ((0, 0.9), 720), (END, 720)],
        "camera": [(START, ISLAND, 0.43), (END, ISLAND, 0.45)],
        "names": ["083"],
        "collapses": {"from": START, "stocked_from": (1, 0.0), "to": END},
        "panel": {"kind": "collapses", "from": START, "second_from": (1, 0.0), "to": END},
        "light_hour": 10,
    },
    {
        "time": [(START, 718), ((0, 0.9), 720), (END, 720)],
        "camera": [(START, npc("083"), 3.6), ((0, 1.0), npc("083"), 3.0), ((1, 0.35), ISLAND, 0.44), (END, ISLAND, 0.46)],
        "names": ["083"],
        "heatmap": {"from": (0, 1.0), "to": END},
        "panel": {"kind": "springs", "from": (1, 0.0), "to": END},
        "quiet": {"from": (2, 1.0), "to": END},
        "chip": (2, 0.0),
        "light_hour": 10,
        "fade_out": 0.7,
    },
]  # fmt: skip
