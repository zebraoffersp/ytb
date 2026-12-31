"""Turn the approved storyboard, the staging and sentence durations into a cut: what the renderer shows in every frame."""
import re

from story.narrative import WORDS_PER_MINUTE, spoken_words
from story.proof import ProofError, need

from . import reading
from .bundle import Clock
from .voice import spoken

FPS, WIDTH, HEIGHT = 30, 1920, 1080
LEAD, TAIL = 0.4, 0.6  # silence around the speech of each scene; together the one second pause of ADR 0009
GAP = 0.25  # silence between recorded sentences
LEAST_PAUSE = 0.6  # share of these pauses that always stays when a recording is long
MIN_SECONDS, MAX_SECONDS = 60, 120
LINE, CUE_LINES = 42, 2
CUE_GAP = 2 / FPS
DIP = 0.3  # seconds in which the picture darkens before another world is shown, and brightens after; never one world over another
BANNER = 1.6  # seconds in which the name of a new world is written large


def estimated(scenes: list[dict]) -> dict[str, float]:
    return {s["sentence_id"]: spoken_words(s["en"]) / WORDS_PER_MINUTE * 60 for scene in scenes for s in scene["narration"]}


KEPT = re.compile(r"\b(World|Resident|Day|cư dân|ngày|giờ) (?=[A-Z]\b|\d)")  # a name and its letter or number stay on one line


def _wrap(text: str, keep: bool = False) -> list[str]:
    """Break into lines; two lines are made as equal as possible, so no word is left alone."""
    if keep:
        return [line.replace("\u00a0", " ") for line in _wrap(KEPT.sub(lambda m: m[0][:-1].replace(" ", "\u00a0") + "\u00a0", text))]
    words = text.split(" ")
    halves = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(1, len(words))]
    fitting = [h for h in halves if max(map(len, h)) <= LINE]
    if len(text) > LINE and fitting:
        return list(min(fitting, key=lambda h: abs(len(h[0]) - len(h[1]))))
    lines = [""]
    for word in words:
        if lines[-1] and len(lines[-1]) + 1 + len(word) > LINE:
            lines.append("")
        lines[-1] = f"{lines[-1]} {word}".strip()
    return lines


def _pieces(text: str, keep: bool = False) -> list[str]:
    """Split a sentence into cues of at most two lines, at a comma when there is one, otherwise near the middle."""
    if keep:
        return [p.replace("\u00a0", " ") for p in _pieces(KEPT.sub(lambda m: m[0][:-1].replace(" ", "\u00a0") + "\u00a0", text))]
    if len(_wrap(text)) <= CUE_LINES:
        return [text]
    words = text.split(" ")
    middle = len(text) / 2
    cuts = [(abs(len(" ".join(words[:i])) - middle) - (30 if words[i - 1][-1] in ",." else 0), i) for i in range(1, len(words))]
    _, i = min(cuts)
    return _pieces(" ".join(words[:i])) + _pieces(" ".join(words[i:]))


def cues(sentence: dict, start: float, seconds: float, letters: list[float] | None = None, keep: bool = False) -> list[dict]:
    """`letters` holds the measured start of every spoken character; without it a sentence is divided by its number of words."""
    pieces = _pieces(sentence["en"], keep)
    total = sum(map(spoken_words, pieces))
    if letters:
        need(len(letters) == len(spoken(sentence["en"])), f"{sentence['sentence_id']}: the measured times belong to another text")
        starts = [0.0] + [letters[len(spoken(" ".join(pieces[:i]))) + 1] for i in range(1, len(pieces))]
    else:
        starts = [seconds * sum(map(spoken_words, pieces[:i])) / total for i in range(len(pieces))]
    return [{"sentence_id": sentence["sentence_id"], "from": start + a, "to": start + b - CUE_GAP, "lines": _wrap(p, keep)} for p, a, b in zip(pieces, starts, [*starts[1:], seconds])]


def translated_cues(sentence: dict, start: float, seconds: float) -> list[dict]:
    """Subtitles of the reference translation, inside the time of the spoken sentence. No sound was made of it, so its parts are placed by their length."""
    pieces, now, found = _pieces(sentence["vi"], True), start, []
    for piece in pieces:
        length = seconds * len(piece) / sum(map(len, pieces))
        found.append({"sentence_id": sentence["sentence_id"], "from": now, "to": now + length - CUE_GAP, "lines": _wrap(piece, True)})
        now += length
    return found


def _camera(target: dict) -> dict:
    return {k: list(v) if k == "tile" else v for k, v in target.items()}


def pauses(scenes: list[dict], seconds: dict[str, float], most: float = MAX_SECONDS) -> float:
    """Share of the planned pauses to keep, so that a somewhat slower voice still fits. The voice itself is never sped up."""
    planned = sum(LEAD + TAIL + GAP * (len(s["narration"]) - 1) for s in scenes)
    return min(1.0, max(LEAST_PAUSE, (most - 0.5 - sum(seconds.values())) / planned))


def word_at(sentence: dict, words: str, start: float, length: float, letters: list[float] | None) -> float:
    """The moment at which these words are spoken: measured when the recording has letter times, otherwise by their place in the text."""
    text = spoken(sentence["en"])
    need(text.count(words) == 1, f"{sentence['sentence_id']}: {words!r} is not there exactly once")
    i = text.index(words)
    return start + (letters[i] if letters else length * i / len(text))


def build(storyboard: dict, bundle: dict, staging, seconds: dict[str, float] | None = None, letters: dict[str, list[float] | None] | None = None) -> dict:
    """`seconds` holds measured speech lengths and `letters` the start of every character in them; without it the approved estimate is used and the cut is marked as silent.
    An episode of several runs (ADR 0015) gives its bundles by the name of the world. There a voice that is faster than planned leaves every chart complete for as long as in the silent cut."""
    several = "worlds" in storyboard
    bundles = bundle if several else {None: bundle}
    if several:
        need({k: w["run_id"] for k, w in storyboard["worlds"].items()} == {k: b["run_id"] for k, b in bundles.items()}, "the storyboard belongs to other runs")
        need([s["world"] for s in storyboard["scenes"]] == [s["world"] for s in staging.SCENES], "a scene is staged in another world than the storyboard says")
    else:
        need(storyboard["run_id"] == bundle["run_id"], "the storyboard belongs to another run")
    least, most = getattr(staging, "SECONDS", (MIN_SECONDS, MAX_SECONDS))
    need(len(storyboard["scenes"]) == len(staging.SCENES), "every storyboard scene needs staging, and nothing else may be shown")
    fixed = sum(s.get("hold", 0.0) for s in staging.SCENES) + getattr(staging, "OUTRO", 0.0)  # time for reading and the closing card, never shortened
    keep = pauses(storyboard["scenes"], seconds, most - fixed if several else MAX_SECONDS) if seconds else 1.0
    lead, tail = LEAD * keep, TAIL * keep
    gap, seconds = (GAP * keep if seconds else 0.0), seconds or estimated(storyboard["scenes"])
    planned = {(i["scene"], i["panel"]): i["fully_visible"] for i in reading.items(build(storyboard, bundle, staging))} if several and letters is not None else {}
    clocks, now, scenes, subtitles, speech, translated = {k: Clock(b) for k, b in bundles.items()}, 0.0, [], [], [], []
    shots = staging.SCENES
    for n, (scene, shot) in enumerate(zip(storyboard["scenes"], shots)):
        start, spans, world, clock = now, [], shot.get("world"), clocks[shot.get("world")]
        arrives, leaves = n == 0 or shots[n - 1].get("world") != world, n + 1 < len(shots) and shots[n + 1].get("world") != world
        now += lead
        for i, sentence in enumerate(scene["narration"]):
            now += gap if i else 0.0
            length = seconds[sentence["sentence_id"]]
            spans.append((now, now + length))
            speech.append({"sentence_id": sentence["sentence_id"], "from": now, "to": now + length})
            subtitles += cues(sentence, now, length, (letters or {}).get(sentence["sentence_id"]), several)
            translated += translated_cues(sentence, now, length) if several else []
            now += length
        if several and letters is not None:  # the gap keeps two cues apart; the last cue of a scene has none after it
            subtitles[-1]["to"] = translated[-1]["to"] = now
        now += tail + shot.get("hold", 0.0)

        def said(value) -> float:
            a, b = spans[value[0]]
            if isinstance(value[1], str):
                sentence = scene["narration"][value[0]]
                return word_at(sentence, value[1], a, b - a, (letters or {}).get(sentence["sentence_id"]))
            return a + (b - a) * value[1]

        for name in ("study", "panel"):
            spec = shot.get(name)
            if (scene["scene"], name) in planned and spec["to"] == staging.END:
                values = [v for v in (spec["from"], spec.get("second_from"), *spec.get("rows", [])) if isinstance(v, tuple) and isinstance(v[0], int)]
                now = max([now, *(said(v) + reading.SETTLE + planned[scene["scene"], name] for v in values)])
        outro = now
        if scene is storyboard["scenes"][-1]:
            now += getattr(staging, "OUTRO", 0.0)
        end = now

        def sim(value) -> float:
            return clock.after(value[1]) if isinstance(value, tuple) else float(value)

        def moment(value) -> float:
            if value == staging.START:
                return start
            if value == staging.END:
                return end
            if value[0] == "seq":
                return _when(times, sim(value))
            if value == ("outro",):
                return outro
            return said(value)

        times = [[moment(m), sim(v)] for m, v in shot["time"]]
        need(all(a[0] < b[0] and a[1] <= b[1] for a, b in zip(times, times[1:])), f"scene {scene['scene']}: time does not run forward")

        def span(item: dict) -> dict:
            return item | {k: moment(item[k]) for k in ("from", "near_from", "second_from", "stocked_from", "to") if k in item} | ({"rows": [moment(m) for m in item["rows"]]} if "rows" in item else {})

        need(not several or end - start >= BANNER, f"scene {scene['scene']}: is too short to read which world it shows")
        scenes.append({
            "scene": scene["scene"], "start": start, "end": end, "time": times,
            **({"world": world, "hero": shot["hero"], "banner_to": start + BANNER if arrives else None, "dip_in": DIP if arrives and n else 0.0, "dip_out": DIP if leaves else 0.0} if several else {}),
            "camera": [[moment(m), _camera(t), z] for m, t, z in shot["camera"]],
            "names": [f"npc-{n}" for n in shot["names"]],
            "springs": [span(s) | {"tile": list(s["tile"])} for s in shot.get("springs", [])],
            "goal": shot.get("goal", False),
            "gift": shot.get("gift"),
            "chart": span(shot["chart"]) if "chart" in shot else None,
            "abilities": span(shot["abilities"]) if "abilities" in shot else None,
            "water_left": span(shot["water_left"]) if "water_left" in shot else None,
            # Scenes without a chip show the approved text on the spring labels instead.
            "chip": {"text": scene["on_screen_text"]["en"], "from": moment(shot["chip"]), "to": moment(shot.get("chip_to", staging.END))} if "chip" in shot else None,
            "light_hour": shot.get("light_hour"),
            "fade_out": shot.get("fade_out", 0.0),
            # Written only when used, so the cut of the first pilot stays as it was
            **{k: span(shot[k]) for k in ("heatmap", "focus", "collapses", "panel", "vitals") if k in shot},
            **({"study": span(shot["study"]) | {"chart": scene["chart"]}} if "study" in shot else {}),
            **({"trail": shot["trail"]} if "trail" in shot else {}),
            **{k: shot[k] for k in ("show", "status") if k in shot},
            **{k: {f"npc-{n}": moment(m) for n, m in shot[k].items()} for k in ("names_from", "names_to", "name_below") if k in shot},
            **({"quiet": span(shot["quiet"])} if "quiet" in shot else {}),
            **({"sounds": [{"kind": kind, "seq": seq, "at": moment(("seq", seq))} for kind, seq in shot["sounds"]]} if "sounds" in shot else {}),
        })  # fmt: skip
    need(least <= now <= most, f"{now:.1f} s is outside the target length")

    def picture(shown: dict) -> dict:
        (x, y), (target, zoom) = shown["spring"], shown["camera"]
        found = {"time": shown["time"], "camera": [_camera(target), zoom], "text": shown["text"], "tile": y * bundles[shown.get("world")]["size"] + x}
        return found | {k: shown[k] for k in ("world", "hero") if k in shown}

    worlds = {k: {"run_id": w["run_id"], "label": w["label"], "policy_label": w["policy_label"], "replay": f"replay_{k}.json"} for k, w in storyboard["worlds"].items()} if several else {}
    return {
        **({"format": "genesis-cut-v2", "worlds": worlds, "limits": [least, most]} if several else {"format": "genesis-cut-v1", "run_id": bundle["run_id"]}), "hero": staging.HERO, "fps": FPS, "width": WIDTH, "height": HEIGHT,
        "seconds": now, "frames": round(now * FPS), "narration": "recorded" if gap else "silent (estimated timing)",
        "scenes": scenes, "subtitles": subtitles, "speech": speech,
        "thumbnail": picture(staging.THUMBNAIL),
        **({"thumbnail_candidates": [picture(c) for c in staging.CANDIDATES]} if hasattr(staging, "CANDIDATES") else {}), **({"subtitles_vi": translated} if several else {}),
        **({"outro": {"from": outro, "to": now, "texts": list(staging.OUTRO_TEXTS)}} if hasattr(staging, "OUTRO") else {}),
        **({"hud": staging.HUD} if hasattr(staging, "HUD") else {}),
        **({"cast_colours": staging.COLOURS} if hasattr(staging, "COLOURS") else {}),  # only when they are not those of series.json
    }  # fmt: skip


def _when(times: list[list[float]], sim: float) -> float:
    """First video moment at which the simulation clock of a scene has reached `sim`."""
    for (a, s), (b, e) in zip(times, times[1:]):
        if s <= sim <= e:
            return a + (b - a) * ((sim - s) / (e - s) if e > s else 0.0)
    raise ProofError(f"simulation time {sim} is not shown in this scene")


def sim_time(cut: dict, seconds: float) -> tuple[dict, float]:
    scene = next((s for s in cut["scenes"] if seconds < s["end"]), cut["scenes"][-1])
    for (a, s), (b, e) in zip(scene["time"], scene["time"][1:]):
        if seconds <= b:
            return scene, s + (e - s) * max(0.0, (seconds - a) / (b - a))
    return scene, scene["time"][-1][1]


def _stamp(seconds: float) -> str:
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt(cut: dict, key: str = "subtitles") -> str:
    return "\n".join(f"{i}\n{_stamp(c['from'])} --> {_stamp(c['to'])}\n" + "\n".join(c["lines"]) + "\n" for i, c in enumerate(cut[key], start=1))


def parse_srt(text: str) -> list[dict]:
    result = []
    for block in re.split(r"\n\n+", text.strip()):
        _, times, *lines = block.split("\n")
        start, end = (sum(float(p) * f for p, f in zip(t.replace(",", ".").split(":"), (3600, 60, 1))) for t in times.split(" --> "))
        result.append({"from": start, "to": end, "lines": lines})
    return result
