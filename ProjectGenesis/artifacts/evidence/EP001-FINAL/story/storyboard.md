# Storyboard: Resident 083

Run `eaa37ae7-1815-4443-91d0-c501b6c3867a` (island-balanced-v1, 100 NPC, seed 2026). 11 cảnh, khoảng 118 giây.
1 tick là 1 giờ mô phỏng. Vị trí là (x,y) trên bản đồ 64x64. Mã câu (S01-1) tra trong evidence_map.json.
Hình ảnh, góc máy, ánh sáng và ngoại hình là dàn dựng, nên luôn thuộc loại DRAMATIZED. Vị trí, chỉ số và thứ tự sự kiện lấy từ dữ liệu.

## Cảnh 1: Trên mặt nước (10.9 giây)
- **Tick:** 503 (bằng chứng từ 502 đến 503)
- **Nhân vật:** npc-083
- **Vị trí:** (53,16), ô suối
- **Sự kiện chính:** event_seq 82140
- **Hình ảnh (DRAMATIZED):** Ô suối nhỏ giữa đồng cỏ, nhìn từ trên. 083 nằm yên trên ô suối. Một chấm nước duy nhất còn sáng. 060 cũng ở ô này; để mờ ở rìa khung hình, không giấu.
- **Máy quay (DRAMATIZED):** Cận từ trên thẳng xuống, giữ yên 3 giây rồi kéo lên nhanh cho tới khi thấy cả hòn đảo.
- **Góc nhìn (DRAMATIZED):** Character View với vùng sáng quanh 083, rồi World View
- **Âm thanh (DRAMATIZED):** Sóng và gió nhỏ. Nền lùi xuống sau câu hỏi, một nhịp lặng ngắn.
- **Chữ trên hình (OBSERVED):** COMPUTER SIMULATION · Day 21, hour 22 / MÔ PHỎNG MÁY TÍNH · Ngày 21, giờ 22

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S01-1 | Resident 083 has collapsed on a spring. | Cư dân 083 gục ngay trên một ô suối. | OBSERVED | 82121, 82140, 82222 |
| S01-2 | The spring still holds one unit of water. | Ô suối vẫn còn 1 đơn vị nước. | OBSERVED | 82140 |
| S01-3 | Why can't 083 drink it? | Điều gì khiến 083 không uống được chỗ nước đó? | QUESTION | không có (câu hỏi) |

## Cảnh 2: Một trong một trăm (11.3 giây)
- **Tick:** 461 (bằng chứng từ 1 đến 461)
- **Nhân vật:** npc-083
- **Vị trí:** (54,15), ô đất khác
- **Sự kiện chính:** event_seq 76832
- **Hình ảnh (DRAMATIZED):** Toàn đảo với 100 chấm di chuyển. Một chấm được khoanh sáng. Thanh máu đầy, sau đó chuyển tới mức 34.
- **Máy quay (DRAMATIZED):** Toàn cảnh, đẩy chậm vào 083 tại (54,16).
- **Góc nhìn (DRAMATIZED):** World View, rồi Character View với biểu đồ máu
- **Âm thanh (DRAMATIZED):** Sóng và gió của toàn đảo.
- **Chữ trên hình (OBSERVED):** Resident 083 · Health 34 · Water 0 / Cư dân 083 · Máu 34 · Nước 0

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S02-1 | One hundred residents share this simulated island. | 100 cư dân cùng sống trên hòn đảo mô phỏng này. | OBSERVED | 1 |
| S02-2 | They follow fixed rules. | Họ hành động theo luật cố định. | INFERRED | 85 |
| S02-3 | On day twenty, 083 is down to thirty-four health, with no water. | Ngày thứ 20, 083 còn 34 máu và không mang theo chút nước nào. | OBSERVED | 76832, 76856 |

## Cảnh 3: Gần nhất, không phải nhiều nhất (16.3 giây)
- **Tick:** 463 (bằng chứng từ 461 đến 463)
- **Nhân vật:** npc-035, npc-051, npc-083
- **Vị trí:** (52,13), ô suối
- **Sự kiện chính:** event_seq 77134
- **Hình ảnh (DRAMATIZED):** Bản đồ tối đi, mỗi ô suối có màu theo lượng nước. Hai suối được ghi khoảng cách và số đơn vị. Sau đó 083 đi về suối gần.
- **Máy quay (DRAMATIZED):** Khung đủ rộng để thấy cả hai suối, rồi lại gần suối thứ nhất.
- **Góc nhìn (DRAMATIZED):** Evidence View: heatmap nước, hai suối được so sánh, rồi đường đi
- **Âm thanh (DRAMATIZED):** Tiếng nước cạn khi số về 0.
- **Chữ trên hình (OBSERVED):** Spring 1: 0 / Suối 1: 0

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S03-1 | One spring, five steps away, holds two units. Another, nine steps away, holds fourteen. | Một suối cách 5 bước có 2 đơn vị. Một suối khác, cách 9 bước, có 14. | OBSERVED | 76832 |
| S03-2 | The rule: go to the nearest spring with water, not the fullest. | Luật là: đi tới suối gần nhất còn nước, không phải suối nhiều nước nhất. | INFERRED | 76856 |
| S03-3 | Two others head there too. | Có 2 cư dân khác cũng đi tới đó. | OBSERVED | 77033, 77118 |
| S03-4 | One of them empties it first. | Một trong số họ lấy cạn trước. | OBSERVED | 76856, 77033, 77134 |

## Cảnh 4: Hai, ba, bốn (6.4 giây)
- **Tick:** 473 (bằng chứng từ 461 đến 473)
- **Nhân vật:** npc-030, npc-051, npc-060, npc-063, npc-083
- **Vị trí:** (54,21), ô suối
- **Sự kiện chính:** event_seq 78150
- **Hình ảnh (DRAMATIZED):** Ba nhịp nhanh, cùng bố cục: đường đi sáng lên, một chấm khác chạm suối, đường đi tắt. Nhịp thứ ba dừng lâu hơn trên 030 để người xem nhớ.
- **Máy quay (DRAMATIZED):** Ba cú cắt từ trên xuống; cú cuối đẩy cận vào 030 tại (54,21).
- **Góc nhìn (DRAMATIZED):** Character View với vết đường đã đi, ba nhịp
- **Âm thanh (DRAMATIZED):** Cùng tiếng nước cạn ở mỗi nhịp.
- **Chữ trên hình (OBSERVED):** Spring 2: 0 · Spring 3: 0 · Spring 4: 0 / Suối 2: 0 · Suối 3: 0 · Suối 4: 0

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S04-1 | It heads for a second spring. Emptied. | Nó đi về suối thứ hai. Bị lấy cạn. | INFERRED | 76856, 77066, 77134, 77167, 77352 |
| S04-2 | A third. Emptied. | Suối thứ ba. Bị lấy cạn. | INFERRED | 76856, 77167, 77352, 77377, 77762 |
| S04-3 | A fourth. Emptied. | Suối thứ tư. Bị lấy cạn. | INFERRED | 76856, 77377, 77762, 77786, 78150 |

## Cảnh 5: Suối thứ năm (5.1 giây)
- **Tick:** 477 (bằng chứng từ 461 đến 477)
- **Nhân vật:** npc-083, npc-097
- **Vị trí:** (54,22), ô suối
- **Sự kiện chính:** event_seq 78523
- **Hình ảnh (DRAMATIZED):** 083 bước lên ô suối (54,22). 097 ở cùng ô, số nước chuyển từ 1 về 0.
- **Máy quay (DRAMATIZED):** Ngang tầm nhân vật, đứng yên. Không cắt cảnh trong lúc số nước đổi.
- **Góc nhìn (DRAMATIZED):** Character View với vết đường đã đi
- **Âm thanh (DRAMATIZED):** Tiếng nước cạn khi số về 0.
- **Chữ trên hình (OBSERVED):** Spring 5: 1 → 0 / Suối 5: 1 → 0

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S05-1 | It reaches a fifth. | Nó tới được suối thứ năm. | OBSERVED | 76856, 78509 |
| S05-2 | Someone drains it that same hour. | Có cư dân lấy cạn nó ngay trong giờ đó. | OBSERVED | 78509, 78523 |

## Cảnh 6: Về không (8.9 giây)
- **Tick:** 480 (bằng chứng từ 477 đến 487)
- **Nhân vật:** npc-083, npc-097
- **Vị trí:** (54,23), ô đất màu
- **Sự kiện chính:** event_seq 78810
- **Hình ảnh (DRAMATIZED):** 083 dừng tại (54,23) và nằm xuống. Biểu tượng đi và thu thập mờ đi; nghỉ, ăn, uống vẫn sáng.
- **Máy quay (DRAMATIZED):** Hạ dần từ trên xuống ngang mặt đất, rồi giữ yên.
- **Góc nhìn (DRAMATIZED):** Character View với biểu đồ khát và máu, rồi biểu tượng hành động
- **Âm thanh (DRAMATIZED):** Tiếng sột soạt nhẹ khi 083 gục; sau đó chỉ còn nền.
- **Chữ trên hình (OBSERVED):** COLLAPSED (can recover) / GỤC (có thể hồi phục)

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S06-1 | Severe thirst drains its health. | Khát nặng làm máu của nó giảm dần. | INFERRED | 78603 |
| S06-2 | Three hours later, its health hits zero. | 3 giờ sau, máu của nó về 0. | OBSERVED | 78523, 78810 |
| S06-3 | Now it can't walk or gather water. | Giờ nó không thể đi hay thu thập nước. | INFERRED | 78815, 80574 |

## Cảnh 7: Đứng dậy (8.4 giây)
- **Tick:** 485 (bằng chứng từ 485 đến 495)
- **Nhân vật:** npc-030, npc-083
- **Vị trí:** (53,23), ô đất khác
- **Sự kiện chính:** event_seq 80312
- **Hình ảnh (DRAMATIZED):** Một chấm nước chuyển từ 030 sang 083. 083 đứng lên, đi tiếp, gục rồi lại đứng lên; đoạn này tua nhanh.
- **Máy quay (DRAMATIZED):** Trung cảnh đứng yên, sau đó bám theo 083.
- **Góc nhìn (DRAMATIZED):** Character View
- **Âm thanh (DRAMATIZED):** Một giọt nước khi món quà được ghi nhận. Không có tiếng cho đoạn tua nhanh.
- **Chữ trên hình (OBSERVED):** +1 water / +1 nước

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S07-1 | Resident 030 gives it one unit of water. | Cư dân 030 đưa cho nó 1 đơn vị nước. | OBSERVED | 80312 |
| S07-2 | It gets up, collapses, and gets up again. | Nó đứng dậy, gục xuống, rồi lại đứng dậy. | OBSERVED | 80312, 80574, 81203, 81395 |

## Cảnh 8: Câu trả lời (15.9 giây)
- **Tick:** 503 (bằng chứng từ 494 đến 720)
- **Nhân vật:** npc-060, npc-083
- **Vị trí:** (53,16), ô suối
- **Sự kiện chính:** event_seq 82140
- **Hình ảnh (DRAMATIZED):** Trở lại đúng khung hình của cảnh 1. 083 bước vào ô (53,16) và gục. 060, đã ở cùng ô từ giờ trước, lấy nước; chấm nước cuối cùng tắt.
- **Máy quay (DRAMATIZED):** Lặp lại góc máy của cảnh 1: thẳng từ trên xuống, đứng yên.
- **Góc nhìn (DRAMATIZED):** Character View với vùng sáng quanh 083 và giọt nước còn lại
- **Âm thanh (DRAMATIZED):** Tiếng sột soạt nhẹ khi 083 gục, rồi nền lùi xuống trong lúc nghe câu trả lời. Tiếng nước cạn khi 060 lấy nước.
- **Chữ trên hình (OBSERVED):** Water underfoot: 1 → 0 / Nước dưới chân: 1 → 0

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S08-1 | Then it reaches a spring with water. | Rồi nó bước lên một ô suối vẫn còn nước. | OBSERVED | 82121 |
| S08-2 | Before it can gather any, its health hits zero. | Khi chưa kịp lấy chút nào, máu của nó về 0. | OBSERVED | 82121, 82140 |
| S08-3 | To drink this water, it has to gather it first. A collapsed resident can't. | Để uống nước này, nó phải thu thập trước. Cư dân đã gục thì không thể. | INFERRED | 81294, 82323, 109720 |
| S08-4 | Someone else takes the last unit. | Một cư dân khác lấy đơn vị cuối cùng. | OBSERVED | 82140, 82199 |

## Cảnh 9: Vì sao nước không đủ (9.7 giây)
- **Tick:** 633 (bằng chứng từ 503 đến 635)
- **Nhân vật:** npc-083, npc-086
- **Vị trí:** (53,16), ô suối
- **Sự kiện chính:** event_seq 99256
- **Hình ảnh (DRAMATIZED):** 086 đứng cùng ô với 083, một chấm nước chuyển sang 083. Thanh khát hạ xuống, thanh đói vẫn đầy, thanh máu đứng yên ở 0.
- **Máy quay (DRAMATIZED):** Cùng bố cục với cảnh 7 để người xem tự so sánh; đẩy vào thanh đói.
- **Góc nhìn (DRAMATIZED):** Character View với biểu đồ đói, khát, máu
- **Âm thanh (DRAMATIZED):** Một giọt nước khi món quà được ghi nhận.
- **Chữ trên hình (OBSERVED):** Day 27 · Thirst 55 · Hunger 100 · Health 0 / Ngày 27 · Khát 55 · Đói 100 · Máu 0

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S09-1 | Later, Resident 086 gives it water. | Về sau, Cư dân 086 đưa nước cho nó. | OBSERVED | 82140, 99256 |
| S09-2 | It drinks, but rest only heals when hunger and thirst are both low. | Nó uống, nhưng nghỉ ngơi chỉ hồi máu khi cả đói và khát đều thấp. | INFERRED | 99256, 99363, 99464 |

## Cảnh 10: Không chỉ 083 (10.1 giây)
- **Tick:** 503 (bằng chứng từ 194 đến 698)
- **Nhân vật:** npc-083
- **Vị trí:** (53,16), ô suối
- **Sự kiện chính:** event_seq 82140
- **Hình ảnh (DRAMATIZED):** Toàn đảo, 30 ngày tua nhanh. Mỗi lần gục để lại một dấu tại đúng ô. Sau đó các lần gục trên ô có thức ăn hoặc nước đổi sang màu xanh.
- **Máy quay (DRAMATIZED):** Toàn cảnh, đứng yên để người xem đọc bản đồ.
- **Góc nhìn (DRAMATIZED):** Analysis View: bản đồ mọi lần gục
- **Âm thanh (DRAMATIZED):** Âm thanh toàn đảo, nhỏ. Không có tiếng cho từng lần gục.
- **Chữ trên hình (OBSERVED):** 54 collapses · 51 residents · 18 on food or water / 54 lần gục · 51 cư dân · 18 lần trên thức ăn hoặc nước

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S10-1 | By day thirty, fifty-one residents have collapsed, fifty-four times in all. | Tới ngày thứ 30, đã có 51 cư dân gục, tổng cộng 54 lần. | OBSERVED | 35308, 107385 |
| S10-2 | Eighteen of those times, food or water was right beneath them. | Trong 18 lần gục đó, ngay bên dưới họ có thức ăn hoặc nước. | OBSERVED | 35308, 107385 |

## Cảnh 11: Ngày ba mươi (15.1 giây)
- **Tick:** 720 (bằng chứng từ 504 đến 720)
- **Nhân vật:** npc-083
- **Vị trí:** (53,16), ô suối
- **Sự kiện chính:** event_seq 109720
- **Hình ảnh (DRAMATIZED):** 083 nằm yên. Kéo lên toàn đảo: heatmap cho thấy suối đầy và suối cạn. Câu hỏi cuối có nhãn chưa thử nghiệm.
- **Máy quay (DRAMATIZED):** Kéo lên chậm và liên tục tới toàn cảnh, giữ 3 giây rồi tối dần.
- **Góc nhìn (DRAMATIZED):** World View với heatmap nước
- **Âm thanh (DRAMATIZED):** Sóng và gió. Nền lùi xuống sau câu hỏi cuối.
- **Chữ trên hình (QUESTION):** UNTESTED QUESTION / CÂU HỎI CHƯA THỬ NGHIỆM

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S11-1 | On day thirty, 083 is still down. | Ngày thứ 30, 083 vẫn chưa đứng dậy. | OBSERVED | 82323, 109720 |
| S11-2 | The springs still hold five thousand six hundred thirteen units of water, and two hundred seventeen are full. | Các suối vẫn còn 5.613 đơn vị nước, và 217 suối đang đầy. | OBSERVED | 109720 |
| S11-3 | What if residents chose fuller springs instead? | Nếu cư dân chọn những suối nhiều nước hơn thì sao? | QUESTION | không có (câu hỏi) |
