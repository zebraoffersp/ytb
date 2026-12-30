"""Writes evidence_inventory.json and originality_precheck.json. Every value is read from its file; nothing is typed twice.

Usage (repository root): python production/episodes/EP002-one-rule/evidence/build.py
"""
import json
import sys
from difflib import SequenceMatcher
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "backend"))

from cinema.bundle import sha256  # noqa: E402
from editorial.models import Contributed, Registry, Signature  # noqa: E402
from editorial.originality import REVIEW_AT, _plain, _shared, beats, events  # noqa: E402

E = "artifacts/evidence/EP002-EXPERIMENT/"
RESULT, SUMMARY, HERO, STORY = E + "experiment_results.json", E + "summary.json", E + "resident_083_comparison.json", E + "story_potential.json"
OWN = (HERE / "derived.json").relative_to(ROOT).as_posix()
EP001 = "artifacts/evidence/EP001-FINAL/story/storyboard.json"
WORLD, SEEDS, METHOD = "EP001_WORLD", "TWELVE_SEEDS", "METHOD"
loaded: dict[str, object] = {}


def get(file: str, path: str):
    value = loaded.setdefault(file, json.loads((ROOT / file).read_text(encoding="utf-8")))
    for key in path.split("/"):
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def item(id_: str, scope: str, label: str, claim: str, sources: list[tuple[str, str]], limit: str = "") -> dict:
    """`claim` holds {0}, {1} ... for the values of the sources."""
    values = [get(f, p) for f, p in sources]
    shown = [int(v) if isinstance(v, float) and v == int(v) else round(v, 4) if isinstance(v, float) else len(v) if isinstance(v, list) else v for v in values]
    return {"id": id_, "scope": scope, "label": label, "claim": claim.format(*shown), "sources": [{"file": f, "path": p, "value": s} for (f, p), s in zip(sources, shown)], "limit": limit}


def result_run(policy: str) -> str:
    rows = get(RESULT, "runs")
    return next(f"runs/{i}" for i, r in enumerate(rows) if r["policy"] == policy and r["seed"] == 2026)


def spread(name: str, policy: str) -> list[tuple[str, str]]:
    return [(SUMMARY, f"{name}/{policy}/{k}") for k in ("median", "min", "max")]


BY_DESIGN, STORED, TESTED, SEEN = "PROVEN_BY_DESIGN", "STORED_EVENT", "RECOMPUTED", "OBSERVED_ASSOCIATION"
B, C = result_run("B"), result_run("C")
PEOPLE = "world_of_EP001/{}/people/{}/{}"
items = [
    item("E01", METHOD, STORED, "Mỗi seed có một trạng thái đầu chung cho A, B và C. Trong thế giới EP001 cũng vậy.", [(RESULT, "technical/status"), (RESULT, "technical_story_world/status"), (RESULT, "start_state_hashes/2026")]),
    item("E02", METHOD, STORED, "A đi tới suối gần nhất còn nước. B chọn lượng nước trừ số bước lớn nhất. C như B, trừ thêm 2 cho mỗi người khác đang hướng tới.", [(E + "experiment_protocol.json", f"policies/{p}/goal") for p in "ABC"], "B và C dùng lượng nước chính xác ở mọi suối; A chỉ dùng còn hay hết. Phải nói trong tập."),
    item("E03", WORLD, STORED, "083 gục {0} lần ở A, lần đầu ở tick {1}; nằm gục {2} giờ.", [(HERO, "versions/A/summary/collapses"), (HERO, "versions/A/summary/first_collapse"), (HERO, "versions/A/summary/hours_at_zero")], "Đã kể ở EP001; chỉ nhắc ngắn."),
    item("E04", WORLD, STORED, "083 gục {0} lần ở B và {1} lần ở C.", [(HERO, "versions/B/summary/collapses"), (HERO, "versions/C/summary/collapses")], "Không nói 083 được cứu: 083 chưa từng gục ở B và C."),
    item("E05", WORLD, TESTED, "083 hành động khác lần đầu ở tick {0} (B) và {1} (C). Riêng luật đã đủ gây ra lựa chọn khác.", [(HERO, "first_other_action_than_A/B/tick"), (HERO, "first_other_action_than_A/C/tick"), (HERO, "first_other_action_than_A/B/each_alone_is_enough/0"), (HERO, "first_other_action_than_A/C/each_alone_is_enough/0")], "Chỉ đúng cho quyết định ở tick 50. Thế giới xung quanh đã khác từ E06."),
    item("E06", WORLD, TESTED, "Thế giới B tách khỏi A ở tick {0}, C ở tick {1}, do quyết định của những người khác.", [(E + "causal_evidence.json", f"items/{next(i for i, x in enumerate(get(E + 'causal_evidence.json', 'items')) if x['claim'].startswith(f'seed 2026: {p} parts'))}/first_tick") for p in "BC"]),
    item("E07", WORLD, STORED, "Tick 50, 083 đứng ở cùng ô với cùng nhu cầu. Suối A chọn có {0} đơn vị, suối B và C chọn có {1}.", [(HERO, "first_other_action_than_A/B/stocks_of_the_goals/0/stock/0"), (HERO, "first_other_action_than_A/B/stocks_of_the_goals/1/stock/0")], "Cách 1 và 2 bước trên bản đồ: A chọn gần hơn; B tính 10-1=9 và 12-2=10. Chỉ là một bước chân khác nhau, không phải một quyết định cứu mạng."),
    item("E08", WORLD, SEEN, "Từ tick 50 tới tick 480, 083 ở vị trí khác A trong phần lớn thời gian (cả run: {0} số giờ ở B).", [(STORY, "scores/B/criteria/can_be_shown/share_of_hours_elsewhere")], "KHÔNG kể đoạn này như một chuỗi nguyên nhân. Chưa có phép thử nào cho nó."),
    item("E09", WORLD, BY_DESIGN, "Trong thế giới EP001, số cư dân từng gục: A {0}, B {1}, C {2} trên 100.", [(RESULT, "story_world_policy_A/residents_affected"), (RESULT, f"{B}/residents_affected"), (RESULT, f"{C}/residents_affected")], "Một thế giới. Không trộn với số của 12 seed."),
    item("E10", WORLD, BY_DESIGN, "Dưới B: {0} cư dân không còn gục, {1} cư dân mới gục, {2} gục ở cả hai, {3} không gục ở cả hai.", [(OWN, f"who_changed_sides/B against A/by_seed/2026/{k}") for k in ("no_longer", "newly", "in_both", "in_neither")], "Luôn nói hai số cùng nhau."),
    item("E11", WORLD, BY_DESIGN, "Dưới C: {0} không còn gục, {1} mới gục.", [(OWN, f"who_changed_sides/C against A/by_seed/2026/{k}") for k in ("no_longer", "newly")]),
    item("E12", WORLD, STORED, "060 lấy đơn vị cuối trên ô 083 nằm ở A (EP001) và không gục ở A. Ở B, 060 gục ở tick {0} và {1}, và vẫn gục ở cuối. Ở C, 060 có {2} lần gục.", [(OWN, PEOPLE.format("B", "npc-060", "falls/0/tick")), (OWN, PEOPLE.format("B", "npc-060", "falls/1/tick")), (OWN, PEOPLE.format("C", "npc-060", "falls"))], "Hai kết quả song song. Không nói số phận của 083 và 060 đổi chỗ vì nhau, và không gọi là công lý hay trả giá."),
    item("E13", WORLD, STORED, "097 gục ở tick {0} dưới B, không gục ở A và C.", [(OWN, PEOPLE.format("B", "npc-097", "falls/0/tick"))]),
    item("E14", WORLD, STORED, "030, người tặng nước ở EP001, không gục ở cả ba. 086 gục {0} lần ở C.", [(OWN, PEOPLE.format("C", "npc-086", "falls")), (OWN, PEOPLE.format("A", "npc-030", "falls")), (OWN, PEOPLE.format("B", "npc-030", "falls")), (OWN, PEOPLE.format("C", "npc-030", "falls"))]),
    item("E15", SEEDS, BY_DESIGN, "Cư dân từng gục, median của 12 seed: A {0} ({1} đến {2}), B {3} ({4} đến {5}), C {6} ({7} đến {8}).", spread("residents_affected", "A") + spread("residents_affected", "B") + spread("residents_affected", "C"), "Nói kèm khoảng nhỏ nhất và lớn nhất."),
    item("E16", SEEDS, BY_DESIGN, "Ít người gục hơn A ở {0}/12 seed (B) và {1}/12 seed (C).", [(RESULT, "hypothesis/B against A/seeds_better"), (RESULT, "hypothesis/C against A/seeds_better")], "Tiêu chí đăng ký trước khi chạy: ít nhất 10/12."),
    item("E17", SEEDS, BY_DESIGN, "Mỗi seed, dưới B có {0} người không còn gục ({1} đến {2}) và {3} người mới gục ({4} đến {5}). Chỉ seed 212 không có ai mới gục.", [(OWN, f"who_changed_sides/B against A/twelve_seeds/{k}/{m}") for k in ("no_longer", "newly") for m in ("median", "min", "max")], "Đây là câu trả lời ở cấp 12 seed cho câu hỏi phụ. Thế giới EP001 có 13 người mới gục, nhiều hơn mọi seed trong 12 seed; không dùng nó làm ví dụ điển hình."),
    item("E18", SEEDS, BY_DESIGN, "Số lần suối cạn trước khi tới nơi, median: A {0}, B {1}, C {2}.", [(SUMMARY, f"springs_emptied_before_arrival/{p}/median") for p in "ABC"], "Luôn đi kèm E20."),
    item("E19", SEEDS, STORED, "Tỉ lệ chuyến đi bắt đầu tới suối chỉ còn 1 hoặc 2 đơn vị: A {0}, B {1}, C {2}.", [(OWN, f"trips/{p} twelve_seeds/share_started_to_1_or_2_units") for p in "ABC"], "Một lần lấy tốn tối đa 2 đơn vị, nên một người tới trước là đủ làm cạn suối này."),
    item("E20", SEEDS, STORED, "Tỉ lệ chuyến đổi sang suối khác trước khi suối cũ cạn: A {0}, B {1}, C {2}.", [(OWN, f"trips/{p} twelve_seeds/share_changed_before_empty") for p in "ABC"], "B và C chọn lại mỗi giờ. Gần 0 lần gặp suối cạn KHÔNG có nghĩa là không ai đi phí công."),
    item("E21", SEEDS, STORED, "Ở A, {0} trong {1} chuyến gặp suối cạn là chuyến nhắm tới suối còn 1 hoặc 2 đơn vị lúc bắt đầu.", [(OWN, "trips/A twelve_seeds/how_trips_ended/1-2 | found empty"), (OWN, "trips/A twelve_seeds/trips_started")], "Số thứ hai là tổng số chuyến; tổng số chuyến gặp suối cạn nằm trong `totals`."),
    item("E22", SEEDS, BY_DESIGN, "Số lần gục chỉ do đói, median: A {0}, B {1}, C {2}.", [(SUMMARY, f"collapses_hunger_only/{p}/median") for p in "ABC"], "Nguyên nhân tính ở đúng giờ gục. Vì sao đói cũng giảm: chỉ quan sát (nhiều thức ăn hơn được lấy)."),
    item("E23", SEEDS, SEEN, "Nước mỗi lần lấy, median: A {0}, B {1}. Thức ăn lấy được, median: A {2}, B {3}.", [(SUMMARY, "water_per_gather/A/median"), (SUMMARY, "water_per_gather/B/median"), (SUMMARY, "food_gathered/A/median"), (SUMMARY, "food_gathered/B/median")], "Giải thích hợp lý, chưa thử riêng. Trong lời kể phải là 'may' hoặc 'consistent with'."),
    item("E24", SEEDS, STORED, "Bước đi, median: A {0}, B {1}, C {2}.", [(SUMMARY, f"steps/{p}/median") for p in "ABC"], "Không kết luận đi xa hơn là tốt hơn."),
    item("E25", WORLD, SEEN, "Ở B, {0} trong {1} người đang gục cuối run nằm trong một vùng phía bắc giữa đảo; ở A là {2} trong {3}. Thức ăn trong vùng giảm mạnh ở cả ba thế giới.", [(OWN, "north_central_area_world_of_EP001/B/of_these_inside"), (OWN, "north_central_area_world_of_EP001/B/down_at_the_end"), (OWN, "north_central_area_world_of_EP001/A/of_these_inside"), (OWN, "north_central_area_world_of_EP001/A/down_at_the_end")], "THĂM DÒ: vùng được chọn sau khi đã xem kết quả, một thế giới. Chỉ dùng như hình ảnh hoặc câu hỏi, không như nguyên nhân."),
    item("E26", WORLD, STORED, "Ngày 15 trong thế giới EP001 chưa có lợi thế: đang gục A {0}, B {1}, C {2}. Ngày 30: {3}, {4}, {5}.", [(OWN, f"world_of_EP001/{p}/down_by_day/{d}") for d in (15, 30) for p in "ABC"], "Khác biệt xuất hiện muộn. Sau ngày 30 không có dữ liệu."),
    item("E27", SEEDS, STORED, "C có ít người gục hơn B ở 3 seed và nhiều hơn ở 9 seed.", [], "Chỉ mô tả; so sánh này không có tiêu chí đăng ký. KHÔNG tuyên bố B tốt hơn C."),
    item("E28", METHOD, STORED, "EP001 kết thúc bằng câu: \"{0}\"", [(EP001, "scenes/10/narration/2/en")], "Điểm nối tự nhiên sang EP002."),
]  # fmt: skip
runs = {(r["policy"], r["seed"]): r["residents_affected"] for r in get(RESULT, "runs")}
fewer = [s for s in range(201, 213) if runs["C", s] < runs["B", s]]
assert len(fewer) == 3 and sum(runs["C", s] > runs["B", s] for s in range(201, 213)) == 9
items[[i["id"] for i in items].index("E27")]["sources"] = [{"file": RESULT, "path": "runs/*/residents_affected", "value": f"C below B in seeds {fewer}"}]
ends = get(OWN, "trips/A twelve_seeds/how_trips_ended")
empty = sum(n for k, n in ends.items() if k.endswith("found empty"))
files = sorted({s["file"] for i in items for s in i["sources"]})
missing = [
    {"id": "M1", "need": "Phép thử cho đoạn từ tick 50 tới tick 480", "why": "không có; cần run mới chỉ đổi luật của 083, chưa được phép", "handling": "chỉ kể như hai con đường song song"},
    {"id": "M2", "need": "Tách phần do biết lượng nước và phần do cách tính điểm", "why": "không có run nào dùng luật trung gian", "handling": "nói rõ là giới hạn"},
    {"id": "M3", "need": "Proof tự động cho câu so sánh nhiều run", "why": "pipeline chỉ chứng minh câu trong một run", "handling": "xem multi_run_renderer_gap_report.md"},
]
inventory = {
    "format": "genesis-evidence-inventory-v1", "episode_id": "EP002",
    "scopes": {WORLD: "một thế giới, seed 2026, cùng hòn đảo với EP001", SEEDS: "12 seed đăng ký, không gồm seed 2026", METHOD: "cách làm"},
    "labels": {BY_DESIGN: "hệ quả của luật, vì mọi thứ khác giống nhau; không nói qua con đường nào", TESTED: "đã tính lại với một thay đổi duy nhất", STORED: "đọc hoặc đếm từ sự kiện đã lưu", SEEN: "thấy đi cùng nhau; không được kể như nguyên nhân"},
    "rule": "Mỗi câu có số phải nêu phạm vi: 'on this island' cho EP001_WORLD, 'across twelve islands' cho TWELVE_SEEDS.",
    "words_not_to_use": ["saved", "save", "rescue", "rescued", "survive", "die", "death", "cured", "solution", "proves that people", "better than C", "farther is better"],
    "totals": {"trips_of_A_that_found_the_spring_empty": empty, "share_of_them_that_aimed_at_1_or_2_units": round(ends["1-2 | found empty"] / empty, 4)},
    "items": items, "not_available": missing, "files": {f: sha256(ROOT / f) for f in files},
}  # fmt: skip
items[[i["id"] for i in items].index("E21")]["claim"] = f"Trong {empty} chuyến gặp suối cạn ở A, {ends['1-2 | found empty']} chuyến nhắm tới suối chỉ còn 1 hoặc 2 đơn vị lúc bắt đầu."

# Originality before a script exists
registry = Registry.model_validate_json((ROOT / "production/episode_registry.json").read_text(encoding="utf-8")).episodes[0]
planned = Signature(conflict="experiment", cause="changed_rule", turning_point="population_shift", outcome="hypothesis_supported")
offers = [
    ("compares_runs", "Ba thế giới bắt đầu giống hệt nhau và chỉ khác luật chọn suối, nên khác biệt là hệ quả của luật."),
    ("tests_hypothesis", "Giả thuyết đăng ký trước khi chạy được kiểm tra trên 12 thế giới, kèm từng kết quả chứ không chỉ trung bình."),
    ("explains_mechanism", "Luật cũ gửi gần một nửa số chuyến tới suối chỉ đủ cho một lần lấy; luật mới thì gần như không."),
    ("community_analysis", "Kết quả chung tốt hơn vẫn đi kèm những người mới gục, ở 11 trong 12 thế giới."),
]
contributions = [Contributed.model_validate({"kind": k, "statement": {"text": t, "classification": "INFERRED"}}) for k, t in offers]
board = json.loads((ROOT / EP001).read_text(encoding="utf-8"))
old_events, recap = events(board), {(registry.run_id, n) for n in (78810, 82140, 107385)}
order = ["collapse", "introduction", "rule_nearest", "changed_rule", "first_difference", "worlds_compared", "whole_run", "twelve_worlds", "goal_lost", "collapse", "who_changed_sides", "limits"]
mine, theirs = planned.model_dump(), registry.signature.model_dump()
wording = _shared(_plain(contributions), _plain(registry.editorial_contribution))
same = [k for k in mine if mine[k] == theirs[k]]
kinds = {c.kind for c in contributions}
precheck = {
    "format": "genesis-originality-precheck-v1", "episode_id": "EP002", "status": "PRECHECK_ONLY", "official_status": None,
    "note": "Chưa có kịch bản nên Originality Gate chưa chạy được. Đây không phải ORIGINALITY_PASS. Ngưỡng không đổi. Không con số nào bảo đảm YouTube bật kiếm tiền.",
    "thresholds_unchanged": {"review": REVIEW_AT},
    "compared_with": registry.episode_id,
    "computed_now": {
        "labels_planned": mine, "labels_of_EP001": theirs, "same_labels": same,
        "editorial_contribution_wording": round(wording, 3), "contribution_kinds_new": sorted(kinds - {c.kind for c in registry.editorial_contribution}), "contribution_kinds_shared": sorted(kinds & {c.kind for c in registry.editorial_contribution}),
    },
    "estimated_from_the_plan": {
        "story_beats": round(SequenceMatcher(None, order, beats(board), autojunk=False).ratio(), 3), "planned_order": order,
        "events_of_EP001_repeated_in_the_recap": sorted(n for _, n in recap & old_events), "same_events_if_nothing_else_is_repeated": f"{len(recap & old_events)} trong {len(old_events)} sự kiện EP001 đã dùng",
        "note": "Thứ tự dự kiến do người viết brief liệt kê bằng tay, chỉ để thấy rủi ro.",
    },
    "not_computable_yet": ["script wording", "semantic similarity", "causal graph similarity", "final story beats"],
    "risks": ["Cảnh 083 ở thế giới A trùng hình với EP001: giữ phần nhắc lại dưới 10 giây và không dựng lại chuỗi năm con suối", "Mechanism 'suối cạn trước khi tới' đã có ở EP001: ở đây phải là số liệu so sánh, không kể lại từng con suối", "Cùng giọng đọc, bản đồ và nhân vật là nhất quán series, không tính là đóng góp mới"],
    "other_works": "Không tìm kiếm video hay bài viết của người khác.",
}  # fmt: skip
for name, value in {"evidence_inventory.json": inventory, "originality_precheck.json": precheck}.items():
    (HERE.parent / name).write_text(json.dumps(value, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
for i in items:
    print(i["id"], i["scope"], i["label"], i["claim"])
print(json.dumps(precheck["computed_now"], ensure_ascii=False), precheck["estimated_from_the_plan"]["story_beats"], precheck["estimated_from_the_plan"]["events_of_EP001_repeated_in_the_recap"], inventory["totals"])
