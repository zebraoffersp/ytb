# Vì sao NPC kiệt sức khi đảo vẫn còn tài nguyên

Phân tích chỉ đọc trên 18 run VS1. Engine và dữ liệu không thay đổi. Bảng theo từng run: collapse_figures.md; dữ liệu đầy đủ: collapse_diagnosis.json.
Có 496 lần kiệt sức, đều ở 12 run Balanced và Scarcity.

## Kết luận
Tài nguyên còn lại nằm sai chỗ, còn NPC đã gục thì gần như không thể tự đứng dậy.

1. **Vùng quanh NPC bị vắt cạn, vùng xa bỏ không.** Trong run balanced-p100-s2026, cuối run có 217 trên 436 ô suối đầy tới giới hạn, còn 94 ô chỉ có 0 hoặc 1 đơn vị. Ô đầy không tái tạo, nên sản lượng ở đó mất đi. Trong 12 run, 60–95% thức ăn và 55–95% nước còn lại nằm cách mọi NPC còn hoạt động hơn 5 bước.
2. **Đi nhiều, lấy được ít.** Ô bị vắt cạn chỉ sinh 1 đơn vị mỗi ngày, trong khi một lần thu thập lấy được tối đa 2.
3. **Gục là gần như vĩnh viễn.** Chỉ có 24 lần hồi phục.

## Bằng chứng theo từng yếu tố

### Khoảng cách tới tài nguyên
- Khi gục, ô gần nhất còn loại đang thiếu cách trung vị 2 bước; 92% trường hợp có ô như vậy trong 5 bước.
- Nhưng 65% các ô gần nhất đó chỉ còn đúng 1 đơn vị. Tổng trong 5 bước có trung vị là 6 đơn vị, và nhiều NPC cùng tìm tới.
- Vậy vấn đề không phải là xa ô gần nhất, mà là ô gần nhất quá ít.

### Lựa chọn hành động
So sánh 48 giờ trước lần gục đầu tiên với NPC không bao giờ gục trong cùng khoảng thời gian (khoảng giá trị của 12 run):

| Chỉ số | Sắp gục | Không bao giờ gục |
|---|---|---|
| Đơn vị mỗi lần thu thập | 1,14–1,51 | 1,50–1,76 |
| Bước đi mỗi lần thu thập | 3,98–6,65 | 2,02–4,00 |
| Đơn vị thu được mỗi ngày (tối thiểu cần 5,41) | 3,07–4,02 | 5,26–6,85 |
| Mục tiêu bị người khác lấy cạn mỗi ngày | 0,31–2,07 | 0,06–0,50 |
| Phần thời gian để đi | 54–61% | 37–51% |

- Luật chọn ô **gần nhất còn hàng**, không xét ô đó còn bao nhiêu hay có ai đang đi tới. Vì vậy nhiều NPC chọn cùng một ô chỉ còn 1 đơn vị.
- Luật không có bước chuyển vùng: chừng nào quanh NPC còn ô có 1 đơn vị, nó không đi tới vùng đầy tài nguyên ở xa.
- Bảng này cho thấy mối liên hệ, chưa chứng minh nguyên nhân. NPC không gục có thể chỉ xuất phát ở chỗ tốt hơn.

### Khả năng di chuyển
- Năng lượng không phải yếu tố chính: trung vị khi gục là 22, và 93 trên 496 lần ở mức 15 trở xuống, là mức buộc phải nghỉ. Hai nhóm nghỉ gần bằng nhau (khoảng 14% thời gian).
- Khi máu bằng 0, engine cấm đi và thu thập. Vì vậy có 264 trên 496 lần NPC từng nằm ngay trên ô còn thức ăn hoặc nước mà không lấy được. npc-083 là một trong số đó.

### Tồn kho
- Trong 625 trường hợp thiếu (129 lần gục thiếu cả hai loại), chỉ 85 trường hợp có sẵn loại đang thiếu trong túi.
- Mức dự trữ mục tiêu là 3 đơn vị mỗi loại, tức khoảng 1 ngày. NPC không tích trữ thêm khi nguồn quanh nó đang cạn dần.

### Điều kiện hồi phục
- Nghỉ chỉ hồi máu khi **cả đói và khát** dưới 70. Trong khi gục, cả hai vẫn tăng mỗi giờ.
- 22 trong 24 lần hồi phục xảy ra trong tối đa 3 giờ và không có quà: NPC còn đồ trong túi, hoặc nhu cầu kia còn thấp.
- NPC đang gục nhận 226 món quà, nhưng 215 món đến khi nhu cầu còn lại đã từ 70 trở lên. Chỉ 2 lần hồi phục xảy ra sau khi có quà, và cả hai đều là câu chuyện VS1 đã chọn (ứng viên 1 và 2).
- Chạy engine hiện tại với một NPC dựng sẵn, đói 100 và khát 100: có 1 thức ăn và 1 nước trong túi vẫn **không** đứng dậy được. Cần ít nhất 2 thức ăn và 1 nước. Lý do: luật bắt ăn trước rồi uống, tới lúc nghỉ thì đói đã lên lại 73.

## Chưa trả lời được
- Chưa thử thay đổi luật, nên chưa biết yếu tố nào đóng góp bao nhiêu.
- Chưa tách ảnh hưởng của vị trí xuất phát.

## Hướng thử nghiệm nếu muốn thay đổi sau này
Mỗi hướng cần ADR, phiên bản engine mới và run mới; không áp dụng ngược cho dữ liệu VS1.
1. Cho NPC đã gục thu thập trên chính ô đang đứng. Thay đổi nhỏ nhất, nhắm thẳng vào 264 trường hợp trên.
2. Khi chọn ô, tính cả lượng còn lại chứ không chỉ khoảng cách. Nhắm vào nguyên nhân gốc.
3. Nới điều kiện hồi máu, hoặc cho phép tặng nhiều hơn 1 đơn vị. Làm quà tặng có tác dụng, nên cũng tạo thêm chất liệu câu chuyện.
