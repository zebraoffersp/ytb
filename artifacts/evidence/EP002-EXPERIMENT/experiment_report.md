# VS4.2: thí nghiệm cách chọn suối (EP002)
Câu hỏi: ít cư dân gục hơn không, nếu họ không chỉ đi tới suối gần nhất còn nước?

| Kết luận | Trạng thái |
|---|---|
| Kỹ thuật, 36 run đăng ký | **TECHNICAL_PASS** |
| Kỹ thuật, 2 run trong thế giới EP001 | **TECHNICAL_PASS** |
| B so với A | **HYPOTHESIS_SUPPORTED**: ít người gục hơn ở 12/12 seed, median giảm 35,5 người |
| C so với A | **HYPOTHESIS_SUPPORTED**: ít người gục hơn ở 12/12 seed, median giảm 32 người |
| STORY_POTENTIAL | **HUMAN_REVIEW_REQUIRED**: 20/20 điểm tính được, 10 điểm chờ người dùng; xem `story_potential_report.md` |

Ngưỡng đã đăng ký: ít hơn ở ít nhất 10/12 seed, median giảm ít nhất 5 người, thời gian nằm gục không cao hơn. "Gục" nghĩa là sức khỏe về 0. Trong mô phỏng này không ai chết.

## Ba chính sách
Chỉ một thứ khác nhau: suối nào là đích khi cư dân đi tìm nước. Mọi luật, điểm ưu tiên và trạng thái đầu đều giống nhau.
- **A:** suối gần nhất còn nước.
- **B:** suối có `lượng nước - số bước` lớn nhất.
- **C:** như B, trừ thêm 2 cho mỗi người khác đang hướng tới suối đó.

**B và C dùng nhiều thông tin hơn A.** Cả ba đều đọc được mọi suối, nhưng A chỉ hỏi "còn nước không", còn B và C dùng lượng nước chính xác, kể cả ở suối xa. Vì vậy kết quả không có nghĩa "chỉ cần đi xa hơn là tốt". Nó nói về việc chọn suối khi biết còn bao nhiêu nước.

## Từng seed
| Seed | Từng gục A / B / C | B trừ A | C trừ A | Lần gục A / B / C | Khát, đói, cả hai: A | B | C | Đang gục cuối run A / B / C | Hồi phục A / B / C |
|---|---|---|---|---|---|---|---|---|---|
| 201 | 44 / 28 / 27 | -16 | -17 | 45 / 28 / 27 | 12, 17, 16 | 3, 15, 10 | 6, 14, 7 | 44 / 28 / 27 | 1 / 0 / 0 |
| 202 | 50 / 11 / 15 | -39 | -35 | 52 / 11 / 17 | 13, 24, 15 | 1, 7, 3 | 4, 9, 4 | 50 / 11 / 15 | 2 / 0 / 2 |
| 203 | 52 / 19 / 26 | -33 | -26 | 54 / 19 / 26 | 17, 23, 14 | 4, 9, 6 | 4, 16, 6 | 52 / 19 / 26 | 2 / 0 / 0 |
| 204 | 49 / 20 / 23 | -29 | -26 | 51 / 23 / 24 | 13, 24, 14 | 4, 11, 8 | 2, 12, 10 | 49 / 20 / 23 | 2 / 3 / 1 |
| 205 | 50 / 12 / 14 | -38 | -36 | 51 / 13 / 14 | 9, 27, 15 | 3, 8, 2 | 5, 7, 2 | 50 / 12 / 14 | 1 / 1 / 0 |
| 206 | 49 / 11 / 13 | -38 | -36 | 56 / 12 / 14 | 10, 33, 13 | 4, 7, 1 | 5, 4, 5 | 49 / 11 / 13 | 7 / 1 / 1 |
| 207 | 56 / 11 / 14 | -45 | -42 | 57 / 11 / 14 | 14, 20, 23 | 3, 7, 1 | 3, 10, 1 | 55 / 11 / 14 | 2 / 0 / 0 |
| 208 | 52 / 21 / 26 | -31 | -26 | 52 / 24 / 27 | 15, 16, 21 | 8, 11, 5 | 4, 14, 9 | 52 / 20 / 26 | 0 / 4 / 1 |
| 209 | 47 / 14 / 19 | -33 | -28 | 47 / 15 / 20 | 10, 19, 18 | 5, 7, 3 | 2, 11, 7 | 47 / 13 / 19 | 0 / 2 / 1 |
| 210 | 51 / 25 / 22 | -26 | -29 | 51 / 28 / 22 | 14, 26, 11 | 3, 19, 6 | 5, 11, 6 | 51 / 25 / 21 | 0 / 3 / 1 |
| 211 | 50 / 5 / 2 | -45 | -48 | 57 / 6 / 3 | 15, 24, 18 | 1, 3, 2 | 2, 0, 1 | 50 / 5 / 2 | 7 / 1 / 1 |
| 212 | 57 / 0 / 1 | -57 | -56 | 59 / 0 / 1 | 19, 24, 16 | 0, 0, 0 | 0, 0, 1 | 57 / 0 / 1 | 2 / 0 / 0 |
| 2026 (EP001) | 51 / 31 / 33 | -20 | -18 | 54 / 33 / 37 | 13, 28, 13 | 9, 16, 8 | 3, 30, 4 | 51 / 30 / 33 | 3 / 3 / 4 |

"Trừ A" âm nghĩa là ít người gục hơn. Seed 2026 không tính vào kết luận; cột A của nó là run đã lưu của EP001, không chạy lại. Đủ mọi chỉ số từng seed: `per_seed_comparison.csv`.

Nguyên nhân gục theo luật engine: đói từ 90 trở lên trừ 3 sức khỏe mỗi giờ, khát từ 90 trở lên trừ 3, cả hai trừ 6. Bảng ghi thứ nào từ 90 trở lên **ở đúng giờ sức khỏe về 0**. Những giờ trước đó có thể do nguyên nhân khác.

## Mười hai seed: median (min đến max)
| Chỉ số | A | B | C | B trừ A | C trừ A |
|---|---|---|---|---|---|
| Cư dân từng gục | 50 (44 đến 57) | 13 (0 đến 28) | 17 (1 đến 27) | -35,5 (-57 đến -16) | -32 (-56 đến -17) |
| Số lần gục | 52 (45 đến 59) | 14 (0 đến 28) | 18,5 (1 đến 27) | -36,5 (-59 đến -17) | -32 (-58 đến -18) |
| Gục: chỉ khát | 13,5 (9 đến 19) | 3 (0 đến 8) | 4 (0 đến 6) | -10 (-19 đến -5) | -10 (-19 đến -4) |
| Gục: chỉ đói | 24 (16 đến 33) | 7,5 (0 đến 19) | 10,5 (0 đến 16) | -13,5 (-26 đến -2) | -13,5 (-29 đến -2) |
| Gục: cả hai | 15,5 (11 đến 23) | 3 (0 đến 10) | 5,5 (1 đến 10) | -12,5 (-22 đến -5) | -11 (-22 đến -4) |
| Tổng giờ nằm gục | 13.254 (9.856 đến 16.057) | 2.764 (0 đến 8.208) | 3.650 (72 đến 6.854) | -11.380 (-13.334 đến -1.648) | -9.537 (-13.262 đến -3.002) |
| Tỉ lệ thời gian nằm gục | 0,1841 (0,1369 đến 0,223) | 0,03839 (0 đến 0,114) | 0,0507 (0,001 đến 0,09519) | -0,158 (-0,1852 đến -0,02289) | -0,1325 (-0,1842 đến -0,04169) |
| Một lần nằm gục, giờ (median) | 244 (191 đến 341) | 171,5 (98 đến 356) | 254,8 (72 đến 303,5) | -61 (-224 đến 165) | -28,75 (-173 đến 69) |
| Lần nằm gục dài nhất, giờ | 470,5 (353 đến 521) | 371 (205 đến 522) | 421,5 (72 đến 467) | -50 (-297 đến 18) | -58 (-386 đến 13) |
| Số lần hồi phục | 2 (0 đến 7) | 1 (0 đến 4) | 1 (0 đến 2) | -1,5 (-6 đến 4) | -1 (-6 đến 1) |
| Đang gục ở tick 720 | 50 (44 đến 57) | 12,5 (0 đến 28) | 17 (1 đến 27) | -36 (-57 đến -16) | -32,5 (-56 đến -17) |
| Sức khỏe cuối run (trung bình) | 47,78 (40,87 đến 53,69) | 84,75 (68,62 đến 99,68) | 82,54 (69,8 đến 98,62) | 35,51 (14,93 đến 58,81) | 33,7 (16,11 đến 57,75) |
| Sức khỏe cuối run (median) | 4 (0 đến 88) | 100 (100 đến 100) | 100 (100 đến 100) | 96 (12 đến 100) | 96 (12 đến 100) |
| Nước thu thập | 8.051 (7.783 đến 8.640) | 10.010 (9.214 đến 10.825) | 9.844 (9.470 đến 10.706) | 1.901 (634 đến 2.880) | 1.764 (905 đến 2.737) |
| Thức ăn thu thập | 7.612 (7.328 đến 8.140) | 9.538 (8.685 đến 10.235) | 9.370 (8.951 đến 10.189) | 1.843 (545 đến 2.634) | 1.720 (811 đến 2.571) |
| Gỗ thu thập | 984 (962 đến 998) | 994 (980 đến 1.000) | 996 (978 đến 1.000) | 9 (-4 đến 30) | 8 (-4 đến 22) |
| Đá thu thập | 388 (374 đến 394) | 394 (388 đến 400) | 396 (388 đến 400) | 6 (0 đến 20) | 8 (0 đến 14) |
| Nước tiêu thụ | 8.220 (7.969 đến 8.814) | 10.074 (9.316 đến 10.836) | 9.902 (9.563 đến 10.717) | 1.785 (575 đến 2.696) | 1.665 (833 đến 2.552) |
| Thức ăn tiêu thụ | 7.796 (7.510 đến 8.317) | 9.604 (8.796 đến 10.240) | 9.438 (9.075 đến 10.222) | 1.744 (479 đến 2.447) | 1.626 (758 đến 2.407) |
| Nước mỗi lần lấy | 1,661 (1,595 đến 1,744) | 1,952 (1,942 đến 1,961) | 1,948 (1,941 đến 1,964) | 0,2855 (0,217 đến 0,356) | 0,285 (0,22 đến 0,347) |
| Bước đi | 22.655 (21.356 đến 23.920) | 26.266 (24.686 đến 27.675) | 25.838 (25.128 đến 27.193) | 3.698 (792 đến 5.395) | 3.758 (1.208 đến 4.913) |
| Bước đi tìm nước | 10.246 (8.309 đến 11.960) | 11.252 (9.932 đến 12.158) | 11.276 (10.131 đến 12.220) | 1.170 (77 đến 2.017) | 1.094 (131 đến 1.887) |
| Bước đi tìm thức ăn | 11.247 (9.956 đến 13.495) | 13.726 (13.305 đến 15.536) | 13.749 (12.919 đến 14.932) | 2.343 (89 đến 4.361) | 1.897 (385 đến 3.926) |
| Suối cạn trước khi tới nơi | 431 (214 đến 780) | 0 (0 đến 3) | 0 (0 đến 2) | -431 (-777 đến -214) | -431 (-779 đến -214) |
| Ô thức ăn cạn trước khi tới nơi | 720,5 (458 đến 961) | 796,5 (567 đến 971) | 724,5 (482 đến 964) | 59 (-141 đến 372) | -46,5 (-180 đến 260) |
| Lần lấy bị từ chối vì tranh nhau | 215,5 (198 đến 272) | 169,5 (139 đến 214) | 135,5 (109 đến 170) | -43,5 (-123 đến -13) | -83 (-137 đến -37) |
| Người trên một suối đang nhắm tới | 1,162 (1,073 đến 1,239) | 1,164 (1,13 đến 1,272) | 1,084 (1,068 đến 1,127) | 0,005 (-0,075 đến 0,169) | -0,0575 (-0,168 đến 0,021) |
| Bước tới nước gần nhất | 1,56 (1,21 đến 1,91) | 0,95 (0,9 đến 1,02) | 0,945 (0,9 đến 1,02) | -0,59 (-0,98 đến -0,27) | -0,59 (-0,97 đến -0,29) |
| Bước tới thức ăn gần nhất | 1,98 (1,59 đến 2,23) | 1,805 (1,55 đến 2,07) | 1,81 (1,61 đến 2,04) | -0,17 (-0,32 đến 0,06) | -0,195 (-0,3 đến 0,11) |
| Số suối trên bản đồ | 416 (397 đến 464) | 416 (397 đến 464) | 416 (397 đến 464) | 0 (0 đến 0) | 0 (0 đến 0) |
| Số suối được dùng | 332 (311 đến 375) | 409 (388 đến 452) | 407,5 (393 đến 456) | 79 (58 đến 100) | 79,5 (58 đến 95) |
| Tỉ lệ suối cạn (trung bình các ngày) | 0,1614 (0,1154 đến 0,1892) | 0,0333 (0,0225 đến 0,0404) | 0,03455 (0,0238 đến 0,0437) | -0,1291 (-0,1543 đến -0,0929) | -0,1266 (-0,151 đến -0,0916) |
| Tỉ lệ nước lấy từ 5 suối đông nhất | 0,0242 (0,0226 đến 0,0251) | 0,0195 (0,018 đến 0,0212) | 0,0198 (0,0182 đến 0,0206) | -0,00475 (-0,0065 đến -0,0015) | -0,00455 (-0,0062 đến -0,0021) |
| Nước trên bản đồ, đầu run | 4.160 (3.970 đến 4.640) | 4.160 (3.970 đến 4.640) | 4.160 (3.970 đến 4.640) | 0 (0 đến 0) | 0 (0 đến 0) |
| Nước trên bản đồ, cuối run | 5.282 (4.642 đến 6.248) | 5.262 (4.453 đến 7.130) | 5.384 (4.448 đến 7.034) | 149,5 (-413 đến 1.120) | 263 (-428 đến 1.089) |
| Thức ăn trên bản đồ, đầu run | 2.508 (2.172 đến 2.646) | 2.508 (2.172 đến 2.646) | 2.508 (2.172 đến 2.646) | 0 (0 đến 0) | 0 (0 đến 0) |
| Thức ăn trên bản đồ, cuối run | 3.098 (2.570 đến 3.530) | 2.313 (1.568 đến 2.629) | 2.289 (1.577 đến 2.656) | -895,5 (-1.280 đến -293) | -811 (-1.323 đến -359) |

"Trừ A" là hiệu tính theo từng cặp seed rồi mới lấy median, nên có thể khác hiệu của hai median. Seed 212 dưới B không có lần gục nào, nên không có độ dài một lần nằm gục. Bước tới nước và thức ăn chỉ đo ở người chưa gục, mỗi ngày một lần. "Nước tiêu thụ" gồm cả nước có sẵn trong túi lúc đầu.

## Đọc kết quả
**Đã chứng minh.** Trong mỗi seed, hai run có cùng trạng thái đầu và cùng engine xác định, chỉ khác luật chọn suối. Mọi khác biệt giữa hai run vì thế là hệ quả của luật đó. Ở cả 26 cặp, mọi hành động ở giờ đầu tiên khác nhau được tính lại đúng từ trạng thái chung.

**Quan sát được, chưa kiểm chứng riêng.** Dưới B và C:
- mỗi lần lấy được gần đủ 2 đơn vị nước (1,95 so với 1,66);
- gần như không còn chuyện suối cạn trước khi tới nơi (median 0 so với 431);
- số suối cạn trung bình giảm từ 16% xuống khoảng 3%;
- cư dân đi nhiều hơn và lấy được nhiều thức ăn hơn.

Một cách giải thích hợp lý là ít chuyến đi phí hơn thì còn nhiều giờ hơn để tìm thức ăn. Thí nghiệm này không tách riêng từng bước đó.

**Khác với dự đoán đã ghi.** ADR 0013 viết rằng tác động nhỏ hoặc không có là kết quả dễ xảy ra, và cách chọn nước không thể trực tiếp bớt các lần gục do đói. Thực tế số lần gục chỉ do đói cũng giảm, median từ 24 xuống 7,5 (B) và 10,5 (C).

**Vẫn còn người gục.** Dưới B có từ 0 đến 28 người mỗi seed, dưới C từ 1 đến 27. Lợi ích không chia đều: trong thế giới EP001, 33 người không còn gục dưới B, nhưng 13 người khác chưa từng gục ở A lại gục. Dưới C là 29 và 11. Trong nhóm mới gục dưới B có 060 và 097, hai cư dân xuất hiện trong EP001.

**C không tốt hơn B.** C ít người gục hơn B ở 3 seed (201, 210, 211), nhiều hơn ở 9 seed. So sánh này chỉ để mô tả, không có kết luận đăng ký.

## Resident 083 trong thế giới EP001
| | A (EP001) | B | C |
|---|---|---|---|
| Số lần gục | 3, ở tick 480, 494, 503 | 0 | 0 |
| Giờ nằm gục | 226 | 0 | 0 |
| Sức khỏe thấp nhất | 0 | 100 | 100 |
| Khát cao nhất, đói cao nhất | 100, 100 | 65, 70 | 60, 61 |
| Tick 720: sức khỏe, đói, khát | 0, 100, 100 | 100, 20, 10 | 100, 24, 0 |
| Vị trí ở tick 480 | (54, 23), phía đông | (8, 28), phía tây | (21, 30), giữa đảo |
| Bước đi | 207 | 286 | 248 |
| Trao đổi, quà, nói chuyện | 4, 2, 4 | 4, 0, 4 | 1, 0, 2 |

- **Khác nhau lần đầu ở tick 50**, với cả B và C. Lúc đó 083 ở cùng một ô, có cùng nhu cầu như ở A (sức khỏe 100, đói 16, khát 5). Hai suối đang xét có lượng nước giống nhau ở mọi phiên bản: ô 2004 có 10, ô 2070 có 12. A chọn 2004, B và C chọn 2070.
- **Nguyên nhân của lựa chọn đó đã chứng minh:** đặt luật B hoặc C vào đúng trạng thái của A, không đổi gì khác, là ra ngay hành động kia.
- Thế giới xung quanh đã khác từ tick 7 (B) và tick 4 (C) do quyết định của người khác. Vì vậy số phận của 083 là hệ quả của việc **mọi người** đổi luật, không phải của riêng lựa chọn ở tick 50.
- Đoạn đường từ tick 50 tới tick 480 chỉ là quan sát. Hai con đường tách xa dần: 083 ở vị trí khác A trong 93% số giờ.
- Hai món quà nước trong EP001, từ 030 ở tick 485 và từ 086 ở tick 633, không xảy ra dưới B và C.
- Không ai cứu 083. Dưới B và C, 083 chưa từng gục.

Timeline từng giờ, lộ trình, nhu cầu và mọi tương tác: `resident_083_comparison.json`. Bằng chứng có nhãn: `causal_evidence.json`.

## Sự cố và sửa chữa
1. **Bộ giám sát dừng sau 31 giây.** Nó đo dung lượng đúng lúc SQLite xóa một file tạm. 11 run đã khởi động là tiến trình riêng và chạy hết bình thường. Tôi sửa phép đo, ghi vào `amendment.json`, commit và push trước khi đọc bất kỳ kết quả nào, rồi chạy 27 run chưa bắt đầu. **Không run nào chạy lại.**
2. **Bảng tổng hợp lỗi vì seed 212 không có lần gục nào.** Tôi sửa sau khi đã có kết quả. Phép đo, ngưỡng và rubric không đổi.

Không run nào FAIL, crash hay timeout.

## Kiểm tra
- Cả 38 run qua `verify`: chuỗi hash, trạng thái dựng lại từ sự kiện, và chạy lại engine.
- `cross_check.txt`: đếm lại bằng SQL thuần khớp 39/39 run; 13/13 seed có trạng thái đầu giống nhau.
- Chính sách A qua đường chạy mới cho đúng hash đã lưu của seed 42, 7 và 2026.
- 448 test backend PASS. `backend/genesis` không đổi so với tag `vs4.1-baseline`. File EP001 không đổi.

## Smoke run trước đó
Test chạy A, B, C và C lần nữa với 30 dân, seed 100, 60 giờ, kịch bản scarcity. Nhật ký phiên cho thấy 5 lượt trước khi khóa protocol. File protocol ghi 4, thiếu một lượt; tôi không sửa file đã khóa. Từ lúc khóa tới nay có thêm 3 lượt. Các run này chỉ cho biết test đạt hay không; không so sánh chính sách nào được in ra. Chúng không tính vào 38 run.

## Giới hạn
- Chỉ đúng cho kịch bản balanced, 100 cư dân, 30 ngày, bản đồ 64x64. Số người gục vẫn đang tăng ở cuối run trong thế giới EP001 (B: 23 ở tick 600, 30 ở tick 720), nên chưa biết sau 30 ngày thì sao.
- Chưa tách được phần nào do biết lượng nước, phần nào do đi xa hơn.
- Trọng số 1 và 2 là lựa chọn trước, chưa thử giá trị khác.

## Hướng kể chuyện trung thực, nếu người dùng chọn làm tập
"Cùng hòn đảo, cùng cư dân, đổi một quy tắc." 083 không gục trong hai phiên bản kia, nhưng 060 và 097 lại gục dưới B. Câu chuyện không nên nói 083 được cứu, không nên gọi B là lời giải, và phải nói rõ cư dân của B biết lượng nước ở từng suối.
