# EP002 bản cuối: báo cáo chất lượng
Ngày 2026-12-31, nhánh `vs4.5`. Người làm và người tự kiểm tra là Claude. **Bản cuối chưa được người nào nghe hoặc duyệt.** Kịch bản, tiêu đề, thumbnail 1 và ngân sách giọng đã được người dùng duyệt.

## Chín kiểm tra kỹ thuật
Render exact, hai lượt đầy đủ, 43 phút: **9 PASS, 0 BLOCKED, 0 FAIL.** 4.944 khung hình được so với database. Lượt thứ hai cho cùng mã ảnh ở mọi khung.

Thumbnail render lại lệch file đã duyệt 16 trên 921.600 điểm ảnh, mỗi điểm một mức màu. File người dùng đã duyệt được giữ nguyên.

## Âm thanh
| | |
|---|---|
| Giọng | Darian, 24 câu, khoảng 128 giây lời đọc |
| Âm lượng | −16,6 LUFS, đỉnh −2,2 dBFS |
| Đã dùng | 2.245 trên 5.000 ký tự; 0,2245 trên 0,50 USD |

Máy đo được âm lượng, cắt tiếng và độ khớp phụ đề. Phát âm, nhịp và cảm xúc cần người nghe.

## Cổng biên tập
| Cổng | Kết quả | Còn thiếu |
|---|---|---|
| Bằng chứng, kỹ thuật, bản quyền, độ giống EP001, liên tục series | PASS | |
| Chính sách | BLOCKED | Ba mục cần người xem: nội dung rập khuôn, nội dung tổng hợp, phù hợp quảng cáo |
| Phê duyệt | BLOCKED | Video cuối; quyền và chính sách |

Điểm của người chưa có. Cổng cần ít nhất 85 trên 100 trước khi báo sẵn sàng đăng.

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
| Backend | 742/742, sáu phần song song |
| Playwright | 14/14 |
| Frontend build | PASS |
| Package, 29 skill, archive 142 file và 38 database | PASS |
| 772 checksum cũ, gồm EP001, và 149 checksum thí nghiệm | Không đổi |
| Engine, ngưỡng, golden hash | Không đổi |

## Video
| File trong `review/` | Cỡ | SHA-256 |
|---|---|---|
| `EP002_final_1080p.mp4` | 129,5 MB | `6282c0aa3d71dd510e94ff10c5deb598b8bb89a540455a9b057aadc0f71a97ed` |
| `EP002_final_review_720p.mp4` | 18,8 MB | `d71bc023ba432135a4e89a95a627cfb7cc3b46ed7e242c802c4d97c55d416db9` |

Hai file chỉ nằm trên máy của người dùng. Bản ghi render: `artifacts/evidence/EP002-FINAL/production/`.

## Điểm yếu đã biết
- "But what about everyone else?" ở 0:55 chỉ dài 1,4 giây, dù đã thu 13 lần.
- Bảy con số trong khoảng 40 giây ở cảnh 8 đến 10; năm biểu đồ cùng một kiểu nền.
- Chưa có người xem thử trên điện thoại.
- Người khác không render lại được từ GitHub, vì database của World B và C không nằm ở đó.
