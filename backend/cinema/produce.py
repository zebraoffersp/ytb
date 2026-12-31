"""Make the episode from the verified run and the approved storyboard: replay, cut, pictures, sound, video and quality gate.

Usage: python -m cinema.produce --manifest <manifest.json> --storyboard <storyboard.json> --out <new folder> [--voice <recorded folder>] [--check-again] [--draft]
   or: python -m cinema.produce --database <run.db> --staging shots_083_polish --storyboard ... --out ...   (episodes made before ADR 0012)
"""
import argparse
import importlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from story import narrative, worlds
from story.proof import need

from . import bundle as bundling, compose, cut as cutting, gate, reading, sound as sounds, verify

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
NODE_LIMIT = 3600
FROZEN_CLAIMS = [("health", 0), ("units", 1), ("on_tile", None)]  # thumbnail of the staging modules of EP001, which are locked and cannot hold them


def _render(replay: Path, folder: Path, port: int, *options: str) -> dict:
    env = os.environ | {"GENESIS_REPLAY_DIR": str(replay.resolve())}
    run = subprocess.run(["node", "scripts/render.mjs", "--out", str(folder.resolve()), "--port", str(port), *options], cwd=FRONTEND, env=env, capture_output=True, text=True, encoding="utf-8", timeout=NODE_LIMIT)
    need(run.returncode == 0, f"rendering failed: {run.stderr[-1500:]}")
    return json.loads(run.stdout.strip().splitlines()[-1])


def _manifest(folder: Path, names: list[str]) -> list[dict]:
    return [{"path": n, "bytes": (folder / n).stat().st_size, "sha256": bundling.sha256(folder / n)} for n in names]


def sources() -> list[dict]:
    """Every file of this repository that takes part in making the video: the Python modules that are loaded, and what the replay page and its renderer are built from.

    Modules that only other episodes use are not loaded, so they are not listed. Versions of Node, FFmpeg and Python are in render_log.json.
    """
    backend = ROOT / "backend"
    loaded = {Path(f).resolve() for m in list(sys.modules.values()) if (f := getattr(m, "__file__", None))}
    page = [*(FRONTEND / "src" / "cinema").glob("*.*"), *(FRONTEND / n for n in ("scripts/render.mjs", "replay.html", "vite.config.ts", "tsconfig.json", "package.json", "package-lock.json"))]
    files = {f for f in loaded if f.is_relative_to(backend) and f.suffix == ".py" and "tests" not in f.parts} | set(page) | {ROOT / "production" / "series.json", backend / "requirements.lock"}
    return [{"path": p.relative_to(ROOT).as_posix(), "sha256": bundling.sha256(p)} for p in sorted(files)]


def video_name(value: str) -> str:
    """A plain file name in the output folder that no other file of a production has."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}\.mp4", value) or value in (compose.SILENT, compose.AMBIENT):
        raise argparse.ArgumentTypeError(f"{value!r} is not a name for the finished video: lower case letters, digits, _ and -, ending in .mp4")
    return value


def worker_count(value: str) -> int:
    if not value.isdecimal() or not 1 <= int(value) <= 32:
        raise argparse.ArgumentTypeError(f"{value!r} is not a number of workers from 1 to 32")
    return int(value)


def other_count(workers: int) -> int:
    """For the second render: another number, so the result may not depend on how the frames were divided."""
    return workers - 1 if workers > 1 else 2


def _version(command: list[str]) -> str:
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout.splitlines()[0]


def check_thumbnail(truth, cut: dict, probe: dict, claims: list[tuple[str, int | None]], shown: dict | None = None) -> dict:
    """Compares what the thumbnail claims with the state in the database at the moment it shows."""
    shown = shown or cut["thumbnail"]
    seq, tile, hero = probe["hud"]["seq"], shown["tile"], int(shown.get("hero", cut["hero"])[4:])
    if isinstance(truth, dict):
        truth = truth[shown["world"]]
        if probe["run_id"] != truth.run_id:
            return {"result": gate.FAIL, "text": shown["text"], "event_seq": seq, "drawn_from": probe["run_id"]}
    x, y, health, *_ = truth.states[seq]["people"][hero]
    stored = {"health": health, "units": truth.states[seq]["stock"][tile], "on_tile": y * truth.size + x == tile}
    true = all(stored[name] == (True if name == "on_tile" else value) for name, value in claims) and probe["hero"] == [x, y, int(health == 0)]
    return {"result": gate.PASS if true else gate.FAIL, "text": shown["text"], "event_seq": seq, "tick": truth.tick_of[seq], "units_on_tile": stored["units"], "health": health}


def main() -> int:
    parser = argparse.ArgumentParser(prog="cinema.produce")
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--manifest", type=Path, help="episode manifest (ADR 0012); it names the database and the staging")
    source.add_argument("--staging", help="module in cinema that says how the storyboard is shown; only for episodes older than the manifest")
    parser.add_argument("--database", type=Path, help="with --staging")
    parser.add_argument("--storyboard", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--voice", type=Path, help="folder made by cinema.voice")
    parser.add_argument("--name", type=video_name, help="file name of the finished video; default: <episode>_<revision>_final.mp4, or <staging>_final.mp4 without a manifest")
    parser.add_argument("--workers", type=worker_count, default=6)
    parser.add_argument("--check-again", action="store_true", help="render everything twice and compare")
    parser.add_argument("--draft", action="store_true", help="draw on the graphics card: fast, but a second render may differ in a few pixels")
    args = parser.parse_args()
    if args.draft and args.check_again:
        parser.error("--draft is a preview: its pictures may differ from one render to the next, so it can not show that the video can be made again")
    if bool(args.staging) != bool(args.database):
        parser.error("--staging and --database belong together")
    if args.manifest:
        from episode.loader import load  # here, because the loader reads modules that import this package

        episode = load(args.manifest)
        staging, databases = episode.staging, {k if episode.several else None: w.database for k, w in episode.worlds.items()}
        book = worlds if episode.several else narrative
        need(json.loads(args.storyboard.read_text(encoding="utf-8")) == json.loads(json.dumps(book.storyboard(book.build(episode.script, episode.root)))), "the storyboard is not the one this manifest gives")
        if args.voice:
            wanted = episode.manifest.voice and episode.manifest.voice.recording_sha256
            need(bundling.sha256(args.voice / "voice.json") == wanted, "the recording is not the one named in the manifest")
        options, final = f"--manifest {args.manifest.as_posix()}", args.name or video_name(f"{episode.manifest.episode_id}_{episode.manifest.revision}_final.mp4".lower())
    else:
        staging, databases = importlib.import_module(f"cinema.{args.staging}"), {None: args.database}
        options, final = f"--database {args.database.as_posix()} --staging {args.staging}", args.name or video_name(f"{args.staging}_final.mp4".lower())
    card = ["--gpu"] if args.draft else []
    out, work = args.out, args.out / "work"
    work.mkdir(parents=True)
    log, began, made_from = [], time.perf_counter(), sources()

    def step(name: str, start: float, **details) -> None:
        log.append({"step": name, "seconds": round(time.perf_counter() - start, 1)} | details)
        print(f"{name}: {log[-1]['seconds']} s", flush=True)

    start, before = time.perf_counter(), {k: bundling.sha256(d) for k, d in databases.items()}
    storyboard = json.loads(args.storyboard.read_text(encoding="utf-8"))
    several = "worlds" in storyboard
    runs = {k: w["run_id"] for k, w in storyboard["worlds"].items()} if several else {None: storyboard["run_id"]}
    bundles = {k: bundling.export(databases[k], r) for k, r in runs.items()}
    bundle = bundles if several else bundles[None]
    recorded = json.loads((args.voice / "voice.json").read_text(encoding="utf-8")) if args.voice else None
    cut = cutting.build(storyboard, bundle, staging, *([{k: v[f] for k, v in recorded["sentences"].items()} for f in ("seconds", "starts")] if recorded else []))
    replays = {k: work / (cut["worlds"][k]["replay"] if several else "replay.json") for k in runs}
    for k, path in replays.items():
        bundling.write_json(path, bundles[k])
    (work / "cut.json").write_text(gate.dump(cut), encoding="utf-8", newline="\n")
    shutil.copyfile(args.storyboard, out / "storyboard.json")
    (out / "subtitles_en.srt").write_text(cutting.srt(cut), encoding="utf-8", newline="\n")
    if several:
        (out / "subtitles_vi.srt").write_text(cutting.srt(cut, "subtitles_vi"), encoding="utf-8", newline="\n")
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
        _render(work, work / "b", 5199, "--video", "--workers", str(other_count(args.workers)), *card)
        again = verify.read_lines(work / "b" / "frames.ndjson")
        step("second render", start)

    start, segments = time.perf_counter(), work / "a" / "segments.txt"
    compose.encode(segments, out)
    if any("sounds" in s or "quiet" in s for s in cut["scenes"]):
        ambience = sounds.bed(cut, ambience, out)
    compose.mux(out / compose.SILENT, [ambience], out / compose.AMBIENT)
    if args.voice:
        spoken = compose.narration(cut, args.voice, out)
        compose.mux(out / compose.SILENT, [spoken, compose.duck(ambience, spoken, out)], out / final)
        shutil.copyfile(args.voice / "voice.json", out / "voice_config.json")
    compose.ffmpeg("-n", "-i", work / "s" / "thumbnail_1080.png", "-vf", "scale=1280:720:flags=lanczos", "-fflags", "+bitexact", out / "thumbnail.png")
    candidates = cut.get("thumbnail_candidates", [])
    for n in range(2, len(candidates) + 2):
        compose.ffmpeg("-n", "-i", work / "s" / f"thumbnail_{n}_1080.png", "-vf", "scale=1280:720:flags=lanczos", "-fflags", "+bitexact", out / f"thumbnail_{n}.png")
    step("video files", start)

    start = time.perf_counter()
    frames, shown = verify.read_lines(work / "a" / "frames.ndjson"), verify.read_lines(work / "s" / "states.ndjson")
    thumbnail = json.loads((work / "s" / "thumbnail_probe.json").read_text(encoding="utf-8"))
    seen = {k: set() for k in runs}
    for f in frames:
        seen[cutting.sim_time(cut, f["frame"] / cut["fps"])[0].get("world")].add(f["hud"]["seq"])
    seen[cut["thumbnail"].get("world")].add(thumbnail["hud"]["seq"])
    others = [json.loads((work / "s" / f"thumbnail_{n}_probe.json").read_text(encoding="utf-8")) for n in range(2, len(candidates) + 2)]
    for shown_there, other in zip(candidates, others):
        seen[shown_there["world"]].add(other["hud"]["seq"])
    truth = {k: verify.Truth(databases[k], r, seen[k]) for k, r in runs.items()}
    truth = truth if several else truth[None]
    result, measured, mapping = gate.run(truth=truth, bundle=bundle, cut=cut, storyboard=storyboard, frames=frames, states=shown, out=out, segments=segments, voice=args.voice, again=again, final=final, draft=args.draft)
    measured["reading_time"] = {"note": "Guidance of this project, not a rule of YouTube; changes no result", "items": reading.items(cut), "warnings": reading.warnings(cut)}
    result["thumbnail"] = check_thumbnail(truth, cut, thumbnail, getattr(staging, "CLAIMS", FROZEN_CLAIMS))
    checked = [result["thumbnail"]]
    if candidates:
        checked += [check_thumbnail(truth, cut, p, c["claims"], s) for p, c, s in zip(others, staging.CANDIDATES, candidates, strict=True)]
        result["thumbnail_candidates"] = checked[1:]
    if gate.FAIL in [c["result"] for c in checked]:
        result["overall"] = gate.FAIL
    need({k: bundling.sha256(d) for k, d in databases.items()} == before, "a database file changed")
    need(sources() == made_from, "a source file was changed while the video was made")
    step("quality gate", start)

    heads = {k: {"run_id": r, "database_sha256": before[k]} | {n: bundles[k][n] for n in ("state_hash", "event_head_hash", "engine_version")} for k, r in runs.items()}
    if several:
        heads = {k: storyboard["worlds"][k] | h | {"replay_bundle_sha256": bundling.sha256(replays[k])} for k, h in heads.items()}
    head = {"worlds": heads} if several else heads[None]
    (out / "quality_gate.json").write_text(gate.dump(result), encoding="utf-8", newline="\n")
    (out / "quality_gate.md").write_text(gate.markdown(result), encoding="utf-8", newline="\n")
    (out / "measurements.json").write_text(gate.dump(measured), encoding="utf-8", newline="\n")
    (out / "evidence_mapping.json").write_text(gate.dump(head | {"sentences": mapping}), encoding="utf-8", newline="\n")
    (out / "render_log.json").write_text(gate.dump({
        "steps": log, "total_seconds": round(time.perf_counter() - began, 1), "platform": platform.platform(), "python": platform.python_version(),
        "node": _version(["node", "--version"]), "ffmpeg": _version(["ffmpeg", "-version"]), "workers": args.workers, "graphics": rendered["graphics"],
    }), encoding="utf-8", newline="\n")  # fmt: skip
    files = sorted(p.name for p in out.iterdir() if p.is_file())
    (out / "replay_manifest.json").write_text(gate.dump({"format": "genesis-episode-v2" if several else "genesis-episode-v1", **head, "storyboard_sha256": bundling.sha256(args.storyboard), **({} if several else {"replay_bundle_sha256": bundling.sha256(replays[None])}),
        "cut_sha256": bundling.sha256(work / "cut.json"), "frames": cut["frames"], "fps": cut["fps"], "seconds": round(cut["seconds"], 3), "narration": recorded and {k: recorded[k] for k in ("provider", "model", "voice")} or "BLOCKED: not recorded",
        "command": f"python -m cinema.produce {options} --storyboard {args.storyboard.as_posix()} --out <new folder> --name {final}",
        **({"episode_manifest_sha256": bundling.sha256(args.manifest)} if args.manifest else {}), "cast_colours": cut.get("cast_colours") or json.loads((ROOT / "production" / "series.json").read_text(encoding="utf-8"))["cast_colours"],
        "rendering": "draft" if args.draft else "exact", "sources_version": 2, "sources": made_from, "files": _manifest(out, files)}), encoding="utf-8", newline="\n")  # fmt: skip
    print(gate.markdown(result))
    for warning in measured["reading_time"]["warnings"]:
        print(f"  reading time: {warning}")
    for c in checked:
        if c["result"] == gate.FAIL:
            print(f"  thumbnail: {c}")
    for name, check in result["checks"].items():
        for problem in check["problems"]:
            print(f"  {name}: {problem}")
    return 0 if result["overall"] != gate.FAIL else 1


if __name__ == "__main__":
    raise SystemExit(main())
