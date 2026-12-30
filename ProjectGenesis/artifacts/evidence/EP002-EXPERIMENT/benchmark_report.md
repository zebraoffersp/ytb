# Benchmark VS4.2
| | Dùng | Giới hạn |
|---|---|---|
| Thời gian chạy 38 run | khoảng 3 phút: khoảng 60 giây trước khi sửa bộ giám sát, 122,8 giây sau đó | 90 phút |
| Một run lâu nhất | 50,3 giây | 600 giây |
| Dung lượng | 3,85 GB lúc cao nhất, 3,81 GB database | 10 GB |
| Chi phí Cloud AI và TTS | 0 USD | 0 USD |

Máy 28 luồng, 9 run cùng lúc. Thời gian từng run đo khi máy đang chạy song song, nên không phải tốc độ của một run chạy riêng. Khoảng 60 giây đầu là ước lượng từ giờ của file, vì bộ giám sát đã dừng.

| Chính sách | Mô phỏng và lưu, giây | Verify, giây | Đo, giây | Dung lượng mỗi run, MB |
|---|---|---|---|---|
| A (12 run) | 13,4 (10,3 đến 24) | 16,9 (13,7 đến 18,2) | 2,8 (2,3 đến 3) | 98,8 (97,7 đến 99,8) |
| B (13 run) | 16,6 (11,7 đến 25,4) | 18,9 (15,3 đến 21,1) | 2,9 (2,3 đến 9,1) | 101,2 (100 đến 103,2) |
| C (13 run) | 16,2 (11,3 đến 25) | 18,4 (17,8 đến 19,5) | 2,8 (2,4 đến 8,8) | 100,5 (99,7 đến 101,7) |

| Run | Trạng thái | Giây | MB | Tick khác A đầu tiên |
|---|---|---|---|---|
| A, seed 201 | COMPLETED | 29,7 | 99,2 | là A |
| B, seed 201 | COMPLETED | 32,6 | 100 | 8 |
| C, seed 201 | COMPLETED | 32,2 | 99,7 | 4 |
| A, seed 202 | COMPLETED | 30,3 | 99,7 | là A |
| B, seed 202 | COMPLETED | 35,9 | 102,6 | 7 |
| C, seed 202 | COMPLETED | 34 | 100,8 | 3 |
| A, seed 203 | COMPLETED | 29,8 | 98,4 | là A |
| B, seed 203 | COMPLETED | 34,7 | 101,7 | 6 |
| C, seed 203 | COMPLETED | 33,3 | 100,6 | 4 |
| A, seed 204 | COMPLETED | 37 | 98,3 | là A |
| B, seed 204 | COMPLETED | 40,1 | 100,5 | 4 |
| C, seed 204 | COMPLETED | 33,1 | 100,3 | 4 |
| A, seed 205 | COMPLETED | 31,6 | 99,8 | là A |
| B, seed 205 | COMPLETED | 36,2 | 102,5 | 5 |
| C, seed 205 | COMPLETED | 33,8 | 100,7 | 3 |
| A, seed 206 | COMPLETED | 30,1 | 98 | là A |
| B, seed 206 | COMPLETED | 36,2 | 101,9 | 6 |
| C, seed 206 | COMPLETED | 34,1 | 100,6 | 3 |
| A, seed 207 | COMPLETED | 31,7 | 99 | là A |
| B, seed 207 | COMPLETED | 34,5 | 101,1 | 6 |
| C, seed 207 | COMPLETED | 50,3 | 100,1 | 4 |
| A, seed 208 | COMPLETED | 41,2 | 99 | là A |
| B, seed 208 | COMPLETED | 49,5 | 100,8 | 5 |
| C, seed 208 | COMPLETED | 48,8 | 100,5 | 4 |
| A, seed 209 | COMPLETED | 39,2 | 98,4 | là A |
| B, seed 209 | COMPLETED | 47,5 | 100,5 | 7 |
| C, seed 209 | COMPLETED | 47,3 | 100,2 | 4 |
| A, seed 210 | COMPLETED | 37,4 | 98,6 | là A |
| B, seed 210 | COMPLETED | 45,3 | 100 | 4 |
| C, seed 210 | COMPLETED | 45,8 | 99,9 | 4 |
| A, seed 211 | COMPLETED | 44,3 | 99,3 | là A |
| B, seed 211 | COMPLETED | 47,8 | 102,9 | 6 |
| C, seed 211 | COMPLETED | 40,1 | 101,7 | 4 |
| A, seed 212 | COMPLETED | 35,7 | 97,7 | là A |
| B, seed 212 | COMPLETED | 40 | 103,2 | 6 |
| C, seed 212 | COMPLETED | 38,3 | 101,1 | 4 |
| B, seed 2026 | COMPLETED | 38,7 | 101,2 | 7 |
| C, seed 2026 | COMPLETED | 37,7 | 100 | 4 |

B và C chậm hơn A khoảng 20% ở bước mô phỏng và lưu (median). Thời gian không nằm trong tiêu chí của thí nghiệm. Database nằm ở `data/ep002/`, không có trong Git; SHA-256 của từng file ở `checksums.sha256`.
