"""Options and provenance of cinema.produce. Real renders with one worker are in artifacts/evidence/REVIEW-REMEDIATION/render_checks.txt."""
import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from cinema import compose, produce

ROOT = Path(__file__).resolve().parents[3]


def test_the_second_render_divides_the_frames_otherwise_and_never_by_zero():
    assert [produce.other_count(n) for n in (1, 2, 8)] == [2, 1, 7]
    for value in ("0", "-1", "1.5", "x", "", "33"):
        with pytest.raises(argparse.ArgumentTypeError):
            produce.worker_count(value)


def test_the_finished_video_has_a_plain_name_of_its_own():
    assert produce.video_name("ep002_v1_final.mp4") == "ep002_v1_final.mp4"
    for value in ("../x.mp4", "a/b.mp4", "C:x.mp4", "x.exe", ".mp4", "Ä.mp4", "x.mp4\n", "a b.mp4", compose.SILENT, compose.AMBIENT, "x" * 81 + ".mp4"):
        with pytest.raises(argparse.ArgumentTypeError):
            produce.video_name(value)
    shared = "".join(p.read_text(encoding="utf-8") for p in (ROOT / "backend/cinema").glob("*.py"))
    assert "pilot_final" not in shared


def test_the_sources_are_what_is_loaded_and_what_the_page_is_built_from():
    code = "import json; from cinema import produce; import episode.loader; print(json.dumps([s['path'] for s in produce.sources()]))"
    listed = set(json.loads(subprocess.run([sys.executable, "-X", "utf8", "-c", code], capture_output=True, text=True, check=True, cwd=ROOT / "backend").stdout))
    needed = {
        "backend/cinema/produce.py", "backend/cinema/verify.py", "backend/episode/manifest.py", "backend/episode/loader.py", "backend/episode/components.py", "backend/story/narrative.py", "backend/story/proof.py",
        "backend/app/persistence/store.py", "backend/app/services/rules.py", "backend/genesis/reducer.py", "backend/experiments/water.py", "backend/requirements.lock",
        "frontend/src/cinema/art.ts", "frontend/src/cinema/viewer.css", "frontend/scripts/render.mjs", "frontend/replay.html", "frontend/vite.config.ts", "frontend/package-lock.json", "production/series.json",
    }  # fmt: skip
    assert needed <= listed
    # Scripts of other episodes, the dashboard page, tests and experiment tools have no part in it
    assert not {p for p in listed if "shots_" in p or "resident_" in p or "/tests/" in p or "App.tsx" in p or p.endswith(("ep002.py", "analyse.py"))}


def test_a_draft_proves_nothing_about_rendering_again(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["produce", "--manifest", "x.json", "--storyboard", "x.json", "--out", "x", "--draft", "--check-again"])
    with pytest.raises(SystemExit) as caught:
        produce.main()
    assert caught.value.code == 2 and "--draft is a preview" in capsys.readouterr().err


def test_a_draft_is_not_a_release(tmp_path):
    from editorial import review

    checks = {"checks": {"9_can_be_rendered_again": {"result": "PASS"}}}
    (tmp_path / "quality_gate.json").write_text(json.dumps(checks), encoding="utf-8")
    for rendering, result in (({}, "PASS"), ({"rendering": "exact"}, "PASS"), ({"rendering": "draft"}, "FAIL")):  # older records do not say it
        (tmp_path / "replay_manifest.json").write_text(json.dumps({"storyboard_sha256": "b", "files": [{"sha256": "v"}]} | rendering), encoding="utf-8")
        assert review.technical(tmp_path, "v", "b")["result"] == result


def _render(folder: Path, out: Path, *options: str) -> subprocess.CompletedProcess:
    return subprocess.run(["node", "scripts/render.mjs", "--out", str(out), "--port", "5197", "--gpu", *options], cwd=ROOT / "frontend", env=os.environ | {"GENESIS_REPLAY_DIR": str(folder)}, capture_output=True, text=True, encoding="utf-8", timeout=120)


@pytest.mark.skipif(shutil.which("node") is None or not (ROOT / "frontend/node_modules").is_dir(), reason="the frontend is not installed")
@pytest.mark.parametrize("options", [("--workers", "0"), ("--workers", "x"), ("--workers", "1.5")])
def test_the_renderer_refuses_an_impossible_number_of_workers(options, tmp_path):
    result = _render(tmp_path, tmp_path / "out", "--video", *options)
    assert result.returncode != 0 and "--workers must be a whole number" in result.stderr and not (tmp_path / "out").exists()
