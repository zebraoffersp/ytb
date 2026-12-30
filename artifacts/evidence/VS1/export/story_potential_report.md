# Đánh giá tiềm năng câu chuyện

**Kết luận: STORY_POTENTIAL_PASS**

Đã xét 918 ứng viên trong 18 run; 16 đạt mọi tiêu chí của ADR 0008. Tiêu chí được commit trước khi chạy thí nghiệm.
Điều kiện: tổng từ 15/30, bằng chứng nhân quả từ 3, hậu quả từ 2, từ 2 nhân vật có tương tác được ghi nhận.
Điểm số là phép đo quy ước, không phải dự đoán mức độ hấp dẫn với người xem.

## Lý do không đạt (một ứng viên có thể thiếu nhiều điều kiện)
| Điều kiện thiếu | Số ứng viên |
| --- | --- |
| chuỗi nhân quả dưới 3 liên kết | 891 |
| tổng điểm dưới 15/30 | 590 |
| hậu quả dưới 2/5 | 361 |
| dưới 2 nhân vật có tương tác được ghi nhận | 55 |

## Ứng viên 1: npc-083 trong balanced-p100-s2026 (22/30)
run_id `eaa37ae7-1815-4443-91d0-c501b6c3867a`. Nhân vật: npc-083, npc-030, npc-086, npc-057, npc-075.

| Tiêu chí | Điểm | Căn cứ |
| --- | --- | --- |
| Bất ngờ | 5/5 | RECOVERED chỉ xảy ra với 2% NPC trong run |
| Mâu thuẫn lợi ích | 2/5 | 1 lần tranh phần tài nguyên cuối giữa các nhân vật trong nhóm |
| Hậu quả | 5/5 | vẫn kiệt sức khi run kết thúc |
| Liên tục | 5/5 | 7 mốc, khoảng trống dài nhất 0.6 ngày |
| Bằng chứng nhân quả | 3/5 | chuỗi chính có 3 liên kết nhân quả được chứng minh |
| Khả năng có tập tiếp | 2/5 | cuối run: kiệt sức ['npc-057', 'npc-075', 'npc-083'], chưa hồi đủ máu không, còn liên kết với không ai, thuộc cộng đồng: không |

| Tick | Sự kiện | Phân loại | event_seq |
| --- | --- | --- | --- |
| 466 | npc-083: mức khát tăng từ 70 lên 75. | OBSERVED | 77358 |
| 480 | npc-083 kiệt sức: máu về 0 khi đói 66, khát 100. | OBSERVED | 78810 |
| 485 | npc-030 tặng 1 water cho npc-083, lúc đó npc-083 có mức khát 100 và máu 0. | OBSERVED | 80312 |
| 486 | npc-083 uống: mức khát giảm từ 100 xuống 55. | OBSERVED | 80472 |
| 487 | npc-083 hồi phục từ trạng thái kiệt sức: máu từ 0 lên 4. | OBSERVED | 80574 |
| 494 | npc-083 kiệt sức: máu về 0 khi đói 52, khát 95. | OBSERVED | 81203 |
| 495 | npc-083 hồi phục từ trạng thái kiệt sức: máu từ 0 lên 4. | OBSERVED | 81395 |

Liên kết nhân quả (INFERRED, đã kiểm lại từ sự kiện gốc):

| event_seq | Quy tắc | Nội dung quy tắc |
| --- | --- | --- |
| 77358 → 80312 | gift_requires_need | Luật chỉ cho phép tặng khi nhu cầu của người nhận từ 75 trở lên. |
| 77358 → 80472 | emergency_policy | Luật khẩn cấp: nhu cầu từ 75 trở lên và có sẵn vật phẩm thì phải dùng. |
| 80312 → 80472 | sole_source | Kho của nhân vật từng bằng 0 và chỉ có một lần nhận vật phẩm trước khi dùng. |
| 80472 → 80574 | rest_heals_below_70 | Nghỉ chỉ hồi máu khi cả đói và khát dưới 70; lần ăn/uống này đưa nhu cầu xuống dưới 70. |

## Ứng viên 2: npc-083 trong scarcity-p100-s42 (21/30)
run_id `9bcd2402-4c89-41d5-8862-46abd745e03f`. Nhân vật: npc-083, npc-054, npc-003, npc-042, npc-092.

| Tiêu chí | Điểm | Căn cứ |
| --- | --- | --- |
| Bất ngờ | 5/5 | RECOVERED chỉ xảy ra với 5% NPC trong run |
| Mâu thuẫn lợi ích | 3/5 | 2 lần tranh phần tài nguyên cuối giữa các nhân vật trong nhóm |
| Hậu quả | 5/5 | vẫn kiệt sức khi run kết thúc |
| Liên tục | 3/5 | 7 mốc, khoảng trống dài nhất 3.7 ngày |
| Bằng chứng nhân quả | 3/5 | chuỗi chính có 3 liên kết nhân quả được chứng minh |
| Khả năng có tập tiếp | 2/5 | cuối run: kiệt sức ['npc-003', 'npc-083', 'npc-092'], chưa hồi đủ máu không, còn liên kết với không ai, thuộc cộng đồng: không |

| Tick | Sự kiện | Phân loại | event_seq |
| --- | --- | --- | --- |
| 375 | npc-083 kiệt sức: máu về 0 khi đói 89, khát 90. | OBSERVED | 56219 |
| 381 | npc-083: mức khát tăng từ 70 lên 75. | OBSERVED | 56833 |
| 469 | npc-054 tặng 1 food cho npc-083, lúc đó npc-083 có mức đói 100 và máu 0. | OBSERVED | 68807 |
| 483 | npc-054 tặng 1 water cho npc-083, lúc đó npc-083 có mức khát 100 và máu 0. | OBSERVED | 70954 |
| 484 | npc-083 uống: mức khát giảm từ 100 xuống 55. | OBSERVED | 70989 |
| 485 | npc-083 hồi phục từ trạng thái kiệt sức: máu từ 0 lên 4. | OBSERVED | 71198 |
| 492 | npc-083 kiệt sức: máu về 0 khi đói 83, khát 95. | OBSERVED | 71831 |

Liên kết nhân quả (INFERRED, đã kiểm lại từ sự kiện gốc):

| event_seq | Quy tắc | Nội dung quy tắc |
| --- | --- | --- |
| 56833 → 70954 | gift_requires_need | Luật chỉ cho phép tặng khi nhu cầu của người nhận từ 75 trở lên. |
| 56833 → 70989 | emergency_policy | Luật khẩn cấp: nhu cầu từ 75 trở lên và có sẵn vật phẩm thì phải dùng. |
| 70954 → 70989 | sole_source | Kho của nhân vật từng bằng 0 và chỉ có một lần nhận vật phẩm trước khi dùng. |
| 70989 → 71198 | rest_heals_below_70 | Nghỉ chỉ hồi máu khi cả đói và khát dưới 70; lần ăn/uống này đưa nhu cầu xuống dưới 70. |

## Ứng viên 3: npc-021 trong balanced-p30-s2026 (20/30)
run_id `335ac31e-b96a-4b97-8126-501ace84e63c`. Nhân vật: npc-021, npc-017, npc-007, npc-003, npc-010.

| Tiêu chí | Điểm | Căn cứ |
| --- | --- | --- |
| Bất ngờ | 4/5 | GIFT chỉ xảy ra với 10% NPC trong run |
| Mâu thuẫn lợi ích | 4/5 | 4 lần tranh phần tài nguyên cuối giữa các nhân vật trong nhóm |
| Hậu quả | 5/5 | vẫn kiệt sức khi run kết thúc |
| Liên tục | 2/5 | 7 mốc, khoảng trống dài nhất 5.0 ngày |
| Bằng chứng nhân quả | 3/5 | chuỗi chính có 3 liên kết nhân quả được chứng minh |
| Khả năng có tập tiếp | 2/5 | cuối run: kiệt sức ['npc-003', 'npc-010', 'npc-021'], chưa hồi đủ máu không, còn liên kết với không ai, thuộc cộng đồng: không |

| Tick | Sự kiện | Phân loại | event_seq |
| --- | --- | --- | --- |
| 81 | npc-007 không thu thập được food tại ô (40,19) vì npc-021 đã lấy phần cuối trong cùng tick. | OBSERVED | 5958 |
| 201 | npc-017 tặng 1 water cho npc-021, lúc đó npc-021 có mức khát 100 và máu 91. | OBSERVED | 15409 |
| 211 | npc-021: mức đói tăng từ 73 lên 77. | OBSERVED | 15726 |
| 212 | npc-017 tặng 1 food cho npc-021, lúc đó npc-021 có mức đói 81 và máu 85. | OBSERVED | 15775 |
| 213 | npc-021 ăn: mức đói giảm từ 85 xuống 50. | OBSERVED | 15815 |
| 217 | npc-021 ngừng suy yếu và bắt đầu hồi máu: 85 lên 89. | OBSERVED | 17012 |
| 329 | npc-021 kiệt sức: máu về 0 khi đói 100, khát 100. | OBSERVED | 23410 |

Liên kết nhân quả (INFERRED, đã kiểm lại từ sự kiện gốc):

| event_seq | Quy tắc | Nội dung quy tắc |
| --- | --- | --- |
| 15726 → 15775 | gift_requires_need | Luật chỉ cho phép tặng khi nhu cầu của người nhận từ 75 trở lên. |
| 15726 → 15815 | emergency_policy | Luật khẩn cấp: nhu cầu từ 75 trở lên và có sẵn vật phẩm thì phải dùng. |
| 15775 → 15815 | sole_source | Kho của nhân vật từng bằng 0 và chỉ có một lần nhận vật phẩm trước khi dùng. |
| 15815 → 17012 | rest_heals_below_70 | Nghỉ chỉ hồi máu khi cả đói và khát dưới 70; lần ăn/uống này đưa nhu cầu xuống dưới 70. |
