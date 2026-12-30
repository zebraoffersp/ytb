"""Collect the Pilot V2 deliverables from the script files and the finished production folder.

Usage, from the repository root: .venv/Scripts/python.exe -X utf8 artifacts/evidence/PILOT-V2/build.py
The review of meaning below was written by reading every English and Vietnamese sentence against the stored events; it is an AI
review and does not replace the user's reading.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

from editorial import originality
from editorial.models import ROOT, Brief
from editorial.review import entry, read

HERE, MADE = Path(__file__).parent, Path("artifacts/vs3/pilot-v2")
# sentence: (kind, what the data show, what the sentence must not be taken to mean)
REVIEW = {
    "S01-1": ("observation", "Tick 503, sự kiện 82140: máu 083 từ 1 về 0 tại ô suối (53,16).", ""),
    "S01-2": ("observation", "Ngay sau sự kiện 82140, ô còn 1 đơn vị; sự kiện 82199 cùng giờ lấy nốt.", "Chỉ đúng trong khoảng giữa hai sự kiện đó, và hình dừng đúng ở đó."),
    "S01-3": ("question", "Câu hỏi, không khẳng định gì. Cảnh 8 trả lời.", ""),
    "S02-1": ("observation", "Trạng thái đầu có 100 cư dân.", ""),
    "S02-2": ("rule", "Run ở chế độ rule: hành động do hàm quyết định cố định chọn, không có mô hình AI.", "Không có nghĩa là mọi cư dân làm giống nhau: luật nhận trạng thái khác nhau."),
    "S02-3": ("observation", "Tick 461: máu 34, nước mang theo 0.", "Là giờ bắt đầu đi tìm nước, không phải cả ngày 20."),
    "S03-1": ("observation", "Tick 461, vị trí (54,16): suối (52,13) cách 5 bước có 2 đơn vị; suối (54,25) cách 9 bước có 14.", "Còn một suối nữa cũng cách 5 bước, (54,21), có 1 đơn vị. Suối 14 đơn vị là suối gần nhất có từ 3 đơn vị trở lên; suối đầy gần nhất cách 13 bước."),
    "S03-2": ("rule", "Chạy lại luật trên trạng thái đã lưu cho đúng ô đích đã ghi. Luật xét khoảng cách và còn nước hay không, không xét còn bao nhiêu.", "Không nói rằng luật này sai hay luật khác sẽ tốt hơn."),
    "S03-3": ("observation", "Ngay trước khi suối cạn, đích MOVE gần nhất của 051 và 035 cũng là ô này; quét cả 100 cư dân, không có ai khác ngoài 083.", "035 chỉ bắt đầu đi tới đó ở tick 463, cùng giờ suối cạn."),
    "S03-4": ("observation", "Sự kiện 77134, tick 463: 051 lấy 2 đơn vị, tồn kho về 0; 083 còn cách 2 bước.", ""),
    "S04-1": ("rule", "083 đổi đích ở tick 464; 063 lấy cạn suối đó ở tick 465.", "Chứng minh: nếu suối cũ còn 1 đơn vị thì luật giữ nguyên đích."),
    "S04-2": ("rule", "083 đổi đích ở tick 466; 060 lấy cạn ở tick 469.", ""),
    "S04-3": ("rule", "083 đổi đích ở tick 470; 030 lấy cạn ở tick 473.", ""),
    "S05-1": ("observation", "Sự kiện 78509, tick 477: 083 đứng trên suối (54,22), còn 1 đơn vị.", ""),
    "S05-2": ("observation", "Sự kiện 78523, cùng tick 477: 097 lấy đơn vị cuối.", "083 đã dùng lượt giờ đó để đi, nên chưa thể thu thập."),
    "S06-1": ("rule", "Khát từ 90 trở lên thì mất 3 máu mỗi giờ. Lúc này đói dưới 90, nên chỉ do khát.", "Đúng cho lần gục đầu. Không nói mọi lần gục đều do khát."),
    "S06-2": ("observation", "Tick 477 tới tick 480, sự kiện 78810: máu 1 về 0.", ""),
    "S06-3": ("rule", "Khi máu bằng 0, luật chỉ cho nghỉ, ăn, uống.", "Gục không phải là chết."),
    "S07-1": ("observation", "Sự kiện 80312: 030 đưa 1 đơn vị nước.", "Không nêu động cơ."),
    "S07-2": ("observation", "Máu trên 0 ở 80574, về 0 ở 81203, trên 0 ở 81395.", "Hồi phục nghĩa là máu trên 0, không phải khỏe hẳn. Các sự kiện nối nhau; câu không nói món quà là nguyên nhân duy nhất."),
    "S08-1": ("observation", "Sự kiện 82121, tick 502: 083 tới ô (53,16), còn 1 đơn vị.", ""),
    "S08-2": ("observation", "Sự kiện 82140 đến trước lượt hành động tiếp theo của 083. Thiệt hại do khát 95; đói 88.", ""),
    "S08-3": ("rule", "DRINK lấy nước từ túi đồ, không lấy từ ô đất; GATHER bị cấm khi máu bằng 0.", "Chỉ nói về nước dưới đất. Nước do người khác đưa vẫn uống được, như cảnh 7 và 9."),
    "S08-4": ("observation", "Sự kiện 82199, cùng tick 503: 060 lấy đơn vị cuối.", "060 không vi phạm luật nào; không có ý định nào được ghi."),
    "S09-1": ("observation", "Sự kiện 99256, tick 633: 086 đưa nước, 130 giờ sau.", ""),
    "S09-2": ("rule", "083 uống ở 99363. Nghỉ chỉ hồi máu khi đói và khát đều dưới 70; lúc đó đói là 100.", "\"Low\" là cách nói gọn của ngưỡng 70."),
    "S10-1": ("observation", "54 lần máu về 0, ở 51 cư dân khác nhau: 083 ba lần, 014 hai lần. Lần cuối ở tick 698, ngày 30.", "54 là số sự kiện, không phải số người."),
    "S10-2": ("observation", "18 trong 54 lần: ngay sau sự kiện gục, ô có thức ăn hoặc nước.", "Không nói cả 18 cư dân đều cần đúng thứ đó: 17 lần nhu cầu tương ứng từ 70 trở lên. Không nói đó là nguyên nhân gục."),
    "S11-1": ("observation", "Máu 083 bằng 0 ở mọi tick từ 504 tới 720.", "Run dừng ở tick 720; không biết điều gì xảy ra sau đó."),
    "S11-2": ("observation", "Sau tick 720: tổng tồn kho 436 ô suối là 5.613; 217 ô bằng đúng giới hạn 20.", "Không gồm 111 đơn vị cư dân đang mang. Nhiều suối đầy ở xa."),
    "S11-3": ("question", "Chưa có thử nghiệm nào. Màn hình ghi UNTESTED QUESTION.", "Không ngụ ý kết quả tốt hơn."),
}
FIGURES = {
    "54": "Số sự kiện máu từ trên 0 về 0, mọi cư dân, tick 1 tới 720.",
    "51": "Số cư dân khác nhau trong 54 sự kiện đó. Cuối run cũng có 51 cư dân đang gục; hai số bằng nhau nhưng định nghĩa khác nhau.",
    "18": "Trong 54 sự kiện, số lần ô bên dưới có thức ăn hoặc nước ngay sau chính sự kiện gục. Dùng trong kịch bản V2.",
    "32": "Trong 54 lần gục, số lần ô bên dưới có thức ăn hoặc nước ở ít nhất một lần kiểm tra hằng giờ, từ lúc gục tới khi đứng dậy hoặc hết run (31 cư dân). Gồm 18 lần có ngay lúc gục và 14 lần chỉ có sau đó. Bỏ khỏi lời kể V2: người nghe dễ hiểu là có sẵn lúc gục.",
    "5613": "Tổng nước trên 436 ô suối sau tick 720. Không gồm 111 đơn vị đang được mang.",
    "217": "Số ô suối có tồn kho bằng đúng giới hạn 20 sau tick 720. 75 ô bằng 0.",
}
CAUSES = {
    "proven_from_rules": ["Khát từ 90 làm mất máu; ở lần gục đầu chỉ có khát vượt ngưỡng.", "Cư dân đã gục không thể đi hay thu thập.", "Luật chọn suối gần nhất còn nước và không xét lượng nước.", "083 đổi đích vì suối cũ đã cạn: đặt lại 1 đơn vị thì luật giữ đích cũ."],
    "observed_only": ["Nhiều cư dân cùng đi tới một suối.", "083 tới chậm hoặc không kịp thu thập ở năm suối, rồi gục.", "18 trong 54 lần gục xảy ra trên ô có thức ăn hoặc nước."],
    "not_tested": ["Luật chọn suối nhiều nước hơn có giúp 083 hay cả đảo hay không.", "Luật chọn suối gần nhất có làm số lần gục tăng lên hay không: chưa có run nào chỉ đổi luật này.", "Trong lúc tìm nước, 083 có ăn ở tick 465 và 474, nghỉ ở tick 471. Kịch bản bỏ qua; chưa biết nếu không có các giờ đó thì 083 có kịp hay không."],
}


def main() -> None:
    story, production = HERE / "story", HERE / "production"
    board = json.loads((story / "storyboard.json").read_text(encoding="utf-8"))
    mapping = {r["sentence_id"]: r for r in json.loads((MADE / "evidence_mapping.json").read_text(encoding="utf-8"))["sentences"]}
    sentences = [s for scene in board["scenes"] for s in scene["narration"]]
    assert [s["sentence_id"] for s in sentences] == list(REVIEW), "the review does not cover exactly the sentences of the script"
    rows = []
    for s in sentences:
        kind, basis, limit = REVIEW[s["sentence_id"]]
        assert kind == {"OBSERVED": "observation", "INFERRED": "rule", "QUESTION": "question"}[s["classification"]], s["sentence_id"]
        rows.append({"sentence_id": s["sentence_id"], "en": s["en"], "vi": s["vi"], "classification": s["classification"], "evidence": s["evidence"], "checks": s["checks"],
                     "seconds_in_preview": [mapping[s["sentence_id"]][k] for k in ("from", "to")], "semantic_review": {"by": "AI", "result": "SUPPORTED" if kind != "question" else "QUESTION_ONLY", "basis": basis, "limit": limit}})  # fmt: skip
    production.mkdir(exist_ok=True)
    for name in ("quality_gate.json", "quality_gate.md", "measurements.json", "evidence_mapping.json", "render_log.json", "replay_manifest.json", "subtitles_en.srt"):
        shutil.copyfile(MADE / name, production / name)
    shutil.copyfile(MADE / "work/cut.json", production / "cut.json")
    shutil.copyfile(MADE / "thumbnail.png", HERE / "pilot_v2_thumbnail.png")
    shutil.copyfile(MADE / "preview_ambience.mp4", MADE / "pilot_v2_preview.mp4")
    shutil.copyfile(story / "storyboard.json", HERE / "pilot_v2_storyboard.json")
    for language in ("en", "vi"):
        shutil.copyfile(story / f"narration_{language}.md", HERE / f"pilot_v2_script_{language}.md")
    value = {"run_id": board["run_id"], "sentences": rows, "figures": FIGURES, "cause_and_association": CAUSES, "independent_count": "audit.py, output in audit.txt"}
    (HERE / "pilot_v2_evidence.json").write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(len(rows), "sentences reviewed")

    folder = "production/episodes/EP001-resident-083"
    print(subprocess.run([sys.executable, "-m", "editorial.review", "--episode", folder, "--register"], capture_output=True, text=True).stdout.strip())
    # The registry has no earlier episode, so V2 is also compared with the first version of the same episode.
    old, new = (read(ROOT / folder / f, Brief) for f in ("baseline_v1/episode_brief.json", "episode_brief.json"))
    old_board, new_board = (read(ROOT / b.storyboard) for b in (old, new))
    against = originality.compare(new, new_board, entry(old, old_board, folder), old_board) | {"episode_id": "EP001 V1 (baseline)"}
    report = {"as_registered": read(ROOT / "production/originality_reports/EP001-resident-083.json"), "against_v1_baseline": against,
              "note": "Thresholds are those of ADR 0011 and were not changed. V2 replaces V1 as the script of EP001; it is not a second episode."}  # fmt: skip
    (HERE / "originality_report.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    shutil.copyfile("production/quality_reports/EP001-resident-083.json", HERE / "quality_gate_v2.json")
    print(json.dumps(against, indent=1))


if __name__ == "__main__":
    main()
