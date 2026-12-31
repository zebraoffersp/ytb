# EP002: hướng hình ảnh
Giữ nguyên hòn đảo, màu cư dân, kiểu chữ và nhãn COMPUTER SIMULATION. Thêm một quy ước: **mỗi thế giới có tên và dải màu riêng ở cạnh khung hình**, luôn hiện khi có hơn một thế giới. Màu này không trùng màu cư dân.

| Hình | Dùng ở phần | Trả lời câu hỏi nào | Bằng chứng | Renderer hiện nay | Ưu tiên |
|---|---|---|---|---|---|
| Split-screen hai thế giới | 1, 4, 5 | Cùng giờ, cùng người, khác chỗ nào? | E05, E07, E03, E04 | Không có | Cao |
| Timeline đồng bộ nhiều run | 5, 8 | Khác biệt xuất hiện khi nào? | E26 | Không có | Cao |
| Biểu đồ đủ 12 seed | 6 | Có đúng ở mọi thế giới không? | E15, E16 | Không có | Cao |
| Ai không còn gục, ai mới gục | 8 | Ai được, ai không? | E10, E17 | Không có | Cao |
| So sánh số phận nhân vật | 5, 8 | 083 và 060 ra sao ở mỗi thế giới? | E03, E04, E12 | Một phần: chỉ một nhân vật, một run | Cao |
| So sánh đường đi | 5 | Hai con đường tách ra thế nào? | E08 | Một phần: một đường của một run | Trung bình |
| Heatmap nước | 7 | Suối cạn ở đâu? | E18, E19 | Có, từng run một | Trung bình |

## Cách vẽ
- **Split-screen:** tối đa hai ô, hai góc máy giống nhau, đồng hồ chung ở giữa. Ba ô trên điện thoại quá nhỏ; C xuất hiện nối tiếp hoặc trong biểu đồ.
- **Giờ 50:** phóng gần vào một ô, hai suối, hai phép tính ngắn: 10 trừ 1 và 12 trừ 2. Đây là hình giải thích luật rõ nhất của tập.
- **Đường đi:** hai vệt trên cùng bản đồ, khác nét. Không vẽ mũi tên nối giờ 50 với giờ 480.
- **12 seed:** mỗi seed một hàng, ba chấm A, B, C trên cùng trục 0 đến 100, nối bằng một đoạn mảnh. Giữ thứ tự seed 201 đến 212, không xếp theo kết quả. Nhãn: "12 other islands".
- **Ai đổi nhóm:** lưới 100 ô, mỗi ô một cư dân, bốn nhóm: 33 không còn gục, 13 mới gục, 18 gục cả hai, 36 không gục. Vẽ 33 và 13 cùng kiểu, cùng độ nổi. Nhãn: "This island only".
- **Heatmap:** A và B ở cùng một ngày, cùng thang màu. Chú thích ghi rõ ngày.
- **Vùng phía bắc (E25):** nếu dùng, chỉ là hình trên bản đồ kèm chữ "where they ended up", không phải lý do.

## Không dùng
- Mũi tên nhân quả giữa các cảnh của 083.
- Màu xanh cho B và đỏ cho A như tốt và xấu.
- Biểu đồ trộn seed 2026 với 12 seed.
- Trục bị cắt để khác biệt trông lớn hơn.
- Hình 083 trông như được ai đó giúp.

## Nhịp
Mỗi biểu đồ cần ít nhất 4 giây đứng yên. Giữa hai biểu đồ có một cảnh trên đảo. Phần nhắc EP001 dưới 10 giây và không dựng lại chuỗi năm con suối.

## Ý tưởng thumbnail, chưa duyệt
| Hình | Chữ | Cần kiểm tra |
|---|---|---|
| Hai nửa cùng ô đất: 083 nằm, 083 đứng | ONE RULE | Cùng giờ, cùng góc; hai database |
| Lưới 100 chấm, vài chấm khác màu | NOT EVERYONE | Số chấm đúng 33 và 13 |
