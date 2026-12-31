# EP002 RC2: ước tính giọng đọc
Chưa gửi gì tới dịch vụ nào. Chi phí đến nay của RC2: **0 USD**.

| Mục | Giá trị | Cách tính |
|---|---|---|
| Số câu | 24 | `voiceover/narration_lines.json` |
| Tổng ký tự | **1.897** | Đếm trên đúng văn bản sẽ gửi, số viết thành chữ. RC1 là 2.087 |
| Credit cho một lượt | khoảng 1.897 | Giả định 1 credit mỗi ký tự với `eleven_multilingual_v2`; cần đối chiếu gói cước trước khi thu |
| Chi phí một lượt | khoảng **0,19 USD** | 0,10 USD cho 1.000 ký tự, giá ghi trong `spec/voice.pilot.json` |
| Thời lượng nói | 129 đến 138 giây | 138 giây theo kế hoạch 145 từ mỗi phút; 129 giây theo tốc độ thật của Darian ở EP001 (1.377 ký tự trong 93,4 giây) |
| Thời lượng video | 161 đến 170 giây | Bản hiện tại 169,9 giây; giọng nhanh như EP001 thì ngắn hơn khoảng 9 giây |
| Giới hạn cứng | 180 giây | Giọng chậm hơn khoảng 7% vẫn vừa, chưa cần rút khoảng lặng. Thời gian đọc biểu đồ không bị rút |

## Ngân sách cần duyệt
EP002 hiện chưa có ngân sách nào, nên cần duyệt mới toàn bộ: **tối đa 5.000 ký tự và 0,50 USD**, gồm cả thu lại.

| Dùng cho | Ký tự |
|---|---|
| Một lượt đầy đủ | 1.897 |
| Thu lại từng câu hoặc một lượt nữa | 1.897 |
| Dự phòng | 1.206 |

Ngân sách của EP001 không được dùng cho tập này. Pipeline dừng khi chạm một trong hai mức. Không mua credit hay nâng gói.

## Điều kiện trước khi thu
1. Người dùng duyệt kịch bản tiếng Anh.
2. Người dùng duyệt ngân sách trên và giọng Darian.
3. Gói dịch vụ còn hiệu lực và còn quyền thương mại vào ngày thu.
4. Khóa API chỉ nằm trong biến môi trường `GENESIS_TTS_API_KEY`. Khóa từng dán vào chat nên được đổi trước.
