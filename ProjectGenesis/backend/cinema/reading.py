"""How long a viewer has for every chart and value panel, worked out from the cut.

Three different lengths, because the longest of them says little: `visible` counts from the first line of the box, `fully_visible` from the moment its last value
stands still, and `for_reading` leaves out the half second in which the eye finds the last value and the fade at the end.

The least times are guidance of this project (skills/evidence-visualization), set by judgement. YouTube has no such rule. A short time is a warning for people; it changes no result of the quality gate.
"""
SETTLE = 0.7  # seconds until a new value stands still
FIND, FADE = 0.5, 0.3
LEAST = {"share": 3.0, "totals": 3.0, "newly": 3.0, "compare": 3.0, "score": 4.0, "trips": 5.0, "medians": 5.0, "seeds": 6.0, "sides": 6.0, "table": 6.0, "collapses": 3.0, "totals_panel": 3.0, "springs": 3.0}


def items(cut: dict) -> list[dict]:
    """Every chart and panel of the cut with its three lengths in seconds."""
    found = []
    for scene in cut["scenes"]:
        for name in ("study", "panel"):
            spec = scene.get(name)
            if not spec:
                continue
            kind = spec["chart"]["kind"] if name == "study" else "totals_panel" if spec["kind"] == "totals" else spec["kind"]
            last = max([spec["from"], *spec.get("rows", []), spec.get("second_from", spec["from"])])
            complete, end = last + SETTLE, spec["to"]
            row = {"scene": scene["scene"], "panel": name, "kind": kind, "from": spec["from"], "complete_at": complete, "to": end, "visible": end - spec["from"], "fully_visible": max(0.0, end - complete), "for_reading": max(0.0, end - complete - FIND - FADE)}
            found.append({k: round(v, 2) if isinstance(v, float) else v for k, v in row.items()} | {"least": LEAST[kind]})
    return found


def warnings(cut: dict) -> list[str]:
    return [f"scene {i['scene']}: the {i['kind']} chart is complete for {i['fully_visible']} s only; {i['least']} s are advised" for i in items(cut) if i["fully_visible"] < i["least"]]
