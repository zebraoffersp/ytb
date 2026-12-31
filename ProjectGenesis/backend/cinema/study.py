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
FILLS = ("medians", "share", "newly", "table")  # these stand on a neutral ground and hide the island
TRACK, HALF_TRACK = 1000, 380  # pixels: a bar for everything there is, on the full picture and in the small box beside the map
STEP, OTHER = 1, 2  # units of water that a step and a resident on the way count (ADR 0013)
MEASURES = {"started_to_little": "Trips toward a spring with {} units or less", "changed_before_empty": "Trips that switched while the first spring still had water"}


def _middle(values: list[int]) -> float:
    ordered, half = sorted(values), len(values) // 2
    return ordered[half] if len(values) % 2 else (ordered[half - 1] + ordered[half]) / 2


def _file(chart: dict) -> dict:
    content = (ROOT / chart["file"]).read_bytes()
    if hashlib.sha256(content).hexdigest() != chart["sha256"]:
        raise ValueError(f"{chart['file']} is not the file of the chart")
    return json.loads(content)


def _score(chart: dict, truth) -> dict:
    """The sum behind one choice, from the stored state before it. Every spring is weighed again, not only the two shown."""
    stored, npc, before = truth[chart["world"]], int(chart["npc"][4:]), chart["tick"] - 1
    people, goals, (health, stock) = stored.committed[before]["people"], stored.goals[before], stored.choosing[chart["tick"]]
    counts = "others" in chart
    cost = OTHER if counts else 0

    def others(tile: int) -> int:
        return sum(n != npc and health[n] > 0 for n in goals.get(tile, ()))

    def score(tile: int) -> int:
        return stock[tile] - STEP * stored.steps(people[npc][:2], tile) - cost * others(tile)

    goal = next(t for t, who in stored.goals[chart["tick"]].items() if npc in who)
    best = max(score(t) for t, units in stock.items() if units > 0)
    if goal != chart["tiles"][0] or score(goal) != best:
        raise ValueError(f"{chart['npc']} walks to tile {goal}, whose sum is {score(goal)}; the best is {best}")
    found = {"water": [stock[t] for t in chart["tiles"]], "steps": [stored.steps(people[npc][:2], t) for t in chart["tiles"]], "scores": [score(t) for t in chart["tiles"]], "step_cost": STEP, "crowd_cost": cost}
    return found | ({"others": [others(t) for t in chart["tiles"]]} if counts else {})


def expected(chart: dict, truth) -> dict:
    """The values of the chart, from the first source."""
    if chart["kind"] == "score":
        return _score(chart, truth)
    if chart["kind"] == "totals":
        return {"counts": [len({c[1] for c in truth[k].collapses}) for k in chart["worlds"]], "population": len(truth[chart["worlds"][0]].committed[0]["people"])}
    if chart["kind"] in ("sides", "table"):
        a, b = ({c[1] for c in truth[k].collapses} for k in chart["worlds"])
        return {"only_first": len(a - b), "only_second": len(b - a), "both": len(a & b), "population": len(truth[chart["worlds"][0]].committed[0]["people"])}
    runs = {(r["policy"], r["seed"]): r for r in _file(chart)["runs"]}
    if chart["kind"] == "trips":
        def share(rule: str, name: str) -> float:
            mine = [runs[rule, s] for s in chart["seeds"]]
            return round(100 * sum(r[name] for r in mine) / sum(r[WHOLE[name]] for r in mine), 2)

        return {"shares": {name: {rule: share(rule, name) for rule in chart["policies"]} for name in SHARES}}
    if chart["kind"] == "share":
        name, mine = chart["measure"], {rule: [runs[rule, s] for s in chart["seeds"]] for rule in chart["policies"]}
        return {"shares": {rule: round(100 * sum(r[name] for r in rs) / sum(r[WHOLE[name]] for r in rs), 2) for rule, rs in mine.items()}}
    if chart["kind"] == "newly":
        first, second = chart["policies"]
        newly = [len(set(runs[first, s]["affected"]) - set(runs[second, s]["affected"])) for s in chart["seeds"]]
        return {"newly": newly, "median": _middle(newly)}
    rows = [[len(set(runs[rule, s]["affected"])) for rule in chart["policies"]] for s in chart["seeds"]]
    if chart["kind"] == "medians":
        return {"medians": [_middle([r[i] for r in rows]) for i in range(len(chart["policies"]))], "lower_on": [sum(r[i] < r[0] for r in rows) for i in range(1, len(chart["policies"]))]}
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


def fills(scene: dict, seconds: float) -> bool:
    """Whether a chart without the island behind it is on screen."""
    spec = scene.get("study")
    return bool(spec) and spec["chart"]["kind"] in FILLS and spec["from"] <= seconds < spec["to"]


def _signed(cost: int, count: int) -> str:
    return f"\u2212{cost * count}" if cost * count else "0"


def _board(cut: dict, chart: dict, since: list[float]) -> tuple[list[list], list[str]]:
    """(marks, every text) of the charts added for reading on a phone. The texts are written here a second time and have to be exactly these."""
    kind, marks, name = chart["kind"], [], {k: w["label"] for k, w in cut["worlds"].items()}
    on = [s >= 0 for s in since]
    if kind == "score":
        texts = ["Far", "Near"] if chart["steps"][0] > chart["steps"][1] else ["Near", "Far"]
        rows = [("Water", [str(v) for v in chart["water"]]), ("Steps", [_signed(chart["step_cost"], v) for v in chart["steps"]])]
        if "others" in chart:
            rows.append(("Others on the way", [_signed(chart["crowd_cost"], v) for v in chart["others"]]))
        rows.append(("Score", [str(v) for v in chart["scores"]]))
        for n, (title, values) in enumerate(rows):
            if on[n]:
                texts += [title, *values] + ([f"{_signed(chart['crowd_cost'], 1)} for each"] if title.startswith("Others") else [])
                marks.append([chart["world"], n, 1])
        return marks, texts
    if kind == "totals":
        texts = ["Our original island", "Residents who collapsed at least once"]
        for n, (world, count) in enumerate(zip(chart["worlds"], chart["counts"])):
            if on[n]:
                texts += [name[world], str(count)]
                marks.append([world, n, HALF_TRACK * count / chart["population"]])
        return marks, texts
    if kind == "table":
        a, b = chart["worlds"]
        neither = chart["population"] - chart["only_first"] - chart["only_second"] - chart["both"]
        texts = [f"Our original island: {chart['population']} residents"]
        rows = [(a, chart["only_first"], f"collapsed only in {name[a]}"), (b, chart["only_second"], f"collapsed only in {name[b]}"), ("both", chart["both"], "collapsed in both"), ("neither", neither, "collapsed in neither")]
        for n, (key, count, title) in enumerate(rows):
            if on[n]:
                texts += [str(count), title]
                marks.append([key, n, count])
        return marks, texts
    texts, islands = [f"Across {len(chart['seeds'])} other islands"], len(chart["seeds"])
    named = {rule: [f"Rule {rule}", cut["worlds"][world]["policy_label"]] for rule, world in chart["policies"].items()}
    if kind == "medians":
        texts += [f"Residents who collapsed at least once, of {chart['population']}", "Median = the middle island"]
        for n, (rule, world) in enumerate(chart["policies"].items()):
            texts += named[rule]
            if on[n]:
                texts.append(f"{chart['medians'][n]:g}")
                marks.append([world, n, TRACK * chart["medians"][n] / chart["population"]])
        if on[-1]:
            first, *rest = chart["policies"]
            if set(chart["lower_on"]) == {islands}:
                texts.append(f"Rules {' and '.join(rest)}: fewer than Rule {first} on all {islands} islands")
            else:
                texts.append("; ".join(f"Rule {p}: fewer than Rule {first} on {v} of {islands} islands" for p, v in zip(rest, chart["lower_on"])))
    elif kind == "share":
        texts.append(MEASURES[chart["measure"]].format(chart["little"]))
        for n, (rule, world) in enumerate(chart["policies"].items()):
            texts += named[rule]
            if on[n]:
                texts.append(_percent(chart["shares"][rule]))
                marks.append([world, n, TRACK * chart["shares"][rule] / 100])
    else:
        first, second = chart["policies"]
        texts.append(f"Residents who collapsed only under Rule {first}, not under Rule {second}")
        if on[0]:
            texts += [f"{sum(v > 0 for v in chart['newly'])} of {islands}", "islands had some"]
            marks += [[chart["policies"][first], i, int(v > 0)] for i, v in enumerate(chart["newly"])]
        if on[1]:
            texts += [f"{chart['median']:g}", "residents on the median island"]
    return marks, texts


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
    added = chart["kind"] in (*FILLS, "totals", "score")
    marks, values = _board(cut, chart, since) if added else _marks(chart, since)
    keys = [chart["world"]] if chart["kind"] == "score" else chart["worlds"] if "worlds" in chart else list(chart["policies"].values())
    if shown["colours"] != {k: COLOURS[list(cut["worlds"]).index(k)] for k in keys}:
        found.append(f"{name}: a world has another colour in the chart")
    if added and Counter(values) != Counter(shown["texts"]):
        found.append(f"{name}: the chart says {sorted((Counter(shown['texts']) - Counter(values)).elements())} and not {sorted((Counter(values) - Counter(shown['texts'])).elements())}")
    elif missing := Counter(values) - Counter(shown["texts"]):
        found.append(f"{name}: the chart does not say {sorted(missing)}")
    if chart["kind"] in ("seeds", "trips") and (early := [str(t) for t in shown["texts"] if t.endswith("%") and t not in values]):
        found.append(f"{name}: the chart says {early} too early")
    if [m[:2] for m in shown["marks"]] != [m[:2] for m in marks]:
        return [*found, f"{name}: the chart shows other groups than have been spoken"]
    growing = chart["kind"] != "seeds" and any(0 <= s < SETTLED + 0.6 for s in since)
    for (world, place, pixels), (*_, right) in zip(shown["marks"], marks):
        if pixels > right + 0.01 or not growing and abs(pixels - right) > 0.01:
            found.append(f"{name}: {world} {place} is drawn at {pixels:.1f}, stored {right:.1f}")
    return found
