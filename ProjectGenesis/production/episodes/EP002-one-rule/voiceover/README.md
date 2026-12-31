# Gói thu giọng EP002 RC2
Chưa thu và chưa gọi dịch vụ nào. Cần kịch bản được duyệt và một ngân sách riêng cho EP002. Ngân sách của EP001 không dùng được cho tập này.

Số ký tự, chi phí và thời lượng ở `RC2_TTS_ESTIMATE.md`. Văn bản sẽ gửi là `narration_lines.json`, không kèm database hay dữ liệu khác.

## Giọng
Darian như EP001: ElevenLabs, `eleven_multilingual_v2`, tốc độ 0,9. Đọc như phim tài liệu: tự nhiên, rõ chữ, nhịp vừa. Không giật gân, không thương cảm, không giọng quảng cáo.

## Cách đọc
| Chỗ | Cách đọc |
|---|---|
| Số cư dân | 083 là "zero eight three", 060 là "zero six zero". Văn bản gửi đi đã viết như vậy. Đọc liền, không nhấn từng số |
| Tên thế giới và luật | Nhấn nhẹ chữ A, B, C; đó là thông tin chính của câu |
| Cảnh 1 sang 2 | Không vội. Nghỉ ngắn sau "collapses" để cú cắt hình có chỗ |
| Cảnh 4 đến 6 | Chậm hơn một chút. Người xem đang theo một phép tính |
| Cảnh 8 | Nghỉ sau "the median", rồi nghỉ ngắn trước mỗi con số |
| Cảnh 9, 10 | Hạ giọng ở số thứ hai ("less than one", "five") |
| Cảnh 12 | Nghỉ một nhịp trước "But zero six zero does." |
| Cảnh 14 | Bốn con số cùng nhịp, cùng độ nhấn. Không nhóm nào quan trọng hơn |
| Cảnh 16 | Câu hỏi cuối đọc như hỏi thật, không gợi ý đã có câu trả lời |

## Sau khi duyệt
1. Khóa kịch bản của `storyboard.json` (`script_lock.json`, như EP001).
2. Tạo file cài đặt giọng của EP002 với ngân sách đã duyệt.
3. Thu, nghe hết, ghi checksum vào manifest.
4. Render lại ở chế độ exact. Hình tự khớp với từng chữ được đọc; đọc lại cảnh báo thời gian đọc biểu đồ.
