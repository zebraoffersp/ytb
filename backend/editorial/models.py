"""Records of the editorial system (ADR 0011). The JSON Schemas in spec/editorial are written from these models.

Usage: python -m editorial.models   (writes spec/editorial/*.schema.json)
"""
import json
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = ROOT / "spec" / "editorial"

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Sha = Annotated[str, StringConstraints(pattern=r"^[0-9a-f]{64}$")]
EpisodeId = Annotated[str, StringConstraints(pattern=r"^EP\d{3}$")]
NpcId = Annotated[str, StringConstraints(pattern=r"^npc-\d{3}$")]
Claim = Literal["OBSERVED", "INFERRED", "DRAMATIZED", "QUESTION"]
# Fixed words, so that two episodes with the same kind of story get the same label. "other" always needs a human look.
Conflict = Literal["resource_scarcity", "competition_for_resource", "failed_exchange", "isolation", "rule_side_effect", "community_change", "experiment", "other"]
Cause = Literal["goal_emptied_by_others", "resource_far_away", "rule_blocks_action", "gift_or_trade", "missing_gift_or_trade", "position_at_start", "changed_rule", "unknown", "other"]
Turning = Literal["collapse", "recovery", "gift_received", "trade", "resource_lost", "resource_found", "relationship_change", "population_shift", "none", "other"]
Outcome = Literal["stays_collapsed", "recovers", "stable", "community_declines", "community_recovers", "hypothesis_supported", "hypothesis_not_supported", "open", "other"]
Contribution = Literal["explains_mechanism", "analyses_decision", "compares_runs", "community_analysis", "tests_hypothesis", "new_perspective"]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Figure(Record):
    """A number read from a stored result file; it is compared when the brief is checked."""

    file: Text
    path: Text = Field(description="Keys joined by dots; [key=value] finds an item of a list")
    value: int | float | str


class Statement(Record):
    text: Text
    classification: Claim
    sentences: list[Text] = Field(default_factory=list, description="Sentence IDs of the storyboard that carry the proof")
    figures: list[Figure] = Field(default_factory=list)


class Contributed(Record):
    kind: Contribution
    statement: Statement


class Signature(Record):
    conflict: Conflict
    cause: Cause
    turning_point: Turning
    outcome: Outcome


class Brief(Record):
    """Written before production. Without a value of its own the episode is EPISODE_NOT_READY."""

    episode_id: EpisodeId
    title: Text
    run_id: Text
    storyboard: Text
    central_question: Statement
    focal_characters: list[NpcId] = Field(min_length=1, max_length=5)
    key_events: list[Statement] = Field(min_length=1)
    causal_chain: list[Statement] = Field(min_length=2)
    turning_point: Statement
    outcome: Statement
    entertainment_value: Text
    analytical_value: list[Contributed] = Field(min_length=1)
    difference_from_previous: Text
    why_watch: Text
    audience_takeaway: Statement
    signature: Signature
    other_world_notice: Text | None = Field(None, description="What viewers are told when the run is not the main world of the series")

    @property
    def people(self) -> list[str]:
        return list(self.focal_characters)


# --- several stored runs in one episode (ADR 0015). Version 1 above stays as it is: an episode of one run keeps its brief, registry entry and checksums.
WorldKey = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]*$")]


class WorldRef(Record):
    """A world the episode shows. `canonical` is the timeline the series goes on with; an `experimental` one is a stored comparison and never becomes its history."""

    run_id: Text
    label: Text = Field(description="Name in the narration and the picture")
    role: Literal["canonical", "experimental"]


class RunGroup(Record):
    """The runs that an aggregate speaks of. They are read from the storyboard, so a brief cannot widen or narrow them."""

    label: Text
    datasets: dict[WorldKey, Sha] = Field(min_length=1, description="Name in the episode manifest, and checksum of the file")
    seeds: list[int] = Field(min_length=2)
    policies: list[Text] = Field(min_length=1, description="Recorded rules, as in the runs")


class StatementV2(Statement):
    """A factual statement says of which worlds it speaks, or of which group of runs; never of both."""

    worlds: list[WorldKey] = Field(default_factory=list)
    run_group: WorldKey | None = None

    @model_validator(mode="after")
    def _one_scope(self):
        if self.worlds and self.run_group:
            raise ValueError("a statement speaks of worlds of the episode or of a group of runs, not of both")
        return self


class ContributedV2(Record):
    kind: Contribution
    statement: StatementV2


class Character(Record):
    npc: NpcId
    worlds: list[WorldKey] = Field(min_length=1, description="Worlds in which the episode says something of this resident")


class BriefV2(Record):
    format: Literal["genesis-episode-brief-v2"]
    episode_id: EpisodeId
    title: Text
    worlds: dict[WorldKey, WorldRef] = Field(min_length=1, max_length=4)
    run_groups: dict[WorldKey, RunGroup] = Field(default_factory=dict)
    storyboard: Text
    central_question: StatementV2
    analytical_question: StatementV2 | None = None
    focal_characters: list[Character] = Field(min_length=1, max_length=5)
    key_events: list[StatementV2] = Field(min_length=1)
    causal_chain: list[StatementV2] = Field(min_length=2)
    turning_point: StatementV2
    outcome: StatementV2
    entertainment_value: Text
    analytical_value: list[ContributedV2] = Field(min_length=1)
    difference_from_previous: Text
    why_watch: Text
    audience_takeaway: StatementV2
    signature: Signature
    other_world_notice: Text | None = Field(None, description="What viewers are told about worlds that are not the canonical timeline")

    @property
    def people(self) -> list[str]:
        return [c.npc for c in self.focal_characters]

    @model_validator(mode="after")
    def _worlds(self):
        for name in ("run_id", "label"):
            if len({getattr(w, name) for w in self.worlds.values()}) != len(self.worlds):
                raise ValueError(f"two worlds have the same {name}")
        if sum(w.role == "canonical" for w in self.worlds.values()) > 1:
            raise ValueError("a series has one canonical timeline")
        if any(w.role == "experimental" for w in self.worlds.values()) and not self.other_world_notice:
            raise ValueError("experimental worlds need other_world_notice")
        if len(set(self.people)) != len(self.people) or {k for c in self.focal_characters for k in c.worlds} - self.worlds.keys():
            raise ValueError("a resident is listed twice, or in a world that the brief does not have")
        return self


class Revision(Record):
    """One version of the same episode. Revisions are not separate episodes; only the release candidate may be published."""

    revision: Annotated[str, StringConstraints(pattern=r"^V\d+$")]
    role: Literal["baseline", "release_candidate"]
    storyboard: Text
    script_fingerprint: Sha


class RegistryEntry(Record):
    episode_id: EpisodeId
    folder: Text
    run_id: Text
    title: Text
    status: Literal["IN_REVIEW", "APPROVED", "PUBLISHED", "REJECTED"]
    central_question: Text
    focal_characters: list[NpcId]
    signature: Signature
    story_beats: list[Text]
    editorial_contribution: list[Contributed]
    storyboard: Text
    script_fingerprint: Sha
    story_signature: Sha
    video_fingerprint: Sha | None = Field(description="SHA-256 of the final video; it recognises the same file only, not a similar video")
    assets: Text
    revisions: list[Revision] = Field(default_factory=list)


    @property
    def people(self) -> list[str]:
        return list(self.focal_characters)


class RegistryEntryV2(Record):
    """An episode of several runs. Its fields are those of version 1, except that worlds and groups of runs take the place of the one run."""

    episode_id: EpisodeId
    folder: Text
    worlds: dict[WorldKey, WorldRef]
    run_groups: dict[WorldKey, RunGroup]
    title: Text
    status: Literal["IN_REVIEW", "APPROVED", "PUBLISHED", "REJECTED"]
    central_question: Text
    focal_characters: list[Character]
    signature: Signature
    story_beats: list[Text]
    editorial_contribution: list[ContributedV2]
    storyboard: Text
    script_fingerprint: Sha
    story_signature: Sha
    video_fingerprint: Sha | None
    assets: Text
    revisions: list[Revision] = Field(default_factory=list)

    @property
    def people(self) -> list[str]:
        return [c.npc for c in self.focal_characters]


class Registry(Record):
    format: Literal["genesis-episode-registry-v1"]
    episodes: list[RegistryEntry]


class RegistryV2(Record):
    """Entries of version 1 are kept unchanged beside those of episodes with several runs."""

    format: Literal["genesis-episode-registry-v2"]
    episodes: list[RegistryEntry | RegistryEntryV2]


class Asset(Record):
    name: Text
    kind: Literal["picture", "font", "sound", "music", "voice", "text", "footage"]
    origin: Text
    license: Text
    license_source: Text = Field(description="File in this repository, or https address, where the licence was read")
    commercial_use: Literal["yes", "no", "unconfirmed"]
    note: str = ""


class Assets(Record):
    """Everything that is seen or heard in the finished video."""

    episode_id: EpisodeId
    assets: list[Asset] = Field(min_length=1)


class PolicyCheck(Record):
    result: Literal["PASS", "FAIL", "REVIEW_REQUIRED", "NOT_CHECKED"]
    basis: Text
    sources: list[Text] = Field(default_factory=list)


POLICY_ITEMS = ("inauthentic_content", "reused_content", "copyright", "commercial_usage_rights", "synthetic_content_disclosure", "advertiser_friendly", "title_and_thumbnail_accuracy")


class Compliance(Record):
    episode_id: EpisodeId
    checked_on: date
    checks: dict[Literal[POLICY_ITEMS], PolicyCheck]


APPROVALS = ("episode_brief", "hook", "editorial_value", "script", "storyboard", "final_video", "title_and_thumbnail", "rights_and_policy")


class Approval(Record):
    decision: Literal["approved", "rejected"] | None = None
    on: date | None = None
    sha256: Sha | None = Field(None, description="Checksum of what was approved; a later change makes the approval invalid")
    note: str = ""


class Score(Record):
    ai_review: float | None = Field(None, ge=0)
    human: float | None = Field(None, ge=0)
    basis: Text


CRITERIA = {"originality": 20, "story": 20, "editorial_value": 15, "visual_storytelling": 15, "voice_and_sound": 15, "audience_retention": 10, "series_continuity": 5}
THRESHOLD = 85


class Review(Record):
    """What people decided, and scores. AI scores are advice; only human scores count towards the threshold."""

    episode_id: EpisodeId
    production: Text | None = Field(None, description="Folder with quality_gate.json and replay_manifest.json of the nine technical checks")
    thumbnail: Text
    approvals: dict[Literal[APPROVALS], Approval]
    originality_accepted: Approval = Field(default_factory=Approval)
    scores: dict[Literal[tuple(CRITERIA)], Score]


class World(Record):
    world_id: Text
    run_id: Text
    role: Literal["main", "other"]
    scenario: Text
    seed: int
    engine_version: Text
    database_sha256: Sha


class Series(Record):
    format: Literal["genesis-series-v1"]
    name: Text
    worlds: list[World] = Field(min_length=1)
    cast_colours: dict[NpcId, Annotated[str, StringConstraints(pattern=r"^#[0-9a-f]{6}$")]]
    narrator_voice: dict[Literal["provider", "model", "voice"], str] | None
    disclosure: Text


class BranchWorld(World):
    """`main`: the canonical timeline. `experiment`: a stored run that starts in the same state as its parent and follows another rule."""

    role: Literal["main", "other", "experiment"]
    start_state_hash: Sha
    branch_of: Text | None = Field(None, description="world_id of the timeline it is compared with; only and always for an experiment")
    changed: Text | None = Field(None, description="Recorded rules of the branch; only and always for an experiment")

    @model_validator(mode="after")
    def _shape(self):
        if (self.role == "experiment") != (self.branch_of is not None) or (self.branch_of is None) != (self.changed is None):
            raise ValueError("an experiment names its parent and its rules, and nothing else does")
        return self


class SeriesV2(Series):
    format: Literal["genesis-series-v2"]
    worlds: list[BranchWorld] = Field(min_length=1)

    @model_validator(mode="after")
    def _branches(self):
        known = {w.world_id: w for w in self.worlds}
        if len(known) != len(self.worlds) or len({w.run_id for w in self.worlds}) != len(self.worlds):
            raise ValueError("a world or a run is registered twice")
        for w in self.worlds:
            if w.branch_of is None:
                continue
            parent = known.get(w.branch_of)
            if parent is None or parent.role != "main" or (parent.seed, parent.scenario, parent.start_state_hash) != (w.seed, w.scenario, w.start_state_hash):
                raise ValueError(f"{w.world_id}: does not start like the timeline {w.branch_of}")
            if w.changed == parent.engine_version:
                raise ValueError(f"{w.world_id}: follows the same rules as {w.branch_of}")
        return self


class Metrics(Record):
    views: int | None = Field(None, ge=0)
    impressions_ctr_percent: float | None = Field(None, ge=0, le=100)
    average_view_duration_seconds: float | None = Field(None, ge=0)
    average_percentage_viewed: float | None = Field(None, ge=0)
    retention_curve: list[tuple[float, float]] | None = Field(None, description="Position in the video and share still watching, both in percent")
    returning_viewers: int | None = Field(None, ge=0)
    traffic_sources_percent: dict[Text, float] | None = None
    subscribers_gained: int | None = None
    comments: int | None = Field(None, ge=0)
    rpm_usd: float | None = Field(None, ge=0)


class AudienceData(Record):
    """Numbers a person exported from YouTube Studio. Empty until a real video has real viewers."""

    episode_id: EpisodeId
    source_file: Text | None = Field(None, description="The unchanged export the numbers were read from")
    period: tuple[date, date] | None = None
    metrics: Metrics = Field(default_factory=Metrics)


MODELS = {"episode_brief": Brief, "episode_registry": Registry, "assets": Assets, "compliance": Compliance, "review": Review, "series": Series, "audience_data": AudienceData,
          "episode_brief_v2": BriefV2, "episode_registry_v2": RegistryV2, "series_v2": SeriesV2}
BY_FORMAT = {"genesis-episode-brief-v2": BriefV2, "genesis-episode-registry-v1": Registry, "genesis-episode-registry-v2": RegistryV2, "genesis-series-v1": Series, "genesis-series-v2": SeriesV2}


def schema(name: str) -> str:
    return json.dumps({"$schema": "https://json-schema.org/draft/2020-12/schema"} | MODELS[name].model_json_schema(), indent=1, ensure_ascii=False) + "\n"


def main() -> int:
    SCHEMAS.mkdir(parents=True, exist_ok=True)
    for name in MODELS:
        (SCHEMAS / f"{name}.schema.json").write_text(schema(name), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
