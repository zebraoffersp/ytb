"""Make the episode from the verified run and the approved storyboard: replay, cut, pictures, sound, video and quality gate.

Usage: python -m cinema.produce --database <run.db> --storyboard <storyboard.json> --out <new folder> [--staging shots_083] [--voice <recorded folder>] [--check-again] [--draft]
"""
import argparse
import importlib
import json
import os
import platform
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from story.proof import need

from . import bundle as bundling, compose, cut as cutting, gate, sound as sounds, verify

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
NODE_LIMIT = 3600


def _render(replay: Path, folder: Path, port: int, *options: str) -> dict:
    env = os.environ | {"GENESIS_REPLAY_DIR": str(replay.resolve())}
    run = subprocess.run(["node", "scripts/render.mjs", "--out", str(folder.resolve()), "--port", str(port), *options], cwd=FRONTEND, env=env, capture_output=True, text=True, encoding="utf-8", timeout=NODE_LIMIT)
    need(run.returncode == 0, f"rendering failed: {run.stderr[-1500:]}")
    return json.loads(run.stdout.strip().splitlines()[-1])


def _manifest(folder: Path, names: list[str]) -> list[dict]:
    return [{"path": n, "bytes": (folder / n).stat().st_size, "sha256": bundling.sha256(folder / n)} for n in names]


def _version(command: list[str]) -> str:
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout.splitlines()[0]


def main() -> int:
    parser = argparse.ArgumentParser(prog="cinema.produce")
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--storyboard", type=Path, required=True)
    parser.add_argument("--staging", default="shots_083", help="module in cinema that says how the storyboard is shown")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--voice", type=Path, help="folder made by cinema.voice")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--check-again", action="store_true", help="render everything twice and compare")
    parser.add_argument("--draft", action="store_true", help="draw on the graphics card: fast, but a second render may differ in a few pixels")
    args = parser.parse_args()
    staging = importlib.import_module(f"cinema.{args.staging}")
    card = ["--gpu"] if args.draft else []
    out, work = args.out, args.out / "work"
    work.mkdir(parents=True)
    log, began = [], time.perf_counter()

    def step(name: str, start: float, **details) -> None:
        log.append({"step": name, "seconds": round(time.perf_counter() - start, 1)} | details)
        print(f"{name}: {log[-1]['seconds']} s", flush=True)

    start, before = time.perf_counter(), bundling.sha256(args.database)
    storyboard = json.loads(args.storyboard.read_text(encoding="utf-8"))
    bundle = bundling.export(args.database, storyboard["run_id"])
    recorded = json.loads((args.voice / "voice.json").read_text(encoding="utf-8")) if args.voice else None
    cut = cutting.build(storyboard, bundle, staging, *([{k: v[f] for k, v in recorded["sentences"].items()} for f in ("seconds", "starts")] if recorded else []))
    bundling.write_json(work / "replay.json", bundle)
    (work / "cut.json").write_text(gate.dump(cut), encoding="utf-8", newline="\n")
    shutil.copyfile(args.storyboard, out / "storyboard.json")
    (out / "subtitles_en.srt").write_text(cutting.srt(cut), encoding="utf-8", newline="\n")
    step("verified run, replay bundle and cut", start)

    start = time.perf_counter()
    need(subprocess.run(["npm.cmd", "run", "build"], cwd=FRONTEND, capture_output=True).returncode == 0, "the replay page does not build")
    step("replay page", start)

    start = time.perf_counter()
    with ThreadPoolExecutor() as pool:
        video = pool.submit(_render, work, work / "a", 5199, "--video", "--workers", str(args.workers), *card)
        states = pool.submit(_render, work, work / "s", 5198, "--states", "--thumbnail", *card)
        sound = pool.submit(compose.ambience, cut["seconds"], out)
        rendered, _, ambience = video.result(), states.result(), sound.result()
    step("pictures", start, **rendered)

    again = None
    if args.check_again:
        start = time.perf_counter()
        # Another number of workers, so the result may not depend on how the frames were divided
        _render(work, work / "b", 5199, "--video", "--workers", str(args.workers - 1), *card)
        again = verify.read_lines(work / "b" / "frames.ndjson")
        step("second render", start)

    start, segments = time.perf_counter(), work / "a" / "segments.txt"
    compose.encode(segments, out)
    if any("sounds" in s or "quiet" in s for s in cut["scenes"]):
        ambience = sounds.bed(cut, ambience, out)
    compose.mux(out / compose.SILENT, [ambience], out / compose.AMBIENT)
    if args.voice:
        spoken = compose.narration(cut, args.voice, out)
        compose.mux(out / compose.SILENT, [spoken, compose.duck(ambience, spoken, out)], out / compose.PILOT)
        shutil.copyfile(args.voice / "voice.json", out / "voice_config.json")
    compose.ffmpeg("-n", "-i", work / "s" / "thumbnail_1080.png", "-vf", "scale=1280:720:flags=lanczos", "-fflags", "+bitexact", out / "thumbnail.png")
    step("video files", start)

    start = time.perf_counter()
    frames, shown = verify.read_lines(work / "a" / "frames.ndjson"), verify.read_lines(work / "s" / "states.ndjson")
    thumbnail = json.loads((work / "s" / "thumbnail_probe.json").read_text(encoding="utf-8"))
    truth = verify.Truth(args.database, storyboard["run_id"], {f["hud"]["seq"] for f in frames} | {thumbnail["hud"]["seq"]})
    result, measured, mapping = gate.run(truth=truth, bundle=bundle, cut=cut, storyboard=storyboard, frames=frames, states=shown, out=out, segments=segments, voice=args.voice, again=again)
    seq, hero = thumbnail["hud"]["seq"], int(staging.HERO[4:])
    person, tile = truth.states[seq]["people"][hero], cut["thumbnail"]["tile"]
    true = truth.states[seq]["stock"][tile] == 1 and person[2] == 0 and person[1] * truth.size + person[0] == tile and thumbnail["hero"] == [*person[:2], 1]
    result["thumbnail"] = {"result": gate.PASS if true else gate.FAIL, "text": cut["thumbnail"]["text"], "event_seq": seq, "tick": truth.tick_of[seq], "units_on_tile": truth.states[seq]["stock"][tile], "health": person[2]}
    if not true:
        result["overall"] = gate.FAIL
    need(bundling.sha256(args.database) == before, "the database file changed")
    step("quality gate", start)

    head = {"run_id": storyboard["run_id"], "database_sha256": before, "state_hash": bundle["state_hash"], "event_head_hash": bundle["event_head_hash"], "engine_version": bundle["engine_version"]}
    sources = [p for f in ("backend/cinema", "frontend/src/cinema", "frontend/scripts") for p in sorted((ROOT / f).glob("*.*"))] + [FRONTEND / "replay.html", FRONTEND / "package-lock.json"]
    (out / "quality_gate.json").write_text(gate.dump(result), encoding="utf-8", newline="\n")
    (out / "quality_gate.md").write_text(gate.markdown(result), encoding="utf-8", newline="\n")
    (out / "measurements.json").write_text(gate.dump(measured), encoding="utf-8", newline="\n")
    (out / "evidence_mapping.json").write_text(gate.dump(head | {"sentences": mapping}), encoding="utf-8", newline="\n")
    (out / "render_log.json").write_text(gate.dump({
        "steps": log, "total_seconds": round(time.perf_counter() - began, 1), "platform": platform.platform(), "python": platform.python_version(),
        "node": _version(["node", "--version"]), "ffmpeg": _version(["ffmpeg", "-version"]), "workers": args.workers, "graphics": rendered["graphics"],
    }), encoding="utf-8", newline="\n")  # fmt: skip
    files = sorted(p.name for p in out.iterdir() if p.is_file())
    (out / "replay_manifest.json").write_text(gate.dump({"format": "genesis-episode-v1", **head, "storyboard_sha256": bundling.sha256(args.storyboard), "replay_bundle_sha256": bundling.sha256(work / "replay.json"),
        "cut_sha256": bundling.sha256(work / "cut.json"), "frames": cut["frames"], "fps": cut["fps"], "seconds": round(cut["seconds"], 3), "narration": recorded and {k: recorded[k] for k in ("provider", "model", "voice")} or "BLOCKED: not recorded",
        "command": "python -m cinema.produce --database data/vs1/balanced-p100-s2026.db --storyboard " + args.storyboard.as_posix() + f" --staging {args.staging} --out <new folder>",
        "sources": [{"path": p.relative_to(ROOT).as_posix(), "sha256": bundling.sha256(p)} for p in sources], "files": _manifest(out, files)}), encoding="utf-8", newline="\n")  # fmt: skip
    print(gate.markdown(result))
    for name, check in result["checks"].items():
        for problem in check["problems"]:
            print(f"  {name}: {problem}")
    return 0 if result["overall"] != gate.FAIL else 1


if __name__ == "__main__":
    raise SystemExit(main())
