# Storyboard: Resident 083

Run `eaa37ae7-1815-4443-91d0-c501b6c3867a` (island-balanced-v1, 100 NPC, seed 2026). 11 cảnh, khoảng 115 giây.
1 tick là 1 giờ mô phỏng. Vị trí là (x,y) trên bản đồ 64x64. Mã câu (S01-1) tra trong evidence_map.json.
Hình ảnh, góc máy, ánh sáng và ngoại hình là dàn dựng, nên luôn thuộc loại DRAMATIZED. Vị trí, chỉ số và thứ tự sự kiện lấy từ dữ liệu.

## Cảnh 1: Trên mặt nước (9.7 giây)
- **Tick:** 503 (bằng chứng từ 502 đến 503)
- **Nhân vật:** npc-083
- **Vị trí:** (53,16), ô suối
- **Sự kiện chính:** event_seq 82140
- **Hình ảnh (DRAMATIZED):** Ô suối nhỏ giữa đồng cỏ, nhìn từ trên. 083 nằm yên trên ô suối. Một chấm nước duy nhất còn sáng. 060 cũng ở ô này; để mờ ở rìa khung hình, không giấu.
- **Máy quay (DRAMATIZED):** Cận từ trên thẳng xuống, giữ yên 3 giây rồi kéo lên nhanh cho tới khi thấy cả hòn đảo.
- **Góc nhìn (DRAMATIZED):** Character View, rồi World View
- **Âm thanh (DRAMATIZED):** Gió nhẹ, một giọt nước. Lặng nửa giây sau câu hỏi.
- **Chữ trên hình (OBSERVED):** COMPUTER SIMULATION · Day 21, hour 22 / MÔ PHỎNG MÁY TÍNH · Ngày 21, giờ 22

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S01-1 | Resident 083 has collapsed on a spring. | Cư dân 083 gục ngay trên một ô suối. | OBSERVED | 82121, 82140, 82222 |
| S01-2 | The spring holds one unit of water. | Ô suối vẫn còn 1 đơn vị nước. | OBSERVED | 82140 |
| S01-3 | Why can't it take it? | Điều gì khiến nó không lấy được chỗ nước đó? | QUESTION | không có (câu hỏi) |

## Cảnh 2: Một trong một trăm (12.6 giây)
- **Tick:** 461 (bằng chứng từ 1 đến 461)
- **Nhân vật:** npc-083
- **Vị trí:** (54,16), ô đất màu
- **Sự kiện chính:** event_seq 76856
- **Hình ảnh (DRAMATIZED):** Toàn đảo với 100 chấm di chuyển. Một chấm được khoanh sáng. Thanh máu đầy, sau đó chuyển tới mức 34.
- **Máy quay (DRAMATIZED):** Toàn cảnh, đẩy chậm vào 083 tại (54,16).
- **Góc nhìn (DRAMATIZED):** World View, rồi Character View
- **Âm thanh (DRAMATIZED):** Tiếng sóng và gió của toàn đảo; lắng xuống khi máy tới gần 083.
- **Chữ trên hình (OBSERVED):** Resident 083 · Health 34 · Water 0 / Cư dân 083 · Máu 34 · Nước 0

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S02-1 | One hundred residents share this simulated island. | 100 cư dân cùng sống trên hòn đảo mô phỏng này. | OBSERVED | 1 |
| S02-2 | For fifteen days, 083 keeps full health. | Trong 15 ngày, 083 giữ nguyên máu tối đa. | OBSERVED | 85, 62976 |
| S02-3 | On day twenty, its health is thirty-four, and it has no water. | Sang ngày thứ 20, máu còn 34, và nó không mang theo chút nước nào. | OBSERVED | 76856 |

## Cảnh 3: Luật chọn suối (8.0 giây)
- **Tick:** 463 (bằng chứng từ 461 đến 463)
- **Nhân vật:** npc-051, npc-083
- **Vị trí:** (52,13), ô suối
- **Sự kiện chính:** event_seq 77134
- **Hình ảnh (DRAMATIZED):** Đường đi chấm sáng nối 083 với suối (52,13). Chấm npc-051 tới trước, số nước trên suối về 0, đường đi tắt.
- **Máy quay (DRAMATIZED):** Bám theo 083 từ phía sau, dừng lại khi con suối phía trước tắt sáng.
- **Góc nhìn (DRAMATIZED):** Evidence View: đường đi tới suối gần nhất, số đơn vị trên từng suối quanh đó
- **Âm thanh (DRAMATIZED):** Bước chân trên cỏ; tiếng nước cạn khi số về 0.
- **Chữ trên hình (OBSERVED):** Spring 1: 0 / Suối 1: 0

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S03-1 | Its rule: go to the nearest spring with water, not the fullest. | Luật của nó: đi tới suối gần nhất còn nước, không phải suối nhiều nước nhất. | INFERRED | 76856 |
| S03-2 | Someone else empties it first. | Một cư dân khác lấy cạn trước. | OBSERVED | 76856, 77066, 77134 |

## Cảnh 4: Hai, ba, bốn (9.3 giây)
- **Tick:** 473 (bằng chứng từ 461 đến 473)
- **Nhân vật:** npc-030, npc-051, npc-060, npc-063, npc-083
- **Vị trí:** (54,21), ô suối
- **Sự kiện chính:** event_seq 78150
- **Hình ảnh (DRAMATIZED):** Ba nhịp nhanh, cùng bố cục: đường đi sáng lên, một chấm khác chạm suối, đường đi tắt. Nhịp thứ ba dừng lâu hơn trên 030 để người xem nhớ.
- **Máy quay (DRAMATIZED):** Ba cú cắt từ trên xuống; cú cuối đẩy cận vào 030 tại (54,21).
- **Góc nhìn (DRAMATIZED):** Character View, ba nhịp
- **Âm thanh (DRAMATIZED):** Cùng tiếng nước cạn ở mỗi nhịp, thưa dần. Không nhạc.
- **Chữ trên hình (OBSERVED):** Spring 2: 0 · Spring 3: 0 · Spring 4: 0 / Suối 2: 0 · Suối 3: 0 · Suối 4: 0

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S04-1 | It turns to a second spring. Emptied. | Nó chuyển sang suối thứ hai. Bị lấy cạn. | INFERRED | 76856, 77066, 77134, 77167, 77352 |
| S04-2 | A third. Emptied. | Suối thứ ba. Bị lấy cạn. | INFERRED | 76856, 77167, 77352, 77377, 77762 |
| S04-3 | A fourth. Resident 030 takes the last unit. | Suối thứ tư. Cư dân 030 lấy đơn vị cuối cùng. | INFERRED | 76856, 77377, 77762, 77786, 78150 |

## Cảnh 5: Suối thứ năm (6.8 giây)
- **Tick:** 477 (bằng chứng từ 461 đến 477)
- **Nhân vật:** npc-083, npc-097
- **Vị trí:** (54,22), ô suối
- **Sự kiện chính:** event_seq 78523
- **Hình ảnh (DRAMATIZED):** 083 bước lên ô suối (54,22). 097 ở cùng ô, số nước chuyển từ 1 về 0.
- **Máy quay (DRAMATIZED):** Ngang tầm nhân vật, đứng yên. Không cắt cảnh trong lúc số nước đổi.
- **Góc nhìn (DRAMATIZED):** Character View
- **Âm thanh (DRAMATIZED):** Tiếng nước cạn lần cuối, rồi lặng.
- **Chữ trên hình (OBSERVED):** Spring 5: 1 → 0 / Suối 5: 1 → 0

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S05-1 | It reaches a fifth. | Nó tới được suối thứ năm. | OBSERVED | 76856, 78509 |
| S05-2 | In that same hour, Resident 097 drains it. | Ngay trong giờ đó, Cư dân 097 lấy cạn suối. | OBSERVED | 78509, 78523 |

## Cảnh 6: Về không (8.4 giây)
- **Tick:** 480 (bằng chứng từ 477 đến 487)
- **Nhân vật:** npc-083, npc-097
- **Vị trí:** (54,23), ô đất màu
- **Sự kiện chính:** event_seq 78810
- **Hình ảnh (DRAMATIZED):** 083 dừng tại (54,23) và nằm xuống. Biểu tượng đi và thu thập mờ đi; nghỉ, ăn, uống vẫn sáng.
- **Máy quay (DRAMATIZED):** Hạ dần từ trên xuống ngang mặt đất, rồi giữ yên.
- **Góc nhìn (DRAMATIZED):** Character View với biểu tượng hành động
- **Âm thanh (DRAMATIZED):** Tiếng cỏ khi nằm xuống; sau đó chỉ còn gió.
- **Chữ trên hình (OBSERVED):** COLLAPSED (can recover) / GỤC (có thể hồi phục)

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S06-1 | Three hours later, its health is zero. | 3 giờ sau, máu của nó về 0. | OBSERVED | 78523, 78810 |
| S06-2 | It can rest, eat and drink, but not walk or gather. | Nó có thể nghỉ, ăn và uống, nhưng không thể đi hay thu thập. | INFERRED | 78815, 80574 |

## Cảnh 7: Đứng dậy (11.3 giây)
- **Tick:** 485 (bằng chứng từ 480 đến 495)
- **Nhân vật:** npc-030, npc-083
- **Vị trí:** (53,23), ô đất khác
- **Sự kiện chính:** event_seq 80312
- **Hình ảnh (DRAMATIZED):** Một chấm nước chuyển từ 030 sang 083. 083 đứng lên và bước đi. Lần gục thứ hai tua nhanh, thanh máu về 0 rồi nhích lên.
- **Máy quay (DRAMATIZED):** Trung cảnh đứng yên, sau đó bám theo 083.
- **Góc nhìn (DRAMATIZED):** Character View
- **Âm thanh (DRAMATIZED):** Một giọt nước khi món quà được ghi nhận; bước chân khi 083 đi lại.
- **Chữ trên hình (OBSERVED):** +1 water / +1 nước

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S07-1 | Five hours on, Resident 030 gives it one unit of water. | Thêm 5 giờ nữa, Cư dân 030 đưa cho nó 1 đơn vị nước. | OBSERVED | 78810, 80312 |
| S07-2 | It drinks, rests, and walks again. | Nó uống, nghỉ, rồi đi lại được. | OBSERVED | 80312, 80472, 80574, 80677 |
| S07-3 | It collapses and recovers once more. | Nó gục và đứng dậy thêm một lần nữa. | OBSERVED | 80677, 81203, 81395 |

## Cảnh 8: Câu trả lời (12.2 giây)
- **Tick:** 503 (bằng chứng từ 502 đến 720)
- **Nhân vật:** npc-060, npc-083
- **Vị trí:** (53,16), ô suối
- **Sự kiện chính:** event_seq 82140
- **Hình ảnh (DRAMATIZED):** Trở lại đúng khung hình của cảnh 1. 083 bước vào ô (53,16) và gục. 060, đã ở cùng ô từ giờ trước, lấy nước; chấm nước cuối cùng tắt.
- **Máy quay (DRAMATIZED):** Lặp lại góc máy của cảnh 1: thẳng từ trên xuống, đứng yên.
- **Góc nhìn (DRAMATIZED):** Character View, rồi Evidence View: biểu tượng thu thập bị khóa trên ô có 1 đơn vị nước
- **Âm thanh (DRAMATIZED):** Gió. Lặng ngay trước câu trả lời. Tiếng nước cạn khi 060 lấy nước.
- **Chữ trên hình (OBSERVED):** Water underfoot: 1 → 0 / Nước dưới chân: 1 → 0

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S08-1 | Then it reaches a spring with water. | Rồi nó bước lên một ô suối vẫn còn nước. | OBSERVED | 82121 |
| S08-2 | Before it gathers any, its health is zero. | Khi chưa kịp lấy chút nào, máu của nó về 0. | OBSERVED | 82121, 82140 |
| S08-3 | A collapsed resident cannot gather. | Cư dân đã gục không thể thu thập. | INFERRED | 82222, 109720 |
| S08-4 | Resident 060 takes the water. | Cư dân 060 lấy phần nước đó. | OBSERVED | 82140, 82199 |

## Cảnh 9: Vì sao nước không đủ (10.9 giây)
- **Tick:** 633 (bằng chứng từ 503 đến 635)
- **Nhân vật:** npc-083, npc-086
- **Vị trí:** (53,16), ô suối
- **Sự kiện chính:** event_seq 99256
- **Hình ảnh (DRAMATIZED):** 086 đứng cùng ô với 083, một chấm nước chuyển sang 083. Thanh khát hạ xuống, thanh đói vẫn đầy, thanh máu đứng yên ở 0.
- **Máy quay (DRAMATIZED):** Cùng bố cục với cảnh 7 để người xem tự so sánh; đẩy vào thanh đói.
- **Góc nhìn (DRAMATIZED):** Character View với thanh đói, khát, máu
- **Âm thanh (DRAMATIZED):** Một giọt nước; sau đó giữ nguyên gió, không tăng kịch tính.
- **Chữ trên hình (OBSERVED):** Day 27 · Thirst 55 · Hunger 100 · Health 0 / Ngày 27 · Khát 55 · Đói 100 · Máu 0

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S09-1 | Later, Resident 086 gives it one unit of water. | Về sau, Cư dân 086 đưa cho nó 1 đơn vị nước. | OBSERVED | 82140, 99256 |
| S09-2 | It drinks, but rest heals only when hunger and thirst are both low. | Nó uống, nhưng nghỉ ngơi chỉ hồi máu khi cả đói và khát đều thấp. | INFERRED | 99256, 99363, 99464 |

## Cảnh 10: Không chỉ 083 (9.3 giây)
- **Tick:** 720 (bằng chứng từ 720 đến 720)
- **Nhân vật:** npc-083
- **Vị trí:** (53,16), ô suối
- **Sự kiện chính:** event_seq 109720
- **Hình ảnh (DRAMATIZED):** Toàn đảo. Các vị trí gục hiện dần theo thời gian đã ghi nhận; những vị trí có tồn kho đổi màu.
- **Máy quay (DRAMATIZED):** Toàn cảnh, đứng yên để người xem đọc bản đồ.
- **Góc nhìn (DRAMATIZED):** Analysis View: bản đồ các ô nơi cư dân gục, rồi heatmap nước
- **Âm thanh (DRAMATIZED):** Âm thanh toàn đảo quay lại, nhỏ. Không có tiếng cho từng lần gục.
- **Chữ trên hình (OBSERVED):** 54 collapses · 32 on food or water / 54 lần gục · 32 lần trên thức ăn hoặc nước

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S10-1 | In this run, residents collapse fifty-four times. | Trong run này, cư dân gục 54 lần. | OBSERVED | 109720 |
| S10-2 | In thirty-two cases, the ground beneath held food or water at some point. | Trong 32 lần đó, ô họ nằm từng có thức ăn hoặc nước. | OBSERVED | 109720 |

## Cảnh 11: Ngày ba mươi (16.7 giây)
- **Tick:** 720 (bằng chứng từ 503 đến 720)
- **Nhân vật:** npc-083
- **Vị trí:** (53,16), ô suối
- **Sự kiện chính:** event_seq 109720
- **Hình ảnh (DRAMATIZED):** 083 nằm yên. Kéo lên toàn đảo: ô suối càng nhiều nước càng sáng; vùng quanh 083 gần như tối. Câu hỏi cuối hiện trên bản đồ với chữ UNTESTED.
- **Máy quay (DRAMATIZED):** Kéo lên chậm và liên tục tới toàn cảnh, giữ 3 giây rồi tối dần.
- **Góc nhìn (DRAMATIZED):** World View với heatmap nước, rồi Before/After ở câu hỏi cuối (ghi rõ: chưa thử nghiệm)
- **Âm thanh (DRAMATIZED):** Sóng và gió nhỏ dần; lặng một giây sau câu hỏi cuối.
- **Chữ trên hình (OBSERVED):** End of run · Day 30 · 5,613 water left on the island / Kết thúc run · Ngày 30 · Toàn đảo còn 5.613 nước

| Câu | Narration | Bản dịch | Phân loại | event_seq |
| --- | --- | --- | --- | --- |
| S11-1 | On day thirty, 083 is still down. | Ngày thứ 30, 083 vẫn nằm đó. | OBSERVED | 82222, 109720 |
| S11-2 | The island holds five thousand six hundred thirteen units of water, and two hundred seventeen springs are full. | Hòn đảo vẫn còn 5.613 đơn vị nước, và 217 ô suối đầy. | OBSERVED | 109720 |
| S11-3 | What would change if residents looked for the fullest spring instead? | Điều gì sẽ khác nếu cư dân tìm suối nhiều nước nhất, chứ không phải suối gần nhất? | QUESTION | không có (câu hỏi) |
