# Project Genesis V1 — Engineering handoff
Version 1.0 | 2026-12-30 | Windows-first | EP001 has narration and a finished video, not published; no AI in the simulation, no dashboard yet

## Tình trạng ngày 2026-12-30
| Phần | Tình trạng |
|---|---|
| Mô phỏng, lưu trữ, replay (M0 đến M2) | xong, đã duyệt |
| EP001 bản V2 | kịch bản đã khóa, giọng đọc và video đã làm; người dùng duyệt về kỹ thuật |
| EP001 hoàn thiện hình ảnh | chờ người dùng nghe, xem và duyệt xuất bản. Chưa đăng ở đâu |
| VS4.1, pipeline chung cho nhiều tập (ADR 0012, 0014) | đã duyệt; báo cáo ở `artifacts/evidence/VS4.1/report.md` |
| EP002, thí nghiệm cách chọn suối (ADR 0013, VS4.2) | đã chạy đủ 38 run, giả thuyết được hỗ trợ; báo cáo ở `artifacts/evidence/EP002-EXPERIMENT/experiment_report.md` |
| EP002, brief biên tập (VS4.3) | đã duyệt: `production/episodes/EP002-one-rule/episode_brief.md` |
| Pipeline cho nhiều thế giới trong một tập (ADR 0015) | bước 1 và 2 đã làm (VS4.4, VS4.5): nhiều thế giới, biểu đồ thí nghiệm, hồ sơ biên tập. Split-screen không làm |
| EP002, bản cuối có giọng đọc, Visual Identity V2 | **hình đã vẽ lại, chờ người dùng duyệt video mới, thumbnail mới và cho điểm**: mở `production/episodes/EP002-one-rule/HUMAN_REVIEW.html` |
| Xử lý review độc lập | `REVIEW.md` và `REVIEW_RESPONSE.md`; ADR 0016 (khóa thí nghiệm) đã duyệt và đã làm; review độc lập xác nhận P0-2 đã sửa, đã gộp vào main |
| Skill và hợp đồng agent (V1.2) | 29 skill, kiểm tra bằng `tools/check_skills.py`; mô hình vận hành Chủ kênh và agent ở `AGENTS.md`; báo cáo V1.1 ở `artifacts/evidence/SKILLS-V1.1/report.md`, V1.2 ở `artifacts/evidence/SKILLS-V1.2/report.md` |
| M3, Cloud AI, dashboard | chưa bắt đầu |

Trên GitHub, dự án nằm trong thư mục `ProjectGenesis/` của repo `zebraoffersp/ytb`. Sau khi clone, chạy mọi lệnh dưới đây từ thư mục `ytb\ProjectGenesis`.
Repo không chứa database (`data/`), video và file giọng đọc (`artifacts/vs3/`). Thiếu chúng thì vẫn chạy được mô phỏng và test đơn vị, nhưng không dựng lại được EP001.

## Mục tiêu
Build một hòn đảo 2D có 100 NPC (tùy chọn 30) tự vận hành bằng luật mô phỏng, có kinh tế hàng đổi hàng, ký ức, quan hệ xã hội và nhật ký sự kiện kiểm chứng được. Hệ thống tạo dữ liệu gốc cho Story Discovery V2, chỉ làm video trên máy (ADR 0010, 0011), không tự đăng YouTube trong V1. Thứ tự ưu tiên hiện tại: một câu chuyện có bằng chứng trước, dashboard sau (ADR 0006).

## Bắt đầu trên Windows
1. Giải nén vào C:\AI\Project-Genesis-V1 (không cần quyền administrator).
2. Mở thư mục trong VS Code bằng Codex hoặc Claude Code. Kiểm tra Git, Python 3.12 x64, Node LTS, npm, dung lượng đĩa. Không cài hệ thống hoặc nâng cấp driver khi chưa xin phép.
3. Với agent: AGENTS.md có bảng trạng thái; việc mới dùng prompts/NEXT_MILESTONE.md. prompts/START_V1.md chỉ còn là hồ sơ của M0.
4. Mở AGENTS.md, docs/01-ARCHITECTURE.md, docs/02-SIMULATION.md, docs/08-ROADMAP.md. Các skill là tài liệu quy trình nội bộ; AGENTS.md quy định cách gọi, không cần cài skill toàn cục.
5. Dùng các lệnh trong mục "Lệnh đã chạy thật" bên dưới. docs/09-WINDOWS.md mô tả giao diện đích; phần lớn lệnh `genesis.cli` ở đó chưa có.
6. Chỉ chuyển milestone sau khi xem artifacts/evidence/<milestone>/report.md và log test thật.

## Lệnh đã chạy thật
Chạy từ thư mục gốc của repo, không cần quyền administrator. Cách này không cần chạy file `.ps1`:
```powershell
py -0p                                          # tìm một bản Python 3.12 x64
py -V:Astral/CPython3.12.16 -m venv .venv       # thay bằng tag 3.12 có trên máy
.\.venv\Scripts\python.exe -m pip install --require-hashes -r backend\requirements.lock
.\.venv\Scripts\python.exe -m pip install --no-deps -e backend
npm.cmd --prefix frontend ci

.\.venv\Scripts\python.exe tools\check_package.py
.\.venv\Scripts\python.exe -m genesis.cli schema-check
.\.venv\Scripts\python.exe -m pytest backend\tests -q
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run smoke             # cần Edge và cổng 8765, 5173 trống

.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8765 --workers 1 --app-dir backend
npm.cmd --prefix frontend run dev               # ở cửa sổ thứ hai
```
Chạy mô phỏng (kết quả in ra JSON). Có `--db` thì lưu vào SQLite; không có thì chỉ chạy trong bộ nhớ, `--out` ghi dữ liệu từng tick vào một thư mục mới:
```powershell
.\.venv\Scripts\python.exe -m genesis.cli run --config spec\config.default.json --ticks 720
.\.venv\Scripts\python.exe -m genesis.cli run --config spec\config.default.json --ticks 720 --population 30 --db data\pilot.db
.\.venv\Scripts\python.exe -m genesis.cli runs --db data\pilot.db                         # xem RUN_ID
.\.venv\Scripts\python.exe -m genesis.cli verify --db data\pilot.db --run-id <RUN_ID>      # kiểm tra dữ liệu và chạy lại từ tick 0
.\.venv\Scripts\python.exe -m genesis.cli resume --db data\pilot.db --run-id <RUN_ID> --ticks 24
.\.venv\Scripts\python.exe -m genesis.cli stats --db data\pilot.db --run-id <RUN_ID>       # chỉ số hành vi
.\.venv\Scripts\python.exe -m genesis.cli events --db data\pilot.db --run-id <RUN_ID> --actor npc-007 --limit 20
.\.venv\Scripts\python.exe -m genesis.cli backup --db data\pilot.db --to data\pilot-backup.db
```
Kịch bản và khám phá câu chuyện (ADR 0007, 0008). Chạy đơn lẻ thì thêm `--scenario island-balanced-v1` hoặc `island-scarcity-v1` vào lệnh `run`:
```powershell
.\.venv\Scripts\python.exe -m story.experiment --dir data\my-experiment --workers 9                      # 18 run, có verify
.\.venv\Scripts\python.exe -m story.report --dir data\my-experiment --out data\my-export --workers 9     # thư mục --out phải mới
```
Kịch bản, storyboard và chẩn đoán kiệt sức (VS2, ADR 0009), chỉ đọc `data/vs1`:
```powershell
.\.venv\Scripts\python.exe -m story.narrative --dir data\vs1 --script resident_083 --out data\my-story   # dừng nếu có câu không chứng minh được
.\.venv\Scripts\python.exe -m story.diagnosis --dir data\vs1 --out data\my-diagnosis --workers 6
```
Replay điện ảnh và video (VS3, ADR 0010). Cần FFmpeg, Node và Edge; chỉ đọc database, không chạy mô phỏng:
```powershell
.\.venv\Scripts\python.exe -m cinema.produce --database data\vs1\balanced-p100-s2026.db --storyboard artifacts\evidence\VS2\story\storyboard.json --staging shots_083 --out artifacts\vs3\my-episode
# EP001 bản V2, đã hoàn thiện hình ảnh; --staging shots_083_v2 dựng lại bản baseline
.\.venv\Scripts\python.exe -m cinema.produce --database data\vs1\balanced-p100-s2026.db --storyboard artifacts\evidence\EP001-FINAL\story\storyboard.json --staging shots_083_polish --voice artifacts\vs3\voice\ep001_v2_darian --out artifacts\vs3\my-ep001 --name civilization_zero_pilot_final.mp4
.\.venv\Scripts\python.exe -m cinema.voice --settings spec\voice.default.json --storyboard artifacts\evidence\VS2\story\storyboard.json --check   # không gửi gì ra ngoài
# Thuyết minh: đặt GENESIS_TTS_API_KEY trước; dùng spec\voice.pilot.json; lần lượt --account (không gửi lời), --sample, --out <thư mục>; rồi thêm --voice <thư mục> vào cinema.produce
npm.cmd --prefix frontend run dev               # rồi mở http://127.0.0.1:5173/replay.html
```
Tập mới chỉ cần một file `manifest.json` (ADR 0012), không cần viết module Python. Schema: `spec/episode/episode_manifest.schema.json`; ví dụ 30 cư dân: `backend/tests/fixtures/episodes/test001_p30.json`:
```powershell
.\.venv\Scripts\python.exe -m episode.manifest --check <manifest.json>                     # so với schema, database, brief và checksum
.\.venv\Scripts\python.exe -m story.narrative --manifest <manifest.json> --out <thư mục mới>
.\.venv\Scripts\python.exe -m cinema.produce --manifest <manifest.json> --storyboard <storyboard.json> --out <thư mục mới> --draft
.\.venv\Scripts\python.exe -m experiments.ep002 --plan                                      # chỉ in kế hoạch EP002, không chạy
.\.venv\Scripts\python.exe -m experiments.lock --check artifacts\evidence\EP002-EXPERIMENT    # hồ sơ EP002 còn đúng bản đã khóa không
.\.venv\Scripts\python.exe tools\verify_archive.py --databases    # và còn đúng bản đã commit không
```
Trang replay đọc `replay.json` và `cut.json` trong `data/vs3`; chép hai file đó từ thư mục `work` của một lần sản xuất.
Biên tập (ADR 0011): brief, so trùng lặp và Quality Gate V2. Không gửi gì ra ngoài:
```powershell
.\.venv\Scripts\python.exe -m editorial.review --episode production\episodes\EP001-resident-083    # mã thoát 0 chỉ khi không còn mục nào chặn
.\.venv\Scripts\python.exe -m story.narrative --dir data\vs1 --out data\my-proposal --script resident_083_v2   # kịch bản đã khóa của EP001
```
Video nằm ở `artifacts/vs3/` (không đưa vào Git), báo cáo và checksum ở `artifacts/evidence/VS3/`.
Kết quả VS2 nằm ở `artifacts/evidence/VS2/`, bản sao lưu dữ liệu ở `data/backups/vs1-2026-12-30`.
Kết quả VS1 nằm ở `artifacts/evidence/VS1/`. Giữ lại `data/vs1`: mọi bằng chứng trích dẫn run_id trong các database đó.

`resume` chỉ chạy được khi run chưa tới `max_ticks` (mặc định 720).
Cùng seed, cấu hình và phiên bản engine luôn cho cùng `hashes`; phần `performance` thay đổi theo máy. 
Nếu execution policy của máy cho phép chạy script, có thể dùng `scripts\bootstrap.ps1`, `scripts\test.ps1` và `scripts\dev.ps1` thay thế. Trên máy kiểm tra M0, policy mặc định chặn file `.ps1`. Dự án không tự đổi hoặc vượt policy này.

Khác biệt so với docs/09-WINDOWS.md:
- `py -3.12` chỉ nhận bản python.org. `bootstrap.ps1` tự tìm Python 3.12 qua `py -0p`, hoặc nhận `-Python <đường dẫn>`.
- `genesis.cli` chưa có `export` và `benchmark`: `benchmark` và `scripts\benchmark.ps1` trả mã lỗi 3 (NOT IMPLEMENTED).
- Trang chính chỉ hiện trạng thái kết nối API và canvas trống; API mới có `GET /api/v1/health`.
- SHA256SUMS.txt là checksum của bộ bàn giao gốc, nên các file đã sửa theo ADR không còn khớp. Lịch sử thay đổi nằm trong Git.

## Bản đồ tài liệu
- AGENTS.md: luật bắt buộc cho agent; CLAUDE.md: điểm vào cho Claude.
- docs/01–10: kiến trúc, thuật toán, economy/social, hybrid, persistence, API/UI, testing, roadmap, Windows, export.
- spec/: DDL SQLite tham chiếu thực thi được, cấu hình, bố cục canonical state và hợp đồng JSON của event.
- examples/: dữ liệu tổng hợp minh họa có nhãn, không phải kết quả chạy simulation.
- skills/: các workflow riêng, có YAML frontmatter; skills/manifest.json ghi phiên bản, trạng thái và ADR của từng skill.
- tools/check_package.py: kiểm tra tài liệu, DDL, ví dụ và hợp đồng skill (gọi tools/check_skills.py); không phải test engine.
- prompts/: prompt khởi động, review và milestone.

## Quyết định phạm vi
Python 3.12, FastAPI, SQLite WAL, React/TypeScript + PixiJS; lõi headless deterministic, CPU trước, Cloud AI tùy chọn từ M3 (ADR 0003), mặc định tắt. Không tải hoặc chạy model local, không gọi API khi chưa đặt ngân sách, không Docker bắt buộc, không multiplayer, không sinh tử/tăng dân số, không tiền tệ, không combat, không 3D (video VS3 là 2.5D vẽ bằng PixiJS). Tất cả ngưỡng benchmark là mục tiêu chưa đo trên PC của ông. Chỉ thử nghiệm khả năng tạo câu chuyện, không đảm bảo nội dung hay, doanh thu hay được YouTube chấp thuận.
