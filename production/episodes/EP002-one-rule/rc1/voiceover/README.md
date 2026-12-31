# Gói thu giọng EP002
Chưa thu và chưa gọi dịch vụ nào. Kịch bản phải được bạn duyệt trước.

| Mục | Giá trị |
|---|---|
| Văn bản sẽ gửi | `narration_lines.json`: 25 câu, 2.087 ký tự. Không gửi database hay dữ liệu khác |
| Giọng đề xuất | Giọng của EP001: ElevenLabs, `eleven_multilingual_v2`, Darian, tốc độ 0,9 |
| Chi phí ước tính | 0,21 USD cho một lượt, theo giá 0,10 USD cho 1.000 ký tự ghi trong `spec/voice.pilot.json` |
| Ngân sách nên duyệt | Tối đa 5.000 ký tự và 0,50 USD, gồm cả lần thu lại. Bằng mức của EP001 |
| Thời lượng | Dự kiến 170 giây, giới hạn 180 giây. Giọng chậm hơn thì pipeline rút khoảng lặng trước, không tăng tốc giọng |

## Cách đọc
- Bình tĩnh, tò mò, như kể một phát hiện. Không thương cảm, không giật gân.
- 083 đọc là "zero eight three", 060 đọc là "zero six zero". Văn bản đã viết sẵn như vậy.
- Tách rõ "World A", "World B", "World C". Đây là thông tin quan trọng nhất của mỗi câu.
- Nghỉ một nhịp sau các câu hỏi ở cảnh 2, 7, 10 và 12.
- Cảnh 8: nghỉ ngắn trước mỗi con số, vì con số trên hình hiện đúng lúc được đọc.
- Cảnh 1 và cảnh 10 đọc cùng nhịp, để hai lần gục có trọng lượng như nhau.

## Các bước sau khi duyệt
1. Tạo file khóa kịch bản cho `storyboard.json` như EP001 (`script_lock.json`).
2. Tạo file cài đặt giọng của EP002 với ngân sách đã duyệt.
3. Thu, nghe, ghi checksum của bản thu vào manifest.
4. Render lại ở chế độ chính xác. Hình tự khớp theo thời điểm từng chữ được đọc.
