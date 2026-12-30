"""Records of the editorial system (ADR 0011). The JSON Schemas in spec/editorial are written from these models.

Usage: python -m editorial.models   (writes spec/editorial/*.schema.json)
"""
import json
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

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


class Registry(Record):
    format: Literal["genesis-episode-registry-v1"]
    episodes: list[RegistryEntry]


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


MODELS = {"episode_brief": Brief, "episode_registry": Registry, "assets": Assets, "compliance": Compliance, "review": Review, "series": Series, "audience_data": AudienceData}


def schema(name: str) -> str:
    return json.dumps({"$schema": "https://json-schema.org/draft/2020-12/schema"} | MODELS[name].model_json_schema(), indent=1, ensure_ascii=False) + "\n"


def main() -> int:
    SCHEMAS.mkdir(parents=True, exist_ok=True)
    for name in MODELS:
        (SCHEMAS / f"{name}.schema.json").write_text(schema(name), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
