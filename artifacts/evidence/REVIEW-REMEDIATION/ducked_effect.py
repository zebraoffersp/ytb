"""Does the varying length of ambience_ducked.wav reach the finished video? Run from backend/ with PYTHONPATH=. Writes temporary files only.

Every length the filter gives is muxed with the approved picture and narration of EP001 as cinema.produce does it; the decoded sound is compared with the approved video.
"""
import array
import subprocess
import tempfile
import wave
from pathlib import Path

from cinema import compose

OLD = Path(__file__).resolve().parents[3] / "artifacts/vs3/ep001-v2-polish"
APPROVED = OLD / "civilization_zero_pilot_final.mp4"


def sound(path: Path) -> array.array:
    return array.array("h", subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:a", "-f", "s16le", "-"], capture_output=True, check=True).stdout)


def frames(path: Path) -> int:
    with wave.open(str(path)) as w:
        return w.getnframes()


with tempfile.TemporaryDirectory() as top:
    found, approved = {}, sound(APPROVED)
    for i in range(40):
        folder = Path(top) / str(i)
        folder.mkdir()
        ducked = compose.duck(OLD / "bed.wav", OLD / "narration.wav", folder)
        found.setdefault(frames(ducked), ducked)
    print("bed", frames(OLD / "bed.wav"), "frames; lengths in 40 repeats:", sorted(found))
    print("narration", frames(OLD / "narration.wav"), "frames; approved video", len(approved), "samples of sound, mono, 48 kHz")
    for length, ducked in sorted(found.items()):
        final = ducked.parent / "final.mp4"
        compose.mux(OLD / compose.SILENT, [OLD / "narration.wav", ducked], final)
        new, k = sound(final), 0
        k = min(len(new), len(approved))
        other = [i for i in range(k) if new[i] != approved[i]]
        print(f"ducked {length}: sound {len(new)} samples, {len(other)} samples differ" + (f", first at {other[0] / 48000:.3f} s, largest difference {max(abs(new[i] - approved[i]) for i in other)} of 32767" if other else "") + f"; same file as approved: {final.read_bytes() == APPROVED.read_bytes()}")
