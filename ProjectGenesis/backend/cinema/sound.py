"""Short generated sounds for stored events, and planned quiet (ADR 0011, addition for the final production). No recording is used.

A cut lists `sounds` (kind, event, second) and `quiet` spans. The sound is staging; that the event happened at that moment is checked.
"""
import math
import random
import wave
from array import array
from pathlib import Path

from . import compose

RATE = 48000
QUIET = 0.25  # the ambience falls to this share, about 12 dB lower; it never stops completely
EDGE = 0.35  # seconds of fade at each end of a quiet span


def _blip(out: list[float], at: float, low: float, high: float, length: float, volume: float) -> None:
    """A drop of water: a tone that rises while it fades."""
    start, count, phase = int(at * RATE), int(length * RATE), 0.0
    for i in range(count):
        u = i / count
        phase += 2 * math.pi * (low + (high - low) * u * u) / RATE
        out[start + i] += volume * min(1.0, i / 96) * (1 - u) ** 3 * math.sin(phase)


def _drain() -> list[float]:
    """The last water runs off: drops that come slower and lower."""
    out = [0.0] * int(0.9 * RATE)
    for at, low, volume in ((0.0, 620, 1.0), (0.09, 560, 0.8), (0.2, 480, 0.7), (0.34, 400, 0.55), (0.52, 320, 0.45)):
        _blip(out, at, low, low * 1.7, 0.16, volume)
    return out


def _gift() -> list[float]:
    out = [0.0] * int(0.6 * RATE)
    _blip(out, 0.0, 900, 1500, 0.2, 1.0)
    _blip(out, 0.16, 1200, 1900, 0.16, 0.35)
    return out


def _fall() -> list[float]:
    """Grass that gives way: soft filtered noise. No voice and no impact."""
    noise, count, smooth, slow, out = random.Random(83), int(0.55 * RATE), 0.0, 0.0, []
    for i in range(count):
        smooth += 0.16 * (noise.uniform(-1, 1) - smooth)
        slow += 0.02 * (smooth - slow)
        out.append((smooth - slow) * min(1.0, i / 1500) * (1 - i / count) ** 2)
    return out


KINDS = {"drain": (_drain, -21.0), "gift": (_gift, -22.0), "fall": (_fall, -23.0)}  # peak in dBFS


def effects(cut: dict, out: Path) -> Path:
    """One track as long as the film, silent except for the sounds of the cut."""
    track, made = array("h", bytes(2 * round(cut["seconds"] * RATE))), {}
    for sound in (s for scene in cut["scenes"] for s in scene.get("sounds", [])):
        if sound["kind"] not in made:
            make, peak = KINDS[sound["kind"]]
            samples = make()
            gain = 32767 * 10 ** (peak / 20) / max(map(abs, samples))
            made[sound["kind"]] = [round(x * gain) for x in samples]
        start = round(sound["at"] * RATE)
        for i, x in enumerate(made[sound["kind"]][: len(track) - start]):
            track[start + i] += x
    path = out / "effects.wav"
    with wave.open(str(path), "wb") as file:
        file.setparams((1, 2, RATE, 0, "NONE", ""))
        file.writeframes(track.tobytes())
    return path


def quiet_spans(cut: dict) -> list[dict]:
    """Planned quiet, and a short breath while the picture darkens between two worlds. Spans that touch become one, so nothing is lowered twice."""
    spans = [scene["quiet"] for scene in cut["scenes"] if "quiet" in scene]
    changes = [{"from": s["end"] - s["dip_out"], "to": s["end"] + s["dip_out"]} for s in cut["scenes"] if s.get("dip_out")]
    if not changes:
        return spans
    joined = []
    for span in sorted(spans + changes, key=lambda q: q["from"]):
        if joined and span["from"] <= joined[-1]["to"] + 2 * EDGE:
            joined[-1] = {"from": joined[-1]["from"], "to": max(joined[-1]["to"], span["to"])}
        else:
            joined.append({"from": span["from"], "to": span["to"]})
    return joined


def bed(cut: dict, ambience: Path, out: Path) -> Path:
    """What is heard besides the narrator: ambience that steps back where the cut asks for quiet, plus the sounds."""
    spans = [f"(1-{1 - QUIET}*clip(min((t-{q['from']:.4f})/{EDGE}+1,({q['to']:.4f}-t)/{EDGE}+1),0,1))" for q in quiet_spans(cut)]
    path = out / "bed.wav"
    chain = f"[0]volume='{'*'.join(spans) or '1'}':eval=frame[a];[1]aformat=channel_layouts=stereo[e];[a][e]amix=inputs=2:normalize=0:duration=first[out]"
    compose.ffmpeg("-n", "-i", ambience, "-i", effects(cut, out), "-filter_complex", chain, "-map", "[out]", "-c:a", "pcm_s16le", "-fflags", "+bitexact", path)
    return path
