# EP002: báo cáo cuối của đợt VS4.5 đến VS4.7
Ngày 2026-12-31, nhánh `vs4.5`. Chi phí: **0 USD**. Người làm và người tự kiểm tra là Claude; review độc lập chưa làm. **EP002 chưa được ai duyệt và chưa sẵn sàng để đăng**: còn thiếu giọng đọc và quyết định của người dùng.

## Kết quả
| Phần | Trạng thái | Ở đâu |
|---|---|---|
| Editorial Gate cho nhiều thế giới | Xong | `backend/editorial/branches.py`, schema v2 trong `spec/editorial/`, ADR 0015 |
| Kịch bản EN và VI, 12 cảnh, 25 câu, 170 giây | Ứng viên, chờ duyệt | `script_en.md`, `script_vi.md`, `storyboard.json` |
| Biểu đồ thí nghiệm trong video | Xong | `backend/cinema/study.py`, `frontend/src/cinema/study.ts` |
| Lỗi P1 `ambience_ducked.wav` | Đã sửa, có test | `backend/tests/integration/test_audio.py` |
| Video 1080p, tiếng nền, chưa có lời đọc | Xong, chế độ exact, hai lượt | `artifacts/ep002/rc1/preview_ambience.mp4` (197 MB) |
| Bản xem nhỏ 720p | Xong, 18,8 MB | `review/EP002_preview_720p.mp4` |
| Phụ đề EN và VI | Xong theo thời gian dự kiến | `subtitles/` |
| Gói giọng đọc | Xong, chưa thu | `voiceover/` |
| 5 tiêu đề, 3 thumbnail, mô tả, chương, bình luận ghim, khai báo, checklist | Ứng viên | `title_thumbnail_candidates.md`, `thumbnails/`, `publishing/` |
| Trang duyệt | Xong, đã mở thử bằng Edge ở cỡ máy tính và điện thoại | `HUMAN_REVIEW.html` |

Hai file video chỉ nằm trên máy của người dùng. SHA-256:
- `preview_ambience.mp4`: `31e15efff2d36eafbcfd882f71ad109c6aa4f1e3811ffcfb254af1745a838aaf`
- `EP002_preview_720p.mp4`: `a89605002ea8fd8222e371e6aa4563eb1fb8b858ceaaa51977bbae3fa1be051f`

## Chín kiểm tra kỹ thuật
| Kết quả | Kiểm tra |
|---|---|
| PASS (7) | hình khớp dữ liệu, lời khớp bằng chứng, không bịa, khung hình không lỗi, hình nhất quán, có nhãn mô phỏng, render lại giống hệt |
| BLOCKED (2) | âm thanh sạch và phụ đề khớp giọng: chưa có giọng đọc |

5.099 khung hình được so với database. Lượt render thứ hai cho cùng mã ảnh ở mọi khung. Tổng thời gian 53 phút.

## Cổng biên tập
| Cổng | Kết quả | Còn thiếu |
|---|---|---|
| Bằng chứng | PASS | |
| Tính liên tục của series | PASS | |
| Độ giống EP001 | PASS theo ngưỡng cũ | Kịch bản 0,027; mạch kể 0,189; sự kiện 0,25; đóng góp 0,014. Ngưỡng xem lại 0,35. **Người dùng vẫn cần đọc** |
| Kỹ thuật | BLOCKED | Giọng đọc và video cuối |
| Bản quyền | BLOCKED | Quyền thương mại của giọng đọc chưa xác nhận |
| Chính sách | BLOCKED | Bốn mục chờ người dùng |
| Phê duyệt | BLOCKED | Cả tám mục, tôi không điền mục nào |

## Hồi quy
| Kiểm tra | Kết quả |
|---|---|
| Backend | 719/719, chạy song song sáu phần |
| Playwright | 13/13 |
| Package, 26 skill, archive và 38 database | PASS |
| 772 checksum cũ (gồm EP001), 149 checksum của thí nghiệm | Không đổi |

Không đổi engine, thí nghiệm, ngưỡng hay EP001. Không chạy simulation mới. `artifacts/evidence/VS4.5/trips.json` là số đếm từ các run đã lưu.

Registry chuyển sang phiên bản 2 vì có tập nhiều thế giới; mục của EP001 giữ nguyên nội dung.

## Điểm yếu đã biết
- Thời lượng và phụ đề theo tốc độ đọc dự kiến. Khi có giọng thật phải render lại, và mốc chương sẽ đổi.
- Cảnh 8 và 9 có năm con số lớn trong khoảng 35 giây; từ "median" không được giải thích.
- Ở cảnh 11, lưới 100 cư dân che phần lớn bản đồ nơi cư dân gục.
- Chữ trên hình chỉ được xem ở cỡ thu nhỏ. Chưa có người thật xem trên điện thoại hay nghe tiếng nền.
- Người khác không render lại được từ GitHub, vì database của World B và C không nằm ở đó.
- Các ngưỡng độ giống là phán đoán, không so với video của người khác.

## Quyết định cần người dùng
1. Duyệt hoặc sửa kịch bản.
2. Giọng đọc: ngân sách (một lượt khoảng 2.087 ký tự, ước tính 0,21 USD) và có giữ giọng Darian không.
3. Tiêu đề và thumbnail. Đề xuất: tiêu đề 1, thumbnail 1.
4. Xem lại độ giống EP001.
5. Xem trên điện thoại.
6. Mục khai báo nội dung tổng hợp của YouTube.
7. Sau review độc lập: có gộp `vs4.5` vào `main` không.
