"""The findings of the independent review of the first release candidate, each kept as a test so that none of them comes back."""
import copy
import json
import re
from pathlib import Path

import pytest
from pydantic import ValidationError

from cinema import cut as cutting, reading, study, verify
from episode.loader import load
from episode.manifest import ManifestV2, read
from story import worlds
from story.proof import ProofError

ROOT = Path(__file__).resolve().parents[3]
EPISODE = ROOT / "production/episodes/EP002-one-rule"
stored_runs = pytest.mark.skipif(not (ROOT / "data/ep002/B-s2026.db").is_file(), reason="the stored runs are not in Git")


def record(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def first():
    """The cut that was reviewed."""
    return record("artifacts/evidence/VS4.6/production/cut.json")


@pytest.fixture(scope="module")
def cut():
    return record("artifacts/evidence/VS4.8/production/cut.json")


@pytest.fixture(scope="module")
def board():
    return record("production/episodes/EP002-one-rule/storyboard.json")


def of_kind(board: dict, kind: str) -> list[dict]:
    return [s for s in board["scenes"] if s.get("chart", {}).get("kind") == kind]


# --- P1-1: a table that was complete for less than a second, over the map it hid
def test_a_table_that_leaves_too_early_is_reported(first, cut):
    (sides,) = [i for i in reading.items(first) if i["kind"] == "sides"]
    assert sides["fully_visible"] == 0.96 and any("sides chart is complete for 0.96 s only" in w for w in reading.warnings(first))
    assert reading.warnings(cut) == []
    (table,) = [i for i in reading.items(cut) if i["kind"] == "table"]
    assert table["fully_visible"] >= 6 and table["visible"] > table["fully_visible"] > table["for_reading"] >= 5


def test_reading_time_counts_from_the_last_value_and_not_from_the_box(cut):
    other = copy.deepcopy(cut)
    scene = next(s for s in other["scenes"] if s.get("study", {}).get("chart", {}).get("kind") == "table")
    before = next(i for i in reading.items(other) if i["kind"] == "table")
    scene["study"]["rows"][-1] += 3
    after = next(i for i in reading.items(other) if i["kind"] == "table")
    assert after["visible"] == before["visible"] and after["fully_visible"] == pytest.approx(before["fully_visible"] - 3, abs=0.011)
    assert len(reading.warnings(other)) == 1


def test_the_table_and_the_map_are_two_beats(cut, board):
    (table,), (totals,) = of_kind(board, "table"), of_kind(board, "totals")
    chart = table["chart"]
    neither = chart["population"] - chart["only_first"] - chart["only_second"] - chart["both"]
    assert (chart["only_first"], chart["only_second"], chart["both"], neither) == (33, 13, 18, 36) and chart["population"] == 100
    assert totals["chart"]["counts"] == [33 + 18, 13 + 18]
    scenes = {s["scene"]: s for s in cut["scenes"]}
    assert "collapses" in scenes[totals["scene"]] and "collapses" not in scenes[table["scene"]]
    assert "table" in study.FILLS and "totals" not in study.FILLS


@stored_runs
def test_no_box_covers_a_marker_of_the_collapse_map(cut):
    """Where every marker of the scene lies on the picture, from the stored run and the camera of the cut."""
    scene = next(s for s in cut["scenes"] if s.get("study", {}).get("chart", {}).get("kind") == "totals")
    truth = verify.Truth(ROOT / "data/ep002/B-s2026.db", cut["worlds"][scene["world"]]["run_id"], set())
    assert len(truth.collapses) >= 31
    for _, target, zoom in scene["camera"]:
        cx, cy = target["tile"]
        for _, _, tile, _ in truth.collapses:
            y, x = divmod(tile, truth.size)
            sx, sy = 960 + (x - y - cx + cy) * 48 * zoom, 540 + (x + y - cx - cy) * 24 * zoom
            assert 680 + 12 < sx < 1908 and 0 < sy < 830, (tile, sx, sy)  # right of the box, inside the picture, above the subtitles


# --- P1-2: wording
def test_the_script_is_spoken_language(board):
    text = " ".join(x["en"] for s in board["scenes"] for x in s["narration"])
    assert not re.search(r"resource-selection|stock information|with World [A-Z]'s", text)
    assert text.count("median") <= 2 and "middle result, the median" in text
    assert text.index("middle result") < text.index("fifty")
    counted = [len(re.findall(r"[\w'-]+", part)) for part in re.split(r"(?<=[.?!:]) ", text)]
    assert max(counted) <= 24


# --- P1-3: a sum that looked wrong, because one term was not shown
def test_the_choice_against_the_crowd_shows_every_term(board):
    charts = [s["chart"] for s in of_kind(board, "score")]
    crowd = next(c for c in charts if "others" in c)
    assert (crowd["water"], crowd["steps"], crowd["others"], crowd["scores"]) == ([13, 11], [4, 1], [0, 1], [9, 8])
    for c in charts:
        others = c.get("others", [0, 0])
        assert c["scores"] == [c["water"][i] - c["step_cost"] * c["steps"][i] - c["crowd_cost"] * others[i] for i in (0, 1)]
    assert crowd["water"][1] - crowd["steps"][1] > crowd["water"][0] - crowd["steps"][0]  # without the crowd the other spring wins


@stored_runs
def test_the_sum_is_worked_out_again_from_the_stored_run(board):
    chart = next(s["chart"] for s in of_kind(board, "score") if "others" in s["chart"])
    stored = board["worlds"][chart["world"]]
    manifest = read(EPISODE / "episode_manifest.json")
    truth = {chart["world"]: verify.Truth(ROOT / manifest.runs[chart["world"]].database, stored["run_id"], set())}
    found = study.expected(chart, truth)
    assert {k: chart[k] for k in found} == found
    with pytest.raises(ValueError, match="walks to tile"):
        study.expected(chart | {"tiles": chart["tiles"][::-1]}, truth)
    scenes = {"scenes": [{"scene": 1, "chart": chart | {"others": [0, 0]}}]}
    assert any("others" in p for p in study.check_charts({"scenes": [{"scene": 1, "study": {"chart": scenes["scenes"][0]["chart"]}}]}, scenes, truth))


@stored_runs
def test_new_proofs_refuse_what_the_runs_do_not_show():
    episode = load(EPISODE / "episode_manifest.json")
    book, choice = worlds.Book(episode.script), next(s["chart"] for s in episode.script.SCENES if s.get("chart", {}).get("kind") == "score" and s["world"] == "c")
    for name, world, args, reason in [
        ("outweighed_by_others", "c", (choice["event"], choice["other"] + 1), "without the others the goal is tile"),
        ("fewer_affected", "a", ("a", "b"), "the worlds have"),
        ("fewer_affected", "a", ("b", "b"), "the worlds have"),
    ]:
        with pytest.raises(ProofError, match=reason):
            book.prove(world, [(name, world, *args)])
    with pytest.raises(ProofError, match="the rule chooses tile"):
        book.score("c", choice["event"], book.runs["c"].view(choice["event"])["action"]["target_tile"])
    told = book.prove("b", [("residents_affected", "a", "x"), ("residents_affected", "b", "y"), ("both_and_neither", "b", "k", "z", "a", "b"), ("changed_sides", "b", "p", "q", "a", "b")]).slots
    assert {k: v for k, (_, v) in told.items()} == {"x": 51, "y": 31, "k": 18, "z": 36, "p": 33, "q": 13}
    # A rule is named by its letter only when the sentence proves something about it
    with pytest.raises(ProofError, match="Rule C is named"):
        book.sentence("b", "S01-1", ("On these islands, {p} percent of trips under Rule C.", "Trên các hòn đảo này, {p} phần trăm số chuyến theo Luật C.", "OBSERVED", [("share_of_trips", "b", "p", "trips", "A", "started_to_little")]), "083")
    # "Another world" needs exactly one other, and digits of a resident need a proof about that resident
    with pytest.raises(ProofError, match="without naming it"):
        book.sentence("b", "S01-1", ("In another world, 083 never collapses.", "Ở một thế giới khác, 083 chưa lần nào gục.", "OBSERVED", [("never_at_zero", "b", "npc-083"), ("never_at_zero", "c", "npc-083"), ("collapses_of", "a", "n", "npc-083")][:2] + [("fewer_affected", "b", "b", "a")]), "083")
    with pytest.raises(ProofError, match="unproven number"):
        book.sentence("b", "S01-1", ("083 never collapses, like 060.", "083 chưa lần nào gục, như 060.", "OBSERVED", [("never_at_zero", "b", "npc-083")]), "083")


# --- P1-4: figures of twelve islands over the map of one
def test_figures_of_many_islands_never_stand_over_the_data_of_one_world(cut):
    data = json.loads((EPISODE / "episode_manifest.json").read_text(encoding="utf-8"))
    scene = next(s for s in data["scenes"] if any(o.get("panel") == "share" for o in s["overlays"]))
    for layer in ({"kind": "heatmap", "from": {"at": "start"}, "to": {"at": "end"}}, {"kind": "trail", "from_tick": 1}):
        other = copy.deepcopy(data)
        other["scenes"][data["scenes"].index(scene)]["overlays"].append(layer)
        with pytest.raises(ValidationError, match="not shown over the map data of one world"):
            ManifestV2.model_validate_json(json.dumps(other))
    for s in cut["scenes"]:
        chart = s.get("study", {}).get("chart", {})
        if "seeds" in chart:
            assert chart["kind"] in study.FILLS and not {"heatmap", "collapses", "trail"} & s.keys() and s["study"]["from"] == s["start"] and s["study"]["to"] == s["end"]


def test_the_two_shares_of_trips_are_two_beats(board):
    shares = of_kind(board, "share")
    assert [s["chart"]["measure"] for s in shares] == ["started_to_little", "changed_before_empty"] and all(len(s["chart"]["shares"]) == 2 for s in shares)


def test_a_world_named_beside_a_chart_of_many_islands_is_found(cut):
    scene = next(s for s in cut["scenes"] if s.get("study", {}).get("chart", {}).get("kind") == "medians")
    n = round((scene["start"] + 2) * cut["fps"])
    run_id = cut["worlds"][scene["world"]]["run_id"]

    class Stored:
        states = {}

    Stored.run_id = run_id
    text = f"{cut['worlds'][scene['world']]['label']} · {cut['worlds'][scene['world']]['policy_label']}"
    clean = {"frame": n, "run_id": run_id, "hud": {"boxes": {"notice": [0, 0, 1, 1]}, "seq": 0}}
    assert verify.check_world(Stored, cut, scene, clean) == []
    for change in ({"hud": clean["hud"] | {"world": text}}, {"hud": clean["hud"] | {"boxes": {"legend": [0, 0, 1, 1]}}}, {"heat": "123"}):
        assert any("something of one world" in p for p in verify.check_world(Stored, cut, scene, clean | change))


# --- the opening, the end and every new chart
def test_the_opening_never_shows_health_while_the_words_say_collapse(cut):
    for scene in [s for s in cut["scenes"] if s.get("vitals")]:
        for sound in scene.get("sounds", []):
            cue = next(c for c in cut["subtitles"] if scene["start"] <= c["from"] < scene["end"] and c["to"] > sound["at"])
            assert sound["at"] <= cue["from"] + 1 / cut["fps"]
    assert cut["scenes"][1]["start"] < 5  # the other world is there within a few seconds


def test_the_last_question_is_written_once(board):
    question = board["scenes"][-1]["narration"][-1]
    assert question["classification"] == "QUESTION" and "nobody knew" in question["en"] and "nobody knew" not in board["scenes"][-1]["on_screen_text"]["en"]


@pytest.mark.parametrize("kind", ["medians", "share", "newly", "totals", "table", "score"])
def test_every_text_and_mark_of_the_new_charts_is_compared(kind, cut):
    scene = next(s for s in cut["scenes"] if s.get("study", {}).get("chart", {}).get("kind") == kind)
    spec, chart = scene["study"], scene["study"]["chart"]
    keys = [chart["world"]] if kind == "score" else chart.get("worlds") or list(chart["policies"].values())
    colours = {k: study.COLOURS[list(cut["worlds"]).index(k)] for k in keys}

    def found(at: float, change=lambda s: None, shown_at=None):
        marks, texts = study._board(cut, chart, [(at if shown_at is None else shown_at) - r for r in spec["rows"]])
        shown = {"kind": kind, "texts": texts, "marks": marks, "colours": dict(colours)}
        change(shown)
        return study.check(cut, scene, {"frame": 0, "hud": {"study": shown}}, at)

    end = spec["to"] - 0.05
    assert found(spec["from"]) == found(end) == []
    assert any("the chart says" in p for p in found(spec["rows"][0] - 0.01, shown_at=end))  # a value before its words
    assert any("the chart says" in p for p in found(end, lambda s: s["texts"].append("World A")))
    assert any("the chart says" in p for p in found(end, lambda s: s["texts"].__setitem__(0, "This island")))
    assert any("is drawn at" in p for p in found(end, lambda s: s["marks"][0].__setitem__(2, s["marks"][0][2] + 5)))


def test_time_for_reading_is_never_taken_from_the_pauses():
    """A slower voice shortens the pauses between scenes, not the time a chart stands."""
    scenes = [{"narration": [{"sentence_id": "a"}]}, {"narration": [{"sentence_id": "b"}]}]
    assert cutting.pauses(scenes, {"a": 60.0, "b": 60.0}, 180.0 - 4.0) == 1.0
    assert cutting.pauses(scenes, {"a": 90.0, "b": 84.5}, 180.0 - 4.0) < 1.0


# --- With the recorded voice, which is faster than planned
def test_a_fast_voice_takes_no_reading_time_away(cut):
    spoken = record("artifacts/evidence/EP002-FINAL/production/cut.json")
    assert spoken["narration"] == "recorded" and spoken["seconds"] < cut["seconds"]
    before, after = ({(i["scene"], i["kind"]): i["fully_visible"] for i in reading.items(c)} for c in (cut, spoken))
    assert before.keys() == after.keys() and all(after[k] >= before[k] - 0.02 for k in before)
    assert reading.warnings(spoken) == []


def test_no_cue_outlasts_its_sentence(cut):
    spoken = record("artifacts/evidence/EP002-FINAL/production/cut.json")
    ends = {s["sentence_id"]: s["to"] for s in spoken["speech"]}
    for name in ("subtitles", "subtitles_vi"):
        cues = spoken[name]
        assert all(c["to"] <= ends[c["sentence_id"]] + 1e-9 for c in cues)
        assert all(a["to"] < b["from"] for a, b in zip(cues, cues[1:]))
