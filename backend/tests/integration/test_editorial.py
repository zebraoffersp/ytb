"""Editorial system (ADR 0011): brief, registry, originality, rights, continuity, gate and the proposed script."""
import copy
import json
import shutil
from datetime import date
from pathlib import Path

import jsonschema
import pytest
from pydantic import ValidationError

from editorial import originality
from editorial.models import APPROVALS, CRITERIA, BY_FORMAT, MODELS, SCHEMAS, Assets, AudienceData, Brief, Compliance, Registry, Review, schema
from editorial.review import check_audience, check_brief, check_registry, entry, evaluate, original, policy, read, read_any, rights, scores, subjects
from story.narrative import QUESTION, build_sentence
from story.proof import ProofError

ROOT = Path(__file__).resolve().parents[3]
FOLDER = "production/episodes/EP001-resident-083"
EPISODE = ROOT / FOLDER
TODAY = date(2026, 12, 31)


def load(name: str) -> dict:
    return json.loads((EPISODE / name).read_text(encoding="utf-8"))


@pytest.fixture
def brief():
    return load("episode_brief.json")


@pytest.fixture
def board(brief):
    return json.loads((ROOT / brief["storyboard"]).read_text(encoding="utf-8"))


@pytest.fixture
def series():
    return read_any(ROOT / "production/series.json")


def problems(brief: dict, board: dict) -> list[str]:
    return check_brief(Brief.model_validate(brief), board, ROOT)


def test_schemas_and_records_agree():
    files = {"episode_brief": "episode_brief.json", "assets": "assets.json", "compliance": "compliance.json", "review": "review.json"}
    for name in MODELS:
        assert (SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8") == schema(name)
        if name in files:
            jsonschema.validate(load(files[name]), json.loads(schema(name)))
    for file in ("episode_registry.json", "series.json", "episode_templates/audience_data.json"):
        value = json.loads((ROOT / "production" / file).read_text(encoding="utf-8"))
        name = next((n for n, m in MODELS.items() if m is BY_FORMAT.get(value.get("format"))), "audience_data")
        jsonschema.validate(value, json.loads(schema(name)))
        MODELS[name].model_validate(value)


@pytest.mark.parametrize("folder", ["", "baseline_v1/", "proposal_v2/"])
def test_every_version_of_the_pilot_has_proof_for_every_statement(folder):
    text = load(f"{folder}episode_brief.json")
    assert problems(text, json.loads((ROOT / text["storyboard"]).read_text(encoding="utf-8"))) == []


def test_a_brief_without_a_contribution_is_not_ready(brief, tmp_path, series):
    for change in ({"analytical_value": []}, {"central_question": None}, {"why_watch": " "}, {"focal_characters": [f"npc-{i:03d}" for i in range(6)]}):
        with pytest.raises(ValidationError):
            Brief.model_validate(brief | change)
    folder = tmp_path / "EP001"
    shutil.copytree(EPISODE, folder)
    (folder / "episode_brief.json").write_text(json.dumps(brief | {"analytical_value": []}), encoding="utf-8")
    quality, _ = evaluate(folder, Registry(format="genesis-episode-registry-v1", episodes=[]), series, TODAY)
    assert (quality["status"], quality["overall"]) == ("EPISODE_NOT_READY", "FAIL")
    shutil.copy(ROOT / "production/episode_templates/episode_brief.json", folder / "episode_brief.json")
    assert evaluate(folder, Registry(format="genesis-episode-registry-v1", episodes=[]), series, TODAY)[0]["status"] == "EPISODE_NOT_READY"


def test_unproven_statements_are_found(brief, board):
    good = brief["outcome"]
    figure = {"file": "artifacts/evidence/VS2/diagnosis/collapse_diagnosis.json", "path": f"runs.[run_id={brief['run_id']}].summary.collapses", "value": 54}
    assert problems(brief | {"outcome": good | {"text": "54 lần gục.", "figures": [figure]}}, board) == []
    wrong = [
        good | {"sentences": []}, good | {"sentences": ["S99-1"]}, good | {"sentences": ["S01-3"]}, good | {"classification": "INFERRED"}, good | {"classification": "DRAMATIZED"},
        good | {"text": "083 còn 7 máu."}, good | {"text": "060 vẫn nằm trên ô suối."}, good | {"text": "55 lần gục.", "figures": [figure | {"value": 55}]}, good | {"figures": [figure | {"path": "runs.[run_id=x].y"}]},
    ]  # fmt: skip
    for statement in wrong:
        assert problems(brief | {"outcome": statement}, board), statement
    assert problems(brief | {"central_question": good}, board)
    assert problems(brief | {"central_question": {"text": "Không phải câu hỏi", "classification": "QUESTION"}}, board)
    assert problems(brief | {"central_question": {"text": "Sao 083 gục?", "classification": "QUESTION", "sentences": ["S01-1"]}}, board)


def test_runs_are_not_mixed(brief, board):
    mixed = copy.deepcopy(board)
    mixed["scenes"][0]["narration"][0]["evidence"][0]["run_id"] = "another-run"
    assert problems(brief, mixed) and problems(brief | {"run_id": "another-run"}, board)


def test_two_versions_are_one_episode_with_one_release_candidate():
    registry = read_any(ROOT / "production/episode_registry.json")
    e = registry.episodes[0]
    assert e.episode_id == "EP001" and len({x.episode_id for x in registry.episodes}) == len(registry.episodes)
    assert [(r.revision, r.role) for r in e.revisions] == [("V1", "baseline"), ("V2", "release_candidate")]
    assert check_registry(registry, ROOT, {}) == []
    first, second = e.revisions

    def wrong(*revisions):
        return check_registry(registry.model_copy(update={"episodes": [e.model_copy(update={"revisions": list(revisions)})]}), ROOT, {})

    assert wrong(first, second.model_copy(update={"role": "baseline"}))
    assert wrong(first.model_copy(update={"role": "release_candidate"}), second)
    assert wrong(first.model_copy(update={"role": "release_candidate"}), second.model_copy(update={"role": "baseline"}))
    assert wrong(first.model_copy(update={"script_fingerprint": "0" * 64}), second)


def registered(brief: dict, board: dict, **changes):
    return entry(Brief.model_validate(brief), board, FOLDER).model_copy(update=changes)


def renamed(board: dict) -> dict:
    """The same story with another resident, other numbers, another run and other camera directions."""
    text = json.dumps(board, ensure_ascii=False).replace("npc-083", "npc-041").replace("083", "041").replace("one unit", "three units").replace("fifteen", "eleven")
    other = json.loads(text.replace(board["run_id"], "other-run"))
    for scene in other["scenes"]:
        scene["camera_direction"] = scene["visual_direction"] = "Khác hẳn."
    return other


def test_a_story_with_other_names_and_seed_is_rejected(brief, board):
    second = brief | {"episode_id": "EP002", "run_id": "other-run", "focal_characters": ["npc-041"]}
    report = originality.judge(Brief.model_validate(second), renamed(board), [(registered(brief, board), board)])
    assert report["status"] == "EPISODE_REJECTED" and report["compared"][0]["similarity"]["same_events"] == 0
    approved = Review.model_validate(load("review.json") | {"originality_accepted": {"decision": "approved", "on": "2026-12-31", "sha256": "0" * 64}})
    assert original(report, approved, "0" * 64)["result"] == "FAIL"  # nobody can approve it away


def test_a_similar_story_needs_a_person_and_a_new_one_passes(brief, board):
    first = registered(brief, board)
    baseline = load("baseline_v1/episode_brief.json")
    old = json.loads((ROOT / baseline["storyboard"]).read_text(encoding="utf-8"))
    assert originality.judge(Brief.model_validate(brief | {"episode_id": "EP002"}), board, [(registered(baseline, old), old)])["status"] == "REVIEW_REQUIRED"
    assert originality.judge(Brief.model_validate(brief), board, [])["status"] == "REVIEW_REQUIRED"  # nothing to compare with is not a pass
    new = copy.deepcopy(board)
    new["scenes"] = new["scenes"][:1]
    new["scenes"][0]["narration"] = [{"sentence_id": "S01-1", "en": "Two neighbours swap berries for logs until both houses stand.", "vi": "x", "classification": "OBSERVED",
                                      "evidence": [{"run_id": brief["run_id"], "event_seq": 5}], "checks": [{"check": "act", "arguments": [5, "npc-001", "TRADE"]}]}]  # fmt: skip
    different = brief | {"episode_id": "EP002", "signature": {"conflict": "failed_exchange", "cause": "gift_or_trade", "turning_point": "trade", "outcome": "stable"}}
    different["analytical_value"] = [{"kind": "analyses_decision", "statement": {"text": "Hai cư dân đổi thức ăn lấy gỗ.", "classification": "OBSERVED", "sentences": ["S01-1"]}}]
    assert originality.judge(Brief.model_validate(different), new, [(first, board)])["status"] == "ORIGINALITY_PASS"


def test_registry_finds_duplicates_and_changes(brief, board):
    def check(*episodes, ready=None):
        return check_registry(Registry(format="genesis-episode-registry-v1", episodes=list(episodes)), ROOT, ready or {})

    good = registered(brief, board)
    assert check(good) == []
    assert any("twice" in p for p in check(good, good))
    assert any("same video or script" in p for p in check(good, good.model_copy(update={"episode_id": "EP002"})))
    assert check(good.model_copy(update={"title": "Another title"})) and check(good.model_copy(update={"script_fingerprint": "0" * 64}))
    assert check(good.model_copy(update={"folder": "production/episodes/none"}))
    stored = read_any(ROOT / "production/episode_registry.json").episodes[0]
    assert stored == good.model_copy(update={"video_fingerprint": stored.video_fingerprint, "revisions": stored.revisions})


@pytest.mark.parametrize("status", ["APPROVED", "PUBLISHED"])
def test_nothing_is_published_without_a_passed_gate(brief, board, status):
    registry = Registry(format="genesis-episode-registry-v1", episodes=[registered(brief, board, status=status)])
    assert check_registry(registry, ROOT, {"EP001": False}) and check_registry(registry, ROOT, {})
    assert check_registry(registry, ROOT, {"EP001": True}) == []


def test_assets_need_a_licence_for_commercial_use():
    assets = load("assets.json")
    assert rights(Assets.model_validate(assets), ROOT)["result"] == "PASS"
    unconfirmed = {"assets": [a | ({"commercial_use": "unconfirmed"} if a["kind"] == "voice" else {}) for a in assets["assets"]]}
    assert rights(Assets.model_validate(assets | unconfirmed), ROOT)["result"] == "BLOCKED"

    def result(**change):
        return rights(Assets.model_validate(assets | {"assets": [assets["assets"][0] | change]}), ROOT)["result"]

    assert result() == "PASS" and result(commercial_use="no") == "FAIL" and result(license_source="missing.txt") == "FAIL" and result(license_source="http://x.test") == "FAIL"
    with pytest.raises(ValidationError):
        result(license=" ")


def test_policies_must_be_read_recently_and_have_sources():
    value = load("compliance.json")
    assert policy(Compliance.model_validate(value), TODAY)["result"] == "BLOCKED"
    passed = {k: v | {"result": "PASS", "sources": ["https://support.google.com/youtube/answer/1311392"]} for k, v in value["checks"].items()}

    def result(checks, today=TODAY):
        return policy(Compliance.model_validate(value | {"checks": checks}), today)["result"]

    assert result(passed) == "PASS" and result(passed, date(2027, 3, 1)) == "BLOCKED"
    assert result({k: v for k, v in passed.items() if k != "copyright"}) == "BLOCKED"
    assert result(passed | {"reused_content": passed["reused_content"] | {"sources": []}}) == "FAIL"
    assert result(passed | {"reused_content": passed["reused_content"] | {"result": "FAIL"}}) == "FAIL"


def test_only_human_scores_count_and_nobody_guesses_retention():
    value = load("review.json")
    full = {n: {"ai_review": None if n == "audience_retention" else m, "basis": "x"} for n, m in CRITERIA.items()}

    def result(rows):
        return scores(Review.model_validate(value | {"scores": rows}))

    assert result(full)["result"] == "BLOCKED" and result(full)["human_total"] is None
    human = {n: s | {"human": CRITERIA[n]} for n, s in full.items()}
    assert result(human)["result"] == "PASS" and result(human)["human_total"] == 100
    assert result(human | {"story": human["story"] | {"human": 4}})["result"] == "FAIL"
    assert result(human | {"story": human["story"] | {"human": 21}})["result"] == "FAIL"
    assert result(human | {"audience_retention": human["audience_retention"] | {"ai_review": 5}})["result"] == "FAIL"
    assert result({k: v for k, v in human.items() if k != "story"})["result"] == "FAIL"


@pytest.fixture
def finished(tmp_path, brief, series):
    """An invented episode in which everything is recorded, approved and licensed. Test data only."""
    folder, made = tmp_path / "EP001", tmp_path / "made"
    shutil.copytree(EPISODE, folder)
    shutil.copytree(ROOT / "artifacts/evidence/EP001-FINAL/production", made)
    shutil.copyfile(ROOT / "artifacts/evidence/EP001-FINAL/thumbnail.png", made / "thumbnail.png")
    video = "a" * 64

    def save(path, value):
        path.write_text(json.dumps(value), encoding="utf-8")

    checks, manifest = (json.loads((made / n).read_text(encoding="utf-8")) for n in ("quality_gate.json", "replay_manifest.json"))
    save(made / "quality_gate.json", checks | {"checks": {k: v | {"result": "PASS"} for k, v in checks["checks"].items()}})
    save(made / "replay_manifest.json", manifest | {"files": [{"path": "final.mp4", "sha256": video}]})
    voice = {"provider": "p", "model": "m", "voice": "v"}
    save(made / "voice_config.json", voice)
    assets, compliance = load("assets.json"), load("compliance.json")
    save(folder / "assets.json", assets | {"assets": [a | {"commercial_use": "yes"} for a in assets["assets"]]})
    save(folder / "compliance.json", compliance | {"checks": {k: v | {"result": "PASS", "sources": ["https://x.test"]} for k, v in compliance["checks"].items()}})
    model = Brief.model_validate(brief)
    wanted = subjects(folder, model, made / "thumbnail.png", video, ROOT)
    review = load("review.json") | {"production": str(made), "thumbnail": str(made / "thumbnail.png"), "approvals": {n: {"decision": "approved", "on": "2026-12-31", "sha256": wanted[n]} for n in APPROVALS},
                                    "originality_accepted": {"decision": "approved", "on": "2026-12-31", "sha256": wanted["episode_brief"]}, "scores": {n: {"human": m, "basis": "test"} for n, m in CRITERIA.items()}}  # fmt: skip
    save(folder / "review.json", review)
    registry = Registry(format="genesis-episode-registry-v1", episodes=[registered(brief, json.loads((ROOT / brief["storyboard"]).read_text(encoding="utf-8")), video_fingerprint=video)])
    return folder, made, registry, series.model_copy(update={"narrator_voice": voice}), save


def test_every_hard_gate_blocks_in_spite_of_full_points(finished):
    folder, made, registry, series, save = finished

    def outcome(today=TODAY, registry=registry, series=series):
        q, _ = evaluate(folder, registry, series, today)
        assert q["scores"]["human_total"] == 100
        return q["overall"], [n for n, g in q["hard_gates"].items() if g["result"] != "PASS"]

    assert outcome() == ("PASS", [])
    assert outcome(today=date(2027, 6, 1)) == ("BLOCKED", ["policy"])
    unknown = registry.model_copy(update={"episodes": [registry.episodes[0].model_copy(update={"video_fingerprint": "b" * 64})]})
    assert outcome(registry=unknown) == ("FAIL", ["technical", "human_approval"])
    assert outcome(series=series.model_copy(update={"narrator_voice": {"provider": "p", "model": "m", "voice": "another"}})) == ("FAIL", ["series_continuity"])
    other = series.model_copy(update={"worlds": [series.worlds[0].model_copy(update={"role": "other"}), series.worlds[0].model_copy(update={"run_id": "main-run"})]})
    assert outcome(series=other) == ("FAIL", ["series_continuity"])
    assert outcome(series=series.model_copy(update={"cast_colours": {"npc-083": "#000000"}})) == ("FAIL", ["series_continuity"])
    for file, change, gate in (
        ("review.json", lambda v: v["approvals"].update(final_video={"decision": "rejected"}), "human_approval"),
        ("review.json", lambda v: v["approvals"].pop("hook"), "human_approval"),
        ("review.json", lambda v: v.update(originality_accepted={}), "originality"),
        ("review.json", lambda v: v.update(production=None), "technical"),
    ):
        original_text = (folder / file).read_text(encoding="utf-8")
        value = json.loads(original_text)
        change(value)
        save(folder / file, value)
        assert outcome()[0] != "PASS" and gate in outcome()[1], gate
        (folder / file).write_text(original_text, encoding="utf-8")
    brief = json.loads((folder / "episode_brief.json").read_text(encoding="utf-8"))
    save(folder / "episode_brief.json", brief | {"why_watch": "Changed after approval."})
    assert outcome() == ("BLOCKED", ["originality", "human_approval"])


def test_the_real_pilot_is_blocked(series):
    quality, report = evaluate(EPISODE, read_any(ROOT / "production/episode_registry.json"), series, TODAY)
    assert quality["overall"] == "BLOCKED" and quality["status"] == "IN_REVIEW" and report["compared"] == []
    assert quality["hard_gates"]["evidence"]["result"] == "PASS" and quality["scores"]["human_total"] is None


def test_audience_numbers_need_an_export():
    empty = {"episode_id": "EP001"}
    assert check_audience(AudienceData.model_validate(empty), ROOT) == []
    filled = empty | {"metrics": {"views": 10}}
    assert check_audience(AudienceData.model_validate(filled), ROOT)
    assert check_audience(AudienceData.model_validate(filled | {"period": ["2027-01-01", "2027-01-08"], "source_file": "missing.csv"}), ROOT)


def test_a_question_claims_nothing():
    class NoRun:
        pass

    good = build_sentence(NoRun(), "Q", ("What would change?", "Điều gì sẽ khác?", QUESTION, []))
    assert good["classification"] == QUESTION and good["evidence"] == []
    for bad in (("It would recover.", "Nó sẽ hồi phục.", QUESTION, []), ("Would 12 recover?", "Có 12 hồi phục?", QUESTION, []), ("What would change?", "Điều gì sẽ khác?", QUESTION, [("run_ends", 1)])):
        with pytest.raises((ProofError, AttributeError)):
            build_sentence(NoRun(), "Q", bad)


def advice(brief, board, others, briefs=None):
    report = originality.judge(Brief.model_validate(brief), board, others, briefs)
    return report, report["advisory"]["earlier_episodes"][0]


def test_meaning_and_cause_are_compared_without_names_or_wording(brief, board):
    """ADR 0014. The numbers advise only: the verdict stays the one of ADR 0011."""
    first, briefs = registered(brief, board), {"EP001": Brief.model_validate(brief)}
    second = brief | {"episode_id": "EP002", "run_id": "other-run", "focal_characters": ["npc-041"]}
    report, found = advice(second, renamed(board), [(first, board)], briefs)
    assert (found["semantic_similarity"], found["causal_graph_similarity"]) == (1.0, 1.0) and found["label"] is None
    plain = originality.compare(Brief.model_validate(second), renamed(board), first, board)
    assert report["compared"] == [plain]
    other_words = copy.deepcopy(board)
    for scene in other_words["scenes"]:
        for i, s in enumerate(scene["narration"]):
            s["en"] = f"Completely new phrase {'abcdefgh'[i]} about {scene['title']}."
    _, found = advice(brief | {"episode_id": "EP002"}, other_words, [(first, board)], briefs)
    assert found["semantic_similarity"] == 1.0 and found["label"] == "POSSIBLE_REVISION"  # same run, resident and events under a new ID
    turned = brief | {"episode_id": "EP002", "causal_chain": brief["causal_chain"][::-1]}
    _, found = advice(turned, board, [(first, board)], briefs)
    assert found["semantic_similarity"] == 1.0 and found["causal_graph_similarity"] < 0.6  # same facts, another cause


def test_causes_come_only_from_checks_and_the_causal_chain(brief, board):
    from editorial import meaning

    stated = meaning.causes(board, "npc-083")
    assert {label for _, label, _ in stated} == {"goal_emptied", "drains", "blocks", "forbids"}
    assert meaning.causes(board, "npc-083", Brief.model_validate(brief)) > stated
    without = copy.deepcopy(board)
    for scene in without["scenes"]:
        for s in scene["narration"]:
            s["checks"] = [c for c in s["checks"] if c["check"] not in ("redirected", "thirst_drains", "rest_blocked_by", "cannot_walk_or_gather")]
    assert meaning.causes(without, "npc-083") == set()  # the order of events alone is no cause
    few, many = [{"a"}, {"a", "b"}], [{"a"}, {"a", "b"}, {"a"}]
    assert meaning.weights(few) == {"a": 1.0, "b": 1.0} and meaning.weights(many)["b"] > meaning.weights(many)["a"] == 1.0


def test_the_report_names_revisions_and_promises_nothing():
    _, report = evaluate(EPISODE, read_any(ROOT / "production/episode_registry.json"), read_any(ROOT / "production/series.json"), TODAY)
    assert report["status"] == "REVIEW_REQUIRED" and report["thresholds"]["review"] == 0.35 and report["thresholds"]["reject"] == 0.8
    advisory = report["advisory"]
    assert [(r["episode_id"], r["revision"]) for r in advisory["revisions"]] == [("EP001", "V1")] and advisory["earlier_episodes"] == []
    assert "monetization" in advisory["note"] and advisory["contribution_of_this_episode"]
