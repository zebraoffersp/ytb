"""Turns a manifest into the script and the staging that story.narrative and cinema.cut already read. Only names are looked up here."""
import json
import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

from pydantic import BaseModel

from cinema.bundle import TICKS_PER_DAY, sha256
from story.narrative import FORBIDDEN_EN, FORBIDDEN_VI
from story.worlds import check_claims
from story.proof import need

from .manifest import ROOT, At, EventMoment, KeyCamera, Manifest, ManifestV2, Part, StoredRun, Target, Word, read
from .registry import World, open_worlds

START, END, CARD = ("start",), ("end",), ("outro",)
MOMENTS = {"start": START, "end": END, "closing": CARD}


@dataclass(frozen=True)
class Episode:
    path: Path
    root: Path
    manifest: Manifest
    script: SimpleNamespace  # what story.narrative reads
    staging: SimpleNamespace  # what cinema.cut reads
    worlds: dict[str, World]  # by the name the manifest gives the run

    @property
    def several(self) -> bool:
        """Made from a manifest of several runs, even when it lists only one."""
        return isinstance(self.manifest, ManifestV2)

    @property
    def only(self) -> World:
        (world,) = self.worlds.values()
        return world

    @property
    def database(self) -> Path:
        return self.only.database

    @property
    def run(self) -> StoredRun:
        return self.only.stored


class _Names:
    """Looks up @names and remembers which were used. An event belongs to one run and is found only while that run is `here`."""

    def __init__(self, manifest: Manifest, size: int):
        self.events, self.here = manifest.events, ""
        self.tiles = {k: tuple(t) for k, t in manifest.tiles.items()}
        self.size, self.used = size, set()
        for name, (x, y) in self.tiles.items():
            need(x < size and y < size, f"tile {name} is outside the map")

    def event(self, ref: str) -> int:
        need(ref[1:] in self.events, f"{ref} is not a named event")
        event = self.events[ref[1:]]
        need(event.run == self.here, f"{ref} is an event of the run {event.run}, not of {self.here}")
        self.used.add(ref[1:])
        return event.seq

    def anywhere(self, ref: str) -> tuple[str, int]:
        """(run, event) for places of the manifest that belong to no scene."""
        need(ref[1:] in self.events, f"{ref} is not a named event")
        self.used.add(ref[1:])
        return self.events[ref[1:]].run, self.events[ref[1:]].seq

    def tile(self, ref: str) -> tuple[int, int]:
        need(ref[1:] in self.tiles, f"{ref} is not a named tile")
        self.used.add(ref[1:])
        return self.tiles[ref[1:]]

    def index(self, ref: str) -> int:
        x, y = self.tile(ref)
        return y * self.size + x

    def finish(self, figures: set[str], quoted: set[str]) -> None:
        idle = (self.events.keys() | self.tiles.keys()) - self.used
        need(not idle, f"names that are never used: {sorted(idle)}")
        need(figures == quoted, f"result files listed {sorted(figures)}, quoted {sorted(quoted)}")


def _checked(root: Path, path: str, wanted: str) -> Path:
    file = (root / path).resolve()
    need(file.is_relative_to(root.resolve()), f"{path} leaves the repository")
    need(file.is_file(), f"{path} is missing")
    need(sha256(file) == wanted, f"{path} was changed: its checksum is not the one in the manifest")
    return file


def _brief(root: Path, manifest: Manifest) -> None:
    if manifest.brief is None:
        return
    brief = json.loads(_checked(root, manifest.brief.path, manifest.brief.sha256).read_text(encoding="utf-8"))
    need(brief["episode_id"] == manifest.episode_id, "the brief belongs to another episode")
    if brief.get("format") == "genesis-episode-brief-v2":
        named = {k: (w["run_id"], w["label"]) for k, w in brief["worlds"].items()}
        need(isinstance(manifest, ManifestV2) and named == {k: (r.run_id, r.label) for k, r in manifest.runs.items()}, "the brief and the manifest speak of other worlds")
        brief = brief | {"focal_characters": [c["npc"] for c in brief["focal_characters"]]}
    else:
        need(brief["run_id"] in {r.run_id for r in manifest.runs.values()}, "the brief speaks of another run")
    need(brief["title"] == manifest.titles[0].en, "the first title is not the title of the brief")
    need(set(brief["focal_characters"]) == {c.npc for c in manifest.cast}, "the brief and the manifest have another cast")


def _colours(root: Path, manifest: Manifest) -> dict[str, str] | None:
    """None when the renderer already has exactly these colours from series.json."""
    mine = {c.npc: c.colour for c in manifest.cast}
    series = json.loads((root / "production" / "series.json").read_text(encoding="utf-8"))
    fixed = series["cast_colours"]
    if {r.run_id for r in manifest.runs.values()} & {w["run_id"] for w in series["worlds"]}:
        for npc, colour in mine.items():
            need(fixed.get(npc, colour) == colour, f"{npc} is {fixed.get(npc)} in series.json, not {colour}")
    return None if mine == fixed and not isinstance(manifest, ManifestV2) else mine


def _slots(values: list) -> Iterator[BaseModel]:
    """Every record inside a record, depth first."""
    for value in values:
        if isinstance(value, BaseModel):
            yield value
            yield from _slots([getattr(value, f) for f in type(value).model_fields])
        elif isinstance(value, (list, tuple)):
            yield from _slots(value)


def _wording(manifest: Manifest) -> None:
    """Every text a viewer sees outside the proven sentences keeps to the same forbidden words."""
    overlays = [o for s in manifest.scenes for o in s.overlays]
    shown = [o.label for o in overlays if o.kind == "spring_label"] + [o.title for o in overlays if o.kind == "chart"] + [manifest.thumbnail.text, *(t.text for t in getattr(manifest, "thumbnail_candidates", [])), *(manifest.closing.texts if manifest.closing else [])]
    if isinstance(manifest, ManifestV2):
        shown += [text for w in manifest.runs.values() for text in (w.label, w.policy_label)]
        for text in [*shown, *(x for t in manifest.titles for x in (t.en, t.vi))]:
            check_claims(text, manifest.words_not_to_use)
    for text, pattern in [(t, FORBIDDEN_EN) for t in shown + [t.en for t in manifest.titles]] + [(t.vi, FORBIDDEN_VI) for t in manifest.titles]:
        found = pattern.search(text)
        need(not found, f"forbidden word {found and found.group()!r}: {text}")


def _moments(scene) -> None:
    for item in _slots([scene]):
        if isinstance(item, (Part, Word)):
            need(item.sentence < len(scene.sentences), f"{scene.title}: there is no sentence {item.sentence}")


def _check_numbers(scenes: list, main: str) -> None:
    """Numbers in titles of charts and in labels are not proven by a sentence, so they must follow from the scene itself."""
    ordinals: dict[int, str] = {}
    for scene in scenes:
        hero = (getattr(scene, "follow", None) or main)[4:]
        for overlay in scene.overlays:
            if overlay.kind == "chart":
                need(overlay.from_tick < overlay.to_tick, f"{overlay.title}: the chart has no length")
                rest = re.sub(rf"\b{hero}\b", "", overlay.title)
                rest = re.sub(rf"\bday {overlay.from_tick // TICKS_PER_DAY + 1}\b", "", rest)
                need(not re.search(r"\d", rest), f"{overlay.title}: a number that is neither the resident nor the first day of the chart")
            elif overlay.kind == "spring_label" and re.search(r"\d", overlay.label):
                match = re.fullmatch(r"\D+ (\d+)", overlay.label)
                need(match is not None, f"{overlay.label}: a label may only end with the place in the order of springs")
                n = int(match[1])
                need(ordinals.setdefault(n, overlay.tile) == overlay.tile and n <= len(ordinals), f"{overlay.label}: springs are numbered in the order in which they appear")
    need(len(set(ordinals.values())) == len(ordinals), "one spring has two numbers")


def load(path: Path, root: Path = ROOT) -> Episode:
    manifest = read(path)
    several = isinstance(manifest, ManifestV2)
    worlds = open_worlds(manifest, {k: _checked(root, r.database, r.database_sha256) for k, r in manifest.runs.items()})
    first = next(iter(worlds.values()))  # all worlds of an episode have the same size and the same residents
    size, everyone = first.size, first.residents
    listed = [c.npc for c in manifest.cast] + [m.npc for m in manifest.minor] + [n.npc for n in manifest.not_used]
    need(set(listed) <= everyone, f"residents that are not in the run: {sorted(set(listed) - everyone)}")
    _brief(root, manifest)
    if manifest.voice:
        need((root / manifest.voice.settings).is_file(), f"{manifest.voice.settings} is missing")
    names, quoted = _Names(manifest, size), set()
    people = {c.npc for c in manifest.cast} | {m.npc for m in manifest.minor}

    def last_tick() -> int:
        return worlds[names.here].last_tick

    def check(item) -> tuple:
        """(check, arguments...), with the world after the name when there may be several."""
        home = names.here
        names.here = getattr(item, "run", None) or home
        need(names.here in worlds, f"{item.check}: {names.here} is not a run of the manifest")
        found = (item.check, *([names.here] if several else []), *arguments(item))
        names.here = home
        return found

    def arguments(item) -> list:
        wanted = item.signatures[item.check]
        kinds = (wanted[-1][:-1],) * len(item.args) if wanted and wanted[-1].endswith("*") else wanted
        found = []
        for kind, value in zip(kinds, item.args):
            kind = kind.removesuffix("?").removesuffix("|null")
            if value is None:
                found.append(None)
            elif kind == "event":
                found.append(names.event(value))
            elif kind == "anyevent":
                found.append(names.anywhere(value))
            elif kind == "tile":
                found.append(names.index(value))
            else:
                if kind in ("npc", "npcs"):
                    need(set([value] if kind == "npc" else value) <= people, f"{item.check}: {value} has no role in the manifest")
                if kind == "tick":
                    need(value <= last_tick(), f"{item.check}: tick {value} is after the run")
                if kind in ("world", "worlds"):
                    need(set([value] if kind == "world" else value) <= worlds.keys(), f"{item.check}: {value} is not a run of the manifest")
                if kind in ("figure", "dataset"):
                    quoted.add(value)
                found.append(tuple(value) if kind in ("npcs", "worlds") else value)
        return found

    def text(item) -> tuple:
        return (item.en, item.vi, item.classification, [check(c) for c in item.checks])

    def moment(item):
        if isinstance(item, At):
            need(item.at != "closing" or manifest.closing is not None, "there is no closing card")
            return MOMENTS[item.at]
        if isinstance(item, EventMoment):
            return ("seq", names.event(item.event))
        return (item.sentence, item.part if isinstance(item, Part) else item.word)

    def hour(value):
        if isinstance(value, str):
            return ("seq", names.event(value))
        need(0 <= value <= last_tick(), f"hour {value} is not in the run")
        return value

    def target(item: Target | None) -> dict:
        if item is None or item.island:
            return {"tile": ((size - 1) / 2, (size - 1) / 2)}
        where = names.tile(item.tile) if item.tile else tuple(item.point) if item.point else None
        need(item.npc is None or item.npc in people, f"the camera follows {item.npc}, who has no role in the manifest")
        return ({"npc": item.npc} if item.npc else {}) | ({"tile": where} if where else {})

    def camera(items: list) -> list[tuple]:
        keys = []
        for item in items:
            if isinstance(item, KeyCamera):
                keys.append((moment(item.at), target(item.target), item.zoom))
                continue
            start = (moment(item.start), target(item.target), item.zoom)
            if not keys or keys[-1][0] != start[0]:
                keys.append(start)
            keys.append((moment(item.end), target(item.target), item.zoom if item.zoom_to is None else item.zoom_to))
        return keys

    def span(item) -> dict:
        return {"from": moment(item.start), "to": moment(item.end)}

    def overlay(shot: dict, item) -> None:
        kind = item.kind
        if kind == "spring_label":
            options = {k: getattr(item, k) for k in ("gauge", "beside", "big") if getattr(item, k) is not None}
            shot.setdefault("springs", []).append({"tile": names.tile(item.tile), "label": item.label} | span(item) | options)
        elif kind == "status_card":
            shot["status"] = list(item.fields)
        elif kind == "chart":
            need(item.to_tick <= last_tick(), f"{item.title}: the chart ends after the run")
            shot["chart"] = {"fields": list(item.fields), "from_tick": item.from_tick, "to_tick": item.to_tick, "title": item.title} | span(item)
        elif kind == "trail":
            shot["trail"] = item.from_tick
        elif kind == "goal_line":
            shot["goal"] = True
        elif kind == "gift":
            shot["gift"] = names.event(item.event)
        elif kind == "chip":
            shot["chip"], shot["chip_to"] = moment(item.start), moment(item.end)
        elif kind == "collapse_map":
            shot["collapses"] = {"from": moment(item.start), "stocked_from": moment(item.stocked_from), "to": moment(item.end)}
        elif kind == "water_left":
            shot["water_left"] = {"from": moment(item.start), "near_from": moment(item.near_from), "to": moment(item.end), "steps": item.steps}
        elif kind == "study_panel":
            shot["study"] = {"from": moment(item.start), "rows": [moment(m) for m in item.rows], "to": moment(item.end)}
        elif kind == "panel":
            shot["panel"] = {
                "kind": item.panel, **({"tiles": [names.tile(t) for t in item.tiles], "tick": item.tick} if item.tiles else {}), "from": moment(item.start),
                **({"rows": [moment(m) for m in item.rows]} if item.rows else {}), **({"second_from": moment(item.second_from)} if item.second_from else {}), "to": moment(item.end),
            }  # fmt: skip
        else:
            shot[{"spotlight": "focus"}.get(kind, kind)] = span(item)  # heatmap, vitals, abilities, spotlight

    def seen(scene) -> dict:
        """Which world the scene shows and whom it follows; there is nothing to say when the episode has one of each."""
        follow = getattr(scene, "follow", None) or manifest.hero
        need(follow in people, f"{scene.title}: follows {follow}, who has no role in the manifest")
        return {"world": scene.run, "hero": follow} if several else {}

    def stage(scene) -> dict:
        names.here = scene.run
        shot = seen(scene) | {"time": [(moment(m), hour(h)) for m, h in scene.time], "camera": camera(scene.camera), "names": [n.npc[4:] for n in scene.names]}
        for n in scene.names:
            need(n.npc in people, f"{n.npc} is named on screen, but has no role in the manifest")
        for key, field in (("names_from", "start"), ("names_to", "end"), ("name_below", "below")):
            if limits := {n.npc[4:]: moment(getattr(n, field)) for n in scene.names if getattr(n, field) is not None}:
                shot[key] = limits
        for item in scene.overlays:
            overlay(shot, item)
        contextual = manifest.hud == "contextual"
        extra = {"status", "vitals", "names_from", "names_to", "name_below"} & shot.keys() or scene.show or any(s.get("big") for s in shot.get("springs", []))
        need(contextual or not extra, f"{scene.title}: show, status_card, vitals, big labels and limits of names need the contextual HUD")
        if contextual:
            parts = {*scene.show, *(["status"] if "status" in shot else [])}
            shot["show"] = [p for p in ("clock", "status", "timeline") if p in parts]
        if scene.sounds:
            shot["sounds"] = [(s.kind, names.event(s.event)) for s in scene.sounds]
        if scene.quiet:
            shot["quiet"] = span(scene.quiet)
        if getattr(scene, "hold", None):
            shot["hold"] = float(scene.hold)
        return shot | {k: getattr(scene, k) for k in ("light_hour", "fade_out") if getattr(scene, k) is not None}

    def write(scene) -> dict:
        names.here = scene.run
        screen, d = text(scene.screen), scene.direction
        return seen(scene) | {
            **({"hold": float(scene.hold)} if getattr(scene, "hold", None) else {}),
            "title": scene.title, "sentences": [text(s) for s in scene.sentences], "focus": names.event(scene.focus), "visual": d.visual, "camera": d.camera,
            "screen": (screen[0], screen[1], screen[3], *([] if screen[2] == "OBSERVED" else [screen[2]])), **{k: getattr(d, k) for k in ("view", "sound") if getattr(d, k)},
        } | (told(scene) if getattr(d, "purpose", None) else {})  # fmt: skip

    def told(scene) -> dict:
        """What the storyboard of an episode of several runs says beyond the proven sentences."""
        d, chart = scene.direction, next((o for o in scene.overlays if o.kind == "study_panel"), None)
        if chart and chart.dataset:
            need(chart.dataset in manifest.datasets, f"{chart.dataset} is not a dataset of the manifest")
            quoted.add(chart.dataset)
        need(chart is None or not chart.worlds or set(chart.worlds) <= worlds.keys(), f"{scene.title}: the chart speaks of another world")
        return {"about": {"visualization": d.visualization, "editorial_purpose": d.purpose, "camera_presets": [c.preset for c in scene.camera], "overlays": sorted({o.kind for o in scene.overlays}), "from": hour(scene.time[0][1]), "to": hour(scene.time[-1][1])},
                **({"chart": {"kind": chart.panel, "dataset": chart.dataset, "policies": chart.policies, "worlds": chart.worlds, **({"measure": chart.measure} if chart.measure else {}),
                              **({"event": names.event(chart.event), "other": names.index(chart.other)} if chart.event else {})}} if chart else {})}  # fmt: skip

    for scene in manifest.scenes:
        _moments(scene)
    _check_numbers(manifest.scenes, manifest.hero)
    _wording(manifest)
    figures = {k: _checked(root, f.file, f.sha256) for k, f in manifest.figures.items()}
    limits = (manifest.gate.min_seconds, manifest.gate.max_seconds)

    def cited(refs: list[str]) -> list:
        """Events by number, or by run and number when there may be several runs."""
        return [names.anywhere(r) if several else names.anywhere(r)[1] for r in refs]

    source = {"WORLDS": worlds, "DAY_AND_HOUR": not manifest.episode_id.startswith("TEST"), "WORDS": manifest.words_not_to_use, "EVENTS": {(e.run, e.seq): e.tick for e in manifest.events.values()},
              "DATASETS": {k: (_checked(root, d.file, d.sha256), d) for k, d in manifest.datasets.items()}} if several else {
              "DATABASE": first.stored.database, "RUN_ID": first.stored.run_id, "SCENARIO": first.scenario, "SEED": first.seed}  # fmt: skip
    script = SimpleNamespace(
        **source, HERO=manifest.hero, MINOR=tuple(m.npc for m in manifest.minor),
        CAST=[(c.npc, c.role, c.note, cited(c.evidence)) for c in manifest.cast],
        MINOR_ROLES=[(m.npc, m.role, cited(m.evidence)) for m in manifest.minor],
        NOT_USED=[(n.npc, n.reason) for n in manifest.not_used], SCENES=[write(s) for s in manifest.scenes],
        TITLES=[(t.en, t.vi, t.note, cited(t.evidence)) for t in manifest.titles],
        THUMBNAILS=[(i.picture, i.text, i.classification, i.note) for i in manifest.thumbnail_ideas], FIGURES=figures, SECONDS=limits,
    )  # fmt: skip

    def thumbnail(shown) -> dict:
        names.here = shown.run
        found = {"time": hour(shown.time), "camera": (target(shown.target), shown.zoom), "text": shown.text, "spring": names.tile(shown.tile)}
        return found | ({"world": shown.run, "hero": shown.target.npc or manifest.hero, "claims": [(c.claim, c.value) for c in shown.claims]} if several else {})

    first_picture = thumbnail(manifest.thumbnail)
    staging = SimpleNamespace(
        START=START, END=END, HERO=manifest.hero, SCENES=[stage(s) for s in manifest.scenes], SECONDS=limits,
        THUMBNAIL=first_picture, CLAIMS=[(c.claim, c.value) for c in manifest.thumbnail.claims],
    )  # fmt: skip
    if several and manifest.thumbnail_candidates:
        staging.CANDIDATES = [thumbnail(t) for t in manifest.thumbnail_candidates]
    if manifest.hud:
        staging.HUD = manifest.hud
    if manifest.closing:
        staging.OUTRO, staging.OUTRO_TEXTS = manifest.closing.seconds, tuple(manifest.closing.texts)
    if colours := _colours(root, manifest):
        staging.COLOURS = colours
    names.finish(set(figures) | set(getattr(manifest, "datasets", {})), quoted)
    return Episode(path, root, manifest, script, staging, worlds)
