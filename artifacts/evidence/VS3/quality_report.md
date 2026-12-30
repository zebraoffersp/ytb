# Báo cáo chất lượng: tập thử nghiệm Resident 083

Kết luận: **video không tiếng đạt; tập hoàn chỉnh BLOCKED** vì chưa có nhà cung cấp giọng đọc.

## Chín mục kiểm tra
| # | Mục | Kết quả | Căn cứ |
|---|---|---|---|
| 1 | Hình ảnh khớp dữ liệu gốc | PASS | 100 NPC và mọi ô tài nguyên ở 721 mốc tick; HUD, nhãn và nhân vật chính ở 3.550 frame. So với trạng thái dựng lại từ database, không qua replay bundle |
| 2 | Lời thuyết minh khớp evidence | PASS | 28 câu giống nguyên văn VS2; sự kiện được dẫn xuất hiện trước khi câu kết thúc, hoặc thuộc cảnh khác |
| 3 | Không bịa sự kiện, hội thoại, kết quả | PASS | Chữ trên hình chỉ lấy từ storyboard hoặc giá trị trong run |
| 4 | Audio không clipping, ngắt, chồng lấn | BLOCKED | Chưa có lời đọc. Riêng âm thanh môi trường đạt |
| 5 | Phụ đề khớp audio | BLOCKED | Chưa có audio để so. Nội dung, thứ tự và tốc độ đọc đã kiểm tra |
| 6 | Không frame đen, mất hình, lỗi render | PASS | Đủ 3.550 frame, không frame lặp, đứng hình hoặc trống; 0,7 giây cuối tối dần có chủ ý |
| 7 | Nhân vật, bản đồ nhất quán | PASS | Ngoại hình theo NPC ID, một cách vẽ cho mỗi loại ô |
| 8 | Báo rõ đây là mô phỏng | PASS | "COMPUTER SIMULATION" có ở mọi frame |
| 9 | Render lại được | PASS | Render lần hai với số tiến trình khác: 3.550/3.550 frame giống hệt |

Thumbnail "1 UNIT LEFT": PASS. Tại tick 503, sau sự kiện 82140 và trước 82199, ô suối (53,16) còn đúng 1 đơn vị, 083 có máu bằng 0.

## Kiểm tra bộ kiểm tra
Audit bằng SQL thuần khớp 100% giá trị lấy mẫu mỗi nửa giây. 780 lỗi cố ý (13 loại, 60 frame mỗi loại) đều bị phát hiện.

## Người xem có thể hiểu nhầm
1. Quanh 083 có những ô suối còn nước trên hình. Đó là dữ liệu thật: luật chọn ô gần nhất còn nước, và NPC đã gục không đi được. Video không giải thích điều này.
2. Hình đặt cạnh nhau có thể gợi ý suối cạn là nguyên nhân làm 083 gục. Dữ liệu chỉ chứng minh 083 đổi hướng.
3. Ánh sáng ngày đêm, vị trí đứng trong một ô và chuyển động giữa hai giờ là dàn dựng.

## Chưa kiểm tra
- Phản ứng của người xem, và cảm nhận nhịp phim khi có giọng đọc.
- Tôi xem các khung hình trích từ video, không nghe được âm thanh; âm lượng và đỉnh được đo bằng FFmpeg.
