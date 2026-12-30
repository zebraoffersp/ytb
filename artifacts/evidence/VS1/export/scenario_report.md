# So sánh kịch bản: 18 lần chạy

Tên run: kịch bản, số NPC (p), seed (s). Mỗi run 720 tick (30 ngày). Mọi run đều có mặt trong bảng. Dữ liệu đầy đủ: scenario_comparison.json.

## Nguồn cung và khả năng tiếp cận trên bản đồ thật
"Cung/cầu" là mức tái tạo tối đa mỗi ngày chia cho nhu cầu tối thiểu (2,74 thức ăn và 2,67 nước cho mỗi NPC mỗi ngày). Mức thật thấp hơn vì ô đầy không tái tạo.
Khoảng cách là số bước từ nơi xuất phát tới ô gần nhất, nhỏ nhất/trung vị/lớn nhất.

| Run | Ô thức ăn | Kho đầu | Tái tạo/ngày | Cung/cầu | Khoảng cách | Ô nước | Kho đầu | Tái tạo/ngày | Cung/cầu | Khoảng cách |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| abundant-p30-s42 | 378 | 4536 | 1512 | 18.375 | 0/1/3 | 269 | 10760 | 5380 | 67.25 | 1/2/5 |
| abundant-p30-s7 | 343 | 4116 | 1372 | 16.674 | 0/1/3 | 253 | 10120 | 5060 | 63.25 | 1/2/3 |
| abundant-p30-s2026 | 356 | 4272 | 1424 | 17.306 | 0/1/5 | 258 | 10320 | 5160 | 64.5 | 1/2/4 |
| abundant-p100-s42 | 378 | 4536 | 1512 | 5.513 | 0/1/3 | 269 | 10760 | 5380 | 20.175 | 1/2/5 |
| abundant-p100-s7 | 343 | 4116 | 1372 | 5.002 | 0/1/3 | 253 | 10120 | 5060 | 18.975 | 1/2/5 |
| abundant-p100-s2026 | 356 | 4272 | 1424 | 5.192 | 0/1/5 | 258 | 10320 | 5160 | 19.35 | 1/2/5 |
| balanced-p30-s42 | 132 | 792 | 132 | 1.604 | 0/3/6 | 121 | 1210 | 121 | 1.512 | 1/3/6 |
| balanced-p30-s7 | 117 | 702 | 117 | 1.422 | 0/2/5 | 113 | 1130 | 113 | 1.413 | 1/2/8 |
| balanced-p30-s2026 | 111 | 666 | 111 | 1.349 | 0/2/8 | 127 | 1270 | 127 | 1.587 | 1/2/7 |
| balanced-p100-s42 | 420 | 2520 | 420 | 1.531 | 0/1/5 | 425 | 4250 | 425 | 1.594 | 1/1/3 |
| balanced-p100-s7 | 407 | 2442 | 407 | 1.484 | 0/1/4 | 425 | 4250 | 425 | 1.594 | 1/1/4 |
| balanced-p100-s2026 | 407 | 2442 | 407 | 1.484 | 0/1/5 | 436 | 4360 | 436 | 1.635 | 1/1/5 |
| scarcity-p30-s42 | 81 | 243 | 81 | 0.984 | 0/4/9 | 100 | 500 | 100 | 1.25 | 1/3/6 |
| scarcity-p30-s7 | 66 | 198 | 66 | 0.802 | 0/4/8 | 98 | 490 | 98 | 1.225 | 1/3/6 |
| scarcity-p30-s2026 | 60 | 180 | 60 | 0.729 | 0/5/11 | 108 | 540 | 108 | 1.35 | 1/3/8 |
| scarcity-p100-s42 | 252 | 756 | 252 | 0.919 | 0/2/5 | 338 | 1690 | 338 | 1.268 | 1/2/6 |
| scarcity-p100-s7 | 229 | 687 | 229 | 0.835 | 0/2/4 | 318 | 1590 | 318 | 1.193 | 1/2/6 |
| scarcity-p100-s2026 | 237 | 711 | 237 | 0.864 | 0/2/6 | 314 | 1570 | 314 | 1.178 | 1/2/5 |

## Sức khỏe
V1 không có cái chết. "Kiệt sức" là máu bằng 0.

| Run | Hoạt động cuối run | Từng mất máu | Từng kiệt sức | Lần hồi phục từ 0 | Kiệt sức cuối run | Tick kiệt sức đầu tiên | Tỷ lệ thời gian kiệt sức |
| --- | --- | --- | --- | --- | --- | --- | --- |
| abundant-p30-s42 | 30 | 0 | 0 | 0 | 0 | không | 0.0% |
| abundant-p30-s7 | 30 | 0 | 0 | 0 | 0 | không | 0.0% |
| abundant-p30-s2026 | 30 | 0 | 0 | 0 | 0 | không | 0.0% |
| abundant-p100-s42 | 100 | 0 | 0 | 0 | 0 | không | 0.0% |
| abundant-p100-s7 | 100 | 0 | 0 | 0 | 0 | không | 0.0% |
| abundant-p100-s2026 | 100 | 0 | 0 | 0 | 0 | không | 0.0% |
| balanced-p30-s42 | 14 | 22 | 16 | 1 | 16 | 165 | 25.8% |
| balanced-p30-s7 | 14 | 20 | 16 | 0 | 16 | 188 | 23.3% |
| balanced-p30-s2026 | 17 | 22 | 13 | 1 | 13 | 247 | 20.8% |
| balanced-p100-s42 | 55 | 63 | 45 | 0 | 45 | 239 | 16.6% |
| balanced-p100-s7 | 50 | 65 | 50 | 1 | 50 | 348 | 16.9% |
| balanced-p100-s2026 | 49 | 69 | 51 | 3 | 51 | 194 | 17.6% |
| scarcity-p30-s42 | 5 | 29 | 25 | 3 | 25 | 112 | 51.2% |
| scarcity-p30-s7 | 3 | 29 | 27 | 1 | 27 | 96 | 62.2% |
| scarcity-p30-s2026 | 7 | 27 | 23 | 0 | 23 | 106 | 52.3% |
| scarcity-p100-s42 | 36 | 82 | 64 | 7 | 64 | 99 | 38.0% |
| scarcity-p100-s7 | 30 | 81 | 70 | 3 | 70 | 106 | 40.1% |
| scarcity-p100-s2026 | 28 | 88 | 73 | 4 | 72 | 166 | 41.6% |

## Tương tác và hành động thất bại
| Run | Trao đổi | Tặng | Trò chuyện | Cạnh tranh tài nguyên | Trùng đề xuất | Ý định lỗi thời | Từ chối xã hội | Tương tác/NPC/ngày | NPC không tương tác |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| abundant-p30-s42 | 18 | 0 | 548 | 0 | 14 | 10 | 0 | 0.0/0.2/5.833 | 15 |
| abundant-p30-s7 | 1 | 0 | 414 | 1 | 1 | 19 | 0 | 0.0/0.0/5.267 | 20 |
| abundant-p30-s2026 | 12 | 0 | 378 | 5 | 3 | 13 | 0 | 0.0/0.0/6.567 | 19 |
| abundant-p100-s42 | 564 | 0 | 2858 | 73 | 273 | 268 | 0 | 0.0/2.0/8.167 | 18 |
| abundant-p100-s7 | 424 | 0 | 2191 | 41 | 268 | 128 | 0 | 0.0/1.4/8.2 | 21 |
| abundant-p100-s2026 | 301 | 0 | 2360 | 73 | 142 | 158 | 0 | 0.0/1.367/7.533 | 17 |
| balanced-p30-s42 | 10 | 4 | 38 | 18 | 2 | 5 | 0 | 0.0/0.033/0.467 | 11 |
| balanced-p30-s7 | 5 | 3 | 12 | 13 | 0 | 1 | 0 | 0.0/0.0/0.233 | 18 |
| balanced-p30-s2026 | 8 | 8 | 35 | 23 | 4 | 6 | 0 | 0.0/0.1/0.4 | 7 |
| balanced-p100-s42 | 92 | 25 | 386 | 223 | 47 | 41 | 0 | 0.0/0.233/1.4 | 4 |
| balanced-p100-s7 | 93 | 59 | 651 | 241 | 30 | 65 | 0 | 0.0/0.367/2.033 | 4 |
| balanced-p100-s2026 | 96 | 32 | 605 | 254 | 44 | 48 | 0 | 0.0/0.333/2.0 | 4 |
| scarcity-p30-s42 | 4 | 0 | 0 | 7 | 0 | 0 | 0 | 0.0/0.0/0.1 | 26 |
| scarcity-p30-s7 | 0 | 12 | 0 | 15 | 0 | 3 | 0 | 0.0/0.0/0.2 | 22 |
| scarcity-p30-s2026 | 1 | 6 | 0 | 13 | 0 | 1 | 0 | 0.0/0.0/0.133 | 22 |
| scarcity-p100-s42 | 13 | 41 | 79 | 183 | 3 | 18 | 0 | 0.0/0.033/1.167 | 45 |
| scarcity-p100-s7 | 18 | 40 | 17 | 142 | 4 | 7 | 0 | 0.0/0.033/0.5 | 46 |
| scarcity-p100-s2026 | 14 | 71 | 43 | 149 | 9 | 13 | 0 | 0.0/0.067/0.467 | 33 |

Phân loại thất bại:
- `RESOURCE_COMPETITION`: GATHER bị từ chối vì người khác lấy phần cuối trong cùng tick; là cạnh tranh tài nguyên.
- `SIMULTANEOUS_SAME_SWAP`: Hai bên cùng đề xuất một cuộc đổi trong một tick; cuộc đổi đã thành công, ý định thứ hai thừa. Lỗi kỹ thuật.
- `OUTDATED_INTENT`: Điều kiện thay đổi giữa lúc chọn và lúc thực hiện (đối tác đi mất, hết dư, hết cần). Lỗi kỹ thuật.
- `SOCIAL_REFUSAL`: Bị từ chối vì độ tin tưởng âm; là loại duy nhất có thể gọi là mâu thuẫn xã hội.

Cột "Từ chối xã hội" bằng 0 nghĩa là không có mâu thuẫn xã hội nào được ghi nhận. Không loại nào khác được diễn giải thành phản bội hay thù địch.

## Nhà, tài sản, quan hệ, đa dạng hành vi
Gini đo chênh lệch số đơn vị đang giữ (0 là bằng nhau). Lặp hành động là tỷ lệ quyết định cùng loại với quyết định ngay trước đó của cùng NPC.

| Run | Chủ nhà | Gini | Liên kết tin tưởng | Cộng đồng cuối run | Đa dạng (bit) | Lặp hành động |
| --- | --- | --- | --- | --- | --- | --- |
| abundant-p30-s42 | 30 | 0.0351 | 14 | 0 | 2.4348 | 6.2% |
| abundant-p30-s7 | 29 | 0.0426 | 10 | 0 | 2.3929 | 9.8% |
| abundant-p30-s2026 | 29 | 0.0482 | 10 | 1 | 2.3941 | 9.2% |
| abundant-p100-s42 | 98 | 0.0364 | 136 | 10 | 2.5004 | 9.3% |
| abundant-p100-s7 | 99 | 0.0397 | 94 | 5 | 2.4492 | 12.7% |
| abundant-p100-s2026 | 97 | 0.0365 | 116 | 6 | 2.4538 | 11.3% |
| balanced-p30-s42 | 27 | 0.226 | 0 | 0 | 2.0851 | 46.0% |
| balanced-p30-s7 | 26 | 0.247 | 2 | 0 | 2.083 | 44.7% |
| balanced-p30-s2026 | 27 | 0.191 | 4 | 0 | 2.117 | 42.8% |
| balanced-p100-s42 | 99 | 0.175 | 20 | 0 | 2.2438 | 32.3% |
| balanced-p100-s7 | 100 | 0.1447 | 39 | 0 | 2.2717 | 31.9% |
| balanced-p100-s2026 | 98 | 0.1521 | 19 | 0 | 2.2582 | 32.9% |
| scarcity-p30-s42 | 15 | 0.2512 | 0 | 0 | 1.6735 | 67.0% |
| scarcity-p30-s7 | 11 | 0.3603 | 2 | 0 | 1.4522 | 74.5% |
| scarcity-p30-s2026 | 16 | 0.4322 | 1 | 0 | 1.6571 | 67.5% |
| scarcity-p100-s42 | 81 | 0.3114 | 18 | 0 | 1.9491 | 53.1% |
| scarcity-p100-s7 | 77 | 0.2741 | 11 | 0 | 1.9089 | 55.4% |
| scarcity-p100-s2026 | 86 | 0.319 | 13 | 0 | 1.8906 | 56.7% |

## Chất liệu câu chuyện
| Run | Ứng viên xét | Đạt tiêu chí | Điểm cao nhất /30 | Chuỗi nhân quả dài nhất |
| --- | --- | --- | --- | --- |
| abundant-p30-s42 | 0 | 0 | không có | 0 |
| abundant-p30-s7 | 2 | 0 | 11 | 1 |
| abundant-p30-s2026 | 8 | 0 | 11 | 2 |
| abundant-p100-s42 | 52 | 0 | 16 | 2 |
| abundant-p100-s7 | 49 | 0 | 17 | 2 |
| abundant-p100-s2026 | 58 | 0 | 16 | 2 |
| balanced-p30-s42 | 26 | 1 | 18 | 3 |
| balanced-p30-s7 | 26 | 1 | 17 | 3 |
| balanced-p30-s2026 | 26 | 2 | 20 | 3 |
| balanced-p100-s42 | 94 | 0 | 21 | 3 |
| balanced-p100-s7 | 95 | 2 | 21 | 3 |
| balanced-p100-s2026 | 99 | 3 | 22 | 3 |
| scarcity-p30-s42 | 29 | 0 | 20 | 2 |
| scarcity-p30-s7 | 30 | 0 | 19 | 2 |
| scarcity-p30-s2026 | 29 | 0 | 17 | 2 |
| scarcity-p100-s42 | 97 | 5 | 21 | 3 |
| scarcity-p100-s7 | 100 | 0 | 19 | 3 |
| scarcity-p100-s2026 | 98 | 2 | 20 | 3 |
