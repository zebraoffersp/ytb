"""Write HUMAN_REVIEW.html of an episode: one page that opens from the disk and shows a person what there is to decide.

Usage: python tools/build_human_review.py <episode folder> --video <file in that folder> --cut <cut.json> [--costs "0 USD"]

It shows what the gates say and stores no decision: approvals are written by the user into review.json.
"""
import argparse
import html
import json
import re
from pathlib import Path

STATUS = {"pending": "CHỜ BẠN"}  # only the user answers; review.json holds the approvals
COLOUR = {"PASS": "ok", "FAIL": "bad", "BLOCKED": "wait", "REVIEW_REQUIRED": "wait"}
STYLE = """code{overflow-wrap:anywhere}
:root{color-scheme:light dark;--bg:#f6f7f8;--card:#fff;--ink:#17212b;--soft:#5a6873;--line:#d8dee3;--ok:#1d7a4f;--bad:#b3261e;--wait:#8a5a00;--accent:#1f5f9e}
@media(prefers-color-scheme:dark){:root{--bg:#0f151b;--card:#18212a;--ink:#eef2f5;--soft:#a9b6c0;--line:#2d3a46;--ok:#5fd09a;--bad:#ff9a90;--wait:#f0c264;--accent:#86bdf5}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 "Segoe UI",system-ui,sans-serif}
main{max-width:1080px;margin:0 auto;padding:28px 20px 80px}h1{font-size:30px;line-height:1.25;margin:0 0 6px}h2{font-size:22px;margin:44px 0 12px}h3{font-size:17px;margin:20px 0 6px}
p{margin:8px 0}.soft{color:var(--soft)}nav{display:flex;flex-wrap:wrap;gap:4px 18px;margin:18px 0}a{color:var(--accent)}
video{width:100%;border-radius:10px;background:#000;display:block}#vi{min-height:3.4em;text-align:center;font-size:20px;font-weight:600;padding:10px 0}
table{border-collapse:collapse;width:100%;background:var(--card);border:1px solid var(--line)}th,td{text-align:left;vertical-align:top;padding:9px 12px;border-bottom:1px solid var(--line)}th{color:var(--soft);font-weight:600}
.scroll{overflow-x:auto}.ok{color:var(--ok);font-weight:700}.bad{color:var(--bad);font-weight:700}.wait{color:var(--wait);font-weight:700}
.thumbs{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}.thumbs figure{margin:0}.thumbs img{width:100%;border-radius:8px;display:block}figcaption{color:var(--soft);font-size:15px;padding-top:6px}
button.t{font:inherit;color:var(--accent);background:none;border:0;padding:0;cursor:pointer;text-decoration:underline;white-space:nowrap}button.t:focus-visible{outline:2px solid var(--accent);outline-offset:3px}
ol.ask li{margin:10px 0}pre{white-space:pre-wrap;background:var(--card);border:1px solid var(--line);padding:14px;border-radius:8px;font:15px/1.55 inherit}
"""


def esc(value) -> str:
    return html.escape(str(value))


def mark(result: str) -> str:
    return f'<span class="{COLOUR.get(result, "wait")}">{esc(result)}</span>'


def inline(text: str) -> str:
    text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(text))
    return re.sub(r"`(.+?)`", r"<code>\1</code>", text)


def markdown(text: str) -> str:
    """Headings, tables, lists and paragraphs: what the documents of an episode use."""
    out, lines, i = [], text.splitlines(), 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append([c.strip() for c in lines[i].strip("|").split("|")])
                i += 1
            body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[2:])
            out.append(f'<div class="scroll"><table><tr>{"".join(f"<th>{inline(c)}</th>" for c in rows[0])}</tr>{body}</table></div>')
            continue
        if line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(f"<li>{inline(lines[i][2:].replace('[ ] ', '☐ '))}</li>")
                i += 1
            out.append(f"<ul>{''.join(items)}</ul>")
            continue
        if line.startswith("#"):
            out.append(f"<h3>{inline(line.lstrip('# '))}</h3>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
        i += 1
    return "\n".join(out)


def page(folder: Path, video: str, cut: dict, costs: str) -> str:
    def read(name: str):
        return json.loads((folder / name).read_text(encoding="utf-8"))

    root = folder.parents[2]
    board, manifest, brief = read("storyboard.json"), read("episode_manifest.json"), read("episode_brief.json")
    quality = json.loads((root / "production/quality_reports" / f"{folder.name}.json").read_text(encoding="utf-8"))
    original = json.loads((root / "production/originality_reports" / f"{folder.name}.json").read_text(encoding="utf-8"))
    technical = read("quality_gate.json")
    starts = {s["sentence_id"]: s["from"] for s in cut["speech"]}
    stamp = lambda t: f"{int(t) // 60}:{int(t) % 60:02d}"  # noqa: E731
    script = "".join(
        f'<tr><td><button class="t" data-t="{scene["start"]:.2f}">{stamp(scene["start"])}</button><br><span class="soft">{esc(board["worlds"][b["world"]]["label"])}</span></td>'
        f"<td>{'<br>'.join(esc(s['en']) for s in b['narration'])}</td><td>{'<br>'.join(esc(s['vi']) for s in b['narration'])}</td></tr>"
        for scene, b in zip(cut["scenes"], board["scenes"], strict=True))  # fmt: skip
    proof = "".join(
        f'<tr><td><button class="t" data-t="{starts[s["sentence_id"]]:.2f}">{s["sentence_id"]}</button></td><td>{esc(s["en"])}</td><td>{esc(s["classification"])}</td>'
        f"<td>{esc(source(s, board))}</td></tr>" for b in board["scenes"] for s in b["narration"])  # fmt: skip
    gates = "".join(f"<tr><td>{esc(n.replace('_', ' '))}</td><td>{mark(g['result'])}</td><td>{'<br>'.join(map(esc, g['problems'])) or esc(g['note'])}</td></tr>" for n, g in quality["hard_gates"].items())
    nine = "".join(f"<tr><td>{esc(n[2:].replace('_', ' '))}</td><td>{mark(c['result'])}</td><td>{esc(c['note'])}</td></tr>" for n, c in technical["checks"].items())
    compared = original["compared"][0] if original["compared"] else None
    alike = "".join(f"<tr><td>{esc(k.replace('_', ' '))}</td><td>{esc(v)}</td></tr>" for k, v in compared["similarity"].items()) if compared else ""
    thumbs = "".join(f'<figure><img src="thumbnails/thumbnail_{n}.png" alt="Thumbnail {n}: {esc(t["text"])}"><figcaption>{n}. {esc(t["text"])}</figcaption></figure>' for n, t in enumerate([manifest["thumbnail"], *manifest.get("thumbnail_candidates", [])], start=1))
    titles = "".join(f"<tr><td>{n}</td><td><strong>{esc(t['en'])}</strong><br>{esc(t['vi'])}</td><td>{esc(t['note'])}</td></tr>" for n, t in enumerate(manifest["titles"], start=1))
    decisions = read("decisions.json")["decisions"]
    ask = "".join(f'<li>{inline(d["question"])}<br><span class="soft">Đề xuất: {inline(d["recommendation"])} Chi phí: {esc(d["cost"])}.</span> {mark(STATUS[d["status"]])}</li>' for d in decisions if d["status"] == "pending")
    told = "".join(f'<li>{inline(d["question"].split(":**")[0] + ":**")} {inline(d["answer"])}</li>' for d in decisions if d["status"] == "answered")
    told = f"<h3>Bạn đã trả lời</h3><ul>{told}</ul>" if told else ""
    issues = "".join(f"<li>{inline(x)}</li>" for x in read("decisions.json")["open_issues"])
    package = "".join(markdown((folder / "publishing" / n).read_text(encoding="utf-8")) for n in ("disclosure.md", "checklist.md"))
    description, pinned = ((folder / "publishing" / n).read_text(encoding="utf-8") for n in ("description.md", "pinned_comment.md"))
    cues = json.dumps([[round(c["from"], 2), round(c["to"], 2), " ".join(c["lines"])] for c in cut["subtitles_vi"]], ensure_ascii=False).replace("<", "\\u003c")
    head = manifest["titles"][0]
    spoken = cut["narration"] == "recorded"
    given = {k: a.get("decision") for k, a in read("review.json")["approvals"].items()}
    yes = lambda k: given.get(k) == "approved"  # noqa: E731
    stale = any(p.startswith("title_and_thumbnail:") for p in quality["hard_gates"]["human_approval"]["problems"])
    picked = "Tiêu đề và thumbnail: bạn đã chọn số 1" + ("; hình vẽ lại đang chờ bạn duyệt" if stale else "")
    state = "Bản cuối, có giọng đọc tổng hợp." if spoken else "Bản xem trước chưa có giọng đọc."
    heard = "Trong video có giọng đọc, tiếng sóng, gió và tiếng cỏ." if spoken else "Trong video hiện chỉ có tiếng sóng, gió và tiếng cỏ."
    return f"""<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(brief["episode_id"])}: xem và duyệt</title><style>{STYLE}</style></head><body><main>
<h1>{esc(head["en"])}</h1>
<p class="soft">{esc(brief["episode_id"])}, bản {esc(manifest["revision"])}. {stamp(cut["seconds"])} phút. {state} Trạng thái: {esc(quality["status"])}, {mark(quality["overall"])}</p>
<nav><a href="#video">Video</a><a href="#decide">Việc cần bạn quyết định</a><a href="#script">Kịch bản</a><a href="#pick">Tiêu đề và thumbnail</a><a href="#proof">Bằng chứng</a><a href="#gates">Kết quả kiểm tra</a><a href="#publish">Gói đăng</a></nav>
<section id="video"><video id="v" controls preload="metadata" src="{esc(video)}"></video><div id="vi" aria-live="off"></div>
<p class="soft">Phụ đề tiếng Anh nằm trong hình. Phụ đề tiếng Việt chạy ngay dưới video. {heard}</p></section>
<h2 id="decide">Việc cần bạn quyết định</h2><ol class="ask">{ask}</ol>{told}
<h3>Vấn đề còn lại</h3><ul>{issues}</ul><h3>Chi phí</h3><p>{esc(costs)}</p>
<h2 id="script">{"Kịch bản đã khóa" if yes("script") else "Kịch bản ứng viên"}</h2><p>Lời đọc là tiếng Anh. Bấm vào thời điểm để xem đúng cảnh. {"Bạn đã duyệt kịch bản này." if yes("script") else "Kịch bản chưa được ai duyệt."}</p><div class="scroll"><table><tr><th>Lúc</th><th>Tiếng Anh</th><th>Tiếng Việt</th></tr>{script}</table></div>
<h2 id="pick">{picked if yes("title_and_thumbnail") else "Tiêu đề và thumbnail ứng viên"}</h2><div class="thumbs">{thumbs}</div><h3>Tiêu đề</h3><div class="scroll"><table><tr><th>#</th><th>Tiêu đề</th><th>Nhận xét</th></tr>{titles}</table></div>
<h2 id="proof">Bằng chứng của từng câu</h2><p>OBSERVED: thấy trực tiếp trong run đã lưu hoặc đếm từ đó. INFERRED: suy ra từ luật đã ghi. QUESTION: câu hỏi, không khẳng định gì.</p><div class="scroll"><table><tr><th>Câu</th><th>Lời đọc</th><th>Loại</th><th>Nguồn</th></tr>{proof}</table></div>
<h2 id="gates">Kết quả kiểm tra</h2><p>BLOCKED là chưa đủ điều kiện, không phải đạt. Điểm số không thay được cổng nào.</p>
<h3>Cổng biên tập</h3><div class="scroll"><table><tr><th>Cổng</th><th>Kết quả</th><th>Còn lại</th></tr>{gates}</table></div>
<h3>Chín kiểm tra kỹ thuật của video</h3><div class="scroll"><table><tr><th>Kiểm tra</th><th>Kết quả</th><th>Cơ sở</th></tr>{nine}</table></div>
<h3>Độ giống EP001: {mark(original["status"])}</h3><p>Ngưỡng cần người xem lại là {original["thresholds"]["review"]}, ngưỡng loại là {original["thresholds"]["reject"]}. Các số này chỉ so trong series, không so với video của người khác.</p><div class="scroll"><table><tr><th>So sánh</th><th>Giá trị</th></tr>{alike}</table></div>
<h2 id="publish">Gói đăng YouTube</h2><h3>Mô tả</h3><pre>{esc(description)}</pre><h3>Bình luận ghim</h3><pre>{esc(pinned)}</pre>{package}
</main><script>
const cues={cues},v=document.getElementById("v"),box=document.getElementById("vi");
v.ontimeupdate=()=>{{const c=cues.find(c=>c[0]<=v.currentTime&&v.currentTime<c[1]);box.textContent=c?c[2]:""}};
document.querySelectorAll("button.t").forEach(b=>b.onclick=()=>{{v.currentTime=Number(b.dataset.t);v.play();v.scrollIntoView({{behavior:"smooth",block:"center"}})}});
</script></body></html>
"""


def source(sentence: dict, board: dict) -> str:
    """Where a sentence comes from, in words a reader can follow."""
    if sentence["datasets"]:
        first = sentence["datasets"][0]
        return f"{len(first['seeds'])} đảo (seed {first['seeds'][0]} đến {first['seeds'][-1]}), {len({i for d in sentence['datasets'] for i in d['run_ids']})} run; " + ", ".join(sorted({Path(d["file"]).name for d in sentence["datasets"]}))
    if not sentence["evidence"]:
        return "Không cần: là câu hỏi"
    by_world = {}
    for e in sentence["evidence"]:
        by_world.setdefault(board["worlds"][e["world"]]["label"], []).append(e["event_seq"])
    return "; ".join(f"{w}: sự kiện {', '.join(map(str, seqs[:4]))}{' …' if len(seqs) > 4 else ''}" for w, seqs in by_world.items())


def main() -> int:
    parser = argparse.ArgumentParser(prog="build_human_review")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--video", required=True)
    parser.add_argument("--cut", type=Path, required=True)
    parser.add_argument("--costs", default="0 USD")
    args = parser.parse_args()
    folder = args.folder.resolve()
    if not (folder / args.video).is_file():
        parser.error(f"{args.video} is not in {folder}")
    (folder / "HUMAN_REVIEW.html").write_text(page(folder, args.video, json.loads(args.cut.read_text(encoding="utf-8")), args.costs), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
