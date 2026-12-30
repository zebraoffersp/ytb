# Review biên tập: pilot Resident 083
Ngày 2026-12-30. Áp dụng ADR 0011 cho video và kịch bản đã duyệt ở VS2/VS3. Điểm bên dưới là ý kiến của AI, không phải phê duyệt.

## Kết luận
**Đúng sự thật, đáng kể, nhưng chưa trả lời trọn câu hỏi của chính nó.** Tiêu đề hỏi vì sao 083 gục trên ô suối còn nước. Video cho thấy chuyện xảy ra, nêu luật ở cảnh 6, nhưng không nối luật đó với cảnh 1.
Nên duyệt hoặc sửa kịch bản **trước khi** thu giọng: đọc lại sau này tốn thêm ký tự.

| Tiêu chí | Tối đa | AI | Lý do |
|---|---|---|---|
| Nguyên bản | 20 | không chấm | Tập đầu tiên, chưa có gì để so |
| Câu chuyện | 20 | 14 | Câu hỏi rõ, quay về hình mở đầu. Hai lần hồi phục làm chậm đoạn giữa; đoạn kết thêm con số thay vì câu trả lời |
| Giá trị biên tập | 15 | 8 | Hai cơ chế được nói lướt qua. Không nói luật chọn suối gần nhất, không cho biết 083 có phải ngoại lệ không |
| Hình ảnh | 15 | 10 | Hình khớp lời và dữ liệu. Chưa có heatmap, bản đồ các lần gục, before/after |
| Giọng và âm thanh | 15 | không chấm | Chưa có giọng. Một nền sóng gió cho mọi cảnh, chưa có âm thanh hành động và khoảng lặng |
| Giữ chân khán giả | 10 | không chấm | Chưa có người xem, không đoán |
| Nhất quán series | 5 | 4 | Một run, một bản đồ, màu cố định. Chưa chọn giọng narrator |

## Năm lớp phân tích có thể thêm
| Lớp | Dữ liệu | Trong kịch bản đề xuất |
|---|---|---|
| Tổng lượng nước | Cuối run còn 5.613 đơn vị; 217 trên 436 ô suối đầy, 94 ô chỉ còn 0 hoặc 1 đơn vị | Cảnh 11, OBSERVED |
| Luật chọn suối gần nhất | Ở quyết định đầu tiên, có suối khác nhiều nước hơn; luật chỉ xét khoảng cách (tính lại trên trạng thái đã lưu) | Cảnh 3, INFERRED |
| Cạnh tranh tại suối | Năm suối bị năm lần thu thập của người khác lấy cạn trước khi 083 lấy được | Cảnh 3–5, giữ như cũ |
| Không tự phục hồi | Gục thì không thu thập được; nghỉ chỉ hồi máu khi cả đói và khát dưới 70. Cả run: 54 lần gục, 3 lần hồi phục | Cảnh 8 và 9, INFERRED |
| Đổi luật chọn nước | **Chưa thử nghiệm.** Không biết kết quả | Cảnh 11, chỉ là QUESTION |

Lớp mạnh nhất là lớp không có trong yêu cầu: 083 **không phải ngoại lệ**. Trong 32 trên 54 lần gục, ô bên dưới từng có thức ăn hoặc nước (cảnh 10). Số này lấy từ chẩn đoán VS2 của cùng run.

## Đề xuất: proposal_v2
11 cảnh, 29 câu, khoảng 115 giây ở 145 từ mỗi phút. 27 câu có bằng chứng, 2 câu là QUESTION. Bản đang có: 12 cảnh, 28 câu, khoảng 118 giây.
- Cảnh 1 hỏi thẳng: "Why can't it take it?" Cảnh 8 trả lời: "A collapsed resident cannot gather."
- Hai cảnh hồi phục gộp thành một; bỏ câu "Within ten steps... twenty".
- Mỗi cảnh có góc nhìn và ghi chú âm thanh riêng.
- Bộ so trùng lặp xếp bản này là REVIEW_REQUIRED so với bản cũ, đúng như mong đợi: cùng sự kiện, đóng góp mới.

**Phải làm thêm nếu duyệt:** dàn dựng mới cho các cảnh đổi, bản đồ các lần gục, heatmap nước, chữ UNTESTED, âm thanh từng cảnh, chạy lại kiểm tra và render. Chưa làm phần nào.

## Người xem vẫn có thể hiểu nhầm
1. "Nearest, not the fullest" được chứng minh cho quyết định đầu tiên của 083. Những suối nhiều nước hơn có thể ở rất xa; câu này không nói 083 tới kịp.
2. "At some point" ở cảnh 10 là bắt buộc: tồn kho có thể xuất hiện sau khi cư dân đã gục.
3. Câu hỏi cuối không được dựng thành hình như một kết quả.
4. Kịch bản bỏ qua chi tiết lần gục thứ hai và 130 giờ nằm chờ; không sai, nhưng ít hơn bản cũ.
