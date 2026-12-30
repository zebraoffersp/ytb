"""EP001 rebuilt by the generic pipeline against the approved video: frames, sound samples, subtitles, data, then containers.

    PYTHONPATH=backend python artifacts/evidence/VS4.1/compare_rebuild.py artifacts/vs4/ep001-rebuilt
"""
import json
import subprocess
import sys
from pathlib import Path

from cinema.bundle import sha256

ROOT = Path(__file__).resolve().parents[3]
OLD, NEW = ROOT / "artifacts/vs3/ep001-v2-polish", ROOT / sys.argv[1]


def lines(folder: Path, name: str) -> list[dict]:
    return [json.loads(x) for x in (folder / name).read_text(encoding="utf-8").splitlines()]


def stream(file: Path, kind: str) -> str:
    """Checksum of the decoded pictures or samples, so the container and its metadata do not count."""
    options = ["-map", "0:v:0", "-f", "rawvideo"] if kind == "video" else ["-map", "0:a:0", "-c:a", "pcm_s16le", "-f", "s16le"]
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(file), *options, "-f", "hash", "-hash", "sha256", "-"], capture_output=True, text=True, check=True).stdout.strip()


def main() -> int:
    content, container = {}, {}
    a, b = lines(OLD / "work/a", "frames.ndjson"), lines(NEW / "work/a", "frames.ndjson")
    content[f"frames: {sum(x['png_sha256'] != y['png_sha256'] for x, y in zip(a, b))} of {len(b)} pictures differ"] = [x["png_sha256"] for x in a] == [x["png_sha256"] for x in b]
    content["frames: everything reported as visible"] = a == b
    content["states of all ticks"] = lines(OLD / "work/s", "states.ndjson") == lines(NEW / "work/s", "states.ndjson")
    for name in ("work/cut.json", "work/replay.json", "storyboard.json", "subtitles_en.srt", "voice_config.json", "evidence_mapping.json", "thumbnail.png", "narration.wav", "ambience.wav", "bed.wav", "effects.wav", "ambience_ducked.wav"):
        content[name] = sha256(OLD / name) == sha256(NEW / name)
    video = "civilization_zero_pilot_final.mp4"
    content["final video: decoded pictures"] = stream(OLD / video, "video") == stream(NEW / video, "video")
    content["final video: decoded sound"] = stream(OLD / video, "audio") == stream(NEW / video, "audio")
    for name in (video, "preview_ambience.mp4", "preview_silent.mp4"):
        container[name] = f"{sha256(OLD / name)} / {sha256(NEW / name)}: " + ("identical file" if sha256(OLD / name) == sha256(NEW / name) else "OTHER CONTAINER BYTES")
    for name, same in content.items():
        print("IDENTICAL" if same else "DIFFERENT", name)
    print("\nContainers, approved / rebuilt")
    for name, note in container.items():
        print(name, note)
    old, new = (json.loads((f / "quality_gate.json").read_text(encoding="utf-8")) for f in (OLD, NEW))
    print("\nNine checks, approved / rebuilt")
    for name in old["checks"]:
        print(name, old["checks"][name]["result"], "/", new["checks"][name]["result"])
    print("thumbnail", old["thumbnail"], "/", new["thumbnail"])
    return 0 if all(content.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
