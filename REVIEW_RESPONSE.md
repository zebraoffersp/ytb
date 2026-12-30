# Phản hồi review độc lập

Trả lời [REVIEW.md](REVIEW.md) (giữ nguyên, SHA-256 `214d942a…`). Ngày 2026-12-30, branch `review-remediation`, tách từ `731107e`.
Bằng chứng nằm trong `artifacts/evidence/REVIEW-REMEDIATION/` (viết tắt: **RR/**).

## Tóm tắt

| ID | Kết luận | Trạng thái sửa |
|---|---|---|
| P0-1 | CONFIRMED | Đã sửa |
| P0-2 | CONFIRMED | Đã có bộ kiểm tra mới và test. Hàm cũ trong `ep002.py` giữ nguyên. **ADR 0016 chờ duyệt** |
| P1-1 | CONFIRMED | Đã sửa |
| P1-2 | CONFIRMED | Đã sửa |
| P1-3 | CONFIRMED | Đã sửa cho video mới. Manifest lịch sử giữ nguyên |
| P1-4 | CONFIRMED | Đã sửa |
| P1-5 | PARTIAL | Đã sửa phần trùng lặp |
| P2-1 | CONFIRMED | Chỉ đề xuất |
| P2-2 | PARTIAL | Chỉ đề xuất |
| P2-3 | CONFIRMED | Đã bổ sung test |
| P2-4 | CONFIRMED | Đã bổ sung hướng dẫn |

Kiểm chứng trên máy Windows thật:

| Kiểm tra | Kết quả | Bằng chứng |
|---|---|---|
| Package check và skill check | PASS, 26 skill | RR/package_checks.txt |
| Toàn bộ backend test | PASS, 527/527 | RR/backend_tests.txt |
| Toàn bộ Playwright test | PASS, 11/11 | RR/playwright.txt |
| Dựng chính xác với một worker, dựng lại lần hai | PASS mục 9: 3.054 frame giống nhau. Tổng thể BLOCKED vì TEST001 không có giọng đọc | RR/exact_one_worker.txt |
| Khóa EP002: 31 file, 1 amendment | PASS | RR/package_checks.txt |
| Bản sao lưu EP002 trên ổ D: 39 database, 112 file | PASS | RR/backup_check.txt |
| Evidence EP002 và 772 file của EP001, engine, evidence cũ | Không đổi | RR/evidence_unchanged.txt |

Không chạy simulation, không gọi Cloud AI hay ElevenLabs, không mở milestone mới. Chi phí 0 USD.

## P0

### P0-1. Package check và skill check FAIL
- **Verdict:** CONFIRMED
- **Evidence:** `check_package.py` của `84e64f0` chạy trên cây có 26 skill dừng ở `assert len(skills) == 24` (RR/skill_contract_damage.txt).
- **Root cause:** Review chụp working tree khi `SKILLS-V1.1` đang làm dở. Lỗi thiết kế thật sự là số 24 được viết cứng: nó chỉ đếm, không biết skill nào thiếu.
- **Files changed:** Commit `731107e`: `tools/check_package.py`, `tools/check_skills.py`, `skills/manifest.json`, `AGENTS.md`, `README.md`.
- **Cách sửa:** Không còn con số cố định. Thư mục skill, routing trong `AGENTS.md` và `skills/manifest.json` phải khớp nhau từng tên.
- **Regression test:** `backend/tests/unit/test_skill_contract.py`. Ngoài ra đã thử trên bản sao: xóa skill, thêm skill lạ, viết sai tên route, xóa manifest. Cả bốn đều bị từ chối.
- **Fix status:** Đã sửa.
- **Remaining limitations:** Công cụ kiểm tra cấu trúc và một số câu lỗi thời đã biết. Nó không đánh giá nội dung skill có đúng hay không.

### P0-2. `check_lock()` chấp nhận amendment giả
- **Verdict:** CONFIRMED
- **Evidence:** Trên bản sao, engine và policy bị đổi với `sha256_before` sai vẫn được chấp nhận (RR/audit_lock.txt). Hồ sơ EP002 thật không bị ảnh hưởng: hai file được amend khớp cả trước và sau, các phần lập kế hoạch, đếm và kết luận giống hệt commit đã khóa.
- **Root cause:** Hàm coi mọi mục trong `amendment.json` là đúng. Không kiểm tra checksum trước, phạm vi hay phê duyệt.
- **Files changed:** `backend/experiments/lock.py` (mới), `docs/adr/0016-experiment-lock.md` (mới), `skills/experiment-design/SKILL.md`.
- **Cách sửa:** Hồ sơ EP002 được coi là đã đóng: checksum của protocol, registration, approval và amendment được ghi cố định, mọi thay đổi hay amendment thêm đều bị từ chối. Thí nghiệm mới dùng định dạng 2: mỗi file có vai trò, engine, policy, seed, giả thuyết, metric, ngưỡng và protocol không bao giờ được amend, các amendment nối nhau bằng checksum và cần file phê duyệt riêng.
- **Regression test:** `backend/tests/unit/test_experiment_lock.py`, 48 test: 39 hồ sơ giả lập bị phá, 7 cách phá trên bản sao EP002, một amendment hợp lệ và hồ sơ EP002 thật.
- **Fix status:** Bộ kiểm tra mới đã chạy. `ep002.py` **chưa sửa và vẫn còn hàm yếu**, vì chính nó là một trong 31 file bị khóa. Định dạng 2 là thay đổi contract nên chờ duyệt ADR 0016, chưa thí nghiệm nào dùng.
- **Remaining limitations:** Checksum cho biết có thay đổi, không cho biết ai thay đổi. Người có quyền ghi vào repo có thể tự viết file phê duyệt. Việc đó chỉ phát hiện được qua lịch sử Git và người đọc.

## P1

### P1-1. Trạng thái ADR 0015 mâu thuẫn
- **Verdict:** CONFIRMED
- **Evidence:** ADR ghi "proposed", README ghi bước 1 đã duyệt.
- **Root cause:** README được cập nhật khi duyệt VS4.4, dòng trạng thái trong ADR thì không.
- **Files changed:** `docs/adr/0015-multi-run-episode.md` (chỉ dòng trạng thái), `README.md`, `AGENTS.md`, `docs/08-ROADMAP.md`, `skills/manifest.json`, `skills/video-composer/SKILL.md`, `tools/check_skills.py`.
- **Cách sửa:** Mọi nơi cùng ghi: bước 1 đã duyệt, **chưa triển khai**; bước 2 đến 4 mới là đề xuất. Manifest có bốn trạng thái, và "implemented_and_verified" bắt buộc có báo cáo bằng chứng.
- **Regression test:** `test_skill_contract.py`.
- **Fix status:** Đã sửa.
- **Remaining limitations:** ADR 0011 có hai phần bổ sung chưa được duyệt. Tôi giữ nguyên trạng thái đó.

### P1-2. `--workers 1 --check-again`
- **Verdict:** CONFIRMED
- **Evidence:** `args.workers - 1` cho 0, và `render.mjs` chia cho 0.
- **Root cause:** Không kiểm tra đầu vào ở cả hai phía.
- **Files changed:** `backend/cinema/produce.py`, `frontend/scripts/render.mjs`.
- **Cách sửa:** Lần dựng hai dùng 2 worker khi lần đầu dùng 1. Số worker và khoảng frame không hợp lệ bị từ chối trước khi tạo file.
- **Regression test:** `backend/tests/integration/test_produce.py`. Dựng thật: 60 frame của EP001 với 1 và 2 worker giống nhau và giống video đã duyệt (RR/render_checks.txt). Lệnh đầy đủ `cinema.produce --workers 1 --check-again` trên TEST001: cả 3.054 frame giống nhau giữa lần 1 (1 worker) và lần 2 (2 worker) (RR/exact_one_worker.txt).
- **Fix status:** Đã sửa.
- **Remaining limitations:** Với `--draft` (card đồ họa), mục 9 của Quality Gate báo **FAIL** vì vài frame khác nhau. RR/render_checks.txt ghi lại đúng kết quả đó. Đây là giới hạn đã ghi sẵn của `--draft`; bản phát hành không dùng chế độ này.

### P1-3. Provenance thiếu `episode/` và `story/`
- **Verdict:** CONFIRMED
- **Evidence:** Danh sách `sources` cũ chỉ có `backend/cinema`, `frontend/src/cinema`, `frontend/scripts` và hai file frontend.
- **Root cause:** Danh sách thư mục viết tay, không được cập nhật sau ADR 0012.
- **Files changed:** `backend/cinema/produce.py`.
- **Cách sửa:** `sources` gồm các module Python thực sự được nạp, các file tạo ra trang replay, `production/series.json` và `requirements.lock`. Sản xuất dừng nếu một file nguồn đổi giữa chừng. Manifest mới ghi `sources_version: 2`.
- **Regression test:** `test_the_sources_are_what_is_loaded_and_what_the_page_is_built_from`. Lần dựng nháp EP001 ghi 59 file.
- **Fix status:** Đã sửa cho video mới.
- **Remaining limitations:** Manifest cũ không có `sources_version` và vẫn thiếu các file đó. Chúng không được viết lại.

### P1-4. Tên `civilization_zero_pilot_final.mp4` viết cứng
- **Verdict:** CONFIRMED
- **Evidence:** Hằng số `PILOT` trong `compose.py`, dùng cho mọi tập.
- **Root cause:** Tên của tập đầu còn sót lại trong pipeline chung.
- **Files changed:** `backend/cinema/compose.py`, `gate.py`, `produce.py`, `README.md`.
- **Cách sửa:** Mặc định là `<tập>_<phiên bản>_final.mp4`. Tùy chọn `--name` cho tên khác và được ghi vào lệnh dựng lại.
- **Regression test:** `test_the_finished_video_has_a_plain_name_of_its_own`. EP001 dựng nháp với tên cũ: cut, phụ đề, giọng đọc, nội dung hiển thị của 3.367 frame và âm thanh của video cuối đều giống bản đã duyệt. Một file trung gian khác độ dài, xem mục Phát hiện thêm.
- **Fix status:** Đã sửa.
- **Remaining limitations:** Muốn có đúng tên cũ của EP001 thì phải thêm `--name`.

### P1-5. Hai bộ kiểm tra frontmatter
- **Verdict:** PARTIAL
- **Evidence:** Đúng là có hai cách kiểm tra khác nhau. Phần "tự mâu thuẫn về lifecycle" thì không: skill chỉ có `name` và `description`, còn trạng thái, phiên bản và ADR nằm trong `skills/manifest.json`. Khi review, file này chưa được tạo.
- **Root cause:** `check_package.py` có regex riêng.
- **Files changed:** `tools/check_package.py`, `tools/check_skills.py` (commit `731107e`).
- **Cách sửa:** Chỉ còn một cách kiểm tra, trong `check_skills.py`; `check_package.py` gọi lại nó.
- **Regression test:** `test_skill_contract.py`.
- **Fix status:** Đã sửa.
- **Remaining limitations:** Thêm trường vào frontmatter sẽ cần sửa công cụ.

## P2

### P2-1. Seed âm thanh nền viết cứng
- **Verdict:** CONFIRMED
- **Evidence:** `backend/cinema/compose.py:18-19`, seed 2026 và 83.
- **Root cause:** Giá trị của tập đầu.
- **Files changed / Regression test:** Không có.
- **Fix status:** Chỉ đề xuất: thêm trường tùy chọn vào manifest, mặc định (2026, 83). Việc này đổi contract manifest nên nên làm cùng VS4.4.
- **Remaining limitations:** Các tập có cùng kiểu tiếng gió và sóng. Không ảnh hưởng dữ liệu.

### P2-2. `meaning.py` không phân biệt tài nguyên
- **Verdict:** PARTIAL
- **Evidence:** Việc không phân biệt nước và thức ăn đã được báo cáo VS4.1 ghi nhận. Phần các proof mới của EP002 (`chose_by_rule`, `first_difference`, `changed_sides`) chưa phải lỗi, vì các proof này chưa tồn tại.
- **Root cause:** Bộ so sánh được viết cho các proof của EP001.
- **Files changed / Regression test:** Không có.
- **Fix status:** Chỉ đề xuất: mở rộng cùng lúc với proof mới, sau khi sửa ADR 0014. Không đổi ngưỡng.
- **Remaining limitations:** Đến lúc đó, điểm giống nhau về nghĩa giữa một tập về nước và một tập về thức ăn có thể cao hơn thực tế.

### P2-3. Khoảng trống kiểm thử
- **Verdict:** CONFIRMED
- **Evidence:** Trước đợt này không có test nào cho ba nhóm được nêu.
- **Root cause:** Test chỉ đi theo đường chạy bình thường.
- **Files changed / Regression test:** `test_experiment_lock.py`, `test_skill_contract.py`, `test_produce.py`.
- **Fix status:** Đã bổ sung cả ba nhóm.
- **Remaining limitations:** Lần dựng dài với một worker là bằng chứng chạy riêng, không nằm trong bộ test tự động vì quá chậm.

### P2-4. `.venv` phụ thuộc đường dẫn ngoài repo
- **Verdict:** CONFIRMED
- **Evidence:** `.venv/pyvenv.cfg` trỏ tới `C:\AI\qwen-teacher\tools\python\…`. Trên máy này interpreter chạy được (RR/package_checks.txt).
- **Root cause:** Virtual environment của Python luôn ghi đường dẫn tuyệt đối.
- **Files changed:** `skills/windows-dev/SKILL.md`: cách kiểm tra và dựng lại.
- **Regression test:** Không có, đây là tài liệu.
- **Fix status:** Đã bổ sung hướng dẫn. Không đổi môi trường hay ExecutionPolicy.
- **Remaining limitations:** Nếu thư mục `C:\AI\qwen-teacher` bị xóa hoặc chuyển đi, `.venv` sẽ hỏng và phải dựng lại.

## Ba nghi vấn trong mục 3 của review
1. **Chưa chạy lại test:** Đã chạy lại toàn bộ trên máy thật, kết quả ở bảng đầu. Người chạy là bên phát triển, nên đây chưa phải xác nhận độc lập.
2. **Bản sao lưu trên ổ D:** Đã đọc lại và so checksum: PASS. Reviewer vẫn chưa tự kiểm tra được.
3. **Xem và nghe EP001 trên điện thoại:** **Vẫn chờ người thật.** Không có mục nào được tự đánh dấu PASS.

## Phát hiện thêm trong lúc xử lý
- **File âm thanh trung gian không ổn định:** `ambience_ducked.wav` của cùng đầu vào có thể ngắn hơn tới 0,18 giây ở cuối. 12 lần chạy cho 4 độ dài (RR/ducked_length.txt). Phần chung giống hệt nhau, và âm thanh video cuối của EP001 giống nhau từng mẫu trong lần so sánh này. Nguyên nhân là bộ lọc FFmpeg có sẵn, không phải đợt sửa này. Kết quả "IDENTICAL" cho file này ở VS4.1 vì vậy có phần may mắn. Đề xuất: cố định độ dài theo file nền. **Chưa sửa**, vì đây là pipeline âm thanh của EP001.
- **Amendment của EP002 mô tả thiếu:** Nó không nhắc rằng `check_lock` cũng đã được sửa. Hồ sơ giữ nguyên.
- **Bốn module được import nhưng không bị khóa trong EP002:** `backend/cinema/bundle.py`, `backend/story/diagnosis.py`, `backend/app/persistence/migrations.py`, `backend/experiments/__init__.py`. Chúng không đổi từ lúc khóa.
- **Ngày viết cứng:** `backend/cinema/voice.py:203` có ngày 2026-12-31 trong một thông báo. Chưa sửa.

## Cần quyết định
1. Duyệt ADR 0016, phương án 1: đóng hồ sơ EP002, dùng định dạng khóa mới cho các thí nghiệm sau.
2. Re-review độc lập trước khi merge hoặc tiếp tục VS4.4.
