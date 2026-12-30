# Giọng narrator thương hiệu: danh sách nghe thử
**Cập nhật cùng ngày:** đã thu mẫu ba giọng Darian, Wyatt, Sawyer; chọn Darian (voice_license.md). Caleb bị bỏ vì mô tả "casual, slight smile". Phần dưới là danh sách ban đầu, trước khi có key.

Các giọng Default (gồm Brian, Roger, Chris, Bill) hết hạn ngày 2026-12-31. Giọng của cả series không thể dùng loại này; chương trình đã được chỉnh để từ chối. ElevenLabs thay bằng giọng "Infinity" và nói các giọng này không có thời hạn.

| Thứ tự nghe | Giọng | Voice ID | Thay cho | Lý do đưa vào danh sách |
|---|---|---|---|---|
| 1 | Sawyer - Midnight Storyteller | 8dEUmyPMdDdK91vboYih | Brian | Tên gợi ý giọng kể trầm |
| 2 | Caleb - Trusted Guide | AaOhDHYJ1XLZk74lXhdE | Chris | Tên gợi ý giọng dẫn giải tự nhiên |
| 3 | Darian - Warm Grounded Storyteller | gOupLcAkjEnguROwi4oS | Roger | Tên gợi ý giọng kể ấm, chắc |

Thứ tự này chỉ dựa trên tên gọi. Trang nguồn không ghi giọng vùng, độ trầm, giá riêng, quyền thương mại, hay việc có chạy tốt với Multilingual v2 không. Chương trình sẽ kiểm tra nhãn American, giá riêng và gói dịch vụ qua tài khoản trước khi gửi lời.

Nguồn, đọc ngày 2026-12-30: https://elevenlabs.io/docs/help-center/product/voices/my-voices/what-are-default-voices.md

## Các bước khi có key
1. Người dùng thêm ba giọng trên vào tài khoản (Voice Library) và đặt `GENESIS_TTS_API_KEY`. Tài khoản phải có gói trả phí đang hoạt động; dự án không tự mua.
2. `cinema.voice --account`: không gửi lời. Dừng nếu gói, quyền hoặc hạn mức không đạt.
3. `--sample` cho từng giọng: cảnh 1. So phát âm "zero eight three", sắc thái, tốc độ.
4. Người dùng nghe và chọn; ghi voice ID vào `series.json` và `spec/voice.pilot.json`.
5. `--out`: thu cả kịch bản, rồi dựng video với `--voice`.

| Ngân sách | Ký tự | USD, tính 0,10 mỗi 1.000 ký tự |
|---|---|---|
| Ba mẫu cảnh 1 | khoảng 390 | 0,04 |
| Toàn bộ kịch bản | 1.452 | 0,15 |
| Còn lại cho thu lại | khoảng 3.200 | 0,32 |
| Trần | 5.000 | 0,50 |
