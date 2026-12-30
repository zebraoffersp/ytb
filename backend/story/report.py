"""Export the VS1 files for a finished experiment. Databases are opened read-only and fingerprinted before and after."""
import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from . import STORY_VERSION
from .analysis import FAILURE_CLASSES
from .candidates import MIN_CAST, MIN_CAUSAL, MIN_CONSEQUENCE, MIN_TOTAL
from .discover import analyse

TOP = 3
SCORE_NAMES = {
    "surprise": "Bất ngờ", "conflict_of_interest": "Mâu thuẫn lợi ích", "consequence": "Hậu quả",
    "continuity": "Liên tục", "causal_evidence": "Bằng chứng nhân quả", "sequel_potential": "Khả năng có tập tiếp",
}  # fmt: skip


def _fingerprint(path: Path) -> str:
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def _job(args: tuple[Path, dict]) -> dict:
    folder, run = args
    path = folder / run["database"]
    before = _fingerprint(path)
    result = analyse(path, run["run_id"], run["name"])
    after = _fingerprint(path)
    if before != after:
        raise RuntimeError(f"{path} changed during analysis")
    return run | {"database_sha256": before} | result


def _table(header: list[str], rows: list[list]) -> str:
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(str(c) for c in line) + " |" for line in lines)


def _scenario_report(runs: list[dict]) -> str:
    supply_rows, life_rows, trade_rows, social_rows, story_rows = [], [], [], [], []
    for r in runs:
        food, water, b, s = r["supply"]["food"], r["supply"]["water"], r["behavior"], r["statistics"]
        life, failed = b["survival"], b["failed_actions"]["by_class"]
        steps = lambda x: "/".join(str(v) for v in x["steps_from_spawn_to_nearest"].values())  # noqa: E731
        spread = lambda x: "/".join(str(v) for v in x.values())  # noqa: E731
        supply_rows.append([r["name"], food["tiles"], food["initial_stock"], food["max_regeneration_per_day"], food["supply_to_need_ratio"], steps(food),
                            water["tiles"], water["initial_stock"], water["max_regeneration_per_day"], water["supply_to_need_ratio"], steps(water)])  # fmt: skip
        life_rows.append([r["name"], life["active_at_end"], life["ever_lost_health"], life["ever_incapacitated"], life["recoveries_from_zero"],
                          life["incapacitated_at_end"], life["first_incapacitation_tick"] or "không", f"{life['incapacitated_npc_ticks_share']:.1%}"])  # fmt: skip
        trade_rows.append([r["name"], s["trades"]["completed"], s["gifts"]["completed"], s["talks"], *failed.values(),
                           spread(b["interactions_per_npc_per_day"]), b["npcs_without_any_interaction"]])  # fmt: skip
        social_rows.append([r["name"], b["shelter_ownership"]["owners"], b["gini_units_held"], s["trust"]["directed_edges"], s["communities"]["count"],
                            s["action_diversity_bits"]["all"], f"{b['repeated_action_rate']:.1%}"])  # fmt: skip
        x = r["stories"]
        best = r["candidates"][0]["total_score"] if r["candidates"] else "không có"
        story_rows.append([r["name"], x["candidates_considered"], x["candidates_qualified"], best, x["longest_causal_chain_links"]])
    classes = "\n".join(f"- `{k}`: {v}" for k, v in FAILURE_CLASSES.items())
    return f"""# So sánh kịch bản: {len(runs)} lần chạy

Tên run: kịch bản, số NPC (p), seed (s). Mỗi run 720 tick (30 ngày). Mọi run đều có mặt trong bảng. Dữ liệu đầy đủ: scenario_comparison.json.

## Nguồn cung và khả năng tiếp cận trên bản đồ thật
"Cung/cầu" là mức tái tạo tối đa mỗi ngày chia cho nhu cầu tối thiểu (2,74 thức ăn và 2,67 nước cho mỗi NPC mỗi ngày). Mức thật thấp hơn vì ô đầy không tái tạo.
Khoảng cách là số bước từ nơi xuất phát tới ô gần nhất, nhỏ nhất/trung vị/lớn nhất.

{_table(["Run", "Ô thức ăn", "Kho đầu", "Tái tạo/ngày", "Cung/cầu", "Khoảng cách", "Ô nước", "Kho đầu", "Tái tạo/ngày", "Cung/cầu", "Khoảng cách"], supply_rows)}

## Sức khỏe
V1 không có cái chết. "Kiệt sức" là máu bằng 0.

{_table(["Run", "Hoạt động cuối run", "Từng mất máu", "Từng kiệt sức", "Lần hồi phục từ 0", "Kiệt sức cuối run", "Tick kiệt sức đầu tiên", "Tỷ lệ thời gian kiệt sức"], life_rows)}

## Tương tác và hành động thất bại
{_table(["Run", "Trao đổi", "Tặng", "Trò chuyện", "Cạnh tranh tài nguyên", "Trùng đề xuất", "Ý định lỗi thời", "Từ chối xã hội", "Tương tác/NPC/ngày", "NPC không tương tác"], trade_rows)}

Phân loại thất bại:
{classes}

Cột "Từ chối xã hội" bằng 0 nghĩa là không có mâu thuẫn xã hội nào được ghi nhận. Không loại nào khác được diễn giải thành phản bội hay thù địch.

## Nhà, tài sản, quan hệ, đa dạng hành vi
Gini đo chênh lệch số đơn vị đang giữ (0 là bằng nhau). Lặp hành động là tỷ lệ quyết định cùng loại với quyết định ngay trước đó của cùng NPC.

{_table(["Run", "Chủ nhà", "Gini", "Liên kết tin tưởng", "Cộng đồng cuối run", "Đa dạng (bit)", "Lặp hành động"], social_rows)}

## Chất liệu câu chuyện
{_table(["Run", "Ứng viên xét", "Đạt tiêu chí", "Điểm cao nhất /30", "Chuỗi nhân quả dài nhất"], story_rows)}
"""


def _potential_report(runs: list[dict], top: list[dict], claims: dict[str, dict]) -> str:
    considered = sum(r["stories"]["candidates_considered"] for r in runs)
    qualified = sum(r["stories"]["candidates_qualified"] for r in runs)
    reasons: dict[str, int] = {}
    for r in runs:
        for reason, count in r["stories"]["failed_criteria_counts"].items():
            reasons[reason] = reasons.get(reason, 0) + count
    text = f"""# Đánh giá tiềm năng câu chuyện

**Kết luận: {"STORY_POTENTIAL_PASS" if top else "STORY_POTENTIAL_FAIL"}**

Đã xét {considered} ứng viên trong {len(runs)} run; {qualified} đạt mọi tiêu chí của ADR 0008. Tiêu chí được commit trước khi chạy thí nghiệm.
Điều kiện: tổng từ {MIN_TOTAL}/30, bằng chứng nhân quả từ {MIN_CAUSAL}, hậu quả từ {MIN_CONSEQUENCE}, từ {MIN_CAST} nhân vật có tương tác được ghi nhận.
Điểm số là phép đo quy ước, không phải dự đoán mức độ hấp dẫn với người xem.

## Lý do không đạt (một ứng viên có thể thiếu nhiều điều kiện)
{_table(["Điều kiện thiếu", "Số ứng viên"], [[k, v] for k, v in sorted(reasons.items(), key=lambda x: -x[1])])}
"""
    names = {r["run_id"]: r["name"] for r in runs}
    for number, c in enumerate(top, start=1):
        rows = [[SCORE_NAMES[k], f"{v}/5", c["score_reasons"][k]] for k, v in c["scores"].items()]
        own = [claims[i] for i in c["claim_ids"]]
        events = [[x["tick"], x["statement"], x["classification"], ", ".join(str(e["event_seq"]) for e in x["evidence"])] for x in own if not x["link"]]
        links = [[f"{x['link']['cause_seq']} → {x['link']['effect_seq']}", x["rule"], x["rule_text"]] for x in own if x["link"]]
        for row, claim in zip(events, [x for x in own if not x["link"]]):
            row[0] = claim["evidence"][0]["tick"]
        text += f"""
## Ứng viên {number}: {c["focal_character"]} trong {names[c["run_id"]]} ({c["total_score"]}/30)
run_id `{c["run_id"]}`. Nhân vật: {", ".join(p["npc_id"] for p in c["cast"])}.

{_table(["Tiêu chí", "Điểm", "Căn cứ"], rows)}

{_table(["Tick", "Sự kiện", "Phân loại", "event_seq"], events)}

Liên kết nhân quả (INFERRED, đã kiểm lại từ sự kiện gốc):

{_table(["event_seq", "Quy tắc", "Nội dung quy tắc"], links)}
"""
    return text


def export(folder: Path, out: Path, workers: int) -> dict:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    out.mkdir(parents=True)
    with ProcessPoolExecutor(workers) as pool:
        runs = list(pool.map(_job, [(folder, run) for run in manifest["runs"]]))
    candidates = [c for r in runs for c in r["candidates"]]
    ordered = sorted(
        (c for c in candidates if c["qualified"]),
        key=lambda c: (-c["total_score"], -c["scores"]["causal_evidence"], -c["scores"]["consequence"], c["candidate_id"]),
    )
    top: list[dict] = []
    for candidate in ordered:
        if len(top) < TOP and candidate["run_id"] not in {c["run_id"] for c in top}:
            top.append(candidate)
    verdict = "STORY_POTENTIAL_PASS" if top else "STORY_POTENTIAL_FAIL"
    claims = {claim["claim_id"]: claim for r in runs for claim in r["claims"]}
    identity = ("name", "scenario", "population", "seed", "run_id", "engine_version", "hashes", "events", "database", "database_sha256")
    head = {"story_version": STORY_VERSION}

    def write(name: str, value: object) -> None:
        (out / name).write_text(json.dumps(value, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    compared = ("supply", "behavior", "statistics", "resources", "stories")
    write("scenario_comparison.json", head | {"runs": [{k: r[k] for k in (*identity, *compared)} for r in runs]})
    write("character_profiles.json", head | {"profiles": [p for r in runs for p in r["profiles"]]})
    write("relationship_timeline.json", head | {"timelines": [t for r in runs for t in r["timelines"]]})
    write("story_candidates.json", head | {"verdict": verdict, "best": [c["candidate_id"] for c in top], "candidates": candidates})
    write("evidence_table.json", head | {"checked": "mọi claim đã được đối chiếu lại với sự kiện gốc khi xuất", "claims": list(claims.values())})
    write("replay_verification.json", {"method": "kiểm tra chuỗi hash, dựng lại trạng thái từ sự kiện, rồi chạy lại engine từ tick 0",
          "runs": [{k: r[k] for k in ("name", "run_id", "database_sha256", "verification")} for r in runs]})  # fmt: skip
    (out / "scenario_report.md").write_text(_scenario_report(runs), encoding="utf-8", newline="\n")
    (out / "story_potential_report.md").write_text(_potential_report(runs, top, claims), encoding="utf-8", newline="\n")
    return {"verdict": verdict, "best": [(c["candidate_id"], c["total_score"]) for c in top], "claims_checked": len(claims)}


def main() -> None:
    parser = argparse.ArgumentParser(prog="story.report")
    parser.add_argument("--dir", type=Path, required=True, help="folder written by story.experiment")
    parser.add_argument("--out", type=Path, required=True, help="new folder for the exported files")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    print(json.dumps(export(args.dir.resolve(), args.out, args.workers), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
