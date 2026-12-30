# Số liệu: vì sao NPC kiệt sức khi đảo vẫn còn tài nguyên

Phân tích chỉ đọc trên các run VS1. Engine không thay đổi. Dữ liệu đầy đủ: collapse_diagnosis.json. Các run Abundant không có lần kiệt sức nào.

## Tại thời điểm kiệt sức
Khoảng cách là số bước tới ô gần nhất còn loại tài nguyên đang thiếu (nhu cầu từ 90 trở lên), trung vị / lớn nhất.

| Run | Lần kiệt sức | Khoảng cách | Đơn vị trên ô đó (trung vị) | Có ô trong 5 bước | Tổng đơn vị trong 5 bước (trung vị) | Có sẵn trong túi | Lần hồi phục | Còn kiệt sức cuối run | Từng nằm trên ô còn thức ăn/nước | Quà nhận khi kiệt sức | Quà đến khi nhu cầu kia từ 70 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| balanced-p30-s42 | 17 | 2.0 / 11 | 1.0 | 91% | 3.5 | 2 | 1 | 16 | 8 | 0 | 0 |
| balanced-p30-s7 | 16 | 2.0 / 8 | 2.0 | 85% | 6.5 | 1 | 0 | 16 | 8 | 1 | 1 |
| balanced-p30-s2026 | 14 | 2.5 / 11 | 2.0 | 78% | 7.0 | 4 | 1 | 13 | 6 | 4 | 4 |
| balanced-p100-s42 | 45 | 2.0 / 7 | 1.0 | 98% | 9.5 | 9 | 0 | 45 | 30 | 18 | 18 |
| balanced-p100-s7 | 51 | 2 / 8 | 1 | 98% | 8 | 10 | 1 | 50 | 37 | 45 | 45 |
| balanced-p100-s2026 | 54 | 2 / 11 | 1 | 93% | 9 | 8 | 3 | 51 | 32 | 22 | 20 |
| scarcity-p30-s42 | 28 | 2.0 / 10 | 2.0 | 93% | 6.0 | 3 | 3 | 25 | 11 | 0 | 0 |
| scarcity-p30-s7 | 28 | 2 / 11 | 2 | 82% | 3 | 4 | 1 | 27 | 14 | 10 | 10 |
| scarcity-p30-s2026 | 23 | 2 / 8 | 2 | 81% | 3 | 1 | 0 | 23 | 7 | 5 | 4 |
| scarcity-p100-s42 | 71 | 2.0 / 15 | 1.0 | 95% | 5.0 | 16 | 7 | 64 | 39 | 30 | 27 |
| scarcity-p100-s7 | 73 | 2.0 / 15 | 1.0 | 91% | 4.0 | 15 | 3 | 70 | 41 | 30 | 29 |
| scarcity-p100-s2026 | 76 | 1 / 7 | 1 | 93% | 5 | 12 | 4 | 72 | 31 | 61 | 57 |

## Hiệu quả thu thập trong 48 tick trước lần kiệt sức đầu tiên
So với NPC không bao giờ kiệt sức trong cùng khoảng thời gian. Chỉ tính thức ăn và nước. Nhu cầu tối thiểu là 5,41 đơn vị mỗi ngày.

| Run | Nhóm | Đơn vị/lần thu thập | Bước đi/lần thu thập | Đơn vị/ngày | Mục tiêu bị người khác lấy cạn/ngày | % thời gian đi | % thời gian nghỉ |
| --- | --- | --- | --- | --- | --- | --- | --- |
| balanced-p30-s42 | sắp kiệt sức | 1.37 | 5.88 | 3.34 | 0.75 | 59.8 | 14.1 |
| balanced-p30-s42 | không bao giờ kiệt sức | 1.66 | 2.82 | 6.14 | 0.11 | 43.7 | 14.5 |
| balanced-p30-s7 | sắp kiệt sức | 1.32 | 4.61 | 3.84 | 0.31 | 55.9 | 14.5 |
| balanced-p30-s7 | không bao giờ kiệt sức | 1.71 | 2.81 | 6.24 | 0.06 | 43.3 | 14.6 |
| balanced-p30-s2026 | sắp kiệt sức | 1.51 | 5.25 | 3.96 | 0.5 | 57.2 | 14.4 |
| balanced-p30-s2026 | không bao giờ kiệt sức | 1.69 | 2.95 | 6.03 | 0.18 | 44.7 | 14.4 |
| balanced-p100-s42 | sắp kiệt sức | 1.17 | 3.98 | 3.83 | 1.48 | 54.3 | 14.4 |
| balanced-p100-s42 | không bao giờ kiệt sức | 1.55 | 2.15 | 6.65 | 0.45 | 38.6 | 14.6 |
| balanced-p100-s7 | sắp kiệt sức | 1.14 | 4.0 | 3.68 | 1.61 | 54.0 | 14.4 |
| balanced-p100-s7 | không bao giờ kiệt sức | 1.57 | 2.02 | 6.85 | 0.45 | 36.9 | 14.8 |
| balanced-p100-s2026 | sắp kiệt sức | 1.23 | 4.69 | 3.54 | 2.07 | 56.2 | 14.1 |
| balanced-p100-s2026 | không bao giờ kiệt sức | 1.57 | 2.07 | 6.8 | 0.43 | 37.4 | 14.5 |
| scarcity-p30-s42 | sắp kiệt sức | 1.43 | 4.76 | 4.02 | 0.42 | 55.9 | 14.5 |
| scarcity-p30-s42 | không bao giờ kiệt sức | 1.76 | 4.0 | 5.26 | 0.13 | 50.5 | 14.0 |
| scarcity-p30-s7 | sắp kiệt sức | 1.37 | 5.64 | 3.44 | 0.46 | 59.2 | 13.9 |
| scarcity-p30-s7 | không bao giờ kiệt sức | 1.68 | 3.49 | 5.52 | 0.25 | 48.0 | 14.2 |
| scarcity-p30-s2026 | sắp kiệt sức | 1.4 | 6.65 | 3.07 | 0.76 | 60.9 | 13.9 |
| scarcity-p30-s2026 | không bao giờ kiệt sức | 1.66 | 3.33 | 5.55 | 0.26 | 47.9 | 14.6 |
| scarcity-p100-s42 | sắp kiệt sức | 1.23 | 4.3 | 3.8 | 1.28 | 55.2 | 14.3 |
| scarcity-p100-s42 | không bao giờ kiệt sức | 1.5 | 2.53 | 5.99 | 0.5 | 42.6 | 14.5 |
| scarcity-p100-s7 | sắp kiệt sức | 1.28 | 5.42 | 3.29 | 1.76 | 58.1 | 14.1 |
| scarcity-p100-s7 | không bao giờ kiệt sức | 1.56 | 2.5 | 6.17 | 0.39 | 42.1 | 14.6 |
| scarcity-p100-s2026 | sắp kiệt sức | 1.24 | 4.51 | 3.68 | 1.43 | 55.7 | 14.3 |
| scarcity-p100-s2026 | không bao giờ kiệt sức | 1.51 | 2.5 | 6.02 | 0.31 | 42.6 | 14.5 |

## Diễn biến theo thời gian (NPC còn hoạt động, trung bình 3 seed)
| Kịch bản, số NPC | Ngày | Đơn vị/lần thu thập | Bước đi/lần thu thập | Nước trên ô gần nhất | Thức ăn trên ô gần nhất | Mục tiêu bị lấy cạn/ngày |
| --- | --- | --- | --- | --- | --- | --- |
| island-balanced-v1, 30 | 1-5 | 1.88 | 2.84 | 7.16 | 4.63 | 0.08 |
| island-balanced-v1, 30 | 6-10 | 1.69 | 3.25 | 8.18 | 5.87 | 0.26 |
| island-balanced-v1, 30 | 11-15 | 1.65 | 3.23 | 8.77 | 5.28 | 0.21 |
| island-balanced-v1, 30 | 16-20 | 1.63 | 3.28 | 8.5 | 4.96 | 0.17 |
| island-balanced-v1, 30 | 21-25 | 1.65 | 2.96 | 8.71 | 5.28 | 0.11 |
| island-balanced-v1, 30 | 26-30 | 1.65 | 2.86 | 8.89 | 5.49 | 0.11 |
| island-balanced-v1, 100 | 1-5 | 1.89 | 1.65 | 7.44 | 4.64 | 0.09 |
| island-balanced-v1, 100 | 6-10 | 1.69 | 1.95 | 7.83 | 5.51 | 0.34 |
| island-balanced-v1, 100 | 11-15 | 1.56 | 2.5 | 8.37 | 4.64 | 0.7 |
| island-balanced-v1, 100 | 16-20 | 1.5 | 2.45 | 8.0 | 3.45 | 0.63 |
| island-balanced-v1, 100 | 21-25 | 1.45 | 2.41 | 7.2 | 3.3 | 0.7 |
| island-balanced-v1, 100 | 26-30 | 1.45 | 2.17 | 6.63 | 3.27 | 0.45 |
| island-scarcity-v1, 30 | 1-5 | 1.7 | 4.54 | 4.14 | 2.47 | 0.34 |
| island-scarcity-v1, 30 | 6-10 | 1.56 | 4.24 | 5.15 | 2.59 | 0.28 |
| island-scarcity-v1, 30 | 11-15 | 1.62 | 3.54 | 4.57 | 2.44 | 0.13 |
| island-scarcity-v1, 30 | 16-20 | 1.58 | 3.32 | 4.96 | 3.1 | 0.08 |
| island-scarcity-v1, 30 | 21-25 | 1.65 | 3.26 | 4.78 | 3.16 | 0.07 |
| island-scarcity-v1, 30 | 26-30 | 1.61 | 3.52 | 5.1 | 3.18 | 0.13 |
| island-scarcity-v1, 100 | 1-5 | 1.66 | 2.9 | 3.8 | 2.38 | 0.52 |
| island-scarcity-v1, 100 | 6-10 | 1.43 | 3.44 | 4.31 | 2.04 | 0.98 |
| island-scarcity-v1, 100 | 11-15 | 1.45 | 2.77 | 3.98 | 2.02 | 0.5 |
| island-scarcity-v1, 100 | 16-20 | 1.48 | 2.61 | 4.16 | 2.09 | 0.4 |
| island-scarcity-v1, 100 | 21-25 | 1.48 | 2.66 | 4.18 | 2.42 | 0.4 |
| island-scarcity-v1, 100 | 26-30 | 1.5 | 2.51 | 4.41 | 2.59 | 0.31 |
| island-v1, 30 | 1-5 | 2.0 | 1.56 | 62.93 | 12.5 | 0.01 |
| island-v1, 30 | 6-10 | 2.0 | 1.29 | 74.19 | 12.66 | 0.01 |
| island-v1, 30 | 11-15 | 2.0 | 1.34 | 74.25 | 12.68 | 0.02 |
| island-v1, 30 | 16-20 | 2.0 | 1.38 | 74.26 | 14.0 | 0.0 |
| island-v1, 30 | 21-25 | 2.0 | 1.45 | 74.27 | 16.79 | 0.01 |
| island-v1, 30 | 26-30 | 2.0 | 1.47 | 74.25 | 17.43 | 0.02 |
| island-v1, 100 | 1-5 | 2.0 | 1.59 | 60.73 | 11.43 | 0.01 |
| island-v1, 100 | 6-10 | 2.0 | 1.53 | 71.98 | 13.54 | 0.04 |
| island-v1, 100 | 11-15 | 2.0 | 1.55 | 71.84 | 14.95 | 0.05 |
| island-v1, 100 | 16-20 | 2.0 | 1.58 | 71.93 | 15.27 | 0.06 |
| island-v1, 100 | 21-25 | 2.0 | 1.62 | 71.49 | 15.23 | 0.07 |
| island-v1, 100 | 26-30 | 2.0 | 1.61 | 72.16 | 15.02 | 0.06 |

## Tài nguyên còn lại cuối run
Tổng đơn vị / phần cách mọi NPC còn hoạt động hơn 5 bước / số ô chỉ còn 0 hoặc 1 đơn vị.

| Run | Thức ăn | Nước |
| --- | --- | --- |
| balanced-p30-s42 | 1178 / 891 / 22 trên 132 | 1711 / 1327 / 20 trên 121 |
| balanced-p30-s7 | 980 / 748 / 20 trên 117 | 1455 / 1067 / 17 trên 113 |
| balanced-p30-s2026 | 848 / 721 / 24 trên 111 | 1814 / 1252 / 16 trên 127 |
| balanced-p100-s42 | 3087 / 1847 / 115 trên 420 | 5200 / 2955 / 106 trên 425 |
| balanced-p100-s7 | 2982 / 2016 / 104 trên 407 | 5285 / 2908 / 89 trên 425 |
| balanced-p100-s2026 | 3130 / 2087 / 103 trên 407 | 5613 / 3391 / 94 trên 436 |
| scarcity-p30-s42 | 416 / 394 / 9 trên 81 | 884 / 831 / 8 trên 100 |
| scarcity-p30-s7 | 350 / 329 / 5 trên 66 | 914 / 867 / 2 trên 98 |
| scarcity-p30-s2026 | 268 / 244 / 12 trên 60 | 932 / 846 / 10 trên 108 |
| scarcity-p100-s42 | 952 / 574 / 75 trên 252 | 2429 / 1589 / 64 trên 338 |
| scarcity-p100-s7 | 897 / 589 / 64 trên 229 | 2366 / 1647 / 44 trên 318 |
| scarcity-p100-s2026 | 999 / 704 / 60 trên 237 | 2436 / 1725 / 48 trên 314 |

## Cần có gì trong túi để tự đứng dậy khi máu bằng 0
Chạy engine hiện tại, không sửa đổi, với một NPC dựng sẵn trong bộ nhớ (không phải dữ liệu của run nào).

| Đói và khát ban đầu | Thức ăn | Nước | Hồi phục sau số tick |
| --- | --- | --- | --- |
| 100 | 0 | 0 | không |
| 100 | 0 | 1 | không |
| 100 | 0 | 2 | không |
| 100 | 0 | 3 | không |
| 100 | 1 | 0 | không |
| 100 | 1 | 1 | không |
| 100 | 1 | 2 | không |
| 100 | 1 | 3 | không |
| 100 | 2 | 0 | không |
| 100 | 2 | 1 | 4 |
| 100 | 2 | 2 | 5 |
| 100 | 2 | 3 | 5 |
| 100 | 3 | 0 | không |
| 100 | 3 | 1 | 4 |
| 100 | 3 | 2 | 5 |
| 100 | 3 | 3 | 5 |
| 60 | 0 | 0 | 1 |
| 60 | 0 | 1 | 2 |
| 60 | 0 | 2 | 2 |
| 60 | 0 | 3 | 2 |
| 60 | 1 | 0 | không |
| 60 | 1 | 1 | 3 |
| 60 | 1 | 2 | 3 |
| 60 | 1 | 3 | 3 |
| 60 | 2 | 0 | không |
| 60 | 2 | 1 | 3 |
| 60 | 2 | 2 | 3 |
| 60 | 2 | 3 | 3 |
| 60 | 3 | 0 | không |
| 60 | 3 | 1 | 3 |
| 60 | 3 | 2 | 3 |
| 60 | 3 | 3 | 3 |
