# Đề xuất cho EP003 trở đi: tên cư dân và bản đồ
Trạng thái: **người dùng đã chọn hướng ngày 2027-01-01, chưa viết dòng code nào.** Tên: phương án B. Lối mòn: duyệt, làm trước. Bản đồ: duyệt việc soạn ADR; ADR đó còn phải được duyệt trước khi có code hay run. Viết ngày 2026-12-31. EP001 và EP002 giữ nguyên trong mọi phương án.

## Tóm tắt lựa chọn
| Quyết định | Đề xuất của tôi | Vì sao |
|---|---|---|
| Tên cư dân | **Phương án B**: tên ngắn trung tính, kèm số ở HUD | dễ nghe, dễ nhớ, không phụ thuộc màu |
| Bản đồ | **Làm `island-biomes-v2`** như một kịch bản mới | vùng rừng, đồng, đá nhìn ra được từ xa; bản đồ hiện tại không thể có vùng |
| Lối mòn | **Làm trước, tách khỏi bản đồ mới** | chỉ đọc dữ liệu đã lưu, không cần chạy lại mô phỏng |

## 1. Tên cư dân
Hiện nay lời kể đọc "Zero eight three" và HUD ghi "Resident 083".

| | A: màu + số ("Orange 83", "Gold 60") | B: tên ngắn ("tên (#083)" trên HUD) |
|---|---|---|
| Ưu | tên chỉ đúng nhân vật trên hình; không gợi giới tính hay tính cách | dễ nhớ nhất; dùng được cho cả 100 cư dân; ngắn khi đọc |
| Nhược | người khó phân biệt màu bị mất manh mối; chỉ khoảng 6–8 màu tách rõ; màu trở thành tên nên không đổi được nữa; "Gold", "Orange" có thể bị nghe thành phần thưởng hay phe | tên có thể gợi giới tính, văn hóa hoặc tính cách; phải chọn và kiểm tra danh sách một lần |
| Dễ sai khi nghe | "Gold 60" gần giống "Gold 16" | tránh được bằng cách chọn tên khác âm đầu |

**Quy tắc cho B:** 3–5 chữ cái; từ tự đặt, không phải tên người phổ biến; không mang nghĩa (nghề, tính cách, thắng thua); không trùng âm đầu trong cùng một tập; gán theo số thứ tự **trước khi** xem kết quả mô phỏng, để không ai được đặt tên theo số phận. Ví dụ để hình dung, chưa phải danh sách chính thức: Tavi, Oren, Kelu, Miro, Sabe. Bạn duyệt danh sách cuối; mỗi tên cần được tra xem có trùng tên riêng hay thương hiệu không.

Tên là nhãn của người kể, không phải dữ liệu mô phỏng. Database vẫn lưu `npc-083`.

**Phần cần sửa**
| Nơi | A | B |
|---|---|---|
| `production/series.json` | thêm tên màu cạnh `cast_colours`; mỗi tên màu chỉ dùng một lần | thêm bảng `cast_names` (số ↔ tên, 1–1); kiểm tra trùng khi nạp |
| `backend/cinema/voice.py` | số đọc là "eighty-three", không còn từng chữ số | tên đọc thẳng; cần nghe thử cách phát âm (tốn ký tự TTS) |
| `frontend/src/cinema/hud.ts` | thẻ tên, tiêu đề, thẻ sức khỏe | như A, thêm `(#083)` nhỏ hơn ở tiêu đề |
| `backend/cinema/verify.py` | chuỗi mong đợi lấy từ `series.json` | như A |
| `backend/editorial/branches.py` | **bắt buộc sửa**: hiện nhận ra cư dân bằng số có số 0 đứng đầu (`083`). Viết "83" thì phép kiểm tra "câu này nói về ai" không còn thấy cư dân đó | **bắt buộc sửa**: nhận ra cư dân bằng tên trong bảng |

Tên phải gắn với phiên bản hồ sơ tập: EP001 và EP002 không có bảng tên thì vẫn hiện "Resident 083". Tập đầu tiên dùng tên nên nói một lần "Resident 083, called …" để người xem cũ không lạc.

## 2. Bản đồ `island-biomes-v2`
**Vì sao phải có kịch bản mới.** Bản đồ hiện tại rút thăm địa hình riêng cho từng ô: chỉ 21,5% cặp ô đất cạnh nhau cùng loại. Đồ họa V2 làm nền liền mạch được, nhưng không thể tạo ra khu rừng mà dữ liệu không có.

**Cách làm đề xuất**
1. Gieo một số tâm vùng bằng chính seed của run, mỗi ô đất nhận loại của tâm gần nhất, biên hơi lệch cho tự nhiên.
2. Giữ **đúng số ô** mỗi loại như `island-balanced-v1` (với 100 cư dân: rừng 20%, đá 15%, đất trồng 17%, suối 17%), để tổng tài nguyên không đổi.
3. Rải suối thành cụm nhỏ, không gom một chỗ. Giữ suối trung tâm như hiện nay.
4. Kiểm tra trước khi khóa: mọi ô đất đi tới được, đủ bốn loại, cùng seed cho cùng hash.

**Cái giá phải biết trước**
- Đây là một thế giới khác, không phải áo mới cho thế giới cũ. Gom cụm làm quãng đường đến nước và thức ăn thay đổi, nên số người gục cũng có thể thay đổi. Kết quả EP001 và EP002 **không** áp dụng cho bản đồ mới, và phim phải nói rõ là hòn đảo khác.
- Cần code mới trong `backend/genesis`, một ADR, quy trình thí nghiệm mới theo ADR 0016, và run mới. `island-balanced-v1` cùng hash cũ phải ra kết quả y hệt; có test cũ canh việc này.
- Không chỉnh tham số sau khi đã xem kết quả để câu chuyện hay hơn.

## 3. Lối mòn từ dữ liệu `MOVE`
Mỗi bước đi được lưu trong database, nên có thể đếm số lần đi qua từng cạnh ô **tính đến thời điểm đang chiếu** và vẽ vệt đất nhạt dần đậm lên.

- **Dữ liệu đủ để thấy lối mòn:** World A có 22.634 bước trên 2.677 cạnh; trung vị 4 bước một cạnh, cạnh đông nhất 89 bước; 5% cạnh đông nhất chiếm 25% tổng số bước.
- **Quy tắc:** chỉ vẽ khi vượt một ngưỡng cố định, 3 mức đậm, không bao giờ lấy bước đi của tương lai. `verify.py` đếm lại từ database để đối chiếu.
- **Rủi ro:** người xem có thể tưởng cư dân đi nhanh hơn trên lối mòn. Engine không có luật đó, nên vệt phải nhạt và mô tả video cần một câu giải thích.

## 4. Thứ tự nếu bạn duyệt
1. Tên và lối mòn: chỉ phần trình bày, không chạy mô phỏng, 0 USD (trừ việc nghe thử tên nếu bạn muốn).
2. ADR và quy trình cho `island-biomes-v2`; bạn duyệt trước khi tạo run.
3. Tạo run, đánh giá theo `docs/EPISODE_QUALITY_GATE.md`, rồi mới viết brief EP003.

## Câu hỏi cho bạn
1. Tên cư dân: A hay B?
2. Có làm `island-biomes-v2` như một hòn đảo mới, tách khỏi EP001 và EP002 không?
3. Có làm lối mòn từ dữ liệu `MOVE` cho EP003 không?
