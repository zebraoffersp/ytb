"""Tables of the reports, written from the result files so that no number is typed by hand."""
import csv
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).parent


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def n(v):
    if v is None:
        return "không có"
    return f"{v:,.4g}".replace(",", " ").replace(".", ",") if isinstance(v, float) and abs(v) < 1000 else f"{v:,.0f}".replace(",", ".")


NAMES = {
    "residents_affected": "Cư dân từng gục", "collapses": "Số lần gục", "collapses_thirst_only": "Gục: chỉ khát", "collapses_hunger_only": "Gục: chỉ đói", "collapses_both": "Gục: cả hai",
    "resident_hours_at_zero": "Tổng giờ nằm gục", "share_of_time_at_zero": "Tỉ lệ thời gian nằm gục", "median_spell_hours": "Một lần nằm gục, giờ (median)", "longest_spell_hours": "Lần nằm gục dài nhất, giờ", "recoveries": "Số lần hồi phục",
    "at_zero_at_the_end": "Đang gục ở tick 720", "health_at_the_end_mean": "Sức khỏe cuối run (trung bình)", "health_at_the_end_median": "Sức khỏe cuối run (median)",
    "water_gathered": "Nước thu thập", "food_gathered": "Thức ăn thu thập", "wood_gathered": "Gỗ thu thập", "stone_gathered": "Đá thu thập", "water_consumed": "Nước tiêu thụ", "food_consumed": "Thức ăn tiêu thụ", "water_per_gather": "Nước mỗi lần lấy",
    "steps": "Bước đi", "steps_for_water": "Bước đi tìm nước", "steps_for_food": "Bước đi tìm thức ăn",
    "springs_emptied_before_arrival": "Suối cạn trước khi tới nơi", "food_emptied_before_arrival": "Ô thức ăn cạn trước khi tới nơi", "gathers_refused_for_conflict": "Lần lấy bị từ chối vì tranh nhau", "residents_per_water_goal": "Người trên một suối đang nhắm tới",
    "steps_to_nearest_water": "Bước tới nước gần nhất", "steps_to_nearest_food": "Bước tới thức ăn gần nhất",
    "springs": "Số suối trên bản đồ", "springs_used": "Số suối được dùng", "share_of_springs_empty": "Tỉ lệ suối cạn (trung bình các ngày)", "share_of_water_from_5_busiest": "Tỉ lệ nước lấy từ 5 suối đông nhất",
    "water_on_map_at_start": "Nước trên bản đồ, đầu run", "water_on_map_at_end": "Nước trên bản đồ, cuối run", "food_on_map_at_start": "Thức ăn trên bản đồ, đầu run", "food_on_map_at_end": "Thức ăn trên bản đồ, cuối run",
}  # fmt: skip


def summary():
    s = read("summary.json")
    rows = ["| Chỉ số | A | B | C | B trừ A | C trừ A |", "|---|---|---|---|---|---|"]
    for k, name in NAMES.items():
        cells = [f"{n(s[k][p]['median'])} ({n(s[k][p]['min'])} đến {n(s[k][p]['max'])})" for p in ("A", "B", "C", "B minus A", "C minus A")]
        rows.append(f"| {name} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def seeds():
    rows = list(csv.DictReader(open(HERE / "per_seed_comparison.csv", encoding="utf-8")))
    out = ["| Seed | Từng gục A / B / C | B trừ A | C trừ A | Lần gục A / B / C | Khát, đói, cả hai: A | B | C | Đang gục cuối run A / B / C | Hồi phục A / B / C |", "|---|---|---|---|---|---|---|---|---|---|"]
    for seed in dict.fromkeys(r["seed"] for r in rows):
        x = {r["policy"]: r for r in rows if r["seed"] == seed}

        def three(c, x=x):
            return " / ".join(x[p][c] for p in "ABC")

        cause = [", ".join(x[p][f"collapses_{c}"] for c in ("thirst_only", "hunger_only", "both")) for p in "ABC"]
        out.append(f"| {seed}{'' if x['A']['for_the_verdict'] == 'True' else ' (EP001)'} | {three('residents_affected')} | {x['B']['residents_affected_minus_A']} | {x['C']['residents_affected_minus_A']} | {three('collapses')} | " + " | ".join(cause) + f" | {three('at_zero_at_the_end')} | {three('recoveries')} |")
    return "\n".join(out)


def benchmark():
    r = read("experiment_results.json")
    out = ["| Chính sách | Mô phỏng và lưu, giây | Verify, giây | Đo, giây | Dung lượng mỗi run, MB |", "|---|---|---|---|---|"]
    for p in "ABC":
        x = [row for row in r["runs"] if row["policy"] == p]
        cells = [[row["seconds"][k] for row in x] for k in ("simulate_and_store", "verify", "measure")] + [[row["detail"]["database_bytes"] / 1e6 for row in x]]
        out.append(f"| {p} ({len(x)} run) | " + " | ".join(f"{n(round(median(c), 1))} ({n(round(min(c), 1))} đến {n(round(max(c), 1))})" for c in cells) + " |")
    out.append("")
    out.append("| Run | Trạng thái | Giây | MB | Tick khác A đầu tiên |")
    out.append("|---|---|---|---|---|")
    first = {(q["policy"], q["seed"]): q["first_tick_unlike_A"] for q in csv.DictReader(open(HERE / "per_seed_comparison.csv", encoding="utf-8"))}
    log = {(q["policy"], q["seed"]): q for q in r["log"]}
    for row in r["runs"]:
        k = row["policy"], row["seed"]
        out.append(f"| {k[0]}, seed {k[1]} | {log[k]['status']} | {n(round(sum(row['seconds'].values()), 1))} | {n(round(row['detail']['database_bytes'] / 1e6, 1))} | {first[k[0], str(k[1])] or 'là A'} |")
    return "\n".join(out)


if __name__ == "__main__":
    print(summary(), seeds(), benchmark(), sep="\n\n")
