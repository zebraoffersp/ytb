"""Replay bundle, cut, displayed-state checks, voice adapter and FFmpeg steps (VS3). The stored test run uses seed 100."""
import copy
import json
import subprocess
from pathlib import Path

import pytest

from app.persistence.store import RunStore
from app.services.simulation import IntegrityError, Session
from cinema import bundle as bundling, compose, cut as cutting, gate, shots_083, verify, voice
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


def test_the_visible_event_is_worked_out_from_the_database(stored, truth):
    clock = bundling.Clock(stored[2])
    for tick in stored[2]["ticks"][100:104]:
        for a, b in zip(tick["actions"], tick["actions"][1:]):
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


def test_voice_is_blocked_until_everything_is_set(storyboard, tmp_path, monkeypatch):
    default = json.loads((ROOT / "spec/voice.default.json").read_text(encoding="utf-8"))
    monkeypatch.setattr(voice.urllib.request, "urlopen", lambda *a, **k: pytest.fail("a request was sent"))
    texts = voice.lines(storyboard)
    needed = sum(map(len, texts.values()))
    assert len(texts) == 28 and "zero eight three" in texts["S01-1"] and "083" not in " ".join(texts.values())
    assert len(voice.blockers(default, needed, {})) == 6
    ready = default | {"enabled": True, "provider": "elevenlabs", "model": "m", "voice": "v", "budget": {"max_characters": needed}}
    assert voice.blockers(ready, needed, {"GENESIS_TTS_API_KEY": "k"}) == []
    assert voice.blockers(ready | {"budget": {"max_characters": needed - 1}}, needed, {"GENESIS_TTS_API_KEY": "k"})
    monkeypatch.delenv("GENESIS_TTS_API_KEY", raising=False)
    arguments = ["voice", "--settings", str(ROOT / "spec/voice.default.json"), "--storyboard", str(ROOT / "artifacts/evidence/VS2/story/storyboard.json"), "--out", str(tmp_path / "x")]
    monkeypatch.setattr("sys.argv", arguments)
    assert voice.main() == 2 and not (tmp_path / "x").exists()


def test_provider_errors_do_not_reveal_the_key(monkeypatch):
    import io
    import urllib.error

    def refuse(request, timeout):
        assert request.get_header("Xi-api-key") == "secret-key"
        raise urllib.error.HTTPError(request.full_url, 401, "bad key secret-key", {}, io.BytesIO(b"secret-key"))

    monkeypatch.setattr(voice.urllib.request, "urlopen", refuse)
    settings = {"base_url": None, "voice": "v", "model": "m", "timeout_seconds": 1}
    with pytest.raises(voice.VoiceError) as error:
        voice.ElevenLabs(settings, "secret-key").synthesize("Hello.")
    assert "secret" not in str(error.value)


class Tone:
    """Test provider: a tone with silence around it, 0.05 s per character. Not speech."""

    def synthesize(self, text: str) -> bytes:
        tone = f"sine=frequency=220:duration={0.05 * len(text)},adelay=300,apad=pad_dur=0.4"
        return subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", tone, "-f", "wav", "-"], capture_output=True, check=True).stdout


def test_recorded_sentences_are_measured_and_placed(tmp_path):
    lengths = voice.record({"A": "x" * 20, "B": "x" * 30}, Tone(), tmp_path / "v")
    assert lengths["A"] == pytest.approx(1.0, abs=0.15) and lengths["B"] == pytest.approx(1.5, abs=0.15)
    cut = {"seconds": 5.0, "speech": [{"sentence_id": "A", "from": 0.5, "to": 1.5}, {"sentence_id": "B", "from": 3.0, "to": 4.5}]}
    track = compose.narration(cut, tmp_path / "v", tmp_path)
    assert voice.seconds_of(track) == pytest.approx(5.0, abs=0.02)
    level = compose.loudness(track)
    assert level["true_peak_dbfs"] <= -1.0
    assert any(1.3 < t < 1.9 for t in level["silent_starts"])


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
