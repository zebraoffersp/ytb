"""Episode Quality Gate V2 (ADR 0011): brief, evidence, technical checks, rights, originality, policy, continuity, approvals and scores.

Usage: python -m editorial.review --episode production/episodes/EP001-resident-083 [--register]
Exit code 0 only when nothing blocks. Nothing is uploaded; this project has no upload code.
"""
import argparse
import json
import re
from datetime import date
from pathlib import Path

from pydantic import ValidationError

from cinema.bundle import sha256
from story.proof import ProofError, need

from . import branches, originality
from .models import APPROVALS, BY_FORMAT, CRITERIA, POLICY_ITEMS, ROOT, THRESHOLD, Approval, Assets, AudienceData, Brief, BriefV2, Compliance, Registry, RegistryEntry, RegistryEntryV2, RegistryV2, Review, Revision, Series, SeriesV2, Statement
from .originality import AnyBrief, AnyEntry

PASS, FAIL, BLOCKED = "PASS", "FAIL", "BLOCKED"
POLICY_DAYS = 30
FACT = ("OBSERVED", "INFERRED")
CONTRACT = {"approved": PASS, "rejected": FAIL, None: BLOCKED}


def read(path: Path, model=None):
    data = json.loads(path.read_text(encoding="utf-8"))
    return model.model_validate(data) if model else data


def read_any(path: Path):
    """A brief, registry or series of whichever version. A brief of version 1 has no format of its own."""
    data = read(path)
    return BY_FORMAT.get(data.get("format"), Brief).model_validate(data)


def _numbers(text: str) -> set[str]:
    """Digits as written, without thousands separators; resident numbers keep their zeros."""
    return {re.sub(r"[.,](?=\d{3}\b)", "", n) for n in re.findall(r"\d[\d.,]*\d|\d", text)}


def figure_value(data, path: str):
    for key in path.split("."):
        if match := re.fullmatch(r"\[(\w+)=(.+)\]", key):
            data = next(x for x in data if str(x[match[1]]) == match[2])
        else:
            data = data[key]
    return data


def check_statement(name: str, s: Statement, sentences: dict, root: Path, known_by_number: set[str]) -> list[str]:
    """`known_by_number`: residents whom sentences may call "it". Everyone else must be named in a cited sentence."""
    if s.classification not in FACT:
        found = [f"{name}: {s.classification} may not carry proof"] if s.sentences or s.figures else []
        return found + ([f"{name}: a QUESTION must be asked as one"] if s.classification == "QUESTION" and not s.text.endswith("?") else [])
    found = [] if s.sentences or s.figures else [f"{name}: a factual statement without evidence"]
    known = [sentences[i] for i in s.sentences if i in sentences]
    found += [f"{name}: sentence {i} is not in the storyboard" for i in s.sentences if i not in sentences]
    found += [f"{name}: sentence {k['sentence_id']} is {k['classification']} and proves nothing" for k in known if not (k["evidence"] or k.get("datasets"))]
    if known and ("INFERRED" in {k["classification"] for k in known}) != (s.classification == "INFERRED"):
        found.append(f"{name}: is {s.classification}, but its sentences are {sorted({k['classification'] for k in known})}")
    allowed = {n.removeprefix("npc-") for n in known_by_number}
    for k in known:
        allowed |= _numbers(k["en"]) | _numbers(k["vi"])
    for f in s.figures:
        try:
            actual = figure_value(read(root / f.file), f.path)
        except (OSError, KeyError, StopIteration, TypeError):
            actual = None
        if actual != f.value:
            found.append(f"{name}: {f.path} is {actual}, not {f.value}")
        allowed |= _numbers(str(f.value))
    if extra := _numbers(s.text) - allowed:
        found.append(f"{name}: no evidence for the number {', '.join(sorted(extra))}")
    return found


def check_brief(brief: AnyBrief, storyboard: dict, root: Path) -> list[str]:
    sentences, several = branches.sentences_of(storyboard), isinstance(brief, BriefV2)
    if several:
        found = branches.check_board(brief, storyboard)
        if found and "worlds" not in storyboard:
            return found
    else:
        found = [] if storyboard.get("run_id") == brief.run_id else ["the storyboard belongs to another run"]
        if any(run != brief.run_id for run, _ in originality.events(storyboard)):
            found.append("the storyboard mixes events of several runs")
    actors = {a for scene in storyboard["scenes"] for a in scene["actor_ids"]}
    found += [f"{n} is not in the storyboard" for n in brief.people if n not in actors]
    if brief.central_question.classification != "QUESTION":
        found.append("central_question: must be a QUESTION")
    facts = {"turning_point": brief.turning_point, "outcome": brief.outcome, "audience_takeaway": brief.audience_takeaway}
    facts |= {f"{n}[{i}]": s for n in ("key_events", "causal_chain") for i, s in enumerate(getattr(brief, n))}
    facts |= {f"analytical_value[{i}]": c.statement for i, c in enumerate(brief.analytical_value)}
    found += [f"{n}: must be OBSERVED or INFERRED" for n, s in facts.items() if s.classification not in FACT]
    asked = {"central_question": brief.central_question}
    if several and brief.analytical_question:
        asked["analytical_question"] = brief.analytical_question
        found += [] if brief.analytical_question.classification == "QUESTION" else ["analytical_question: must be a QUESTION"]
    for name, s in (facts | asked).items():
        if several:  # a resident may be called by number when a cited sentence proves something about them, in whatever words
            proven = {n for i in s.sentences if i in sentences for n, _ in branches.spoken_of(sentences[i])}
            found += check_statement(name, s, sentences, root, proven) + branches.check_scope(name, s, brief, sentences)
        else:
            found += check_statement(name, s, sentences, root, {brief.people[0]})
    return found


def _gate(problems: list[str], waiting: list[str] = (), note: str = "") -> dict:
    return {"result": FAIL if problems else BLOCKED if waiting else PASS, "problems": [*problems, *waiting], "note": note}


def technical(production: Path | None, video: str | None, storyboard_sha: str) -> dict:
    """The nine checks of ADR 0010 stay in force. They must belong to this video and this storyboard."""
    if production is None or not (production / "quality_gate.json").exists():
        return _gate([], ["the nine technical checks were not made for this storyboard"])
    checks, manifest = read(production / "quality_gate.json"), read(production / "replay_manifest.json")
    problems = [f"{n}: {c['result']}" for n, c in checks["checks"].items() if c["result"] == FAIL]
    waiting = [f"{n}: {c['result']}" for n, c in checks["checks"].items() if c["result"] not in (PASS, FAIL)]
    if manifest.get("rendering") == "draft":
        problems.append("the video is a draft; a release is rendered in exact mode")
    if manifest["storyboard_sha256"] != storyboard_sha:
        problems.append("the video was made from another storyboard")
    if video is None:
        waiting.append("there is no final video")
    elif video not in {f["sha256"] for f in manifest["files"]}:
        problems.append("the registered video is not the one that was checked")
    return _gate(problems, waiting)


def rights(assets: Assets, root: Path) -> dict:
    problems = [f"{a.name}: no commercial use" for a in assets.assets if a.commercial_use == "no"]
    problems += [f"{a.name}: licence source {a.license_source} does not exist" for a in assets.assets if not a.license_source.startswith("https://") and not (root / a.license_source).is_file()]
    return _gate(problems, [f"{a.name}: commercial use is not confirmed" for a in assets.assets if a.commercial_use == "unconfirmed"])


def policy(compliance: Compliance, today: date) -> dict:
    problems = [f"{n}: {c.basis}" for n, c in compliance.checks.items() if c.result == "FAIL"]
    problems += [f"{n}: PASS without a source" for n, c in compliance.checks.items() if c.result == "PASS" and not c.sources]
    waiting = [f"{n}: {c.result}" for n, c in compliance.checks.items() if c.result in ("REVIEW_REQUIRED", "NOT_CHECKED")]
    waiting += [f"{n}: missing" for n in POLICY_ITEMS if n not in compliance.checks]
    if not 0 <= (today - compliance.checked_on).days <= POLICY_DAYS:
        waiting.append(f"the policies were read on {compliance.checked_on}; read them again")
    return _gate(problems, waiting, "Says nothing about whether YouTube will accept the channel for monetization.")


def _registered(series: Series | SeriesV2, brief: BriefV2) -> list[str]:
    """Every world of the brief is one of the series, in the same role; a branch belongs to the timeline that the brief compares it with."""
    known, found = {w.run_id: w for w in series.worlds}, []
    canonical = next((known.get(w.run_id) for w in brief.worlds.values() if w.role == "canonical"), None)
    for ref in brief.worlds.values():
        world = known.get(ref.run_id)
        if world is None:
            found.append(f"{ref.label}: the run is not a registered world of the series")
        elif (world.role == "main") != (ref.role == "canonical"):
            found.append(f"{ref.label}: is {ref.role} in the brief and {world.role} in the series")
        elif canonical and getattr(world, "branch_of", None) not in (None, canonical.world_id):
            found.append(f"{ref.label}: is a branch of another timeline")
    return found


def continuity(series: Series | SeriesV2, brief: AnyBrief, production: Path | None, folder: Path) -> dict:
    several = isinstance(brief, BriefV2)
    runs = {k: w.run_id for k, w in brief.worlds.items()} if several else {None: brief.run_id}
    worlds = {k: next((w for w in series.worlds if w.run_id == r), None) for k, r in runs.items()}
    problems, waiting = [], []
    if several:
        problems += _registered(series, brief)
    elif worlds[None] is None:
        problems.append("the run is not a registered world of the series")
    elif worlds[None].role != "main" and not brief.other_world_notice:
        problems.append("another world is used and viewers are not told")
    if sum(w.role == "main" for w in series.worlds) != 1:
        problems.append("the series needs exactly one main world")
    # Newer productions record the colours that were drawn; for older ones the episode manifest says them (ADR 0012)
    drawn = (read(production / "replay_manifest.json").get("cast_colours") if production else None) or (next(({c["npc"]: c["colour"] for c in read(folder / n)["cast"]} for n in ("manifest.json", "episode_manifest.json") if (folder / n).exists()), {}))
    if several or worlds[None] and worlds[None].role == "main":  # a branch has the same residents as its timeline
        problems += [f"{n}: drawn in {c}, the series says {series.cast_colours[n]}" for n, c in drawn.items() if series.cast_colours.get(n, c) != c]
    if not drawn:
        waiting.append("the colours of the residents are recorded nowhere")
    if production:
        made = read(production / "replay_manifest.json")
        used = {k: (made.get("worlds", {}).get(k, {}) if several else made).get("database_sha256") for k in worlds}
        problems += [f"{brief.worlds[k].label}: the video was made from another database" if several else "the video was made from another database" for k, w in worlds.items() if w and used[k] != w.database_sha256]
    if series.narrator_voice is None:
        waiting.append("the series has no narrator voice yet")
    elif production and (production / "voice_config.json").exists():
        used = read(production / "voice_config.json")
        problems += [f"narrator {k} is {used.get(k)}, the series uses {v}" for k, v in series.narrator_voice.items() if used.get(k) != v]
    return _gate(problems, waiting)


def subjects(folder: Path, brief: AnyBrief, thumbnail: Path, video: str | None, root: Path) -> dict[str, str | None]:
    """Checksum of what each approval refers to."""
    text, board = sha256(folder / "episode_brief.json"), sha256(root / brief.storyboard)
    return {"episode_brief": text, "hook": board, "editorial_value": text, "script": board, "storyboard": board, "final_video": video,
            "title_and_thumbnail": originality.digest([brief.title, sha256(thumbnail)]), "rights_and_policy": originality.digest([sha256(folder / n) for n in ("assets.json", "compliance.json")])}  # fmt: skip


def _approval(name: str, a: Approval, wanted: str | None) -> tuple[str, str | None]:
    result = CONTRACT[a.decision]
    if result != PASS:
        return result, f"{name}: {a.decision or 'not decided'}"
    if a.on is None or wanted is None or a.sha256 != wanted:
        return BLOCKED, f"{name}: the approval does not refer to the present version"
    return PASS, None


def approvals(review: Review, wanted: dict[str, str | None]) -> dict:
    rows = [_approval(n, review.approvals.get(n, Approval()), wanted[n]) for n in APPROVALS]
    return _gate([m for r, m in rows if r == FAIL], [m for r, m in rows if r == BLOCKED])


def original(report: dict, review: Review, wanted: str) -> dict:
    if report["status"] == originality.REJECTED:
        return _gate(["EPISODE_REJECTED: a person can not overrule this; change the content"])
    if report["status"] == originality.PASS:
        return _gate([], note="ORIGINALITY_PASS")
    result, message = _approval("originality", review.originality_accepted, wanted)
    return _gate([message] if result == FAIL else [], [f"REVIEW_REQUIRED; {message}"] if result == BLOCKED else [], "REVIEW_REQUIRED, decided by a person" if result == PASS else "")


def scores(review: Review) -> dict:
    wrong = [f"{n}: more than {m} points" for n, m in CRITERIA.items() for v in (review.scores[n].ai_review, review.scores[n].human) if n in review.scores and v is not None and v > m] if set(review.scores) == set(CRITERIA) else ["a criterion is missing"]
    if review.scores.get("audience_retention") and review.scores["audience_retention"].ai_review is not None:
        wrong.append("audience_retention: an AI may not guess how viewers behave")
    given = {n: s for n, s in review.scores.items()}
    ai = {n: s.ai_review for n, s in given.items() if s.ai_review is not None}
    human = {n: s.human for n, s in given.items() if s.human is not None}
    total = sum(human.values()) if len(human) == len(CRITERIA) else None
    gate = _gate(wrong + ([f"{total} of 100 is below {THRESHOLD}"] if total is not None and total < THRESHOLD else []), [] if total is not None else ["human scores are missing"])
    return gate | {"human_total": total, "threshold": THRESHOLD, "ai_review_points": sum(ai.values()), "ai_review_possible": sum(CRITERIA[n] for n in ai), "ai_review_not_scored": [n for n in CRITERIA if n not in ai],
                   "criteria": {n: {"max": CRITERIA[n]} | s.model_dump() for n, s in given.items()}}  # fmt: skip


def check_registry(registry: Registry | RegistryV2, root: Path, ready: dict[str, bool]) -> list[str]:
    """`ready` tells for which episodes the quality gate passes; no other may be approved or published."""
    ids = [e.episode_id for e in registry.episodes]
    found = [f"{i} is registered twice" for i in sorted({i for i in ids if ids.count(i) > 1})]
    for e in registry.episodes:
        try:
            brief, board = read_any(root / e.folder / "episode_brief.json"), read(root / e.storyboard)
        except (OSError, ValidationError) as exc:
            found.append(f"{e.episode_id}: {type(exc).__name__} in its files")
            continue
        if entry(brief, board, e.folder, e.status, e.video_fingerprint, e.revisions) != e:
            found.append(f"{e.episode_id}: the registry does not match its brief and storyboard")
        found += check_revisions(e, root)
        if e.status in ("APPROVED", "PUBLISHED") and not ready.get(e.episode_id):
            found.append(f"{e.episode_id}: {e.status} without a passed quality gate")
    seen = {}
    for e in registry.episodes:
        for key in filter(None, (e.video_fingerprint, e.script_fingerprint)):
            if key in seen:
                found.append(f"{e.episode_id}: same video or script as {seen[key]}")
            seen.setdefault(key, e.episode_id)
    return found


def check_revisions(e: AnyEntry, root: Path) -> list[str]:
    """Versions of one episode: one release candidate, which is the registered script; the others keep their text."""
    if not e.revisions:
        return []
    found, names = [], [r.revision for r in e.revisions]
    chosen = [r for r in e.revisions if r.role == "release_candidate"]
    if len(set(names)) != len(names) or len(chosen) != 1:
        found.append(f"{e.episode_id}: needs different revisions and exactly one release candidate")
    found += [f"{e.episode_id}: the registered script is not the release candidate" for r in chosen if (r.storyboard, r.script_fingerprint) != (e.storyboard, e.script_fingerprint)]
    for r in e.revisions:
        if not (root / r.storyboard).is_file() or originality.digest(originality.script(read(root / r.storyboard))) != r.script_fingerprint:
            found.append(f"{e.episode_id}: the script of {r.revision} was changed or is missing")
    return found


def entry(brief: AnyBrief, storyboard: dict, folder: str, status: str = "IN_REVIEW", video: str | None = None, revisions: list[Revision] = ()) -> AnyEntry:
    several = isinstance(brief, BriefV2)
    made_from = {"worlds": brief.worlds, "run_groups": brief.run_groups} if several else {"run_id": brief.run_id}
    return (RegistryEntryV2 if several else RegistryEntry)(
        episode_id=brief.episode_id, folder=folder, **made_from, title=brief.title, status=status, central_question=brief.central_question.text, focal_characters=brief.focal_characters,
        signature=brief.signature, story_beats=originality.beats(storyboard), editorial_contribution=brief.analytical_value, storyboard=brief.storyboard,
        script_fingerprint=originality.digest(originality.script(storyboard)), story_signature=originality.story_signature(brief, storyboard), video_fingerprint=video, assets=f"{folder}/assets.json", revisions=list(revisions),
    )  # fmt: skip


def check_audience(data: AudienceData, root: Path) -> list[str]:
    filled = [k for k, v in data.metrics.model_dump().items() if v is not None]
    if filled and (data.source_file is None or data.period is None or not (root / data.source_file).is_file()):
        return [f"{', '.join(filled)}: numbers without a stored YouTube Studio export"]
    return []


def evaluate(folder: Path, registry: Registry | RegistryV2, series: Series | SeriesV2, today: date, root: Path = ROOT) -> tuple[dict, dict | None]:
    """(quality report, originality report)"""
    try:
        brief = read_any(folder / "episode_brief.json")
        storyboard = read(root / brief.storyboard)
        not_ready = check_brief(brief, storyboard, root)
    except (OSError, ValidationError, ValueError) as exc:
        return {"status": "EPISODE_NOT_READY", "overall": FAIL, "problems": [str(exc)[:1500]]}, None
    others = [(e, read(root / e.storyboard)) for e in registry.episodes if e.episode_id < brief.episode_id]
    briefs = {e.episode_id: read_any(root / e.folder / "episode_brief.json") for e, _ in others}
    old = [(e.episode_id, r.revision, read(root / r.storyboard), e.people[0]) for e in registry.episodes if e.episode_id <= brief.episode_id for r in e.revisions if r.role != "release_candidate"]
    report = originality.judge(brief, storyboard, others, briefs, old)
    assets, compliance, review = read(folder / "assets.json", Assets), read(folder / "compliance.json", Compliance), read(folder / "review.json", Review)
    need({assets.episode_id, compliance.episode_id, review.episode_id} == {brief.episode_id}, "files of different episodes are mixed")
    production = root / review.production if review.production else None
    video = next((e.video_fingerprint for e in registry.episodes if e.episode_id == brief.episode_id), None)
    wanted = subjects(folder, brief, root / review.thumbnail, video, root)
    gates = {
        "evidence": _gate(not_ready, note="Every factual statement of the brief points to a proven sentence or a stored figure"),
        "technical": technical(production, video, wanted["storyboard"]),
        "copyright": rights(assets, root),
        "originality": original(report, review, wanted["episode_brief"]),
        "policy": policy(compliance, today),
        "series_continuity": continuity(series, brief, production, folder),
        "human_approval": approvals(review, wanted),
    }
    points = scores(review)
    results = {g["result"] for g in (*gates.values(), points)}
    overall = FAIL if FAIL in results else BLOCKED if BLOCKED in results else PASS
    status = "EPISODE_NOT_READY" if not_ready else "EPISODE_REJECTED" if report["status"] == originality.REJECTED else "READY_FOR_THE_USER_TO_PUBLISH" if overall == PASS else "IN_REVIEW"
    return {"episode_id": brief.episode_id, "title": brief.title, "status": status, "overall": overall, "hard_gates": gates, "scores": points, "approval_checksums": wanted}, report


def markdown(q: dict) -> str:
    if "hard_gates" not in q:
        return f"# {q['status']}\n\n" + "\n".join(f"- {p}" for p in q["problems"]) + "\n"
    rows = "\n".join(f"| {n.replace('_', ' ')} | {g['result']} | {'<br>'.join(g['problems']) or g['note']} |" for n, g in q["hard_gates"].items())
    s = q["scores"]
    points = "\n".join(f"| {n.replace('_', ' ')} | {c['max']} | {'-' if c['ai_review'] is None else c['ai_review']} | {'-' if c['human'] is None else c['human']} | {c['basis']} |" for n, c in s["criteria"].items())
    return f"""# {q['episode_id']}: {q['title']}

Status: **{q['status']}**. Overall: **{q['overall']}**. A score never outweighs a hard gate.

| Hard gate | Result | Open points |
|---|---|---|
{rows}

## Scores
Human total: {s['human_total'] if s['human_total'] is not None else 'not given'} (needs {s['threshold']} of 100): **{s['result']}**. AI review, advice only: {s['ai_review_points']:g} of {s['ai_review_possible']} points that could be judged.

| Criterion | Max | AI review | Human | Basis |
|---|---|---|---|---|
{points}
"""


def main() -> int:
    parser = argparse.ArgumentParser(prog="editorial.review")
    parser.add_argument("--episode", type=Path, required=True)
    parser.add_argument("--production-root", type=Path, default=ROOT / "production")
    parser.add_argument("--today", type=date.fromisoformat, default=date.today())
    parser.add_argument("--register", action="store_true", help="write the episode into the registry as IN_REVIEW")
    args = parser.parse_args()
    base, folder = args.production_root, args.episode.resolve()
    registry, series = read_any(base / "episode_registry.json"), read_any(base / "series.json")
    if args.register:
        brief = read_any(folder / "episode_brief.json")
        need(all(e.episode_id != brief.episode_id or e.status == "IN_REVIEW" for e in registry.episodes), "a decided episode is not changed")
        old = next((e for e in registry.episodes if e.episode_id == brief.episode_id), None)
        new = entry(brief, read(ROOT / brief.storyboard), folder.relative_to(ROOT).as_posix(), video=old and old.video_fingerprint)
        # A changed script is the new text of the release candidate; the baseline is never touched
        new.revisions = [r.model_copy(update={"storyboard": new.storyboard, "script_fingerprint": new.script_fingerprint}) if r.role == "release_candidate" else r for r in (old.revisions if old else [])]
        episodes = sorted([e for e in registry.episodes if e is not old] + [new], key=lambda e: e.episode_id)
        # Version 2 only when an episode of several runs is there; entries of version 1 are written as they were
        registry = RegistryV2(format="genesis-episode-registry-v2", episodes=episodes) if any(isinstance(e, RegistryEntryV2) for e in episodes) else Registry(format="genesis-episode-registry-v1", episodes=episodes)
        (base / "episode_registry.json").write_text(registry.model_dump_json(indent=1) + "\n", encoding="utf-8", newline="\n")
    quality, report = evaluate(folder, registry, series, args.today)
    name = folder.name
    (base / "quality_reports" / f"{name}.json").write_text(json.dumps(quality, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (base / "quality_reports" / f"{name}.md").write_text(markdown(quality), encoding="utf-8", newline="\n")
    if report:
        (base / "originality_reports" / f"{name}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    ready = {e.episode_id: evaluate(ROOT / e.folder, registry, series, args.today)[0]["overall"] == PASS for e in registry.episodes if e.status in ("APPROVED", "PUBLISHED")}
    wrong = check_registry(registry, ROOT, ready)
    print(f"{quality['status']} / {quality['overall']}" + "".join(f"\nregistry: {w}" for w in wrong))
    return 0 if quality["overall"] == PASS and not wrong else 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ProofError, ValidationError) as exc:
        raise SystemExit(f"FAIL: {exc}") from None
