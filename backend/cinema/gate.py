"""The nine checks of the VS3 quality gate. BLOCKED means the check could not be made; it is never counted as a pass."""
import json
import math
from pathlib import Path

from story.narrative import spoken_words

from . import compose, cut as cutting, study, verify

PASS, FAIL, BLOCKED = "PASS", "FAIL", "BLOCKED"
FADE_START = 0.7  # last seconds that may be dark


def _result(problems: list[str], note: str) -> dict:
    return {"result": FAIL if problems else PASS, "note": note, "problems": problems[:20], "problem_count": len(problems)}


def picture(out: Path, name: str, cut: dict, frames: list[dict], faults: dict, info: dict) -> list[str]:
    found = []
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    wanted = {"codec_name": "h264", "width": 1920, "height": 1080, "pix_fmt": "yuv420p", "r_frame_rate": "30/1", "nb_read_frames": str(cut["frames"])}
    found += [f"{name}: {k} is {video.get(k)}, not {v}" for k, v in wanted.items() if video.get(k) != v]
    least, most = cut.get("limits", (60, 120))
    if not least <= float(info["format"]["duration"]) <= most:
        found.append(f"{name}: lasts {info['format']['duration']} s")
    limit = cut["seconds"] - FADE_START
    found += [f"black from {a} to {b} s" for a, b in faults["black"] if a < limit]
    found += [f"frozen picture at {t} s" for t in faults["frozen_starts"] if t < limit]
    found += [f"frame {b['frame']} repeats the previous one" for a, b in zip(frames, frames[1:]) if a["png_sha256"] == b["png_sha256"] and b["frame"] / cut["fps"] < limit]
    found += [f"frame {f['frame']} is nearly empty" for f in frames if f["png_bytes"] < 200_000 and f["frame"] / cut["fps"] < limit]
    return found


def text_checks(cut: dict, storyboard: dict, srt: str) -> tuple[list[str], list[str]]:
    """(narration problems, subtitle problems)"""
    sentences = {s["sentence_id"]: s["en"] for scene in storyboard["scenes"] for s in scene["narration"]}
    words = {k: [] for k in sentences}
    for cue in cut["subtitles"]:
        words[cue["sentence_id"]] += cue["lines"]
    narration = [f"{k}: subtitles differ from the approved sentence" for k, v in sentences.items() if " ".join(words[k]) != v]
    if [s["sentence_id"] for s in cut["speech"]] != list(sentences):
        narration.append("sentences are missing, added or in another order")
    subtitles, parsed = [], cutting.parse_srt(srt)
    if [c["lines"] for c in parsed] != [c["lines"] for c in cut["subtitles"]]:
        subtitles.append("the SRT text differs from the text in the picture")
    speech = {s["sentence_id"]: s for s in cut["speech"]}
    for a, b in zip(parsed, cut["subtitles"]):
        line = speech[b["sentence_id"]]
        if abs(a["from"] - b["from"]) > 0.001 or abs(a["to"] - b["to"]) > 0.001 or a["from"] < line["from"] - 0.001 or a["to"] > line["to"] + 0.001:
            subtitles.append(f"cue at {a['from']} s is outside its sentence")
        if len(a["lines"]) > 2 or max(map(len, a["lines"])) > cutting.LINE or a["to"] - a["from"] < 0.8 or sum(map(len, a["lines"])) / (a["to"] - a["from"]) > 21:
            subtitles.append(f"cue at {a['from']} s is too long or too fast to read")
    subtitles += [f"cues overlap at {b['from']} s" for a, b in zip(parsed, parsed[1:]) if b["from"] < a["to"]]
    return narration, subtitles


def translation(cut: dict, storyboard: dict, srt: str) -> list[str]:
    """The Vietnamese subtitles hold the reference translation, whole and in the time of the spoken sentence."""
    wanted = {s["sentence_id"]: s["vi"] for scene in storyboard["scenes"] for s in scene["narration"]}
    parsed, speech, words, found = cutting.parse_srt(srt), {s["sentence_id"]: s for s in cut["speech"]}, {k: [] for k in wanted}, []
    if [c["lines"] for c in parsed] != [c["lines"] for c in cut["subtitles_vi"]]:
        return ["the Vietnamese SRT text is not that of the cut"]
    for a, b in zip(parsed, cut["subtitles_vi"]):
        words[b["sentence_id"]] += a["lines"]
        line = speech[b["sentence_id"]]
        if a["from"] < line["from"] - 0.001 or a["to"] > line["to"] + 0.001:
            found.append(f"Vietnamese cue at {a['from']} s is outside its sentence")
        if len(a["lines"]) > 2 or max(map(len, a["lines"])) > cutting.LINE or a["to"] - a["from"] < 0.8 or sum(map(len, a["lines"])) / (a["to"] - a["from"]) > 21:
            found.append(f"Vietnamese cue at {a['from']} s is too long or too fast to read")
    return found + [f"{k}: the Vietnamese subtitles differ from the translation" for k, v in wanted.items() if " ".join(words[k]) != v]


def sound(name: str, level: dict, cut: dict) -> list[str]:
    found = []
    if level["true_peak_dbfs"] > -1.0:
        found.append(f"{name}: true peak {level['true_peak_dbfs']} dBFS")
    found += [f"{name}: drops out at {t} s" for t in level["silent_starts"] if t < cut["seconds"] - 2.5]
    return found


def _mean(values: list[float]) -> float:
    return 10 * math.log10(sum(10 ** (v / 10) for v in values) / len(values))


def speech(cut: dict, recorded: dict, speech_levels: list[float], bed: list[float], ducked: list[float], pilot: dict) -> tuple[list[str], list[str], dict]:
    """(sound problems, timing problems, measurements) of the finished narration track. Sound quality itself needs a listener."""
    faults, timing, rows, spoken = [], [], [], set()
    for line in cut["speech"]:
        name, note = line["sentence_id"], recorded["sentences"][line["sentence_id"]]
        a, b = round(line["from"] * 100), round(line["to"] * 100)
        spoken |= set(range(a, b))
        loud = [i for i in range(max(0, a - 15), min(len(speech_levels), b + 15)) if speech_levels[i] > -50]
        if not loud or abs(loud[0] - a) > 12 or abs(loud[-1] - b) > 18:
            timing.append(f"{name}: speech is not where the cut and the subtitles place it")
        if note["full_scale_samples"] > 2:
            faults.append(f"{name}: the recording is clipped")
        rows.append({"sentence_id": name, "from": round(line["from"], 2), "seconds": round(note["seconds"], 2), "words_per_minute": round(spoken_words(note["text"]) / note["seconds"] * 60),
                     "level_db": round(_mean(speech_levels[a:b]), 1), "ends_abruptly": note["ends_abruptly"], "measured_letters": bool(note["starts"])})  # fmt: skip
    if stray := [i for i, v in enumerate(speech_levels) if v > -50 and not any(j in spoken for j in range(i - 3, i + 4))]:
        faults.append(f"there is speech outside the sentences, first at {stray[0] / 100} s")
    inside = [i for i in sorted(spoken) if i < min(map(len, (speech_levels, bed, ducked)))]
    lowered = _mean([bed[i] for i in inside]) - _mean([ducked[i] for i in inside])
    above = _mean([speech_levels[i] for i in inside]) - _mean([ducked[i] for i in inside])
    if lowered < 6:
        faults.append(f"the ambience is only {lowered:.1f} dB lower under speech")
    if above < 15:
        faults.append(f"speech is only {above:.1f} dB above the ambience")
    if abs(pilot["integrated_lufs"] - compose.SPEECH_LUFS) > 1.5:
        faults.append(f"the finished sound has {pilot['integrated_lufs']} LUFS")
    typical = sorted(r["level_db"] for r in rows)[len(rows) // 2]
    faults += [f"{r['sentence_id']}: {r['level_db'] - typical:+.1f} dB against the usual level" for r in rows if abs(r["level_db"] - typical) > 6]
    return faults, timing, {"sentences": rows, "ambience_lowered_db": round(lowered, 1), "speech_above_ambience_db": round(above, 1)}


def run(*, truth, bundle: dict, cut: dict, storyboard: dict, frames: list[dict], states: list[dict], out: Path, segments: Path, voice: Path | None, again: list[dict] | None, final: str, draft: bool = False) -> tuple[dict, dict, list[dict]]:
    """An episode of several runs gives `truth` and `bundle` by the name of the world."""
    names = [compose.SILENT, compose.AMBIENT] + ([final] if voice else [])
    infos = {n: compose.probe(out / n) for n in names}
    faults = compose.picture_faults(out / compose.SILENT)
    levels = {n: compose.loudness(out / n) for n in names[1:]}
    measured = {"files": infos, "picture": faults, "sound": levels, "ssim_against_lossless_frames": compose.similarity(out / compose.SILENT, segments), "frames_checked": len(frames), "states_checked": len(states)}
    if isinstance(truth, dict):
        parts = {k: [s for s in states if s["world"] == k] for k in truth}
        drawn = [f"{cut['worlds'][k]['label']}: {p}" for k in truth for p in verify.check_states(truth[k], bundle[k], parts[k])]
        drawn += [f"{cut['worlds'][k]['label']}: a state was drawn from another run" for k in truth if {s["run_id"] for s in parts[k]} != {truth[k].run_id}]
        residents = len(next(iter(bundle.values()))["npcs"])
    else:
        drawn, residents = verify.check_states(truth, bundle, states), len(bundle["npcs"])
    shown = verify.check_frames(truth, cut, storyboard, frames) + study.check_charts(cut, storyboard, truth)
    scenes, mapping = verify.check_scenes(cut, storyboard, frames)
    narration, subtitles = text_checks(cut, storyboard, (out / "subtitles_en.srt").read_text(encoding="utf-8"))
    if "subtitles_vi" in cut:
        subtitles += translation(cut, storyboard, (out / "subtitles_vi.srt").read_text(encoding="utf-8"))
    pictures = picture(out, compose.SILENT, cut, frames, faults, infos[compose.SILENT])
    if measured["ssim_against_lossless_frames"] < 0.97:
        pictures.append("the encoded video differs too much from the rendered frames")
    noises = [p for n, level in levels.items() for p in sound(n, level, cut)]
    bed = "bed.wav" if (out / "bed.wav").exists() else "ambience.wav"
    if (out / "effects.wav").exists():
        noises += verify.check_sounds(truth, cut, frames, compose.levels(out / "effects.wav"))
    if voice:
        recorded = json.loads((voice / "voice.json").read_text(encoding="utf-8"))
        faults_heard, misplaced, measured["speech"] = speech(cut, recorded, *(compose.levels(out / n) for n in ("narration.wav", bed, "ambience_ducked.wav")), levels[final])
        noises += faults_heard
        subtitles += misplaced
        if infos[final]["streams"][0].get("nb_read_frames") != str(cut["frames"]) or [s["codec_type"] for s in infos[final]["streams"]] != ["video", "audio"]:
            pictures.append("the final video does not have one full picture stream and one sound stream")
    overlaps = [f"{b['sentence_id']} starts before the previous sentence ends" for a, b in zip(cut["speech"], cut["speech"][1:]) if b["from"] < a["to"] - 1e-9]
    if infos[compose.SILENT]["streams"][1:]:
        pictures.append("the silent preview has more than a video stream")
    blocked = {"result": BLOCKED, "problems": noises, "problem_count": len(noises)}
    checks = {
        "1_picture_matches_data": _result(drawn + shown, f"{len(states)} ticks x {residents} residents and all resource tiles; {len(frames)} frames of HUD, labels and camera subject, compared with the database"),
        "2_narration_matches_evidence": _result(narration + scenes, "All sentences equal the text of the storyboard; cited events are on screen before the sentence ends or belong to another scene"),
        "3_nothing_invented": _result([p for p in shown if "event" in p or "text" in p] + narration, "Shown text comes only from the storyboard or from replay values; events are shown in stored order"),
        "4_audio_clean": _result(noises + overlaps, "Peaks, clipping, drop-outs, overlaps, level of every sentence, and ambience under speech. Measured only: how it sounds awaits a human listener") if voice else (_result(noises, "") if noises else blocked) | {"note": "No narration was recorded. The generated ambience and event sounds pass their own checks." if not noises else "Ambience or event sounds have faults"},
        "5_subtitles_match_audio": _result(subtitles, "Cues follow the measured sentences") if voice else {"result": FAIL if subtitles else BLOCKED, "problems": subtitles, "problem_count": len(subtitles), "note": "There is no speech to compare with. Text, order, reading speed and planned times are correct."},
        "6_no_broken_frames": _result(pictures, "Format, frame count, black, frozen, repeated and empty frames; the last 0.7 s fade out on purpose"),
        "7_consistent_look": _result([p for p in drawn if "drawn" in p], "One figure per resident ID and one drawing rule per tile for the whole run; looks are also covered by unit tests"),
        "8_simulation_disclosed": _result([f"frame {f['frame']}: no notice" for f in frames if f["hud"]["disclosure"] != "COMPUTER SIMULATION"], "The notice is visible in every frame" if isinstance(truth, dict) else "The notice is visible in every frame; the narration says 'simulated island'"),
        "9_can_be_rendered_again": _result([f"frame {a['frame']} differs" for a, b in zip(frames, again) if a["png_sha256"] != b["png_sha256"]] + ([] if len(again) == len(frames) else ["another number of frames"]), "A second full render gave the same picture hashes") if again and not draft else {"result": BLOCKED, "note": "Draft on the graphics card: a preview, not a release" if draft else "No second render was made", "problems": [], "problem_count": 0},
    }  # fmt: skip
    results = {c["result"] for c in checks.values()}
    overall = FAIL if FAIL in results else BLOCKED if BLOCKED in results else PASS
    return {"overall": overall, "human_listening": "PENDING" if voice else "NOT POSSIBLE: no narration", "checks": checks}, measured, mapping


def markdown(gate: dict) -> str:
    rows = "\n".join(f"| {name[0]} | {name[2:].replace('_', ' ')} | {c['result']} | {c['note']} |" for name, c in gate["checks"].items())
    return f"Overall: **{gate['overall']}**. Human listening: {gate['human_listening']}\n\n| # | Check | Result | Basis |\n| --- | --- | --- | --- |\n{rows}\n"


def dump(value) -> str:
    return json.dumps(value, indent=1, ensure_ascii=False) + "\n"
