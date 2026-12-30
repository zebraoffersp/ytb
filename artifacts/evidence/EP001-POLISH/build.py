"""Collect the evidence of the polished EP001 video, register it and run Quality Gate V2.

Usage, from the repository root, with PYTHONPATH=backend: .venv/Scripts/python.exe -X utf8 artifacts/evidence/EP001-POLISH/build.py <folder made by cinema.produce>
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
EPISODE = ROOT / "production/episodes/EP001-resident-083"
FINAL = ROOT / "artifacts/evidence/EP001-FINAL"


def read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def main(made: Path) -> None:
    production = HERE / "production"
    production.mkdir(exist_ok=True)
    for name in ("quality_gate.json", "quality_gate.md", "measurements.json", "evidence_mapping.json", "render_log.json", "replay_manifest.json", "subtitles_en.srt", "voice_config.json"):
        shutil.copyfile(made / name, production / name)
    shutil.copyfile(made / "work/cut.json", production / "cut.json")
    shutil.copyfile(made / "thumbnail.png", HERE / "thumbnail.png")
    assert (made / "storyboard.json").read_bytes() == (FINAL / "story/storyboard.json").read_bytes(), "the locked script was changed"
    assert (HERE / "thumbnail.png").read_bytes() == (FINAL / "thumbnail.png").read_bytes(), "the approved thumbnail was changed"
    assert (production / "voice_config.json").read_bytes() == (FINAL / "production/voice_config.json").read_bytes(), "another recording was used"

    video = next(f["sha256"] for f in read(production / "replay_manifest.json")["files"] if f["path"] == "civilization_zero_pilot_final.mp4")
    registry, review = ROOT / "production/episode_registry.json", EPISODE / "review.json"
    value = read(registry)
    next(e for e in value["episodes"] if e["episode_id"] == "EP001")["video_fingerprint"] = video
    save(registry, value)
    value = read(review)
    value["production"] = "artifacts/evidence/EP001-POLISH/production"
    value["thumbnail"] = "artifacts/evidence/EP001-POLISH/thumbnail.png"
    value["approvals"]["final_video"] = {"note": "The user approved the earlier video technically and ordered a visual polish. The polished video waits for the user to watch and listen."}
    save(review, value)
    print(subprocess.run([sys.executable, "-X", "utf8", "-m", "editorial.review", "--episode", str(EPISODE), "--register"], capture_output=True, text=True, encoding="utf-8").stdout.strip())
    shutil.copyfile(ROOT / "production/quality_reports/EP001-resident-083.json", HERE / "quality_gate_v2.json")
    print("video", video)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
