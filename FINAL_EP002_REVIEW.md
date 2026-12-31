# FINAL EP002 REVIEW — Independent Production, Content & Technical QA

- **Reviewer Role**: Independent Documentary Reviewer, YouTube Content Strategist & Technical QA Reviewer
- **Branch / Commit Inspected**: Local branch `vs4.5` at `HEAD = 7a32103` *(Lưu ý: prompt báo cáo commit GitHub `c5ab45c`, khác hash local — xem mục UNVERIFIED-1)*
- **Review Date**: 2026-12-31
- **Code / API / Data Mutation**: Không sửa code, không gọi API trả phí, không chạy simulation, không merge, không đăng video.
- **KẾT LUẬN TỔNG THỂ**: **`REQUIRES_REVISION`** *(nên sửa các lỗi P1 về kịch bản & bố cục hình ảnh trước khi thu giọng TTS trả phí; không có lỗi P0 chặn kỹ thuật)*.

---

## 0. Minh bạch phạm vi kiểm chứng (Trực tiếp vs Đọc báo cáo)

| Hạng mục | Hình thức kiểm chứng | Chi tiết |
|---|---|---|
| **Video `EP002_preview_720p.mp4`** | **Xem trực tiếp (Frames)** | Đã xem trực tiếp khung hình toàn bộ 12 cảnh (`00:00–01:19` ở 0,25 FPS, `01:20–02:45` ở 0,35 FPS, và `02:10–02:17` ở 1 FPS độ phân giải cao). *Âm thanh trong video preview chưa nghe trực tiếp bằng tai.* |
| **3 Thumbnail ứng viên** | **Xem trực tiếp (Ảnh)** | Đã xem trực tiếp `thumbnail_1.png`, `thumbnail_2.png`, `thumbnail_3.png`. |
| **Kịch bản, báo cáo, publishing package** | **Đọc trực tiếp** | `FINAL_BATCH_REPORT.md`, `HUMAN_REVIEW.html`, `script_en.md`, `timing_report.md`, `editorial_gate_report.md`, `originality_report.json`, `title_thumbnail_candidates.md`, `publishing/*`. |
| **Kiểm tra kỹ thuật & bảo toàn dữ liệu** | **Chạy trực tiếp (Read-only)** | Chạy `tools/check_package.py`, `tools/verify_archive.py`, `git diff` bảo toàn `backend/genesis` / EP001 / EP002, xác minh SHA-256 của 2 file video, đọc code sửa audio `compose.py` & `test_audio.py`. |
| **Regression 719 pytest & 13 Playwright** | **Chỉ đọc từ báo cáo** | Đọc từ `FINAL_BATCH_REPORT.md`; không tự chạy lại `pytest`/`Playwright` trong sandbox vì `.venv` trỏ ngoài workspace. |

---

## 1. Review như một khán giả mới (Chưa xem EP001, chưa biết Project Genesis)

- **Hook 5 giây đầu (`00:00–00:05`)**: Mở thẳng vào cảnh cư dân `083` gục trên bản đồ isometric 2.5D — trực quan, không vòng vo, không intro dài dòng. Tuy nhiên câu đầu *"Day twenty, hour twenty-three. In World A, Resident 083 collapses: no health left."* nghe hơi khô như đọc log; người mới cũng chưa hiểu "World A" hay "Resident 083" là gì trong 3 giây đầu.
- **Hook 15 giây đầu (`00:05–00:17`)**: Cắt sang `World B` ở đúng giờ đó (`00:08`) với `083 health: 100` xanh rực — **cú đối lập hình ảnh rất mạnh**, giúp khán giả mới hiểu ngay đây là thí nghiệm "cùng một người, cùng một giờ, hai kết cục trái ngược". Tiếc là câu hỏi chốt hook ở `00:12` (*"What happens when we change one resource-selection rule?"*) dùng cụm từ học thuật *"resource-selection rule"* làm giảm lực hút.
- **Khả năng hiểu nội dung**: Khán giả mới **hoàn toàn xem độc lập được mà không cần xem EP001** (Cảnh 3 giải thích gọn: 1 đảo, 100 cư dân, 30 ngày, 3 thế giới chỉ khác 1 luật chọn suối). Tuy nhiên độ khó tăng đột ngột ở **Cảnh 6** (luật World C không hiện số người đang đi tới suối nên phép tính trên màn hình trông mâu thuẫn) và **Cảnh 8–9** (dồn 5 con số + từ `"median"` không giải thích).
- **Mức độ tò mò & điểm dễ gây nhàm chán**:
  - Giữ tò mò tốt từ `00:00` đến `01:18` (Cảnh 1–7).
  - **Điểm dễ chùng nhịp**: `01:36–01:55` (Cảnh 9) — chuyển từ kết quả lớn (50 → 13 → 17) sang hai thống kê kỹ thuật (`47%`, `<1%`, `39%`) với văn phong lặp lại (*"On those islands..."*, *"on these islands..."*, *"with World B's rule"*), dễ khiến khán giả phổ thông mất tập trung trước khi kịp tới bước ngoặt.
- **Mức độ hấp dẫn của Resident 083 và 060**:
  - **083**: Có hành trình rõ ràng từ Cảnh 1 → 5 → 7, dễ theo dõi.
  - **060**: **Hơi yếu về mặt cảm xúc với khán giả mới.** Khán giả chưa xem EP001 không biết 060 là ai; 060 bất ngờ xuất hiện ở `01:55`, gục trong 12 giây rồi hết. Dù vậy, vai trò làm bằng chứng phản ví dụ cho câu hỏi *"Liệu luật tốt hơn có tốt cho tất cả?"* là hợp lý và trung thực.
- **Chất lượng bước ngoặt (`01:55–02:23`, Cảnh 10–11)**: **Ý tưởng bước ngoặt rất hay** (tổng thể tốt lên mạnh nhưng 13 người trên đảo này và 4 người ở các đảo khác lại gục mới). Cách thể hiện hình ảnh ở Cảnh 11 bị tụt lực vì bảng 100 ô vuông biến mất quá nhanh (`02:15 → 02:16`).
- **Chất lượng đoạn kết (`02:24–02:49`, Cảnh 12)**: Trung thực, giữ được phong cách khoa học (nêu giới hạn không thử riêng lẻ 1 cá nhân), nhưng câu đầu Cảnh 12 (*"In each run on these islands, all residents share one rule, so no single choice is tested alone."*) hơi nặng kiểu báo cáo. Câu hỏi mở ở cuối (*"What would residents choose if nobody knew how much water was left?"*) **rất tốt** — tạo cầu nối tự nhiên sang tập tiếp theo (EP003: luật không cần biết trước trữ lượng suối).

---

## 2. Review Visual (Từ khung hình xem trực tiếp trên `EP002_preview_720p.mp4`)

| Khía cạnh | Đánh giá & Timestamp cụ thể |
|---|---|
| **Camera movement & Animation** | Mượt, ổn định, có mục đích rõ ràng (zoom cận 083/060, lia sang 2 suối ở Cảnh 4–5, time-lapse đường đi ở `01:08–01:16`). Không có khung hình vỡ hay giật cục. |
| **Character identity** | Rất tốt: 083 (cam) và 060 (vàng) nổi bật nhờ vòng tròn chân + nhãn tên/máu rõ ràng; dễ phân biệt với cư dân nền. |
| **World transition** | Nhãn góc trái trên (`World A · nearest spring`, `World B · most water minus steps`, `World C · as B, minus others heading there`) rõ ràng, chuyển mượt bằng chấm màu phân biệt thế giới. |
| **Visual hierarchy & Subtitle readability** | Phụ đề nền tối, chữ trắng lớn, căn giữa đáy màn hình, độ tương phản tốt và dễ đọc trên điện thoại. Nhãn `COMPUTER SIMULATION` luôn hiện rõ góc trên trái. |
| **Cảnh 1 (`00:00–00:04`)** | Ở `00:00`, đồng hồ góc phải ghi `Day 20 Hour 22` và `083 health: 1` đang đứng, trong khi phụ đề đã hiện *"Day twenty, hour twenty-three... collapses: no health left."* (phải tới `00:04` mới chuyển sang `Hour 23`, `health: 0`). Nên đồng bộ phụ đề hoặc bắt đầu sát giờ 23 hơn để hình khớp lời ở giây 0–2. |
| **Cảnh 6 (`00:52–01:04`) — Lỗi truyền đạt dữ liệu** | **P1**: Bảng so sánh ở `00:56–01:00` hiện `13 of 20 units (4 steps away · the rule picks this one)` và `11 of 20 units (1 step away)`, nhưng **không hiển thị số cư dân đang đi tới suối `Near: 11`**. Khán giả nhẩm `13 - 4 = 9 < 11 - 1 = 10` sẽ thấy vô lý và không thấy quy tắc "trừ người đang tới" của World C hoạt động ra sao. |
| **Cảnh 8 (`01:20–01:36`) — Dot chart** | **Khá tốt** về ý tưởng (hiện tuần tự World A → B → C kèm số lớn `50 / 13 / 17`). **Điểm yếu trên mobile**: Ở `01:31–01:34`, các chấm xanh (World B) và hồng (World C) chồng sát nhau vùng 10–27; hai đường dọc median `13` và `17` đứng quá gần; chữ chú thích đáy (`Each row is one island with 100 residents`) và số trục `0 20 40 60` khá nhỏ trên màn hình điện thoại. |
| **Cảnh 9 (`01:37–01:54`) — Bar chart & Heatmap** | **P1**: Xung đột phạm vi & mật độ thông tin quá dày. Góc trên trái ghi `World A · nearest spring` kèm chú giải heatmap 5 mức (`Water per spring`) của **hòn đảo này**, trong khi thanh giữa ghi `12 other islands: all trips to springs` và bên phải là 2 biểu đồ cột ngang (`47% vs <1%`, `5% vs 39%`). Trên điện thoại, 5 mức legend + heatmap + 2 biểu đồ cột + 4 con số + phụ đề tạo cảm giác quá tải; ngoài ra `5%` của World A hiện trên biểu đồ nhưng không được nhắc trong lời đọc. |
| **Cảnh 11 (`02:10–02:17`) — Lưới 100 ô vuông** | **P1 (Xác nhận trực tiếp ở 1 FPS)**: (1) Từ `02:11–02:13`, bảng chỉ hiện 1 dòng `33 collapse only in World A`; ở `02:14` dòng `13 collapse only in World B` mới chạy dở 5/13 ô; tới `02:15` cả 4 dòng (`33 / 13 / 18 / 36`) mới hiện đủ — nhưng ngay tại **`02:16` toàn bộ bảng biến mất hẳn**! Người xem có **chưa tới 1 giây** để đọc 3 dòng cuối (`13 / 18 / 36`). (2) Trong suốt `02:11–02:15`, bảng đen che mất ~70% cụm chấm cam gục phía đông bắc (`Where residents collapsed`). |
| **Cảnh 12 (`02:42–02:45`)** | Thanh tiêu đề trên cùng (`What if nobody knew how much water was left?`) gần như lặp lại nguyên văn phụ đề bên dưới, còn nhãn `World B` vẫn để nguyên trong lúc đặt câu hỏi chung cho cả mô phỏng. |

---

## 3. Review Script (`script_en.md`)

**Đánh giá tổng quan**: Tiếng Anh đúng ngữ pháp, trung thực tuyệt đối với dữ liệu, **không có sáo ngữ AI** (*"little did they know"*, *"in a world where"*, *"everything changed"*), không gán cảm xúc cho cư dân, không vượt ranh giới nhân quả. Tuy nhiên văn phong còn mang dáng dấp **báo cáo kỹ thuật đọc thành tiếng** hơn là **phim tài liệu dễ nghe**, nổi bật ở 3 vấn đề:
1. **Lặp cấu trúc câu nặng**: Cụm `"with World A's rule"` / `"with World B's rule"` / `"with World C's rule"` lặp 6 lần trong Cảnh 8–9; `"on those islands"` / `"on these islands"` lặp liên tiếp ở Cảnh 9–12.
2. **Thuật ngữ `"median"` không giải thích** (Cảnh 8 & 11) + mật độ số liệu cao trong 35 giây (`50, 13, 17, 12, 47%, <1%, 39%`).
3. **Thuật ngữ học thuật ở hook**: `"resource-selection rule"`, `"stock information"`, `"no single choice is tested alone"`.

### Bảng đề xuất viết lại cụ thể (Giữ nguyên 100% tính chính xác thống kê & ranh giới nhân quả)

| Cảnh | Câu gốc trong `script_en.md` | Vấn đề | Đề xuất thay thế (tự nhiên hơn, giữ đúng chứng cứ) |
|---|---|---|---|
| **Cảnh 2** (`S02-2`) | *"What happens when we change one resource-selection rule?"* | Quá học thuật ngay ở giây 13. | *"What happens when we change just one rule for how they pick water?"* |
| **Cảnh 6** (`S06-2`) | *"Both World B and World C use stock information that World A's rule ignores."* | *"stock information"* nghe như tài chính/kho bãi. | *"Unlike World A, both new rules know how much water each spring still holds."* |
| **Cảnh 8** (`S08-1`) | *"On twelve other islands, the median number of residents who collapse at least once is fifty with World A's rule, thirteen with World B's, seventeen with World C's."* | Quá dài (29 từ), không giải thích `"median"`, lặp `"with World X's"`. | *"Across twelve other islands, the typical island—the middle result—sees fifty residents collapse under Rule A. Under Rule B, that drops to thirteen; under Rule C, seventeen."* *(hoặc ngắn hơn: "...the middle island sees fifty residents collapse under Rule A, just thirteen under Rule B, and seventeen under Rule C.")* |
| **Cảnh 9** (`S09-1`–`2`) | *"On those islands, forty-seven percent of trips start toward a nearly empty spring with World A's rule, and less than one percent with World B's. But residents on these islands change destination midway on thirty-nine percent of trips with World B's rule."* | Lặp `"islands"` và `"with World B's rule"`; dồn 3 phần trăm liên tiếp. | *"Under Rule A, nearly half of all water trips—forty-seven percent—head for an almost empty spring. Under Rule B, that drops below one percent. The trade-off: residents switch targets mid-trip thirty-nine percent of the time."* |
| **Cảnh 11** (`S11-2`) | *"On eleven of twelve other islands, some residents also collapse only under World B's rule: a median of four."* | Chưa giải thích `"median"`, đuôi câu cụt. | *"On eleven of the twelve other islands, a few residents also collapse only under Rule B—typically four per island."* *(ghi chú: giữ chữ `median: 4` trên đồ họa màn hình để đảm bảo chính xác thống kê)* |
| **Cảnh 12** (`S12-1`) | *"In each run on these islands, all residents share one rule, so no single choice is tested alone."* | Nghe giống chú thích phương pháp luận hơn là kết phim. | *"Because every resident on an island shares the same rule, we can't isolate one single decision."* |

*(Lưu ý: Mọi sửa đổi kịch bản phải chạy lại kiểm tra bằng chứng VS2/manifest trước khi khóa và thu giọng.)*

---

## 4. Technical Verification

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| **Package, 26 Skills, Lock Gate & Archive** | **PASS (Chạy trực tiếp)** | `python tools/check_package.py` → `PACKAGE PASS: 26 skill frontmatters, skill contract, 1 experiment lock, 142 archived files equal to commit 9c78762...` (exit 0). |
| **EP002 Archive (142 files vs commit `9c78762`)** | **PASS (Chạy trực tiếp)** | `python tools/verify_archive.py` → `ARCHIVE PASS` (142 files khớp `9c7876234ed4...`). |
| **Preservation of Engine, EP001 & EP002 Locked Records** | **PASS (Chạy trực tiếp)** | `git diff --stat vs4.1-baseline..HEAD -- backend/genesis` → **0 thay đổi**. `git diff --stat 1b917bb..HEAD -- backend/experiments/ep002.py artifacts/evidence/EP001-FINAL artifacts/evidence/EP001-POLISH artifacts/evidence/EP002-EXPERIMENT production/episodes/EP001-resident-083` → **0 thay đổi**. |
| **Video SHA-256 Integrity** | **PASS (Chạy trực tiếp)** | Cả `EP002_preview_720p.mp4` (`a8960500...`) và `artifacts/ep002/rc1/preview_ambience.mp4` (`31e15eff...`) khớp chính xác SHA-256 trong `FINAL_BATCH_REPORT.md`. |
| **Audio Reproducibility Fix (P1 cũ)** | **PASS về code & test design (Static Review)** | [compose.py](file:///e:/Project-Genesis-V1/Project-Genesis-V1/backend/cinema/compose.py#L61-L71) đã pad cả 2 input (`apad`) + cắt chính xác theo `atrim=end_sample={length}` + assert `samples(path) == length`. [test_audio.py](file:///e:/Project-Genesis-V1/Project-Genesis-V1/backend/tests/integration/test_audio.py) kiểm tra 3 độ dài speech × 8 lượt song song khẳng định cùng SHA-256 và không hụt đuôi. |
| **Multi-run Editorial Gate & Originality** | **PASS (Đọc báo cáo & artifact)** | `editorial_gate_report.md`: `evidence` PASS, `series continuity` PASS, `originality` PASS (`script: 0.027`, `story_beats: 0.189`, `same_events: 0.25`, `editorial_contribution: 0.014`, `causal_graph_similarity: 0.0` so với EP001). Các cổng còn lại (`technical`, `copyright`, `policy`, `human approval`) giữ đúng trạng thái `BLOCKED` (không điền thay người dùng). |
| **Regression 719 backend tests & 13 Playwright** | **UNVERIFIED độc lập (Chỉ đọc báo cáo)** | Báo cáo ghi 719/719 backend và 13/13 Playwright PASS; reviewer không chạy lại được trong sandbox do `.venv` trỏ ngoài workspace. |

---

## 5. YouTube Packaging Review (Titles, Thumbnails, Description, Compliance)

### Đánh giá 5 Title ứng viên
1. **`We Changed One Rule. Not Every Islander Was Better Off`** *(Đề xuất của Dev)* — Rất trung thực, nêu đúng xung đột cốt lõi. Hơi dài (56 ký tự) và vế sau *"Not Every Islander Was Better Off"* hơi bị động/nhẹ.
2. **`Same Resident, Same Hour, Two Different Worlds`** — Khớp hook 15 giây đầu, tò mò, nhưng không nói tới thí nghiệm đổi luật.
3. **`One Rule Changed Who Collapsed on This Island`** — Khô, phạm vi hẹp ("on this island").
4. **`The Better Rule That Did Not Help Everyone`** — Ngắn gọn nhưng hơi lộ kết luận sớm.
5. **`What Happens When 100 Islanders Get One New Rule?`** — Rất rõ cho khán giả mới, câu hỏi mở tự nhiên.

### Đánh giá 3 Thumbnail ứng viên *(Đã xem trực tiếp ảnh)*
- **`thumbnail_1.png` (`NOT EVERYONE`)**: Bố cục sạch nhất, không rối mắt, chữ `NOT EVERYONE` lớn, tương phản cao, nằm góc dưới trái (an toàn khỏi đồng hồ thời lượng góc dưới phải của YouTube), 060 màu vàng nằm rõ ở góc trên phải, tránh trùng hình 083 cam của EP001. *Điểm trừ nhẹ*: Khán giả mới chưa hiểu ngay vì sao nhân vật nằm đó nếu chỉ nhìn ảnh mà không đọc title.
- **`thumbnail_2.png` (`ONE RULE`)**: **Không nên chọn** — quá nhiều chi tiết (2 người đứng + 2 nhà + giọt nước + 083 nằm gục + chữ `ONE RULE` đè lên suối và nhà), đồng thời lặp lại hình 083 gục của EP001 (tăng rủi ro cảm giác lặp nội dung).
- **`thumbnail_3.png` (`WHICH SPRING?`)**: Sạch, dễ đọc trên điện thoại, 083 đứng giữa các suối xanh rất rõ bối cảnh trò chơi/mô phỏng. Ít kịch tính hơn Thumbnail 1 nhưng dễ hiểu ngay lập tức với người lạ.

### Combo đề xuất tốt nhất
- **Lựa chọn 1 (Thiên về tò mò + bước ngoặt — khuyên dùng)**: **Title 1** (có thể rút gọn nhịp nếu duyệt lại, ví dụ *"We Changed One Rule. Not Everyone Survived It"* — *LƯU Ý: KHÔNG dùng "Survived" vì trong mô phỏng không ai chết!* → giữ đúng ranh giới dữ kiện: **`We Changed One Rule. Not Every Islander Was Better Off`**) + **`thumbnail_1.png` (`NOT EVERYONE`)**.
- **Lựa chọn 2 (Thiên về khán giả hoàn toàn mới)**: **Title 5** (`What Happens When 100 Islanders Get One New Rule?`) + **`thumbnail_3.png` (`WHICH SPRING?`)**.

### Kiểm tra rủi ro chính sách & chất lượng biên tập
- **Misleading metadata**: Không có dấu hiệu đánh tráo dữ kiện; không gọi cư dân là AI; không nói 083 "được cứu"; không nói B tốt hơn C; mô tả nêu rõ giới hạn ("What we did not test") và phân tách rõ 1 đảo vs 12 đảo.
- **Repetitive content / Editorial contribution**: Đóng góp biên tập rõ ràng (thí nghiệm so sánh có đối chứng 36 run, 4 nhóm đóng góp mới, độ tương đồng kịch bản với EP001 chỉ `0.027`). Tuy nhiên **vẫn cần người dùng tự đánh giá** độ tương đồng thị giác giữa các tập và tránh dùng lại `thumbnail_2.png`.
- **Disclosure**: Đầy đủ cả nhãn trên hình (`COMPUTER SIMULATION`), mô tả luật cố định + giọng tổng hợp; mục "altered or synthetic content" trên YouTube Studio giữ đúng quyền quyết định cho người dùng. *(Không đưa ra bất kỳ cam kết nào về khả năng bật kiếm tiền hay CTR/retention.)*

---

## 6. Tổng hợp phân loại phát hiện

### P0 — Phải sửa trước khi tiếp tục
- **Không có P0.** (Kiến trúc multi-run, bảo toàn EP001/EP002, khóa thí nghiệm, bản vá audio reproducibility và cổng biên tập đều vững.)

### P1 — Nên sửa trước khi thu giọng TTS
1. **[P1-1] Thời lượng hiển thị & che khuất ở Cảnh 11 (`02:10–02:17`)**: Bảng 100 ô vuông (`33 / 13 / 18 / 36`) hiện đủ 4 dòng ở `02:15` rồi biến mất ngay ở `02:16` (< 1 giây để đọc) và che ~70% cụm chấm cam gục phía đông bắc. **Đề xuất**: Kéo dài thời gian giữ bảng thêm ít nhất 2–3 giây sau khi hiện đủ 4 dòng (hoặc tách thành 2 nhịp gọn) và đặt lệch khỏi cụm chấm đông bắc (hoặc ẩn bản đồ chấm khi đang hiện bảng ô vuông để tránh chồng chéo).
2. **[P1-2] Kịch bản Cảnh 2, 6, 8, 9, 11, 12 (Thuật ngữ `median`, mật độ số, lặp cụm từ)**: Giải thích tự nhiên `"median"` bằng lời (ví dụ *"the middle island"* / *"typically four"* trong khi vẫn giữ nhãn `median` chính xác trên biểu đồ), giảm lặp *"with World X's rule"* và *"on these/those islands"*, làm mềm cụm *"resource-selection rule"* ở giây 13 (xem bảng mục 3). Phải sửa **trước khi thu TTS** để không tốn chi phí thu lại.
3. **[P1-3] Thiếu số lượng cư dân đang tới suối ở Cảnh 6 (`00:56–01:00`)**: Bảng so sánh của World C chọn `13 units (4 steps)` thay vì `11 units (1 step)` nhưng không ghi số người đang nhắm tới suối `Near: 11`, khiến phép tính trông sai với khán giả. **Đề xuất**: Hiển thị thêm dòng số người đang tới suối (`e.g. X heading here`) trên thẻ so sánh của World C.
4. **[P1-4] Xung đột phạm vi & mật độ cao ở Cảnh 9 (`01:37–01:51`)**: Đặt heatmap + chú giải 5 mức của `World A` làm nền cho 2 biểu đồ cột của `12 other islands` dễ gây nhầm lẫn phạm vi và rối trên điện thoại. **Đề xuất**: Làm mờ/tắt chú giải heatmap của World A khi hiện 2 biểu đồ cột của 12 đảo khác, hoặc tách rõ nền cho thống kê 12 đảo.

### P2 — Có thể sửa sau
1. **[P2-1] Đồng bộ giây `00:00–00:03` (Cảnh 1)**: Phụ đề nói *"hour twenty-three... collapses"* trong khi đồng hồ màn hình còn ở `Hour 22` và `health: 1` (đến `00:04` mới về `Hour 23`, `health: 0`).
2. **[P2-2] Độ dễ đọc trên điện thoại của Cảnh 8 (`01:31–01:34`)**: Tăng kích thước chữ trục `0 20 40 60`, dòng footnote đáy, và tăng nhẹ độ tách giữa chấm xanh (B) và hồng (C).
3. **[P2-3] Cảnh 12 (`02:42–02:45`)**: Thanh trên cùng lặp gần nguyên văn phụ đề; có thể ẩn nhãn `World B` ở câu hỏi kết để người xem thấy đây là câu hỏi chung cho cả series.
4. **[P2-4] Nhắc cập nhật `chapters.txt` sau khi thu giọng**: Mốc chương hiện theo thời lượng ước tính 145 wpm, cần sinh lại từ `cut.json` cuối cùng (đã có trong `checklist.md`).

### EDITORIAL — Đề xuất sáng tạo
- **Tăng kết nối nhân vật 060**: Có thể thoáng nhắc hoặc gắn nhãn 060 trong nhóm 100 cư dân sớm hơn (nếu có sự kiện phù hợp) hoặc thêm một nhịp nghỉ 0,5–1 giây trước khi đọc *"Resident 060 collapses."* ở `01:55` để cú ngoặt có trọng lượng hơn với khán giả mới.
- **Giữ chặt combo `Title 1 + Thumbnail 1`** (tránh `Thumbnail 2` vì rối và dễ trùng cảm giác EP001).

### UNVERIFIED — Không đủ công cụ kiểm chứng trong phiên này
1. **[UNVERIFIED-1] Commit GitHub `c5ab45c`**: Branch `vs4.5` cục bộ đang ở `7a32103`, không có object `c5ab45c` trong repo local (có thể do `c5ab45c` là commit của repo mirror GitHub `zebraoffersp/ytb`). Cần đối chiếu thủ công giữa `7a32103` và `c5ab45c` trước khi merge.
2. **[UNVERIFIED-2] Chạy lại độc lập 719 pytest, 13 Playwright và `test_audio.py`**: Mới kiểm chứng qua mã nguồn và `FINAL_BATCH_REPORT.md`, chưa tự chạy trong sandbox do `.venv` trỏ ngoài workspace.
3. **[UNVERIFIED-3] Nghe âm thanh thực tế & xem trên màn hình điện thoại thật**: Chưa nghe trực tiếp track tiếng nền của `EP002_preview_720p.mp4` và chưa có người thật kiểm tra kích thước chữ trên điện thoại thực tế.

---

## Kết luận cuối cùng

**`REQUIRES_REVISION`**

EP002 đã đạt nền tảng kỹ thuật, tính trung thực bằng chứng và độ khác biệt so với EP001 rất tốt (0 lỗi P0). Tuy nhiên, **chưa nên thu giọng TTS ngay** vì có **4 lỗi P1** ảnh hưởng trực tiếp tới khả năng hiểu của khán giả mới (đặc biệt là bảng Cảnh 11 chỉ hiện < 1 giây, Cảnh 6 thiếu số người đi tới suối trong phép tính World C, Cảnh 9 chồng lấn phạm vi World A / 12 đảo, và kịch bản Cảnh 2/8/9/11 còn cứng + chưa giải thích `median`). Sửa gọn 4 điểm P1 này rồi chốt kịch bản trước khi thu giọng sẽ tránh tốn chi phí TTS và tránh phải dựng lại nhiều lần.
