"""The lowered ambience has the length of the film every time (P1 found in the review of the first pilot)."""
import hashlib
import shutil
import wave
from array import array
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from cinema import compose

pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg is not installed")
RATE = 48000


def tone(path: Path, seconds: float, channels: int, speaking) -> Path:
    """SYNTHETIC: a square wave where `speaking(second)` holds, otherwise silence."""
    values = array("h", [(6000 if (i // 60) % 2 else -6000) if speaking(i / RATE) else 0 for i in range(round(seconds * RATE)) for _ in range(channels)])
    with wave.open(str(path), "wb") as file:
        file.setparams((channels, 2, RATE, 0, "NONE", ""))
        file.writeframes(values.tobytes())
    return path


@pytest.mark.parametrize("speech_seconds", [23.0, 24.01, 26.5])  # shorter, as long, longer than the bed
def test_the_lowered_ambience_is_as_long_as_the_bed_and_the_same_every_time(speech_seconds, tmp_path):
    bed = tone(tmp_path / "bed.wav", 24.01, 2, lambda s: True)
    speech = tone(tmp_path / "speech.wav", speech_seconds, 1, lambda s: 5 < s < 15)

    def once(i: int) -> tuple[int, str]:
        folder = tmp_path / str(i)
        folder.mkdir()
        path = compose.duck(bed, speech, folder)
        return compose.samples(path), hashlib.sha256(path.read_bytes()).hexdigest()

    with ThreadPoolExecutor(4) as pool:  # under load the old filter ended at different places
        found = set(pool.map(once, range(8)))
    assert len(found) == 1 and found.pop()[0] == compose.samples(bed)
    levels = compose.levels(tmp_path / "0" / "ambience_ducked.wav")
    assert levels[300] - levels[1200] > 6, "the ambience steps back under speech"
    assert abs(levels[-20] - levels[300]) < 0.5, "and is there to the very end"
