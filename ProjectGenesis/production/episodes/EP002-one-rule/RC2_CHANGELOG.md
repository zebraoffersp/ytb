# EP002 RC2: thay đổi so với RC1
RC1 giữ nguyên trong `rc1/`, `artifacts/ep002/rc1/`, `artifacts/evidence/VS4.6/` và `review/EP002_preview_720p.mp4`.

| | RC1 | RC2 |
|---|---|---|
| Cảnh / câu | 12 / 25 | 16 / 24 |
| Từ / ký tự gửi đọc | 25 câu, 2.087 ký tự | 334 từ, 1.897 ký tự |
| Thời lượng | 169,97 giây | 169,9 giây |
| Biểu đồ trên nền riêng | Không | 5 |

## Kịch bản
- Hook mới: "In one world, Resident 083 collapses. In another world, same moment, the same resident is perfectly healthy."
- Ba luật được gọi là Rule A, B, C và mỗi luật có một câu bằng lời thường.
- "Median" được giải thích khi dùng lần đầu.
- Hồi tưởng về 060 ở suối của 083, trước bước ngoặt.
- Kết quả của đảo gốc (51 và 31) tách khỏi kết quả của 12 đảo khác.
- Câu hỏi kết xuất hiện một lần.

## Hình
- Hook khớp cảnh: cùng ô, cùng cỡ hình, máu 0 rồi 100. Lời đọc không còn chạy trước số máu.
- Phép tính của luật B và C hiện từng dòng: nước, bước đi, cư dân đang tới, điểm.
- Trung vị thành ba thanh ngang thay cho 36 chấm.
- Hai tỉ lệ về chuyến đi thành hai cảnh.
- Bản đồ gục và bảng 100 cư dân thành hai cảnh. Cả hòn đảo nằm trong khung; không dấu nào bị che.
- Nhãn ngắn NEAREST, STOCK-AWARE, CROWD-AWARE.
- Cây phía trước mờ đi khi che nhân vật; tua nhanh dùng ánh sáng ban ngày.

## Pipeline
- Cảnh biểu đồ lấp khung và `hold`, tức thời gian đọc không bị rút (`docs/adr/0015-multi-run-episode.md`, phần VS4.8).
- `backend/cinema/reading.py`: đo thời gian hiện, thời gian hiện đủ, thời gian để đọc; cảnh báo khi thiếu.
- Từ chối thống kê nhiều đảo đặt trên dữ liệu của một thế giới.
- Năm kiểm tra bằng chứng mới, gồm phép tính "vì có người đang tới".
- Bốn skill có thêm hướng dẫn. Không có skill mới.

## Không đổi
Engine, 38 run, đăng ký thí nghiệm, EP001, golden hash, ngưỡng của Quality Gate và của Originality Engine, bản sửa tiếng nền.
