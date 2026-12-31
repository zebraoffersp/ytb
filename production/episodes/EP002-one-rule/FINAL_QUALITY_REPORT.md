# EP002 bản cuối, Visual Identity V2: báo cáo chất lượng
Ngày 2026-12-31, nhánh `vs4.5`. Người làm và người tự kiểm tra là Claude. Người dùng đã duyệt bản hình cũ ngày 2026-12-31. **Bản này vẽ lại toàn bộ hình theo Visual Identity V2 và chưa được duyệt.** Kịch bản, tiêu đề và ba mục chính sách vẫn giữ duyệt cũ. Còn thiếu điểm bảy tiêu chí.

## Chín kiểm tra kỹ thuật
Render exact, hai lượt đầy đủ, 57 phút: **9 PASS, 0 BLOCKED, 0 FAIL.** 4.944 khung hình được so với database. Lượt thứ hai cho cùng mã ảnh ở mọi khung.

Bản dựng (`cut.json`) giống hệt bản hình cũ, nên thời điểm của mọi câu, cảnh và biểu đồ không đổi. Hai thumbnail được vẽ lại, cùng chủ thể, giờ và chữ.

## Kiểm tra hình bằng mắt
Đã xem ảnh tĩnh qua tám vòng sửa, một bản nháp trọn phim và khung hình của file cuối. Những gì đã sửa sau khi xem:

| Thấy gì | Đã sửa |
|---|---|
| Đường bờ có vệt nhọn ở góc | Tự tính đường bờ thay cho nét viền có sẵn |
| Vòng sáng của nhân vật bị luống ruộng che | Đưa vòng sáng lên trên mặt ruộng |
| Gợn nước phủ lên người 083 | Đưa gợn nước xuống lớp mặt đất |
| 060 chìm vào ruộng ở thumbnail 1 | Đổi ánh sáng và tập trung sáng vào 060 |
| Đốm ăn uống ở thumbnail gây hiểu sai | Thumbnail không hiện dấu hành động |
| Túi đeo của cư dân không có trong dữ liệu | Bỏ |

`verify.py` có thêm một phép so: mỗi dấu GATHER, DRINK hay EAT trên hình phải có đúng sự kiện đó trong database.

## Âm thanh
| | |
|---|---|
| Giọng | Darian, 24 câu, khoảng 128 giây lời đọc |
| Âm lượng | −16,6 LUFS, đỉnh −2,2 dBFS |
| Đã dùng | 2.245 trên 5.000 ký tự; 0,2245 trên 0,50 USD |

Máy đo được âm lượng, cắt tiếng và độ khớp phụ đề. Bản thu là bản người dùng đã nghe và chấp nhận; không gọi lại nhà cung cấp giọng đọc.

## Cổng biên tập
| Cổng | Kết quả | Còn thiếu |
|---|---|---|
| Sáu cổng, gồm chính sách | PASS | |
| Phê duyệt của người | BLOCKED | Video mới, thumbnail 1 mới |
| Điểm của người | BLOCKED | Bảy điểm của người dùng |

Tổng điểm cần ít nhất 85 trên 100 thì cổng mới báo sẵn sàng đăng.

Độ giống EP001 không đổi so với RC2; mức 0,32 ở phần sự kiện đã được người dùng chấp nhận.

## Thời gian đọc biểu đồ
Giọng thật nhanh hơn dự kiến, nên video còn 164,8 giây thay vì 169,9 giây. Pipeline giữ mỗi biểu đồ hiện đủ ít nhất lâu như ở RC2. Không có cảnh báo nào.

| Cảnh | Biểu đồ | Hiện (s) | Hiện đủ (s) | Để đọc (s) | Mức tối thiểu (s) |
|---|---|---|---|---|---|
| 4 | Hai suối | 5,1 | 3,4 | 2,6 | 3 |
| 5 | Phép tính luật B | 8,4 | 4,5 | 3,7 | 4 |
| 6 | Phép tính luật C | 10,8 | 4,1 | 3,3 | 4 |
| 8 | Ba trung vị | 17,5 | 6,0 | 5,2 | 5 |
| 9 | Suối gần cạn | 11,1 | 3,8 | 3,0 | 3 |
| 10 | Đổi suối | 10,8 | 4,0 | 3,2 | 3 |
| 13 | Hai tổng | 9,0 | 3,6 | 2,8 | 3 |
| 14 | Bảng 100 cư dân | 18,1 | 7,3 | 6,5 | 6 |
| 15 | 12 đảo | 10,2 | 3,5 | 2,7 | 3 |

Mức tối thiểu là hướng dẫn của dự án, so với cột "Hiện đủ". Thời gian dự kiến trước khi thu nằm ở `timing_report.md`.

## Hồi quy
| Kiểm tra | Kết quả |
|---|---|
| Backend | 743/743, sáu phần song song |
| Playwright | 15/15 |
| Frontend build | PASS |
| Package, 29 skill, archive 142 file và 38 database | PASS |
| 772 checksum cũ, gồm EP001, và 149 checksum thí nghiệm | Không đổi |
| Engine, ngưỡng, golden hash | Không đổi |

## Video
| File trong `review/` | Cỡ | SHA-256 |
|---|---|---|
| `EP002_final_1080p.mp4` | 158,9 MB | `50cf67d2731d7924be772171e60227203368bad768ebc740018da077bd7cbc36` |
| `EP002_final_review_720p.mp4` | 18,8 MB | `a2e3855157ea5b890e04a3cee3df06ca46e167f41b067ba2fcc493af94d2aede` |

Hai file chỉ nằm trên máy của người dùng. Bản ghi render: `artifacts/evidence/EP002-DIORAMA/production/`. Bản hình cũ: `artifacts/evidence/EP002-FINAL/`.

## Điểm yếu đã biết
- Chỉ có hai thumbnail; EP001 giữ hình cũ nên khác EP002.
- Địa hình rút thăm từng ô, nên không có vùng rừng hay đồng lớn.
- "But what about everyone else?" ở 0:55 chỉ dài 1,4 giây, dù đã thu 13 lần.
- Bảy con số trong khoảng 40 giây ở cảnh 8 đến 10; năm biểu đồ cùng một kiểu nền.
- Chưa có người xem nào ngoài người dùng.
- Người khác không render lại được từ GitHub, vì database của World B và C không nằm ở đó.
