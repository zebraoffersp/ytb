"""Write the documents of an episode of several runs from its manifest: storyboard, scripts, evidence, timing and what a narrator needs.

Usage: python -m episode.package --manifest <episode_manifest.json> --out <folder>

Every sentence is proven again from the stored runs. Files of the same name are replaced; nothing here approves anything.
"""
import argparse
import json
from pathlib import Path

from cinema.cut import LEAD, TAIL, estimated
from cinema.voice import spoken
from story import worlds
from story.narrative import WORDS_PER_MINUTE, spoken_words
from story.proof import need

from .loader import load

CANDIDATE = {"en": "Candidate script. It is proven from the stored runs and waits for approval by a person.", "vi": "Kịch bản ứng viên. Đã chứng minh từ các run đã lưu và đang chờ người thật duyệt."}


def script(board: dict, title: str, language: str) -> str:
    vi = language == "vi"
    head = f"# {title}\n\n{CANDIDATE[language]}\n\n" + ("COMPUTER SIMULATION. Bản tiếng Việt là bản dịch để đọc và làm phụ đề; lời đọc là tiếng Anh.\n" if vi else "COMPUTER SIMULATION.\n")
    body = [f"\n## {s['scene']}. {board['worlds'][s['world']]['label']}\n" + "\n".join(x[language] for x in s["narration"]) + f"\n\n*{'Chữ trên hình' if vi else 'On screen'}: {s['on_screen_text'][language]}*\n" for s in board["scenes"]]
    return head + "".join(body)


def evidence(episode_id: str, board: dict) -> dict:
    keep = ("sentence_id", "en", "vi", "classification", "scope", "worlds", "checks", "evidence", "datasets")
    return {"format": "genesis-episode-evidence-v1", "episode_id": episode_id, "worlds": board["worlds"],
            "sentences": [{"scene": s["scene"], "shown_world": s["world"]} | {k: x[k] for k in keep} for s in board["scenes"] for x in s["narration"]]}  # fmt: skip


def timing(board: dict, closing: float, limits: tuple) -> str:
    seconds, now, rows = estimated(board["scenes"]), 0.0, []
    for s in board["scenes"]:
        words = sum(spoken_words(x["en"]) for x in s["narration"])
        length = LEAD + TAIL + s.get("hold", 0.0) + sum(seconds[x["sentence_id"]] for x in s["narration"])
        rows.append(f"| {s['scene']} | {board['worlds'][s['world']]['label']} | {now:.1f} | {length:.1f} | {words} | {' to '.join('day {day} hour {hour}'.format(**c) for c in s['clock_range'])} |")
        now += length
    words = sum(spoken_words(x["en"]) for s in board["scenes"] for x in s["narration"])
    return (f"# Timing\n\nPlanned at {WORDS_PER_MINUTE} words per minute with {LEAD + TAIL:.0f} second of pause per scene" + (", and more where a chart has to be read" if any("hold" in s for s in board["scenes"]) else "") + f". No voice is recorded, so real lengths will differ.\n\n"
            f"- Total: **{now + closing:.1f} s**, closing card of {closing} s included. Allowed: {limits[0]:g} to {limits[1]:g} s.\n- Spoken words: {words}\n\n"
            "| Scene | World | Starts (s) | Lasts (s) | Words | Simulated time |\n|---|---|---|---|---|---|\n" + "\n".join(rows) + "\n")  # fmt: skip


def narration(board: dict) -> dict:
    """What would be sent to a voice: the text of the sentences and nothing else."""
    lines = [{"sentence_id": x["sentence_id"], "scene": s["scene"], "text": spoken(x["en"]), "characters": len(spoken(x["en"])), "planned_seconds": round(spoken_words(x["en"]) / WORDS_PER_MINUTE * 60, 2)} for s in board["scenes"] for x in s["narration"]]
    return {"format": "genesis-narration-package-v1", "status": "CANDIDATE: not approved, not recorded", "characters": sum(x["characters"] for x in lines), "sentences": lines}


def write(manifest: Path, out: Path) -> dict:
    episode = load(manifest)
    need(episode.several, "this command is for episodes of several runs")
    board = worlds.storyboard(worlds.build(episode.script, episode.root))
    board = json.loads(json.dumps(board))
    out.mkdir(parents=True, exist_ok=True)
    title = episode.manifest.titles[0]
    closing, limits = getattr(episode.staging, "OUTRO", 0.0), episode.script.SECONDS
    files = {"storyboard.json": board, "script_en.md": script(board, title.en, "en"), "script_vi.md": script(board, title.vi, "vi"), "evidence.json": evidence(episode.manifest.episode_id, board), "timing_report.md": timing(board, closing, limits), "voiceover/narration_lines.json": narration(board)}
    for name, value in files.items():
        (out / name).parent.mkdir(exist_ok=True)
        (out / name).write_text(value if isinstance(value, str) else json.dumps(value, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    return board


def main() -> int:
    parser = argparse.ArgumentParser(prog="episode.package")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    board = write(args.manifest, args.out)
    print(f"{args.manifest}: {len(board['scenes'])} scenes, {sum(len(s['narration']) for s in board['scenes'])} sentences")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
