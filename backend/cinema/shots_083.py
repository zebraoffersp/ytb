"""Staging of the approved VS2 storyboard. Everything here is DRAMATIZED: it selects what is shown, never what happened.

Moments inside a scene are written (sentence, fraction): (0, 0.0) is the start of the first sentence, (1, 1.0) the end of the
second. ("start",) and ("end",) are the scene limits. Simulation time is a number, or ("seq", n) for just after event n.
"""
HERO = "npc-083"
START, END = ("start",), ("end",)
SPRINGS = {1: (52, 13), 2: (50, 11), 3: (50, 19), 4: (54, 21), 5: (54, 22)}
ISLAND = {"tile": (31.5, 31.5)}


def at(x: float, y: float) -> dict:
    return {"tile": (x, y)}


def npc(number: str) -> dict:
    return {"npc": f"npc-{number}"}


def between(a: str, x: float, y: float) -> dict:
    return {"npc": f"npc-{a}", "tile": (x, y)}


# time: (moment, simulation time); camera: (moment, target, zoom). Zoom 1 shows 20 tiles across the frame.
SCENES = [
    {  # 1: the frozen moment. Shown after event 82140 and before 82199, when the tile still holds one unit.
        "time": [(START, 502.2), (END, 502.45)],
        "camera": [(START, npc("083"), 4.6), ((1, 1.0), npc("083"), 5.2), (END, ISLAND, 0.45)],
        "names": ["083"],
        "springs": [{"tile": (53, 16), "label": "Spring", "from": (1, 0.0), "to": (1, 1.0)}],
        "chip": START,
    },
    {  # 2: from the first hour to day 20
        "time": [(START, 0), ((0, 1.0), 20), ((1, 1.0), 376), ((2, 0.45), 460), ((2, 0.95), 461), (END, 461)],
        "camera": [(START, ISLAND, 0.45), ((0, 1.0), ISLAND, 0.48), ((1, 1.0), npc("083"), 0.95), (END, npc("083"), 2.3)],
        "names": ["083"],
        "chart": {"fields": ["health"], "from_tick": 0, "to_tick": 480, "title": "Health of Resident 083", "from": (1, 0.0), "to": END},
        "chip": (2, 0.5),
        "light_hour": 10,  # a time-lapse with real day and night would flicker
    },
    {
        "time": [(START, 461), ((0, 1.0), 462), ((1, 0.6), 463), (END, 463)],
        "camera": [(START, npc("083"), 2.3), ((0, 1.0), between("083", 52, 13), 2.5), (END, at(52.4, 13.4), 2.9)],
        "names": ["083"],
        "springs": [{"tile": SPRINGS[1], "label": "Spring 1", "from": START, "to": END}],
        "goal": True,
    },
    {
        "time": [(START, 463), ((0, 1.0), 465), ((1, 1.0), 469), ((2, 0.85), 473), (END, 473)],
        "camera": [(START, at(52.0, 13.0), 2.4), ((0, 1.0), between("083", 50, 11), 2.4), ((1, 0.35), between("083", 50, 19), 2.3), ((1, 1.0), between("083", 50, 19), 2.3), ((2, 0.4), between("083", 54, 21), 2.4), (END, at(54, 20.6), 3.2)],
        "names": ["083", "030"],
        "springs": [
            {"tile": SPRINGS[2], "label": "Spring 2", "from": START, "to": (1, 0.3)},
            {"tile": SPRINGS[3], "label": "Spring 3", "from": (1, 0.0), "to": (2, 0.3)},
            {"tile": SPRINGS[4], "label": "Spring 4", "from": (2, 0.0), "to": END},
        ],
        "goal": True,
    },
    {
        "time": [(START, 473), ((0, 0.97), ("seq", 78509)), ((1, 0.6), ("seq", 78523)), ((1, 0.9), 477), (END, 477)],
        "camera": [(START, at(54, 20.6), 3.2), ((0, 1.0), at(54, 21.8), 4.0), (END, at(54, 21.9), 4.3)],
        "names": ["083", "097"],
        "springs": [{"tile": SPRINGS[5], "label": "Spring 5", "from": START, "to": END}],
        "goal": True,
    },
    {
        "time": [(START, 477), ((0, 0.65), ("seq", 78810)), ((0, 1.0), 479.5), (END, 481.9)],
        "camera": [(START, at(54, 21.9), 4.0), ((0, 1.0), npc("083"), 4.6), (END, npc("083"), 5.0)],
        "names": ["083"],
        "abilities": {"from": (1, 0.0), "to": END},
        "chip": (0, 0.7),
    },
    {
        "time": [(START, 482), ((0, 0.62), 484.4), ((0, 0.85), ("seq", 80312)), ((0, 0.99), 485), (END, 485)],
        "camera": [(START, at(53.6, 23), 3.6), (END, at(53.5, 23), 4.4)],
        "names": ["083", "030"],
        "gift": 80312,
        "chip": ("seq", 80312),
    },
    {
        "time": [(START, 485), ((0, 0.5), ("seq", 80472)), ((0, 0.97), ("seq", 80574)), ((1, 0.3), 487), ((1, 0.95), 488), (END, 488.4)],
        "camera": [(START, npc("083"), 4.4), ((1, 0.6), npc("083"), 5.0), (END, npc("083"), 3.6)],
        "names": ["083"],
        "chip": ("seq", 80574),
    },
    {
        "time": [(START, 488.4), ((0, 0.15), 492), ((0, 0.9), ("seq", 81395)), (END, 495.3)],
        "camera": [(START, npc("083"), 3.4), ((0, 0.2), npc("083"), 3.8), (END, npc("083"), 4.2)],
        "names": ["083"],
        "springs": [{"tile": (56, 20), "label": "Spring", "from": START, "to": END}],
        "chip": ("seq", 81395),
    },
    {
        "time": [(START, 495.3), ((0, 1.0), 502), ((1, 0.55), ("seq", 82140)), ((2, 0.1), 502.6), ((2, 0.7), ("seq", 82199)), (END, 503)],
        "camera": [(START, npc("083"), 3.0), ((0, 1.0), npc("083"), 4.6), (END, npc("083"), 5.2)],
        "names": ["083", "060"],
        "springs": [{"tile": (53, 16), "label": "Spring", "from": (0, 0.4), "to": END}],
        "chip": ("seq", 82199),
    },
    {
        "time": [(START, 503), ((0, 0.6), 632.0), ((0, 0.9), ("seq", 99256)), ((1, 0.12), ("seq", 99363)), ((1, 0.2), 634), ((1, 0.66), 634), (END, 636.9)],
        "camera": [(START, npc("083"), 3.0), ((0, 0.6), npc("083"), 3.6), ((0, 1.0), npc("083"), 4.4), (END, npc("083"), 4.8)],
        "names": ["083", "086"],
        "gift": 99256,
        "chart": {"fields": ["health", "hunger", "thirst"], "from_tick": 456, "to_tick": 648, "title": "Resident 083 since day 20", "from": START, "to": END},
        "chip": ("seq", 99363),
        "chip_to": (1, 0.66),  # an hour later the numbers in it are no longer the current ones
        "light_hour": 21,  # a time-lapse with real day and night would flicker
    },
    {
        "time": [(START, 636.9), ((0, 0.97), 720), (END, 720)],
        "camera": [(START, npc("083"), 4.8), ((0, 1.0), npc("083"), 4.2), ((1, 1.0), npc("083"), 3.0), ((2, 0.6), ISLAND, 0.45), ((3, 0.2), ISLAND, 0.45), (END, at(50, 18), 0.74)],
        "names": ["083"],
        "water_left": {"from": (2, 0.0), "near_from": (3, 0.0), "to": END, "steps": 10},
        "chip": (0, 1.0),
        "light_hour": 22,  # a time-lapse with real day and night would flicker
        "fade_out": 0.7,
    },
]  # fmt: skip

# 502.3 is after event 82140 and before 82199: health 0, one unit on the tile
THUMBNAIL = {"time": 502.3, "camera": (at(52.3, 16.4), 8.4), "text": "1 UNIT LEFT", "spring": (53, 16)}
