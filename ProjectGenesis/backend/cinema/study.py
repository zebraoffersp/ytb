"""Charts of an experiment in the picture, compared with the experiment itself: its result file and the stored runs are read again here.

The storyboard already holds these values. This module works them out once more in its own way, so that a wrong storyboard and a wrong picture are both found.
"""
import hashlib
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
COLOURS = ("#c98500", "#3987e5", "#d55181")  # by the order of the worlds in the cut
DOTS, BARS = 600, 760  # pixels: a full axis of dots, and a bar for all trips
SHARES = ("started_to_little", "changed_before_empty")
WHOLE = {"started_to_little": "started", "changed_before_empty": "finished"}  # a trip that is still open has not kept or changed its goal
SETTLED = 0.8  # seconds after which nothing grows any more


def _middle(values: list[int]) -> float:
    ordered, half = sorted(values), len(values) // 2
    return ordered[half] if len(values) % 2 else (ordered[half - 1] + ordered[half]) / 2


def _file(chart: dict) -> dict:
    content = (ROOT / chart["file"]).read_bytes()
    if hashlib.sha256(content).hexdigest() != chart["sha256"]:
        raise ValueError(f"{chart['file']} is not the file of the chart")
    return json.loads(content)


def expected(chart: dict, truth) -> dict:
    """The values of the chart, from the first source."""
    if chart["kind"] == "sides":
        a, b = ({c[1] for c in truth[k].collapses} for k in chart["worlds"])
        return {"only_first": len(a - b), "only_second": len(b - a), "both": len(a & b), "population": len(truth[chart["worlds"][0]].committed[0]["people"])}
    runs = {(r["policy"], r["seed"]): r for r in _file(chart)["runs"]}
    if chart["kind"] == "trips":
        def share(rule: str, name: str) -> float:
            mine = [runs[rule, s] for s in chart["seeds"]]
            return round(100 * sum(r[name] for r in mine) / sum(r[WHOLE[name]] for r in mine), 2)

        return {"shares": {name: {rule: share(rule, name) for rule in chart["policies"]} for name in SHARES}}
    rows = [[len(set(runs[rule, s]["affected"])) for rule in chart["policies"]] for s in chart["seeds"]]
    return {"rows": rows, "medians": [_middle([r[i] for r in rows]) for i in range(len(chart["policies"]))]}


def check_charts(cut: dict, storyboard: dict, truth) -> list[str]:
    found = []
    for scene, board in zip(cut["scenes"], storyboard["scenes"], strict=True):
        chart = scene.get("study", {}).get("chart")
        if chart != board.get("chart"):
            found.append(f"scene {scene['scene']}: the chart shown is not that of the storyboard")
        elif chart:
            try:
                wrong = [k for k, v in expected(chart, truth).items() if chart[k] != v]
            except (ValueError, KeyError) as exc:
                wrong = [str(exc)]
            found += [f"scene {scene['scene']}: the chart shows other values than the experiment: {k}" for k in wrong]
    return found


def _percent(value: float) -> str:
    return "<1%" if 0 < value < 1 else f"{round(value)}%"


def _marks(chart: dict, since: list[float]) -> tuple[list[list], list[str]]:
    """(marks when nothing grows any more, values that have to be readable) for the groups that have appeared."""
    marks, values = [], []
    if chart["kind"] == "seeds":
        most = -(-max(v for r in chart["rows"] for v in r) // 20) * 20
        for k, world in enumerate(chart["policies"].values()):
            if since[k] >= 0:
                marks += [[world, i, DOTS * r[k] / most] for i, r in enumerate(chart["rows"])]
                values.append(f"{chart['medians'][k]:g}")
    elif chart["kind"] == "trips":
        for n, name in enumerate(SHARES):
            if since[n] >= 0:
                marks += [[world, n, BARS * chart["shares"][name][rule] / 100] for rule, world in chart["policies"].items()]
                values += [_percent(chart["shares"][name][rule]) for rule in chart["policies"]]
    else:
        a, b = chart["worlds"]
        neither = chart["population"] - chart["only_first"] - chart["only_second"] - chart["both"]
        groups = [(a, chart["only_first"], since[0]), (b, chart["only_second"], since[1]), ("both", chart["both"], since[1] - 0.6), ("neither", neither, since[1] - 0.6)]
        for n, (name, count, passed) in enumerate(groups):
            if passed >= 0:
                marks.append([name, n, count])
                values.append(str(count))
    return marks, values


def check(cut: dict, scene: dict, frame: dict, seconds: float) -> list[str]:
    """One frame: the chart is there exactly when the cut asks for it, no value comes before it is spoken, and every mark has its place."""
    spec, shown, name = scene.get("study"), frame["hud"].get("study"), f"frame {frame['frame']}"
    if not (spec and spec["from"] <= seconds < spec["to"]):
        return [f"{name}: a chart is shown that the cut does not have"] if shown else []
    if not shown or shown["kind"] != spec["chart"]["kind"]:
        return [f"{name}: the chart of the experiment is missing"]
    chart, since, found = spec["chart"], [seconds - r for r in spec["rows"]], []
    marks, values = _marks(chart, since)
    keys = chart["worlds"] if chart["kind"] == "sides" else list(chart["policies"].values())
    if shown["colours"] != {k: COLOURS[list(cut["worlds"]).index(k)] for k in keys}:
        found.append(f"{name}: a world has another colour in the chart")
    if missing := Counter(values) - Counter(shown["texts"]):
        found.append(f"{name}: the chart does not say {sorted(missing)}")
    if chart["kind"] != "sides" and (early := [str(t) for t in shown["texts"] if t.endswith("%") and t not in values]):
        found.append(f"{name}: the chart says {early} too early")
    if [m[:2] for m in shown["marks"]] != [m[:2] for m in marks]:
        return [*found, f"{name}: the chart shows other groups than have been spoken"]
    growing = chart["kind"] != "seeds" and any(0 <= s < SETTLED + 0.6 for s in since)
    for (world, place, pixels), (*_, right) in zip(shown["marks"], marks):
        if pixels > right + 0.01 or not growing and abs(pixels - right) > 0.01:
            found.append(f"{name}: {world} {place} is drawn at {pixels:.1f}, stored {right:.1f}")
    return found
