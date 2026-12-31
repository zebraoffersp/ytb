"""The episode manifest (ADR 0012) and its version for several runs (ADR 0015). The two schemas in spec/episode are written from these models.

Usage: python -m episode.manifest                  (writes the schemas)
       python -m episode.manifest --check <file>   (validates one manifest against the files and the run it names)
"""
import argparse
import json
import re
from pathlib import Path
from typing import Annotated, ClassVar, Literal, Union

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError, model_validator

from .components import COMPARISONS, PATTERNS, PROOFS, WORDS, WORLD_PROOFS, Hud, HudPart, Need, SoundName

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "spec" / "episode" / "episode_manifest.schema.json"
SCHEMA_V2 = ROOT / "spec" / "episode" / "episode_manifest_v2.schema.json"
FORMAT, FORMAT_V2 = "genesis-episode-manifest-v1", "genesis-episode-manifest-v2"
BASE_POLICY = "base"  # the rules of the engine itself; its version is recorded without a policy

Text = Annotated[str, StringConstraints(min_length=1, max_length=600)]
Sha = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
Key = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$")]
Ref = Annotated[str, StringConstraints(pattern=r"^@[a-z][a-z0-9_]*$")]
NpcId = Annotated[str, StringConstraints(pattern=r"^npc-\d{3}$")]
Colour = Annotated[str, StringConstraints(pattern=r"^#[0-9a-f]{6}$")]
Number = Union[int, Annotated[float, Field(allow_inf_nan=False)]]
Claim = Literal["OBSERVED", "INFERRED", "DRAMATIZED", "QUESTION"]


def local_path(folder: str, suffix: str):
    """A path inside one folder of this repository: no drive, no "..", no other folder."""
    return Annotated[str, StringConstraints(pattern=rf"^{folder}/([A-Za-z0-9_][A-Za-z0-9_.\-]*/)*[A-Za-z0-9_][A-Za-z0-9_.\-]*{suffix}$")]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class At(Record):
    at: Literal["start", "end", "closing"]


class Part(Record):
    sentence: int = Field(ge=0)
    part: float = Field(ge=0, le=1, allow_inf_nan=False)


class Word(Record):
    sentence: int = Field(ge=0)
    word: Text = Field(description="Exact words of the finished sentence, there once; the moment is when they are spoken")


class EventMoment(Record):
    event: Ref


Moment = Union[At, Part, Word, EventMoment]


class Span(Record):
    start: Moment = Field(alias="from")
    end: Moment = Field(alias="to")


class Check(Record):
    signatures: ClassVar[dict[str, tuple[str, ...]]] = PROOFS

    check: Literal[tuple(PROOFS)]
    args: list[Union[str, int, None, list[Union[str, int]]]] = Field(max_length=12)

    @model_validator(mode="after")
    def _signature(self):
        wanted, args = self.signatures[self.check], self.args
        if wanted and wanted[-1].endswith("*"):
            if not args:
                raise ValueError(f"{self.check}: at least one argument is needed")
            wanted = (wanted[-1][:-1],) * len(args)
        least = len([w for w in wanted if not w.endswith("?")])
        if not least <= len(args) <= len(wanted):
            raise ValueError(f"{self.check}: takes {wanted}, not {len(args)} arguments")
        for kind, value in zip(wanted, args):
            if not _fits(kind, value):
                raise ValueError(f"{self.check}: {value!r} is not a {kind}")
        return self


def _fits(kind: str, value) -> bool:
    if kind.endswith(("?", "|null")):
        return value is None or _fits(kind.removesuffix("?").removesuffix("|null"), value)
    if kind == "value":
        return True
    if kind in ("int", "tick"):
        return type(value) is int and value >= 0
    if kind in ("npcs", "worlds"):
        return isinstance(value, list) and bool(value) and len(set(value)) == len(value) and all(_fits(kind[:-1], v) for v in value)
    if kind in WORDS:
        return value in WORDS[kind]
    return isinstance(value, str) and re.fullmatch(PATTERNS[kind], value) is not None


class Template(Record):
    """Text with {slots}. A slot is filled by a check with a proven number or name; no other braces are allowed."""

    en: Text
    vi: Text
    classification: Claim = Field(alias="class")
    checks: list[Check] = Field(max_length=20)

    @model_validator(mode="after")
    def _only_slots(self):
        for text in (self.en, self.vi):
            if re.search(r"[{}]", re.sub(r"\{[a-z][a-z0-9_]*\}", "", text)):
                raise ValueError(f"only {{slot}} may stand in braces: {text}")
        return self


class Target(Record):
    """`island` is the middle of the map. `npc` with `tile` or `point` frames both."""

    island: Literal[True] | None = None
    npc: NpcId | None = None
    tile: Ref | None = None
    point: list[Number] | None = Field(None, min_length=2, max_length=2)

    @model_validator(mode="after")
    def _one(self):
        given = self.model_dump(exclude_none=True).keys()
        if given not in ({"island"}, {"npc"}, {"tile"}, {"point"}, {"npc", "tile"}, {"npc", "point"}):
            raise ValueError(f"not a camera target: {sorted(given)}")
        return self


Zoom = Annotated[Number, Field(ge=0.3, le=10)]


class KeyCamera(Record):
    """One key frame; the camera glides from one key frame to the next."""

    preset: Literal["key"]
    at: Moment
    target: Target
    zoom: Zoom


class MovingCamera(Record):
    """Expands to two key frames. A preset that starts where the last one ended glides on from there."""

    preset: Literal["island", "follow", "hold", "between", "push_in", "pull_back"]
    start: Moment = Field(alias="from")
    end: Moment = Field(alias="to")
    target: Target | None = Field(None, description="Not for `island`")
    zoom: Zoom
    zoom_to: Zoom | None = Field(None, description="Only for push_in (larger) and pull_back (smaller)")

    @model_validator(mode="after")
    def _shape(self):
        given = set(self.target.model_dump(exclude_none=True)) if self.target else set()
        fits = {
            "island": not given, "follow": given == {"npc"}, "between": "npc" in given and len(given) == 2,
            "hold": given in ({"tile"}, {"point"}), "push_in": bool(given), "pull_back": bool(given),
        }  # fmt: skip
        if not fits[self.preset]:
            raise ValueError(f"{self.preset} does not take the target {sorted(given)}")
        if self.preset in ("push_in", "pull_back"):
            if self.zoom_to is None or (self.zoom_to > self.zoom) != (self.preset == "push_in") or self.zoom_to == self.zoom:
                raise ValueError(f"{self.preset} needs a zoom_to on the right side of zoom")
        elif self.zoom_to is not None:
            raise ValueError(f"{self.preset} keeps its zoom")
        return self


Camera = Annotated[Union[KeyCamera, MovingCamera], Field(discriminator="preset")]


class SpringLabel(Span):
    """Name and stock of a tile. `big` writes it in large type; `beside` puts it to the right of the tile."""

    kind: Literal["spring_label"]
    tile: Ref
    label: Text
    gauge: bool | None = None
    beside: bool | None = None
    big: Literal[True] | None = None


class Vitals(Span):
    kind: Literal["vitals"]


class StatusCard(Record):
    kind: Literal["status_card"]
    fields: list[Need] = Field(min_length=1, max_length=4)


class Chart(Span):
    kind: Literal["chart"]
    fields: list[Need] = Field(min_length=1, max_length=4)
    from_tick: int = Field(ge=0)
    to_tick: int = Field(ge=1)
    title: Text


class Heatmap(Span):
    kind: Literal["heatmap"]


class Trail(Record):
    kind: Literal["trail"]
    from_tick: int = Field(ge=0)


class GoalLine(Record):
    kind: Literal["goal_line"]


class GiftDrop(Record):
    kind: Literal["gift"]
    event: Ref


class Spotlight(Span):
    kind: Literal["spotlight"]


class CollapseMap(Span):
    kind: Literal["collapse_map"]
    stocked_from: Moment


class Abilities(Span):
    kind: Literal["abilities"]


class WaterLeft(Span):
    kind: Literal["water_left"]
    near_from: Moment
    steps: int = Field(ge=1, le=64)


class Chip(Span):
    """The proven on-screen text of the scene."""

    kind: Literal["chip"]


class Panel(Span):
    kind: Literal["panel"]
    panel: Literal["compare", "collapses", "totals", "springs"]
    tiles: list[Ref] | None = Field(None, min_length=2, max_length=2)
    tick: int | None = Field(None, ge=0)
    rows: list[Moment] | None = Field(None, min_length=1, max_length=3, description="When each value appears")
    second_from: Moment | None = None

    @model_validator(mode="after")
    def _shape(self):
        if (self.panel == "compare") != (self.tiles is not None) or (self.tiles is None) != (self.tick is None):
            raise ValueError("tiles and tick belong to the panel `compare`, and it needs both")
        if self.second_from is not None and self.panel not in ("compare", "collapses"):
            raise ValueError(f"the panel `{self.panel}` has no second part")
        return self


Overlay = Annotated[
    Union[SpringLabel, Vitals, StatusCard, Chart, Heatmap, Trail, GoalLine, GiftDrop, Spotlight, CollapseMap, Abilities, WaterLeft, Chip, Panel], Field(discriminator="kind")
]


class Named(Record):
    """A resident whose name is written; without limits during the whole scene. From `below` on the name stands under the feet."""

    npc: NpcId
    start: Moment | None = Field(None, alias="from")
    end: Moment | None = Field(None, alias="to")
    below: Moment | None = None


class Sound(Record):
    kind: SoundName
    event: Ref


class Direction(Record):
    """Free text for people who read the storyboard. It is never shown or checked as a fact."""

    visual: Text
    camera: Text
    view: Text | None = None
    sound: Text | None = None


class Scene(Record):
    run: Key
    title: Text
    focus: Ref
    sentences: list[Template] = Field(min_length=1, max_length=8)
    screen: Template
    direction: Direction
    time: list[Annotated[list[Union[At, Part, Word, EventMoment, Number, Ref]], Field(min_length=2, max_length=2)]] = Field(
        min_length=2, description="[moment of the video, hour of the simulation or @event]"
    )
    camera: list[Camera] = Field(min_length=1)
    names: list[Named] = Field(default_factory=list)
    show: list[HudPart] = Field(default_factory=list)
    overlays: list[Overlay] = Field(default_factory=list)
    sounds: list[Sound] = Field(default_factory=list)
    quiet: Span | None = None
    light_hour: Annotated[Number, Field(ge=0, le=24)] | None = None
    fade_out: Annotated[Number, Field(ge=0, le=2)] | None = None

    @model_validator(mode="after")
    def _shape(self):
        for moment, hour in self.time:
            if isinstance(moment, (int, float, str)) or not isinstance(hour, (int, float, str)):
                raise ValueError("a time point is [moment, hour or @event]")
        single = [o.kind for o in self.overlays if o.kind != "spring_label"]
        if len(set(single)) != len(single):
            raise ValueError("an overlay is there once per scene; only spring_label may repeat")
        if len({n.npc for n in self.names}) != len(self.names) or len(set(self.show)) != len(self.show):
            raise ValueError("a resident or HUD part is listed twice")
        return self


class StoredRun(Record):
    run_id: Text
    database: local_path("data", r"\.db")
    database_sha256: Sha
    state_hash: Sha
    event_head_hash: Sha
    rules: Text = Field(description="Engine version recorded in the run; it names the decision rules")


class BriefFile(Record):
    path: local_path("production/episodes", r"\.json")
    sha256: Sha


class Cast(Record):
    npc: NpcId
    role: Text
    note: Text
    evidence: list[Ref] = Field(min_length=1)
    colour: Colour


class Minor(Record):
    """Appears in proofs or by number in the picture; the narration does not name them."""

    npc: NpcId
    role: Text
    evidence: list[Ref] = Field(min_length=1)


class NotUsed(Record):
    npc: NpcId
    reason: Text


class NamedEvent(Record):
    run: Key
    seq: int = Field(ge=1)


class Title(Record):
    en: Text
    vi: Text
    note: Text
    evidence: list[Ref] = Field(min_length=1)


class Idea(Record):
    picture: Text
    text: Text
    classification: Text
    note: Text


class PictureClaim(Record):
    """What the thumbnail says, compared with the database at the shown moment. `on_tile` and `units` speak of the tile of the thumbnail."""

    claim: Literal["health", "units", "on_tile"]
    value: int | None = Field(None, ge=0)

    @model_validator(mode="after")
    def _shape(self):
        if (self.claim == "on_tile") != (self.value is None):
            raise ValueError("health and units need a value, on_tile has none")
        return self


class Thumbnail(Record):
    run: Key
    time: Number
    target: Target
    zoom: Zoom
    text: Text
    tile: Ref
    claims: list[PictureClaim] = Field(min_length=1)

    @model_validator(mode="after")
    def _numbers(self):
        loose = {int(n.replace(",", "")) for n in re.findall(r"\d[\d,]*", self.text)} - {c.value for c in self.claims}
        if loose:
            raise ValueError(f"the thumbnail states {sorted(loose)} without a claim")
        return self


class Voice(Record):
    settings: local_path("spec", r"\.json")
    recording_sha256: Sha | None = Field(None, description="Checksum of voice.json of the recording")


class Gate(Record):
    """Limits may only become tighter than those of the format."""

    min_seconds: int = Field(60, ge=60, le=120)
    max_seconds: int = Field(120, ge=60, le=120)


class Figures(Record):
    file: local_path("artifacts/evidence", r"\.json")
    sha256: Sha


class Closing(Record):
    seconds: Annotated[Number, Field(gt=0, le=5)]
    texts: list[Text] = Field(min_length=1, max_length=2)


class Manifest(Record):
    format: Literal["genesis-episode-manifest-v1"]
    episode_id: Annotated[str, StringConstraints(pattern=r"^(EP|TEST)\d{3}$")] = Field(description="TEST episodes are never published")
    revision: Annotated[str, StringConstraints(pattern=r"^V\d+$")]
    brief: BriefFile | None = Field(description="Null only for TEST episodes")
    runs: dict[Key, StoredRun] = Field(min_length=1, max_length=1, description="Several runs in one episode are step VS4c of ADR 0012")
    hero: NpcId
    cast: list[Cast] = Field(min_length=1, max_length=5)
    minor: list[Minor] = Field(default_factory=list)
    not_used: list[NotUsed] = Field(default_factory=list)
    events: dict[Key, NamedEvent]
    tiles: dict[Key, Annotated[list[Annotated[int, Field(ge=0)]], Field(min_length=2, max_length=2)]]
    figures: dict[Key, Figures] = Field(default_factory=dict)
    hud: Hud | None = None
    scenes: list[Scene] = Field(min_length=8, max_length=12)
    titles: list[Title] = Field(min_length=1)
    thumbnail: Thumbnail
    thumbnail_ideas: list[Idea] = Field(default_factory=list)
    closing: Closing | None = None
    voice: Voice | None = None
    gate: Gate = Field(default_factory=Gate)

    @model_validator(mode="after")
    def _together(self):
        if (self.brief is None) and not self.episode_id.startswith("TEST"):
            raise ValueError("an episode needs its brief; only a TEST has none")
        if self.voice and self.episode_id.startswith("TEST"):
            raise ValueError("a TEST episode has no voice")
        people = [c.npc for c in self.cast] + [m.npc for m in self.minor]
        if len(set(people)) != len(people) or self.hero != self.cast[0].npc:
            raise ValueError("every resident has one role, and the followed resident comes first in the cast")
        if len({c.colour for c in self.cast}) != len(self.cast):
            raise ValueError("two residents of the cast have the same colour")
        if self.gate.min_seconds > self.gate.max_seconds:
            raise ValueError("min_seconds is above max_seconds")
        used_runs = {s.run for s in self.scenes} | {e.run for e in self.events.values()} | {self.thumbnail.run}
        if used_runs != set(self.runs):
            raise ValueError(f"runs named {sorted(used_runs)}, listed {sorted(self.runs)}")
        if set(self.events) & set(self.tiles):
            raise ValueError("an event and a tile have the same name")
        return self


# --- several runs in one episode (ADR 0015)
class StoredWorld(Record):
    """One stored run and what the picture calls it. Everything but the two labels is compared with the database."""

    run_id: Text
    policy_id: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9-]*$")] = Field(description=f"Rules added to the engine; `{BASE_POLICY}` for the engine's own")
    engine_version: Annotated[str, StringConstraints(pattern=r"^[0-9a-z][0-9a-z.\-]*$")] = Field(description="Without the policy")
    seed: int = Field(ge=0)
    island: Key = Field(description="Worlds with the same name here must have the same state at tick 0")
    database: local_path("data", r"\.db")
    database_sha256: Sha
    state_hash: Sha
    event_head_hash: Sha
    start_state_hash: Sha
    ticks: list[int] = Field(min_length=2, max_length=2, description="First and last tick of the stored run")
    label: Annotated[str, StringConstraints(pattern=r"^[^\d{}]{1,24}$")]
    policy_label: Annotated[str, StringConstraints(pattern=r"^[^\d{}]{1,40}$")]

    @property
    def rules(self) -> str:
        """The version as the run records it."""
        return self.engine_version if self.policy_id == BASE_POLICY else f"{self.engine_version}+{self.policy_id}"


class CheckV2(Check):
    signatures: ClassVar[dict[str, tuple[str, ...]]] = PROOFS | WORLD_PROOFS | COMPARISONS

    check: Literal[tuple(PROOFS | WORLD_PROOFS | COMPARISONS)]
    run: Key | None = Field(None, description="World in which the check is made; without it the world of the scene")

    @model_validator(mode="after")
    def _where(self):
        if self.run and self.check in COMPARISONS:
            raise ValueError(f"{self.check}: names its worlds itself and takes no run")
        return self


class TemplateV2(Template):
    checks: list[CheckV2] = Field(max_length=20)


class StudyPanel(Span):
    """A chart of figures that were worked out from the experiment, or from two worlds of the episode. `rows`: when each group of values appears."""

    kind: Literal["study_panel"]
    panel: Literal["seeds", "trips", "sides", "medians", "share", "newly", "totals", "table", "score"] = Field(description="medians, share, newly and table fill the picture and hide the island")
    dataset: Key | None = Field(None, description="For seeds, trips, medians, share and newly")
    policies: list[Annotated[str, StringConstraints(pattern=r"^[A-Z]$")]] | None = Field(None, min_length=2, max_length=3, description="With a dataset; each must be the rule of a world of the episode. newly: collapsed under the first, never under the second")
    worlds: list[Key] | None = Field(None, min_length=2, max_length=2, description="For sides, totals and table")
    measure: Literal["started_to_little", "changed_before_empty"] | None = Field(None, description="For share")
    event: Ref | None = Field(None, description="For score: the MOVE whose choice is worked out")
    other: Ref | None = Field(None, description="For score: the spring that was not chosen")
    rows: list[Moment] = Field(min_length=2, max_length=4)

    @model_validator(mode="after")
    def _shape(self):
        sides, score = self.panel in ("sides", "totals", "table"), self.panel == "score"
        if sides != (self.worlds is not None) or (sides or score) == (self.dataset is not None) or (sides or score) == (self.policies is not None):
            raise ValueError("sides, totals and table need two worlds; the charts of an experiment need a dataset and its policies")
        if (self.panel == "share") != (self.measure is not None) or score != (self.event is not None) or score != (self.other is not None):
            raise ValueError("measure belongs to share; event and other belong to score")
        if self.panel == "newly" and len(self.policies) != 2:
            raise ValueError("newly compares two policies")
        wanted = {"sides": (2,), "trips": (2,), "totals": (2,), "newly": (2,), "table": (4,), "score": (3, 4)}.get(self.panel) or (len(self.policies),)
        if self.panel == "medians":
            wanted = (len(self.policies) + 1,)
        if len(self.rows) not in wanted:
            raise ValueError(f"{self.panel}: needs a moment for every group of values")
        return self


OverlayV2 = Annotated[
    Union[SpringLabel, Vitals, StatusCard, Chart, Heatmap, Trail, GoalLine, GiftDrop, Spotlight, CollapseMap, Abilities, WaterLeft, Chip, Panel, StudyPanel], Field(discriminator="kind")
]


class DirectionV2(Direction):
    """For people who read the storyboard: what the picture explains, and why the scene is there."""

    visualization: Text | None = None
    purpose: Text | None = None


class SceneV2(Scene):
    """Shows one world. Events, tiles, times and values on screen are those of its run."""

    direction: DirectionV2
    overlays: list[OverlayV2] = Field(default_factory=list)

    follow: NpcId | None = Field(None, description="Resident followed in this scene; without it the hero of the episode")
    hold: Annotated[Number, Field(ge=0, le=6)] | None = Field(None, description="Seconds the picture stays after the speech, so that a chart can be read")
    sentences: list[TemplateV2] = Field(min_length=1, max_length=8)
    screen: TemplateV2


class NamedEventV2(NamedEvent):
    tick: int = Field(ge=1)


class Dataset(Record):
    """Result file of an experiment. Its aggregates are worked out again from its rows before a sentence may state one."""

    file: local_path("artifacts/evidence", r"\.json")
    sha256: Sha
    seeds: list[int] = Field(min_length=2, description="All seeds of the comparison; every other row must be a world of this episode")
    policies: dict[Annotated[str, StringConstraints(pattern=r"^[A-Z]$")], Text] = Field(min_length=2, description="Name in the file and recorded rules")
    unit: Literal["residents", "trips"] = Field(description="What one unit of the figures is; the sentence must say it")


class GateV2(Record):
    min_seconds: int = Field(60, ge=15, le=180)
    max_seconds: int = Field(120, ge=15, le=180)
    longer_approved: Text | None = Field(None, description="Which message of the user allows more than 120 seconds")


class ManifestV2(Manifest):
    format: Literal["genesis-episode-manifest-v2"]
    runs: dict[Key, StoredWorld] = Field(min_length=1, max_length=4)
    events: dict[Key, NamedEventV2]
    hud: Literal["contextual"]
    scenes: list[SceneV2] = Field(min_length=3, max_length=16)
    datasets: dict[Key, Dataset] = Field(default_factory=dict)
    thumbnail_candidates: list[Thumbnail] = Field(default_factory=list, max_length=4, description="Other pictures the user may choose; each is drawn and compared with the database like the first")
    words_not_to_use: list[Text] = Field(default_factory=list, description="In addition to those that are never allowed")
    gate: GateV2 = Field(default_factory=GateV2)

    @model_validator(mode="after")
    def _worlds(self):
        test = self.episode_id.startswith("TEST")
        if not test and (self.gate.min_seconds < 60 or len(self.scenes) < 8):
            raise ValueError("only a TEST may be shorter than 60 seconds or have fewer than 8 scenes")
        if not test and (bare := [s.title for s in self.scenes if not (s.direction.visualization and s.direction.purpose and s.direction.sound)]):
            raise ValueError(f"scenes without visualization, sound or purpose: {bare}")
        if self.gate.max_seconds > 120 and not self.gate.longer_approved:
            raise ValueError("more than 120 seconds need the approval of the user")
        if unknown := {t.run for t in self.thumbnail_candidates} - self.runs.keys():
            raise ValueError(f"thumbnail candidates show {sorted(unknown)}, which is not a run")
        for scene in self.scenes:
            kinds = {o.kind for o in scene.overlays}
            if any(o.kind == "study_panel" and o.dataset for o in scene.overlays) and kinds & {"heatmap", "collapse_map", "trail", "goal_line"}:
                raise ValueError(f"{scene.title}: figures of many islands are not shown over the map data of one world")
        worlds = list(self.runs.values())
        for name in ("run_id", "database", "label"):
            if len({getattr(w, name) for w in worlds}) != len(worlds):
                raise ValueError(f"two worlds have the same {name}")
        if len({(w.rules, w.policy_label) for w in worlds}) != len({w.rules for w in worlds}) or len({w.policy_label for w in worlds}) != len({w.rules for w in worlds}):
            raise ValueError("a policy has one policy_label, and no two policies share it")
        return self


def _once(pairs: list[tuple]) -> dict:
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError(f"a key is there twice: {[k for k, _ in pairs]}")
    return result


def _constant(name: str):
    raise ValueError(f"{name} is not a number")


def read(path: Path) -> Manifest:
    text = path.read_text(encoding="utf-8")
    value = json.loads(text, object_pairs_hook=_once, parse_constant=_constant)  # the validator below would keep the last of two equal keys
    several = isinstance(value, dict) and value.get("format") == FORMAT_V2
    return (ManifestV2 if several else Manifest).model_validate_json(text)


def schema(model: type[Manifest] = Manifest) -> str:
    return json.dumps({"$schema": "https://json-schema.org/draft/2020-12/schema"} | model.model_json_schema(by_alias=True), indent=1, ensure_ascii=False) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(prog="episode.manifest")
    parser.add_argument("--check", type=Path)
    args = parser.parse_args()
    if not args.check:
        SCHEMA.parent.mkdir(parents=True, exist_ok=True)
        SCHEMA.write_text(schema(), encoding="utf-8", newline="\n")
        SCHEMA_V2.write_text(schema(ManifestV2), encoding="utf-8", newline="\n")
        return 0
    from .loader import load

    try:
        episode = load(args.check)
    except (ValidationError, ValueError, OSError) as exc:
        print(f"MANIFEST FAIL: {exc}")
        return 1
    print(f"MANIFEST PASS: {episode.manifest.episode_id} {episode.manifest.revision}, {len(episode.script.SCENES)} scenes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
