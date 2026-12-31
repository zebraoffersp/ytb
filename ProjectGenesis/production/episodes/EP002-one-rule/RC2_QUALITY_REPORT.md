# EP002 RC2: báo cáo chất lượng
Ngày 2026-12-31, nhánh `vs4.5`. Người làm và người tự kiểm tra là Claude. **RC2 chưa được người nào duyệt.**

## Chín kiểm tra kỹ thuật
Render exact, hai lượt đầy đủ, 48 phút. Bản ghi: `artifacts/evidence/VS4.8/production/`.

| Kết quả | Kiểm tra |
|---|---|
| PASS (7) | hình khớp dữ liệu, lời khớp bằng chứng, không bịa, khung hình không lỗi, hình nhất quán, có nhãn mô phỏng, render lại giống hệt |
| BLOCKED (2) | âm thanh sạch, phụ đề khớp giọng: chưa có giọng đọc |

5.097 khung hình được so với database. Lượt thứ hai cho cùng mã ảnh ở mọi khung.

## Cổng biên tập
| Cổng | Kết quả | Còn thiếu |
|---|---|---|
| Bằng chứng, liên tục series, độ giống EP001 | PASS | |
| Kỹ thuật | BLOCKED | Giọng đọc và video cuối |
| Bản quyền | BLOCKED | Quyền thương mại của giọng đọc |
| Chính sách | BLOCKED | Bốn mục chờ người dùng |
| Phê duyệt | BLOCKED | Cả tám mục, không mục nào được điền thay |

## Độ giống EP001
| So sánh | RC1 | RC2 | Ngưỡng xem lại |
|---|---|---|---|
| Kịch bản | 0,027 | 0,040 | 0,35 |
| Mạch kể | 0,189 | 0,222 | 0,35 |
| Sự kiện | 0,25 | **0,32** | 0,35 |
| Đóng góp biên tập | 0,014 | 0,014 | 0,35 |

Đạt ngưỡng cũ, nhưng **RC2 giống EP001 hơn RC1**, và phần sự kiện chỉ còn cách ngưỡng 0,03. Lý do là cảnh 11 quay lại suối nơi 083 gục, theo chỉ thị. Người dùng nên tự quyết định. Các số chỉ so trong series.

## Thời gian đọc biểu đồ
Hướng dẫn nội bộ của dự án, không phải tiêu chuẩn YouTube, và không làm trượt cổng nào. "Để đọc" đã trừ 0,5 giây tìm vị trí và 0,3 giây mờ dần.

| Cảnh | Biểu đồ | Hiện (s) | Hiện đủ (s) | Để đọc (s) | Mức tối thiểu (s) |
|---|---|---|---|---|---|
| 4 | Hai suối | 5,5 | 3,4 | 2,6 | 3 |
| 5 | Phép tính luật B | 9,1 | 4,5 | 3,7 | 4 |
| 6 | Phép tính luật C | 12,5 | 4,1 | 3,3 | 4 |
| 8 | Ba trung vị | 16,4 | 5,5 | 4,7 | 5 |
| 9 | Suối gần cạn | 11,8 | 3,7 | 2,9 | 3 |
| 10 | Đổi suối | 11,3 | 3,2 | 2,4 | 3 |
| 13 | Hai tổng | 8,6 | 3,2 | 2,4 | 3 |
| 14 | Bảng 100 cư dân | 16,4 | **7,3** | 6,5 | 6 |
| 15 | 12 đảo | 10,1 | 3,2 | 2,4 | 3 |

Mức tối thiểu so với cột "Hiện đủ". Không có cảnh báo nào. RC1 bị cảnh báo hai lần.

## Cỡ hình
Tôi xem khung hình ở 1920×1080, 1280×720, 960×540 và 640×360. Số, tiêu đề biểu đồ và phụ đề đọc được ở cả bốn cỡ. Chữ nhỏ nhất ở 640×360 là chú giải "Where residents collapsed", "−2 for each" và ghi chú ở bảng cảnh 4. Đây **không phải** kiểm tra trên điện thoại thật.

## Hồi quy
| Kiểm tra | Kết quả |
|---|---|
| Backend | 739/739, sáu phần song song |
| Playwright | 14/14 |
| Frontend build | PASS |
| Package, 29 skill, archive 142 file và 38 database | PASS |
| 772 checksum cũ, gồm EP001 | Không đổi |
| Engine, thí nghiệm, ngưỡng, golden hash | Không đổi |

So với RC1 có thêm 20 test backend, chủ yếu cho bốn P1, và một test Playwright. Hai chỗ trong test cũ chỉ đổi nơi lấy dữ liệu: một test trỏ tới câu tương đương của kịch bản mới, một test đọc storyboard RC1 cho kiểu biểu đồ cũ.

Khung biểu đồ trống ban đầu bị kiểm tra "khung hình gần như trống" báo lỗi. Kiểm tra đo dung lượng ảnh, nên tôi thêm lưới nền mảnh thay vì đổi ngưỡng. Nền này không mang dữ liệu.

## Video
| File trong `review/` | Cỡ | SHA-256 |
|---|---|---|
| `EP002_RC2_review_720p.mp4` | 18,6 MB | `f5f72f767980fb682babc6de247e92961242022c3b11689c2e5b9db24a66eb23` |
| `EP002_RC2_preview_1080p.mp4` | 136 MB | `1dd51e3dca302e33ef79c7a94f94ba29d5fc7d4a63d3ff3429633845177ceccf` |

Thời lượng 169,9 giây. Hai file chỉ nằm trên máy của người dùng.

## Điểm yếu đã biết
- Chưa có giọng đọc; thời lượng, phụ đề và mốc chương sẽ đổi khi thu.
- Bảy con số trong khoảng 40 giây ở cảnh 8 đến 10.
- Năm biểu đồ có cùng một kiểu nền; người xem có thể thấy đều đều. Cần người xem thử.
- Chưa có người thật xem trên điện thoại hay nghe tiếng nền.
- Người khác không render lại được từ GitHub, vì database của World B và C không nằm ở đó.
