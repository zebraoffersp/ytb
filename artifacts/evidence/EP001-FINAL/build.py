"""Lock the script of EP001 (V2, release candidate) and collect the evidence of its final production.

Usage, from the repository root, with .venv/Scripts/python.exe -X utf8 artifacts/evidence/EP001-FINAL/build.py <step>
  lock               write the review of meaning and production/episodes/EP001-resident-083/script_lock.json; refuses to change an existing lock
  collect <folder>   copy the results of cinema.produce, then run Quality Gate V2 and the comparison with V1
The review of meaning was written by reading every sentence against the stored events. It is an AI review, not the user's.
"""
import hashlib
import json
import runpy
import shutil
import subprocess
import sys
from pathlib import Path

from cinema.bundle import sha256
from cinema.voice import lines
from editorial import originality
from editorial.models import ROOT, Brief
from editorial.review import entry, read

HERE, EPISODE = Path(__file__).resolve().parent, ROOT / "production/episodes/EP001-resident-083"
BEFORE = ROOT / "artifacts/evidence/PILOT-V2"
OLD = runpy.run_path(str(BEFORE / "build.py"))
# Only sentences whose wording changed are listed again: (what the data show, what the sentence must not be taken to mean)
CHANGED = {
    "S01-2": ("Ngay sau sự kiện 82140, ô còn 1 đơn vị; sự kiện 82199 cùng giờ lấy nốt.", "\"Still\" chỉ đúng trong khoảng giữa hai sự kiện đó, và hình dừng đúng ở đó."),
    "S01-3": ("Câu hỏi, không khẳng định gì. Cảnh 8 trả lời đúng động từ này: muốn uống phải thu thập trước.", ""),
    "S02-3": ("Tick 461: máu 34, nước mang theo 0. Máu lúc đầu là 100, nên \"down to\" đúng.", "Máu từng thấp hơn 34 trước đó (18 ở tick 440) rồi tăng lại; câu không nói 34 là mức thấp nhất."),
    "S03-1": OLD["REVIEW"]["S03-1"][1:],
    "S04-1": ("083 đổi đích ở tick 464; 063 lấy cạn suối đó ở tick 465.", "\"Heads for\" là đi về phía đó, không phải đã tới."),
    "S05-2": ("Sự kiện 78523, cùng tick 477: 097 lấy đơn vị cuối.", "Không gán ý định cho 097."),
    "S06-1": ("Khát từ 90 trở lên thì mất 3 máu mỗi giờ. Lúc này đói dưới 90, nên chỉ do khát.", "\"Severe\" là cách nói gọn của ngưỡng 90 trên 100. Đúng cho lần gục đầu, không nói mọi lần gục đều do khát."),
    "S06-2": ("Tick 477 tới tick 480, sự kiện 78810: máu 1 về 0.", ""),
    "S06-3": ("Khi máu bằng 0, luật chỉ cho nghỉ, ăn, uống.", "Cấm thu thập mọi thứ, không riêng nước; câu nói hẹp hơn luật nhưng không sai."),
    "S07-2": ("Máu trên 0 ở 80574 và 083 đi lại ở 80677; về 0 ở 81203; trên 0 ở 81395 và 083 đi tiếp.", "\"Gets up\" rõ hơn \"recovers\": chỉ là đứng dậy đi được, không phải khỏe hẳn. Không nói món quà là nguyên nhân duy nhất."),
    "S08-2": ("Sự kiện 82140 đến trước lượt hành động tiếp theo của 083. Thiệt hại do khát 95; đói 88.", ""),
    "S08-3": OLD["REVIEW"]["S08-3"][1:],
    "S09-2": OLD["REVIEW"]["S09-2"][1:],
    "S10-2": ("18 trong 54 lần: ngay sau sự kiện gục, ô có thức ăn hoặc nước. \"Of those times\" gắn câu với lúc gục.", "Không nói đó là thứ họ cần (17 trong 18 lần là vậy), và không nói đó là nguyên nhân gục."),
    "S11-3": ("Chưa có thử nghiệm nào. Màn hình ghi UNTESTED QUESTION.", "\"Chose\" là cách nói về luật chọn đích, không phải ý muốn. Không ngụ ý kết quả tốt hơn."),
}


def save(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def sentences(folder: Path) -> list[dict]:
    return [s for scene in read(folder / "story/storyboard.json")["scenes"] for s in scene["narration"]]


def lock() -> None:
    new, old = sentences(HERE), {s["sentence_id"]: s for s in sentences(BEFORE)}
    changed = [s["sentence_id"] for s in new if s["en"] != old[s["sentence_id"]]["en"]]
    assert set(changed) == set(CHANGED), f"reviewed {sorted(CHANGED)}, changed {changed}"
    rows = []
    for s in new:
        name = s["sentence_id"]
        assert s["classification"] == old[name]["classification"] and [e["event_seq"] for e in s["evidence"]] == [e["event_seq"] for e in old[name]["evidence"]], f"{name}: the proof changed too"
        basis, limit = CHANGED.get(name) or OLD["REVIEW"][name][1:]
        rows.append({"sentence_id": name, "en": s["en"], "vi": s["vi"], "en_in_the_approved_preview": old[name]["en"] if name in changed else None, "classification": s["classification"], "evidence": s["evidence"], "checks": s["checks"],
                     "semantic_review": {"by": "AI", "result": "QUESTION_ONLY" if s["classification"] == "QUESTION" else "SUPPORTED", "basis": basis, "limit": limit}})  # fmt: skip
    save(HERE / "script_evidence.json", {"sentences": rows, "figures": OLD["FIGURES"], "cause_and_association": OLD["CAUSES"]})
    board = HERE / "story/storyboard.json"
    spoken = "\n".join(lines(read(board)).values())
    files = [board, *(HERE / f"story/narration_{n}.md" for n in ("en", "vi"))]
    value = {"episode_id": "EP001", "revision": "V2", "locked_on": "2026-12-30", "storyboard": board.relative_to(ROOT).as_posix(), "files": {f.relative_to(ROOT).as_posix(): sha256(f) for f in files},
             "spoken_text_sha256": hashlib.sha256(spoken.encode()).hexdigest(), "characters_to_be_spoken": sum(map(len, lines(read(board)).values())), "sentences": len(new),
             "basis": "Pilot V2 was approved by the user on 2026-12-30, with small changes of style in English to be made and proven again. A different text needs a new approval and a new lock."}  # fmt: skip
    path = EPISODE / "script_lock.json"
    assert not path.exists() or read(path) == value, "the script is already locked with another text"
    save(path, value)
    print(len(rows), "sentences reviewed,", len(changed), "changed;", value["characters_to_be_spoken"], "characters; storyboard", sha256(board))


def collect(made: Path) -> None:
    production = HERE / "production"
    production.mkdir(exist_ok=True)
    for name in ("quality_gate.json", "quality_gate.md", "measurements.json", "evidence_mapping.json", "render_log.json", "replay_manifest.json", "subtitles_en.srt", "voice_config.json"):
        if (made / name).exists():
            shutil.copyfile(made / name, production / name)
    shutil.copyfile(made / "work/cut.json", production / "cut.json")
    shutil.copyfile(made / "thumbnail.png", HERE / "thumbnail.png")
    print(subprocess.run([sys.executable, "-m", "editorial.review", "--episode", str(EPISODE), "--register"], capture_output=True, text=True).stdout.strip())
    old, new = (read(EPISODE / f, Brief) for f in ("baseline_v1/episode_brief.json", "episode_brief.json"))
    boards = [read(ROOT / b.storyboard) for b in (old, new)]
    folder = EPISODE.relative_to(ROOT).as_posix()
    against = originality.compare(new, boards[1], entry(old, boards[0], folder), boards[0]) | {"episode_id": "EP001 V1 (baseline)"}
    save(HERE / "originality_report.json", {"as_registered": read(ROOT / "production/originality_reports/EP001-resident-083.json"), "against_v1_baseline": against,
                                            "note": "V1 and V2 are two revisions of EP001. Thresholds were not changed."})  # fmt: skip
    shutil.copyfile(ROOT / "production/quality_reports/EP001-resident-083.json", HERE / "quality_gate_v2.json")
    print(json.dumps(against, indent=1))


if __name__ == "__main__":
    lock() if sys.argv[1] == "lock" else collect(Path(sys.argv[2]))
