"""Replay bundle, cut, displayed-state checks, voice adapter and FFmpeg steps (VS3). The stored test run uses seed 100."""
import copy
import json
import subprocess
from pathlib import Path

import pytest

from app.persistence.store import RunStore
from app.services.simulation import IntegrityError, Session
from cinema import bundle as bundling, compose, cut as cutting, gate, shots_083, shots_083_polish, shots_083_v2, sound, verify, voice
from story.proof import ProofError

ROOT = Path(__file__).resolve().parents[3]
TICKS = 192


@pytest.fixture(scope="module")
def stored(tmp_path_factory):
    raw = json.loads((ROOT / "spec/config.default.json").read_text(encoding="utf-8"))
    path = tmp_path_factory.mktemp("vs3") / "run.db"
    with RunStore(path, writable=True) as store:
        session = Session.create(store, raw | {"population": 30, "seed": 100, "scenario_version": "island-scarcity-v1"})
        session.advance(TICKS)
        run_id = session.run_id
    before = bundling.sha256(path)
    bundle = bundling.export(path, run_id)
    assert bundling.sha256(path) == before
    return path, run_id, bundle


@pytest.fixture(scope="module")
def truth(stored):
    path, run_id, bundle = stored
    return verify.Truth(path, run_id, {a["seq"] for t in bundle["ticks"][100:104] for a in t["actions"]})


@pytest.fixture
def storyboard():
    return json.loads((ROOT / "artifacts/evidence/VS2/story/storyboard.json").read_text(encoding="utf-8"))


def drawn(truth, bundle):
    """What a faultless renderer reports for every tick."""
    return [
        {"time": tick, "people": [[p[0], p[1], int(p[2] == 0)] for p in state["people"]],
         "levels": [[i, verify.level(t, state["stock"][i], bundle["cap"][i])] for i, t in enumerate(truth.terrain) if t in verify.TERRAIN_WITH_LEVEL]}
        for tick, state in sorted(truth.committed.items())
    ]  # fmt: skip


def test_bundle_holds_every_change_and_repeats_exactly(stored, truth):
    path, run_id, bundle = stored
    assert bundling.export(path, run_id) == bundle
    stock, people = list(bundle["stock"]), [n["start"] + n["needs"][:3] for n in bundle["npcs"]]
    for tick in bundle["ticks"]:
        for _, tile, after in tick["regen"]:
            stock[tile] = after
        for i, needs in enumerate(tick["needs"]["values"]):
            if needs:
                people[i][2:] = needs[:3]
        for a in tick["actions"]:
            if a["ok"]:
                people[a["npc"]] = [*a["position"], *a["needs"][:3]]
            for where, tile, _, delta in a["moved"]:
                stock[tile] += delta if where == "tile" else 0
        real = truth.committed[tick["tick"]]
        assert people == [list(p[:5]) for p in real["people"]] and stock == real["stock"]


def test_a_changed_database_is_refused(stored, tmp_path):
    path, run_id, _ = stored
    damaged = tmp_path / "damaged.db"
    with RunStore(path) as store:
        store.backup(damaged)
    import sqlite3

    with sqlite3.connect(damaged) as db:
        db.execute("DROP TRIGGER IF EXISTS events_no_update")
        for (name,) in db.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall():
            db.execute(f"DROP TRIGGER {name}")
        db.execute("UPDATE events SET payload_json=replace(payload_json,'\"health\":100','\"health\":99') WHERE seq=(SELECT min(seq) FROM events WHERE kind='metabolism_changed')")
    db.close()
    with pytest.raises((IntegrityError, ValueError)):
        bundling.export(damaged, run_id)


def test_display_time_keeps_the_order_of_events(stored):
    _, _, bundle = stored
    clock = bundling.Clock(bundle)
    seqs = sorted(clock.times)
    assert all(clock.times[a] <= clock.times[b] for a, b in zip(seqs, seqs[1:]))
    for tick in bundle["ticks"]:
        assert all(tick["tick"] - 1 < clock.times[a["seq"]] < tick["tick"] for a in tick["actions"])


def test_displayed_states_are_compared_with_the_database(stored, truth):
    _, _, bundle = stored
    states = drawn(truth, bundle)
    assert verify.check_states(truth, bundle, states) == []

    def moved(s):
        s[50]["people"][3][0] += 1

    def posture(s):
        s[191]["people"][7][2] ^= 1

    def stock(s):
        s[20]["levels"][5][1] += 1

    def missing(s):
        del s[9]

    for damage in (moved, posture, stock, missing):
        wrong = copy.deepcopy(states)
        damage(wrong)
        assert verify.check_states(truth, bundle, wrong), damage.__name__


def test_a_sign_of_an_action_needs_its_stored_event(stored, truth):
    """Dust, drops and rings: right resident, right hour, right kind, not before the event and not long after it."""
    _, _, bundle = stored
    clock, tick = bundling.Clock(bundle), bundle["ticks"][100]
    shown = {kind: next(a for t in bundle["ticks"] for a in t["actions"] if a["type"] == kind.upper() and a["ok"]) for kind in ("gather", "drink", "eat")}
    for kind, a in shown.items():
        at, hour = clock.times[a["seq"]], next(t["tick"] for t in bundle["ticks"] if a in t["actions"])

        def found(signs, time=min(at + 0.01, hour), seq=a["seq"]):
            return verify.check_signs(truth, {"frame": 0, "signs": signs}, time, seq, hour)

        right = [kind, a["seq"], a["npc"]]
        assert found([right]) == [] == found([])
        other = (a["npc"] + 1) % 30
        assert found([[kind, a["seq"], other]]) and found([[kind, a["seq"] + 1, a["npc"]]]) and found([["trade", a["seq"], a["npc"]]])
        assert found([["eat" if kind != "eat" else "drink", a["seq"], a["npc"]]])
        assert found([right], time=at - 0.01, seq=a["seq"] - 1) and found([right], time=at + 0.31)
    walk = next(a for a in tick["actions"] if a["type"] == "MOVE" and a["ok"])
    still = next(a for a in tick["actions"] if a["type"] != "MOVE")
    assert verify.check_signs(truth, {"frame": 0, "signs": [["walk", walk["seq"], walk["npc"]]]}, 100.5, 0, 101) == []
    assert verify.check_signs(truth, {"frame": 0, "signs": [["walk", still["seq"], still["npc"]]]}, 100.5, 0, 101)
    assert verify.check_signs(truth, {"frame": 0, "signs": [["walk", walk["seq"], walk["npc"]]]}, 99.5, 0, 100)


def test_displayed_frame_is_compared_with_the_database(stored, truth):
    _, _, bundle = stored
    tick = bundle["ticks"][100]
    action = next(a for a in tick["actions"] if a["type"] == "MOVE" and a["ok"] and truth.committed[101]["people"][a["npc"]][2] > 0)
    time, hero = bundling.Clock(bundle).after(action["seq"]), action["npc"]
    x, y, health, hunger, thirst, water, food = truth.states[action["seq"]]["people"][hero]
    spring = next(i for i, t in enumerate(truth.terrain) if t == "spring")
    scene = {"scene": 1, "start": 0, "end": 1, "time": [[0, time], [1, time]], "springs": [{"tile": [spring % 64, spring // 64], "label": "Spring", "from": 0, "to": 1}],
             "chip": {"text": "x", "from": 0, "to": 1}, "water_left": None}  # fmt: skip
    cut = {"hero": f"npc-{hero:03d}", "fps": 30, "frames": 1, "scenes": [scene], "subtitles": [{"from": 0, "to": 1, "lines": ["Line"]}]}
    board = {"scenes": [{"on_screen_text": {"en": f"Health {health}"}}]}
    good = {"frame": 0, "time": time, "hero": [x, y, 0], "hud": {
        "seq": action["seq"], "day": "Day 5", "hour": "Hour 4", "name": f"Resident {hero:03d}", "carried": f"Carries: water {water}, food {food}", "bars": [health, hunger, thirst],
        "widths": {"health": 2 * health, "hunger": 2 * hunger, "thirst": 2 * thirst}, "labels": {str(spring): f"Spring: {truth.states[action['seq']]['stock'][spring]}"},
        "chip": f"Health {health}", "subtitle": ["Line"], "stats": None, "disclosure": "COMPUTER SIMULATION"}}  # fmt: skip
    assert verify.check_frames(truth, cut, board, [good]) == []
    changes = {"bars": [health, hunger, thirst + 1], "day": "Day 6", "hour": "Hour 5", "carried": "Carries: water 9, food 9", "labels": {str(spring): "Spring: 99"}, "chip": "Health 1",
               "subtitle": None, "disclosure": False, "stats": ["1", "", "1", ""], "seq": tick["actions"][0]["seq"] if tick["actions"][0] is not action else tick["last_seq"]}  # fmt: skip
    for key, value in changes.items():
        assert verify.check_frames(truth, cut, board, [good | {"hud": good["hud"] | {key: value}}]), key
    assert verify.check_frames(truth, cut, board, [good | {"hero": [x + 2, y, 0]}])
    assert verify.check_frames(truth, cut, board, [good | {"time": time - 0.1}])
    assert verify.check_frames(truth, cut, board, [])


def test_added_layers_are_compared_with_the_database(stored, truth):
    """Pilot V2: every layer must show stored values, and must be there exactly when the cut asks for it."""
    tick, hero = 102, 5
    seq, state = truth.committed[tick]["seq"], truth.committed[tick]
    springs = [i for i, t in enumerate(truth.terrain) if t == "spring"]
    tile, stock = springs[0], state["stock"]
    assert truth.caps[tile] == 10
    place = (springs[0] % 64, springs[0] // 64)
    route = []
    for t in range(90, tick + 1):
        x, y = truth.committed[t]["people"][hero][:2]
        route += [y * 64 + x] if not route or route[-1] != y * 64 + x else []
    truth.collapses[:] = [(1, "npc-001", 70, True), (2, "npc-001", 71, False), (3, "npc-002", 72, True), (seq + 1, "npc-003", 73, True)]
    span = {"from": 0, "to": 9}
    scene = {"springs": [{"tile": list(place), "label": "Spring", "gauge": True} | span], "heatmap": span, "trail": 90, "focus": span,
             "collapses": span | {"stocked_from": 0.5}, "panel": span | {"kind": "collapses", "second_from": 0.5}}  # fmt: skip
    good = {"frame": 30, "zoom": 2, "hero_on_screen": [500, 400], "focus": [500, 372], "trail": route, "fallen": [[70, 1], [71, 0], [72, 1]],
            "heat": "".join("0" if not stock[i] else str(1 + (4 * stock[i] - 1) // truth.caps[i]) for i in springs),
            "hud": {"seq": seq, "gauges": {str(tile): 160 * stock[tile] / truth.caps[tile]}, "panel": ["3", "collapses so far", "2", "different residents", "2", "on a tile that held food or water"],
                    "legend": ["Water per spring", "empty", "1–2 units", "3–5 units", "6–7 units", "8–10 units"]}}  # fmt: skip

    def found(frame, scene=scene, seconds=1.0):
        return verify.check_layers(truth, scene, frame, seconds, tick, hero, stock)

    assert found(good) == []
    wrong = {"heat": good["heat"][:-1] + "9", "trail": [*route, 1], "focus": [560, 372], "fallen": [[70, 1], [71, 1], [72, 1]]}
    for key, value in wrong.items():
        assert found(good | {key: value}), key
        assert found({k: v for k, v in good.items() if k != key}), f"{key} missing"
    for key, value in {"gauges": {str(tile): 1.0}, "panel": ["4", *good["hud"]["panel"][1:]], "legend": ["Water per spring"]}.items():
        assert found(good | {"hud": good["hud"] | {key: value}}), key
    assert len(found(good, {"springs": []})) == 7  # nothing was asked for, so all seven are too much
    assert found(good, seconds=0.2)  # the tile colours came too early
    full = f"{sum(stock[i] == truth.caps[i] for i in springs)} of {len(springs)}"
    counts = ["2", "residents collapsed", "3", "collapses in all", "2", "with food or water beneath"]
    for panel, texts in (
        ({"kind": "totals", "rows": [0.1, 0.9, 1.0]}, counts),
        ({"kind": "totals", "rows": [0.1, 0.9, 1.1]}, counts[:4]),  # the third number has not been spoken yet
        ({"kind": "springs"}, [f"{sum(stock[i] for i in springs):,}", "units of water in the springs", full, "springs are full"]),
        ({"kind": "compare", "tick": 100, "tiles": [list(place)], "second_from": 0}, [f"{stock[tile]} of {truth.caps[tile]} units", f"{_walk(truth, truth.committed[100]['people'][hero][:2], tile)} steps away · the rule picks this one"]),
    ):
        frame = {"frame": 30, "hud": {"seq": seq, "panel": texts}}
        assert found(frame, {"springs": [], "panel": span | panel}) == []
        assert found(frame | {"hud": {"seq": seq, "panel": ["1", *texts[1:]]}}, {"springs": [], "panel": span | panel})


def _walk(truth, start, tile):
    """Breadth-first search with a queue, written apart from the checker."""
    queue, seen = [(start, 0)], {start}
    for (x, y), steps in queue:
        if y * 64 + x == tile:
            return steps
        for a, b in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= a < 64 and 0 <= b < 64 and truth.terrain[b * 64 + a] != "water" and (a, b) not in seen:
                seen.add((a, b))
                queue.append(((a, b), steps + 1))


def test_the_second_pilot_has_staging_for_every_scene_and_leaves_the_first_alone():
    board = json.loads((ROOT / "artifacts/evidence/EP001-FINAL/story/storyboard.json").read_text(encoding="utf-8"))
    assert len(board["scenes"]) == len(shots_083_v2.SCENES) and shots_083_v2.THUMBNAIL is shots_083.THUMBNAIL
    added = {"heatmap", "trail", "focus", "collapses", "panel", "sounds", "quiet"}
    assert not hasattr(shots_083, "HUD")
    assert not any(added & scene.keys() for scene in shots_083.SCENES)
    assert added == set().union(*(added & scene.keys() for scene in shots_083_v2.SCENES))


def test_a_moment_can_be_the_spoken_word():
    sentence = {"sentence_id": "S1", "en": "Resident 083 has two units, not three."}
    text = cutting.spoken(sentence["en"])
    letters = [i * 0.1 for i in range(len(text))]
    assert cutting.word_at(sentence, "two", 5.0, 9.0, letters) == pytest.approx(5 + text.index("two") * 0.1)
    assert cutting.word_at(sentence, "two", 5.0, 9.0, None) == pytest.approx(5 + 9 * text.index("two") / len(text))
    for words in ("four", "t"):  # absent, and there more than once
        with pytest.raises(ProofError):
            cutting.word_at(sentence, words, 5.0, 9.0, letters)


def test_the_polished_staging_keeps_script_events_and_sounds_of_the_baseline():
    assert len(shots_083_polish.SCENES) == len(shots_083_v2.SCENES) and shots_083_polish.THUMBNAIL is shots_083.THUMBNAIL
    assert (shots_083_v2.HUD, shots_083_polish.HUD) == ("large", "contextual") and not hasattr(shots_083_v2, "OUTRO")
    for new, old in zip(shots_083_polish.SCENES, shots_083_v2.SCENES, strict=True):
        assert (new.get("sounds"), new.get("gift"), new["names"]) == (old.get("sounds"), old.get("gift"), old["names"])
        assert "show" in new and not {"show", "status", "vitals", "names_from", "names_to", "name_below"} & old.keys()
    assert "chip" not in shots_083_polish.SCENES[0]  # its text repeated the permanent notice


def test_the_contextual_hud_shows_what_was_asked_for_and_nothing_covers_anything():
    scene = {"names": ["npc-083", "npc-030"], "names_from": {"npc-030": 2}, "show": ["clock", "status"], "status": ["health"], "vitals": {"from": 5, "to": 6}}
    cut = {"hero": "npc-083", "outro": {"from": 8, "to": 9, "texts": ["A", "B"]}}
    boxes = {"notice": [0, 0, 100, 40], "clock": [200, 0, 300, 40], "tag npc-083": [0, 100, 50, 130], "tag npc-030": [51, 100, 99, 130]}
    good = {"frame": 1, "hud": {"parts": ["clock", "status"], "needs": ["health"], "boxes": boxes}}

    def found(changes=None, seconds=3.0):
        return verify.check_contextual(cut, scene, good | {"hud": good["hud"] | (changes or {})}, seconds, 7)

    assert found() == []
    assert found(seconds=1.0)  # 030 is named too early
    without = {k: v for k, v in boxes.items() if k != "tag npc-083"}
    assert found({"vital": "083 health: 7", "boxes": without}, 5.5) == []
    assert found({"vital": "083 health: 8", "boxes": without}, 5.5)
    closing = {"parts": [], "outro": ["A", "B"], "boxes": {"notice": boxes["notice"]}}
    assert found(closing, 8.5) == [] and found(closing, 7.5) and found(closing | {"boxes": {}}, 8.5)
    for wrong in ({"parts": ["clock"]}, {"needs": []}, {"outro": ["A", "B"]}, {"vital": "083 health: 7"}, {"boxes": boxes | {"tag npc-030": [40, 110, 90, 140]}}):
        assert found(wrong), wrong


def test_sounds_need_a_stored_event_at_the_right_moment(tmp_path, truth):
    kind, seq, _ = next(h for h in sorted(truth.heard, key=lambda h: h[1]) if h[0] == "drain")
    cut = {"hero": "npc-083", "fps": 30, "seconds": 4.0, "scenes": [{"start": 0, "end": 4, "sounds": [{"kind": kind, "seq": seq, "at": 1.0}], "quiet": {"from": 2.5, "to": 3.5}}]}
    frames = [{"frame": i, "hud": {"seq": seq if i >= 30 else seq - 1}} for i in range(120)]
    bed = sound.bed(cut, compose.ambience(4.0, tmp_path), tmp_path)
    levels = compose.levels(tmp_path / "effects.wav")
    assert verify.check_sounds(truth, cut, frames, levels) == []

    def changed(**new):
        return cut | {"scenes": [cut["scenes"][0] | {"sounds": [cut["scenes"][0]["sounds"][0] | new]}]}

    assert verify.check_sounds(truth, changed(kind="gift"), frames, levels)
    assert verify.check_sounds(truth, changed(seq=seq + 1), frames, levels)
    assert verify.check_sounds(truth, changed(at=0.5), frames, levels)
    assert verify.check_sounds(truth, cut | {"scenes": [{"start": 0, "end": 4}]}, frames, levels)  # a sound that belongs to nothing
    assert verify.check_sounds(truth, cut, frames, [-90.0] * len(levels))
    plain, heard = compose.levels(tmp_path / "ambience.wav"), compose.levels(bed)
    assert gate._mean(plain[270:330]) - gate._mean(heard[270:330]) == pytest.approx(12, abs=1)
    assert gate._mean(plain[20:90]) == pytest.approx(gate._mean(heard[20:90]), abs=0.2)
    assert compose.loudness(bed)["true_peak_dbfs"] < -6


def test_voice_is_made_only_for_the_locked_script(tmp_path):
    final = ROOT / "artifacts/evidence/EP001-FINAL/story/storyboard.json"
    assert voice.lock_blockers(PILOT, final) == []
    assert voice.lock_blockers(PILOT, ROOT / "artifacts/evidence/VS2/story/storyboard.json") == ["the storyboard is not the locked script"]
    changed = tmp_path / "storyboard.json"
    changed.write_text(final.read_text(encoding="utf-8").replace("drink it?", "have it?"), encoding="utf-8")
    assert voice.lock_blockers(PILOT, changed)
    assert voice.lock_blockers(PILOT, final, tmp_path) == ["the script is not locked"]


def test_the_visible_event_is_worked_out_from_the_database(stored, truth):
    clock = bundling.Clock(stored[2])
    for tick in stored[2]["ticks"][100:104]:
        for a, b in zip(tick["actions"], tick["actions"][1:]):
            assert truth.seq_at(clock.times[a["seq"]]) == a["seq"]  # a frame exactly on the event
            assert truth.seq_at(clock.after(a["seq"])) == a["seq"] == truth.seq_at(clock.times[b["seq"]] - 1e-6)
        assert truth.seq_at(tick["tick"]) == tick["last_seq"] == truth.seq_at(tick["tick"] + 0.01)
        assert truth.seq_at(tick["tick"] - 0.5) == tick["needs"]["seq"]


def test_approved_text_is_kept_and_wrapped(storyboard):
    for scene in storyboard["scenes"]:
        for sentence in scene["narration"]:
            cues = cutting.cues(sentence, 10.0, 4.0)
            assert " ".join(line for c in cues for line in c["lines"]) == sentence["en"]
            assert all(len(c["lines"]) <= 2 and max(map(len, c["lines"])) <= cutting.LINE for c in cues)
            assert cues[0]["from"] == 10.0 and cues[-1]["to"] < 14.0
    cut = {"subtitles": cutting.cues(storyboard["scenes"][10]["narration"][1], 61.5, 9.0)}
    parsed = cutting.parse_srt(cutting.srt(cut))
    assert [c["lines"] for c in parsed] == [c["lines"] for c in cut["subtitles"]]
    assert all(abs(a["from"] - b["from"]) <= 0.0005 for a, b in zip(parsed, cut["subtitles"]))


def test_pauses_shrink_for_a_slow_voice_but_not_away():
    scenes = [{"narration": [{}, {}, {}]}] * 11  # 16.5 s of pauses
    assert cutting.pauses(scenes, {"a": 90.0}) == 1.0
    assert cutting.pauses(scenes, {"a": 107.0}) == pytest.approx(12.5 / 16.5)
    assert cutting.pauses(scenes, {"a": 118.0}) == cutting.LEAST_PAUSE


def test_changed_words_fail_the_gate(storyboard):
    speech, subtitles, now = [], [], 0.0
    for scene in storyboard["scenes"]:
        for s in scene["narration"]:
            length = cutting.estimated([{"narration": [s]}])[s["sentence_id"]]
            speech.append({"sentence_id": s["sentence_id"], "from": now, "to": now + length})
            subtitles += cutting.cues(s, now, length)
            now += length
    cut = {"speech": speech, "subtitles": subtitles}
    assert gate.text_checks(cut, storyboard, cutting.srt(cut)) == ([], [])
    wrong = copy.deepcopy(cut)
    wrong["subtitles"][0]["lines"] = ["Resident 083 is sad."]
    narration, subtitle = gate.text_checks(wrong, storyboard, cutting.srt(cut))
    assert narration and subtitle


def test_staging_cannot_run_backwards_or_show_another_run(storyboard, stored):
    with pytest.raises(ProofError):
        cutting.build(storyboard, stored[2], shots_083)  # the test run is not the run of the storyboard
    assert cutting._when([[0, 10], [2, 14]], 12) == 1
    with pytest.raises(ProofError):
        cutting._when([[0, 10], [2, 14]], 15)


PILOT = json.loads((ROOT / "spec/voice.pilot.json").read_text(encoding="utf-8"))
ACCOUNT = {"tier": "starter", "status": "active", "character_count": 0, "character_limit": 30000}
STOCK = {"voice_id": "v", "name": "Test", "category": "professional", "labels": {"accent": "american"}, "rate": None, "fiat_rate": None}


def test_voice_is_blocked_until_everything_is_set(storyboard, tmp_path, monkeypatch):
    default = json.loads((ROOT / "spec/voice.default.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(voice, "urlopen", lambda *a, **k: pytest.fail("a request was sent"))
    texts = voice.lines(storyboard)
    needed = sum(map(len, texts.values()))
    assert len(texts) == 28 and "zero eight three" in texts["S01-1"] and "083" not in " ".join(texts.values())
    assert len(voice.blockers(default, needed, {})) == 6
    key = {"GENESIS_TTS_API_KEY": "k"}
    ready = PILOT | {"voice": "v"}
    assert voice.blockers(PILOT | {"voice": None}, needed, key) == ["no voice is chosen"] and voice.blockers(ready, needed, key) == []
    assert voice.blockers(ready | {"budget": {"max_characters": needed - 1}}, needed, key)
    assert voice.blockers(ready | {"voice_settings": {"speed": 1.2}}, needed, key)
    monkeypatch.delenv("GENESIS_TTS_API_KEY", raising=False)
    for step in (["--check"], ["--account"], ["--sample"], ["--out", str(tmp_path / "x")]):
        arguments = ["voice", "--settings", str(ROOT / "spec/voice.pilot.json"), "--storyboard", str(ROOT / "artifacts/evidence/VS2/story/storyboard.json"), "--store", str(tmp_path / "s"), *step]
        monkeypatch.setattr("sys.argv", arguments)
        assert voice.main() == 2
    assert not (tmp_path / "x").exists() and not (tmp_path / "s").exists()


def test_provider_errors_do_not_reveal_the_key(monkeypatch):
    import io
    import urllib.error

    def refuse(request, timeout):
        assert request.get_header("Xi-api-key") == "secret-key"
        raise urllib.error.HTTPError(request.full_url, 401, "bad key secret-key", {}, io.BytesIO(b"secret-key"))

    monkeypatch.setattr(voice, "urlopen", refuse)
    with pytest.raises(voice.VoiceError) as error:
        voice.ElevenLabs(PILOT | {"voice": "v"}, "secret-key").synthesize("Hello.", [])
    assert "secret" not in str(error.value)
    with pytest.raises(voice.VoiceBlocked):
        voice.ElevenLabs(PILOT | {"voice": "v", "base_url": "http://example.test"}, "secret-key").synthesize("Hello.", [])


def test_only_the_sentence_and_its_settings_are_sent(monkeypatch):
    import base64
    import contextlib
    import types

    sent = []

    def answer(request, timeout):
        sent.append((request.full_url, json.loads(request.data)))
        reply = {"audio_base64": base64.b64encode(b"sound").decode(), "alignment": {"characters": ["H", "i"], "character_start_times_seconds": [0.0, 0.1]}}
        return contextlib.nullcontext(types.SimpleNamespace(read=lambda: json.dumps(reply).encode(), headers={"Request-Id": "r1", "Character-Cost": "2"}))

    monkeypatch.setattr(voice, "urlopen", answer)
    speech = voice.ElevenLabs(PILOT | {"voice": "v"}, "secret-key").synthesize("Hi", ["a", "b", "c", "d"])
    assert speech == voice.Speech(b"sound", "r1", "2", [0.0, 0.1])
    (url, body), = sent
    assert url == "https://api.elevenlabs.io/v1/text-to-speech/v/with-timestamps?output_format=mp3_44100_128" and "secret" not in json.dumps(body)
    assert body == {"text": "Hi", "model_id": "eleven_multilingual_v2", "voice_settings": PILOT["voice_settings"], "seed": 2026, "previous_request_ids": ["b", "c", "d"]}


def test_a_library_voice_is_found_by_its_exact_id(monkeypatch):
    import contextlib
    import types

    entries = [{"voice_id": "other", "name": "v"}, {"voice_id": "v", "name": "Test", "category": "high_quality", "accent": "american", "rate": 1.0, "fiat_rate": None}]
    monkeypatch.setattr(voice, "urlopen", lambda request, timeout: contextlib.nullcontext(types.SimpleNamespace(read=lambda: json.dumps({"voices": entries}).encode(), headers={})))
    found = voice.ElevenLabs(PILOT, "secret-key").library_voice("v")
    assert found["name"] == "Test" and voice.account_blockers(ACCOUNT, found, 1396, "commercial") == []
    entries[1]["rate"] = 2.0
    assert voice.account_blockers(ACCOUNT, voice.ElevenLabs(PILOT, "secret-key").library_voice("v"), 1396, "commercial")
    entries.pop()
    assert voice.ElevenLabs(PILOT, "secret-key").library_voice("v") is None


def test_licence_quota_and_voice_are_checked_before_recording():
    assert voice.account_blockers(ACCOUNT, STOCK, 1396, "commercial") == []
    for change in ({"tier": "free"}, {"tier": None}, {"status": "trialing"}, {"status": "past_due"}, {"status": None}, {"character_count": 29000}, {"character_limit": None}):
        assert voice.account_blockers(ACCOUNT | change, STOCK, 1396, "commercial"), change
    for change in ({"category": "premade"}, {"category": "cloned"}, {"category": "famous"}, {"category": "generated"}, {"labels": {"accent": "british"}}, {"labels": None}, {"rate": 2.0}, {"fiat_rate": 0.2}):
        assert voice.account_blockers(ACCOUNT, STOCK | change, 1396, "commercial"), change
    assert voice.account_blockers(ACCOUNT, None, 1396, "commercial")


class Tone:
    """Test provider: a tone with silence around it, 0.05 s per character. Not speech."""

    def __init__(self, broken: int = 0):
        self.calls, self.broken = [], broken

    def synthesize(self, text: str, previous: list[str]) -> voice.Speech:
        self.calls.append((text, list(previous)))
        if len(self.calls) == self.broken:
            raise voice.VoiceError("the provider answered HTTP 500")
        tone = f"sine=frequency=220:duration={0.05 * len(text)},adelay=300,apad=pad_dur=0.4"
        audio = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", tone, "-f", "wav", "-"], capture_output=True, check=True).stdout
        return voice.Speech(audio, f"r{len(self.calls)}", str(len(text)), [0.3 + 0.05 * i for i in range(len(text))])


def budget(characters: int, usd: float = 0.5) -> dict:
    return PILOT | {"voice": "v", "budget": {"max_characters": characters, "max_cost_usd": usd, "usd_per_1000_characters": 0.1}}


def test_every_request_counts_and_stored_audio_is_used_again(tmp_path):
    texts = {"A": "x" * 20, "B": "y" * 30, "C": "z" * 10}
    failing = Tone(broken=2)
    with pytest.raises(voice.VoiceError):
        voice.fetch(texts, failing, budget(100), tmp_path)
    ledger = voice.Ledger(tmp_path / "ledger.jsonl", budget(100)["budget"])
    assert ledger.characters() == 50 and not (tmp_path / "recording.lock").exists()  # the failed request counts too
    with pytest.raises(voice.VoiceBlocked):  # B and C need 40 more
        voice.fetch(texts, Tone(), budget(89), tmp_path)
    with pytest.raises(voice.VoiceBlocked):
        voice.fetch(texts, Tone(), budget(1000, usd=0.0089), tmp_path)
    assert ledger.characters() == 50
    second = Tone()
    voice.fetch(texts, second, budget(90), tmp_path)
    assert second.calls == [(texts["B"], ["r1"]), (texts["C"], ["r1", "r1"])] and ledger.characters() == 90
    again = Tone()
    found = voice.fetch(texts, again, budget(90), tmp_path)
    assert again.calls == [] and ledger.characters() == 90
    (tmp_path / found["A"]["file"]).write_bytes(b"other")
    with pytest.raises(voice.VoiceError):
        voice.fetch(texts, again, budget(90), tmp_path)
    (tmp_path / "recording.lock").touch()
    with pytest.raises(voice.VoiceBlocked):
        voice.fetch(texts, again, budget(90), tmp_path)


def test_one_sentence_can_be_recorded_again_with_its_own_seed(tmp_path):
    texts, provider = {"A": "x" * 20, "B": "y" * 30}, Tone()
    provider.settings = first = budget(100)
    before = voice.fetch(texts, provider, first, tmp_path)
    after = voice.fetch(texts, provider, first | {"seeds": {"B": 7}}, tmp_path)
    assert [c[0] for c in provider.calls] == [texts["A"], texts["B"], texts["B"]] and provider.settings is first
    assert after["A"] == before["A"] and after["B"]["file"] != before["B"]["file"] and after["B"]["text"] == texts["B"]
    assert voice.Ledger(tmp_path / "ledger.jsonl", first["budget"]).characters() == 80
    with pytest.raises(voice.VoiceBlocked):  # new recordings count against the same budget
        voice.fetch(texts, provider, first | {"seeds": {"B": 8}}, tmp_path)


def test_recorded_sentences_are_measured_placed_and_heard_above_the_ambience(tmp_path):
    texts = {"A": "x" * 40, "B": "y" * 60}
    sentences = voice.prepare(voice.fetch(texts, Tone(), budget(100), tmp_path / "s"), tmp_path / "s", tmp_path / "v")
    assert sentences["A"]["seconds"] == pytest.approx(2.1, abs=0.05) and sentences["B"]["seconds"] == pytest.approx(3.1, abs=0.05)
    assert sentences["A"]["starts"][0] == pytest.approx(0.03, abs=0.015) and sentences["A"]["full_scale_samples"] == 0
    a, b = sentences["A"]["seconds"], sentences["B"]["seconds"]
    cut = {"seconds": 10.0, "speech": [{"sentence_id": "A", "from": 1.0, "to": 1.0 + a}, {"sentence_id": "B", "from": 5.0, "to": 5.0 + b}]}
    track, bed = compose.narration(cut, tmp_path / "v", tmp_path), compose.ambience(10.0, tmp_path)
    ducked = compose.duck(bed, track, tmp_path)
    assert voice.seconds_of(track) == pytest.approx(10.0, abs=0.02)
    level = compose.loudness(track)
    assert level["true_peak_dbfs"] <= -1.0 and level["integrated_lufs"] == pytest.approx(-16, abs=1)
    heard = [compose.levels(p) for p in (track, bed, ducked)]
    faults, timing, numbers = gate.speech(cut, {"sentences": sentences}, *heard, level)
    assert faults == timing == [] and numbers["ambience_lowered_db"] >= 6
    late = copy.deepcopy(cut)
    late["speech"][1]["from"] += 0.5
    late["speech"][1]["to"] += 0.5
    assert gate.speech(late, {"sentences": sentences}, *heard, level)[1]
    assert gate.speech(cut, {"sentences": sentences}, heard[0], heard[1], heard[1], level)[0]
    clipped = copy.deepcopy(sentences)
    clipped["A"]["full_scale_samples"] = 9
    assert gate.speech(cut, {"sentences": clipped}, *heard, level)[0]


def test_cues_follow_the_measured_words(storyboard):
    sentence = max((s for scene in storyboard["scenes"] for s in scene["narration"]), key=lambda s: len(s["en"]))
    text = voice.spoken(sentence["en"])
    letters = [0.01 * i for i in range(len(text))]
    found = cutting.cues(sentence, 10.0, 12.0, letters)
    assert len(found) > 1
    first = voice.spoken(" ".join(found[0]["lines"]))
    assert found[1]["from"] == pytest.approx(10 + 0.01 * (len(first) + 1)) and text[len(first)] == " "
    with pytest.raises(ProofError):
        cutting.cues(sentence, 10.0, 12.0, letters[:-1])


def test_sound_and_picture_faults_are_found(tmp_path):
    loud, gap = tmp_path / "loud.wav", tmp_path / "gap.wav"
    compose.ffmpeg("-f", "lavfi", "-i", "sine=frequency=300:duration=5", "-af", "volume=30dB", loud)
    compose.ffmpeg("-f", "lavfi", "-i", "anoisesrc=amplitude=0.1:duration=8", "-af", "volume=0:enable='between(t,2,3)'", gap)
    assert gate.sound("loud", compose.loudness(loud), {"seconds": 5})
    assert gate.sound("gap", compose.loudness(gap), {"seconds": 8})
    clip = tmp_path / "clip.mp4"
    compose.ffmpeg("-f", "lavfi", "-i", "testsrc2=s=320x180:r=30:d=2", "-f", "lavfi", "-i", "color=black:s=320x180:r=30:d=1", "-filter_complex", "[0][1]concat", clip)
    faults = compose.picture_faults(clip)
    assert faults["black"] and faults["frozen_starts"]


def test_ambience_is_clean_and_repeats_exactly(tmp_path):
    (tmp_path / "a").mkdir(), (tmp_path / "b").mkdir()
    a, b = compose.ambience(12.0, tmp_path / "a"), compose.ambience(12.0, tmp_path / "b")
    assert a.read_bytes() == b.read_bytes()
    assert gate.sound("ambience", compose.loudness(a), {"seconds": 12.0}) == []
