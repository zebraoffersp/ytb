# Skill Alignment V1.1: audit và kết quả
Ngày 2026-12-30. Chi phí 0 USD. Không sửa engine, ADR, spec, database, evidence cũ hay ngưỡng. Không render, không chạy simulation, không gọi API trả phí.

| Hạng mục | Kết quả |
|---|---|
| Baseline 24 skill, nay 26 | PASS |
| Kiểm tra cấu trúc và nội dung skill | PASS (`check_after.txt`; trước khi sửa: `check_before.txt`) |
| `tools/check_package.py` | PASS |
| Test cho tool kiểm tra (21 lỗi cố ý đều bị bắt) | PASS, `backend/tests/unit/test_skill_contract.py` |
| Toàn bộ unit test backend | PASS, `unit_tests.txt` |

## 1. Audit 24 skill, AGENTS.md, CLAUDE.md, README.md
| Loại | Tìm thấy | Xử lý |
|---|---|---|
| Lỗi thời | AGENTS.md: "specification at handoff, not working code" | đã thay bằng bảng trạng thái |
| Lỗi thời | CLAUDE.md và README.md gửi người đọc tới START_V1, prompt của M0 | dùng NEXT_MILESTONE; START_V1 giữ nguyên nội dung, thêm một dòng ghi rõ là hồ sơ |
| Lỗi thời | AGENTS.md chỉ cho làm kịch bản ở VS1, VS2 và hình ở VS3, trong khi VS4 đã được duyệt | đổi thành "milestone đã duyệt", vẫn phải duyệt từng bước |
| Lỗi thời | README, roadmap: VS4.1 và VS4.3 "chờ duyệt" | đã cập nhật |
| Lỗi thời | story-export: "no V2 implementation" dù `story.report` đã chạy | thêm mục State |
| Lỗi thời | check_package in "Engine NOT implemented/tested" | nay ghi "engine is not tested here" |
| Hardcode tập phim | visual-identity: màu của năm cư dân | đọc từ production/series.json |
| Hardcode tập phim | voice-direction: cách đọc 083, chỗ nghỉ sau "Emptied.", 31 câu, 120 s, file giọng của EP001 | chuyển thành một dòng ví dụ |
| Hardcode ngày | voice-direction: mốc nhà cung cấp dừng giọng mặc định | thay bằng yêu cầu kiểm tra nhà cung cấp tại lúc sản xuất |
| Đường dẫn không tồn tại | Không có file thiếu trong 24 skill. AGENTS.md có `Mx/report.md` là chỗ điền | đổi thành `<milestone>` |
| Trùng lặp | Hai câu giống nhau ở 10 skill cũ (mô tả và lệnh dừng) | mô tả viết riêng từng skill; quy tắc dừng chỉ còn ở AGENTS.md |
| Mâu thuẫn | series-continuity và docs/SERIES_CONTINUITY.md bắt thêm màu vào art.ts; code đọc từ series.json và manifest | đã sửa cả hai |
| Mâu thuẫn | "no provider call before M3" trong khi giọng đọc đã được duyệt và gọi | ghi rõ là model ngôn ngữ; giọng đọc vẫn theo quy tắc riêng, không nới |
| Mô tả như đã có | hybrid-ai, api-dashboard, story-export (gói export) không nói là chưa làm | thêm mục State, ghi **Not built** |

Skill không cần sửa nội dung: audience-retention, episode-quality-gate, sound-design, storytelling.

## 2. Hai skill mới
- `experiment-design`: từ câu hỏi, giả thuyết, khóa protocol, đăng ký seed, tới kiểm tra độc lập và verdict. Chưa có tool chạy được mọi protocol; skill nói rõ điều này.
- `youtube-packaging`: tiêu đề, thumbnail, mô tả, chapter, khai báo, bình luận ghim, duyệt tay. Các con số chính sách nằm ở docs/YOUTUBE_COMPLIANCE.md kèm địa chỉ chính thức và ngày đọc, không nằm trong skill.

## 3. Hợp đồng skill
`skills/manifest.json` ghi phiên bản, trạng thái, ADR, file code và phần chưa làm của từng skill, cùng trạng thái 15 ADR. `tools/check_skills.py` báo riêng hai phần:
- **STRUCTURE**: metadata, tên trùng, tham chiếu thiếu, routing, ADR, manifest. Đây là sự thật kiểm được.
- **CONTENT**: dữ liệu tập phim, ngày cố định, câu trùng, cụm từ lỗi thời. Đây chỉ là mẫu nhận dạng. PASS không có nghĩa quy tắc đúng; người vẫn phải đọc.

Ví dụ về giới hạn đó: trong lúc viết có một tên trường không tồn tại trong manifest tập phim. Tool không bắt được, chỉ thấy khi đối chiếu tay với code.

## 4. Chưa xử lý
| Vấn đề | Vì sao |
|---|---|
| ADR 0015 vẫn ghi "proposed" dù bước 1 đã duyệt | batch này không sửa ADR; cập nhật cùng VS4.4. Manifest đã ghi lần duyệt |
| ADR 0011 ghi hai phần bổ sung "not approved yet" | cần người dùng xác nhận; không tự sửa |
| `backend/cinema/voice.py` có câu báo lỗi chứa mốc 2026-12-31 | là code, ngoài phạm vi; điều kiện chặn vẫn đúng, chỉ câu chữ sẽ cũ |
| docs/09-WINDOWS.md mô tả lệnh chưa có | tài liệu bàn giao gốc; README ghi khác biệt và skill windows-dev chỉ rõ README là bản đúng |
| Thumbnail 1280 x 720 | YouTube cho phép (tối thiểu rộng 640) nhưng khuyến nghị 3840 x 2160; đổi thì phải sửa code |
| Mô tả, chapter, bình luận ghim chưa có schema | chưa được yêu cầu |
| Trang chính sách quảng cáo mới đọc một phần từ trước | cần đọc đủ trước khi đăng; không thuộc batch này |

## Lệnh
```
python tools/check_skills.py
python tools/check_package.py
python -m pytest backend/tests/unit -q
```
