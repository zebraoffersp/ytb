"""What VS4.5 added to an episode of several runs: proofs about rules and groups of runs, charts of the experiment, subtitles of the translation."""
import copy
import json
import re
from collections import Counter
from pathlib import Path
from types import SimpleNamespace

import pytest

from cinema import cut as cutting, gate, study
from episode.loader import load
from story import trips, worlds
from story.proof import ProofError

ROOT = Path(__file__).resolve().parents[3]
EPISODE = ROOT / "production/episodes/EP002-one-rule"
RESULTS = json.loads((ROOT / "artifacts/evidence/EP002-EXPERIMENT/experiment_results.json").read_text(encoding="utf-8"))
stored_runs = pytest.mark.skipif(not (ROOT / "data/ep002/B-s2026.db").is_file(), reason="the stored runs are not in Git")


@pytest.fixture(scope="module")
def board():
    """The charts seeds, trips and sides are those of the first release candidate; the manifest may still name them."""
    return json.loads((EPISODE / "rc1/storyboard.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def book():
    return worlds.Book(load(EPISODE / "episode_manifest.json").script)


# --- proofs
@stored_runs
@pytest.mark.parametrize(("en", "vi", "kind", "checks", "reason"), [
    ("World A ignores the amount.", "World A bỏ qua lượng nước.", "INFERRED", [("ignores_stock", "b", 8638)], "with other amounts of water the choice is"),
    ("The rule of World A counts water.", "Luật của World A đếm nước.", "INFERRED", [("uses_stock", "a", 8655)], "the amounts of water make no difference"),
    ("World B counts others.", "World B tính người khác.", "INFERRED", [("uses_others", "b", 8638)], "the others make no difference"),
    ("World A and World B at one hour.", "World A và World B cùng giờ.", "OBSERVED", [("same_moment", "a", ("a", 78810), ("b", 78498))], "belong to the ticks [471, 480]"),
    ("World A and World B part.", "World A và World B tách ra.", "OBSERVED", [("first_apart", "a", "npc-083", ("a", 78810), ("b", 79474))], "for the first time at tick 50"),
    ("083 collapses at hour {h} in World A.", "083 gục ở giờ {h} trong World A.", "OBSERVED", [("collapse", "a", 78810, "npc-083"), ("hours", "a", "h", 52797, 78810)], "it needs the check hour_of_day"),
    ("083 collapses at tick {h} in World A.", "083 gục ở tick {h} trong World A.", "OBSERVED", [("collapse", "a", 78810, "npc-083"), ("hour_of_day", "a", "h", 78810)], "a tick is not told to viewers"),
    ("On these islands, the number of residents who collapse is {n}.", "Trên các hòn đảo, số cư dân gục là {n}.", "OBSERVED", [("median_affected", "a", "n", "study", "A")], "a median has to be called one"),
    ("On these islands, {n} percent of residents turn.", "Trên các hòn đảo, {n} phần trăm cư dân đổi.", "OBSERVED", [("share_of_trips", "a", "n", "trips", "B", "changed_before_empty")], "what is counted"),
    ("On these islands, less than one percent of trips change.", "Trên các hòn đảo, chưa tới một phần trăm số chuyến đổi.", "OBSERVED", [("share_under_one", "a", "trips", "B", "changed_before_empty")], "is not between zero and one"),
])  # fmt: skip
def test_what_the_rules_and_runs_do_not_show_is_refused(book, en, vi, kind, checks, reason):
    with pytest.raises(ProofError, match=re.escape(reason)):
        book.sentence("a", "S01-1", (en, vi, kind, checks), "083")


@stored_runs
def test_the_new_figures_equal_a_count_of_the_rows(book):
    rows = {(r["policy"], r["seed"]): set(r["affected"]) for r in RESULTS["runs"] if r["seed"] != 2026}
    seeds = sorted({s for _, s in rows})
    newly = sorted(len(rows["B", s] - rows["A", s]) for s in seeds)
    found = book.prove("a", [("median_newly", "a", "k", "study", "B", "A"), ("seeds_newly", "a", "m", "all", "study", "B", "A")]).slots
    assert found["k"][1] == (newly[5] + newly[6]) / 2 == 4 and (found["m"][1], found["all"][1]) == (sum(n > 0 for n in newly), 12) == (11, 12)
    counted = json.loads((ROOT / "artifacts/evidence/VS4.5/trips.json").read_text(encoding="utf-8"))["runs"]
    total = Counter()
    for r in counted:
        if r["policy"] == "B" and r["seed"] in seeds:
            total.update({k: r[k] for k in ("started", "changed_before_empty")})
    assert book.prove("a", [("share_of_trips", "a", "p", "trips", "B", "changed_before_empty")]).slots["p"][1] == round(100 * total["changed_before_empty"] / total["started"]) == 39


@stored_runs
def test_trips_are_counted_the_same_way_again():
    stored = next(r for r in json.loads((ROOT / "artifacts/evidence/VS4.5/trips.json").read_text(encoding="utf-8"))["runs"] if (r["policy"], r["seed"]) == ("B", 201))
    row = next(r for r in RESULTS["runs"] if (r["policy"], r["seed"]) == ("B", 201))
    again = trips.count((str(ROOT / "data/ep002" / Path(row["database"]).name), row["run_id"]))
    assert {k: again[k] for k in trips.COUNTS} == {k: stored[k] for k in trips.COUNTS}
    assert again["finished"] == again["took_water"] + again["refused"] + again["found_empty"] + again["changed_before_empty"] <= again["started"]


# --- charts
WORLDS = {"a": {}, "b": {}, "c": {}}


def charts(board) -> dict[str, dict]:
    return {s["chart"]["kind"]: s["chart"] for s in board["scenes"] if "chart" in s}


def fallen() -> dict:
    """Collapses as the two story worlds have them, from the stored measurement."""
    affected = {"a": RESULTS["story_world_policy_A"]["affected"], "b": next(r["affected"] for r in RESULTS["runs"] if (r["policy"], r["seed"]) == ("B", 2026))}
    return {k: SimpleNamespace(collapses=[(0, n, 0, False) for n in v], committed={0: {"people": [0] * 100}}) for k, v in affected.items()}


def test_charts_are_worked_out_again_from_the_experiment(board):
    def found(change=lambda c: None):
        other = copy.deepcopy(board)
        for s in other["scenes"]:
            if "chart" in s:
                change(s["chart"])
        cut = {"scenes": [{"scene": s["scene"]} | ({"study": {"chart": s["chart"]}} if "chart" in s else {}) for s in other["scenes"]]}
        return study.check_charts(cut, other, fallen())

    assert found() == [] and set(charts(board)) == {"seeds", "trips", "sides"}
    assert any("medians" in p for p in found(lambda c: c.get("medians") and c["medians"].__setitem__(0, 49.0)))
    assert any("rows" in p for p in found(lambda c: "rows" in c and c["rows"][3].__setitem__(1, 1)))
    assert any("only_second" in p for p in found(lambda c: "only_second" in c and c.update(only_second=3)))
    assert any("shares" in p for p in found(lambda c: "shares" in c and c["shares"]["changed_before_empty"].update(B=12.0)))
    assert any("is not the file" in p for p in found(lambda c: "sha256" in c and c.update(sha256="0" * 64)))
    assert study.check_charts({"scenes": [{"scene": 1, "study": {"chart": None}}]}, {"scenes": [{"chart": {"kind": "sides"}}]}, {})


def frame(chart: dict, since: list[float]) -> dict:
    marks, values = study._marks(chart, since)
    keys = chart["worlds"] if chart["kind"] == "sides" else chart["policies"].values()
    return {"frame": 0, "hud": {"study": {"kind": chart["kind"], "texts": values, "marks": marks, "colours": {k: study.COLOURS["abc".index(k)] for k in keys}}}}


@pytest.mark.parametrize("kind", ["seeds", "trips", "sides"])
def test_every_mark_of_a_chart_has_its_place_and_its_time(kind, board):
    chart = charts(board)[kind]
    scene = {"study": {"from": 0.0, "to": 20.0, "rows": [1.0, 3.0, 5.0][: 3 if kind == "seeds" else 2], "chart": chart}}

    def found(at: float, change=lambda s: None, shown_at=None):
        shown = frame(chart, [(at if shown_at is None else shown_at) - r for r in scene["study"]["rows"]])
        change(shown["hud"]["study"])
        return study.check({"worlds": WORLDS}, scene, shown, at)

    for at in (0.5, 2.0, 4.0, 12.0):
        assert found(at) == []
    assert any("than have been spoken" in p for p in found(2.0, shown_at=12.0))  # a value before its words
    assert any("than have been spoken" in p for p in found(12.0, shown_at=2.0))
    assert any("is drawn at" in p for p in found(12.0, lambda s: s["marks"][0].__setitem__(2, s["marks"][0][2] + 5)))
    assert any("another colour" in p for p in found(12.0, lambda s: s["colours"].update(a=study.COLOURS[2])))
    assert any("does not say" in p for p in found(12.0, lambda s: s["texts"].pop(0)))
    assert study.check({"worlds": WORLDS}, scene, {"frame": 0, "hud": {}}, 2.0) and study.check({"worlds": WORLDS}, {}, frame(chart, [1.0] * 3), 2.0)


# --- subtitles of the translation
def test_translated_subtitles_stay_inside_the_spoken_sentence(board):
    subtitles, speech, now = [], [], 0.0
    for s in (x for scene in board["scenes"] for x in scene["narration"]):
        length = len(s["en"].split()) / 2.4
        speech.append({"sentence_id": s["sentence_id"], "from": now, "to": now + length})
        subtitles += cutting.translated_cues(s, now, length)
        now += length + 0.5
    cut = {"speech": speech, "subtitles_vi": subtitles}
    text = cutting.srt(cut, "subtitles_vi")
    assert gate.translation(cut, board, text) == []
    assert gate.translation(cut, board, text.replace("World A", "World B", 1)) == ["the Vietnamese SRT text is not that of the cut"]
    late = cut | {"speech": [s | {"to": s["to"] - 1} for s in speech]}
    assert any("outside its sentence" in p for p in gate.translation(late, board, text))
    other = copy.deepcopy(board)
    other["scenes"][0]["narration"][0]["vi"] += " Và nữa."
    assert any("differ from the translation" in p for p in gate.translation(cut, other, text))
