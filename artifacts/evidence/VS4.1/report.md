# VS4.1: báo cáo pipeline chung cho nhiều tập
Phạm vi: ADR 0012 và 0014, cùng phần chuẩn bị của ADR 0013. EP002 **chưa chạy**. Không gọi Cloud AI hay ElevenLabs, không phát sinh chi phí, không đăng gì. `backend/genesis` không đổi so với tag `vs4.1-baseline`.

| Hạng mục | Kết quả | Bằng chứng |
|---|---|---|
| Khóa baseline, tag Git | PASS | `baseline_before.sha256`, tag `vs4.1-baseline` |
| Episode Manifest, schema, validation | PASS | `logs/test_episode.txt` (44 test) |
| Dựng lại EP001, không gọi TTS | PASS | `compare_rebuild.txt`, `compare_manifest.txt` |
| Tập khác EP001, không thêm module Python | PASS về kỹ thuật, bản nháp không lời | `logs/test001_draft.txt` |
| Originality theo nghĩa và nhân quả | PASS về code; điểm số **chưa hiệu chuẩn** | `originality_pairs.txt`, `logs/test_editorial.txt` |
| Chuẩn bị EP002 | PASS về code; thí nghiệm BLOCKED, chờ duyệt | `logs/test_experiment.txt`, `registration.json` |

## 1. File tạo và sửa
**Tạo**
- `backend/episode/`: `components.py` (danh mục thành phần được phép), `manifest.py` (model và kiểm tra), `loader.py`
- `spec/episode/episode_manifest.schema.json`; `production/episodes/EP001-resident-083/manifest.json`
- `backend/editorial/meaning.py`; `backend/app/services/rules.py`
- `backend/experiments/`: `water.py` (ba chính sách), `measure.py` (thống kê), `ep002.py` (đăng ký, chạy, kết luận)
- `artifacts/evidence/EP002-EXPERIMENT/registration.json`
- `backend/tests/integration/test_episode.py`, `test_experiment.py`; ba fixture trong `backend/tests/fixtures/episodes/`
- `artifacts/evidence/VS4.1/`: script so sánh, checksum, log, báo cáo này

**Sửa**
- Backend: `app/persistence/store.py`, `app/services/simulation.py`, `cinema/cut.py`, `cinema/produce.py`, `editorial/originality.py`, `editorial/review.py`, `story/diagnosis.py`, `story/narrative.py`, `story/proof.py`, `pyproject.toml`
- Test: `test_editorial.py` (thêm 3), `test_narrative.py` (nhân vật chính nay là tham số)
- Frontend: `scripts/render.mjs`, `src/cinema/art.ts`, `cut.ts`, `main.ts`, `vite.config.ts`
- Tài liệu: README, roadmap, ADR 0012, ba skill, báo cáo originality của EP001 (thêm phần tham khảo, trạng thái không đổi)

`simulation.py` nay chọn luật theo từng run. Run không khai báo luật vẫn dùng luật cũ và cho cùng hash.

## 2. Hardcoded
**Đã bỏ khỏi pipeline chung:** nhân vật 083, số dân, run ID, database, episode ID, tiêu đề, số tick, số cảnh, thumbnail và sự kiện của nó, tên module dàn cảnh, bảng màu nhân vật. Tất cả nằm trong manifest. Manifest chỉ là dữ liệu: trường lạ, proof lạ, hiệu ứng lạ, SQL hay code đều bị từ chối.

**Ngoại lệ còn lại**
- `story/resident_083*.py`, `cinema/shots_083*.py`: module gốc của EP001, giữ nguyên để đối chiếu. Đường dẫn manifest không dùng chúng.
- `FROZEN_CLAIMS` trong `produce.py`: phục vụ các module gốc đó.
- `story/experiment.py`, `experiments/ep002.py`: hằng số của thí nghiệm đã đăng ký (seed, số dân, run gốc), cố ý cố định.
- `cinema/compose.py`: seed 83 của tiếng gió tổng hợp, không liên quan nhân vật. Đổi nó sẽ đổi âm thanh EP001.

## 3. Dựng lại EP001: PASS
| So sánh | Khác biệt |
|---|---|
| Khung hình | 0 trên 3.367 |
| Âm thanh PCM: lời, nền, hiệu ứng, bản trộn | 0 |
| Phụ đề, storyboard, cut, replay, trạng thái mọi tick, thumbnail | 0 |
| Hình và tiếng giải mã từ video cuối | 0 |
| Container và metadata | 0: ba file MP4 trùng từng byte |

SHA-256 video cuối, cả hai bản: `0f3f4f447efea033556c90930e7ce2d71f3b961b28bfb89ad9a51625d5611029`. Giọng đọc dùng lại bản đã lưu, `GENESIS_TTS_API_KEY` không được đặt.

- Tám trong chín mục kiểm tra PASS. Mục 9 (dựng lại được) ghi **BLOCKED** trong log vì lần này chỉ render một lượt. Việc trùng với bản đã duyệt là bằng chứng tương đương, nhưng log không được sửa thành PASS.
- Dữ liệu dựng từ manifest được so với module gốc: 37 mục, 0 khác. Hai bản cut không lời trong kho lưu trữ khác với kết quả hiện nay: một bản có trước lời văn đã duyệt, một bản lệch 1e-14 giây ở một phụ đề. Module gốc hiện nay cũng cho đúng kết quả như manifest, nên khác biệt không do VS4.1.

## 4. Generalization: PASS về kỹ thuật
Fixture TEST001, chỉ là một file JSON:

| | EP001 | TEST001 |
|---|---|---|
| Nhân vật, số dân, run | 083, 100, seed 2026 | 027, 30, seed 7 |
| Số cảnh, khung hình | 12, 3.367 | 10, 3.054 |
| Tài nguyên chính | nước | thức ăn |

- Mục 1, 2, 3, 6, 7, 8 PASS. Mục 4, 5, 9 BLOCKED: không có giọng đọc và không render lần hai.
- Không thêm module Python nào cho fixture.
- Hai bản nháp đầu FAIL mục 1 vì chữ đè nhau. Đã sửa vị trí trong JSON, không đổi phép kiểm tra. Vậy tác giả tập mới vẫn phải chỉnh bố cục bằng tay.
- Tập này đánh dấu TEST, không được có giọng đọc và không để xuất bản.

## 5. Regression: PASS
432 test backend: unit 149, simulation 94, episode 44, persistence 36, cinema 27, editorial 23, narrative 17, experiment 14, story 13, migrations 8, smoke 7. 11 test trình duyệt, TypeScript và package check PASS. Chẩn đoán VS2 của run 30 dân, seed 7 không đổi sau khi tách code.

Bộ đầy đủ chạy trước commit `231439c`. Sau đó chỉ đổi tài liệu và script so sánh; các nhóm editorial, narrative, experiment được chạy lại (54 PASS).

## 6. Checksum baseline: PASS
770 file trước, 772 file sau. 770 file cũ không đổi và không mất file nào. Hai file thêm: `production/episodes/EP001-resident-083/manifest.json` và `artifacts/evidence/EP002-EXPERIMENT/registration.json`.

## Originality (ADR 0014)
| Cặp | Từ ngữ | Thứ tự | Sự kiện | Nghĩa (tham khảo) | Nhân quả (tham khảo) |
|---|---|---|---|---|---|
| EP001 V2 và V1 | 0,269 | 0,848 | 0,824 | 0,622 | 0,75 |
| TEST001 và EP001 V2 | 0,211 | 0,458 | 0 | 0,413 | 0,25 |

- Ba cột đầu quyết định như cũ, ngưỡng không đổi. Hai cột sau chỉ để tham khảo, không có ngưỡng.
- Editorial contribution được ghi thành phần riêng, không cộng vào điểm.
- EP001 vẫn REVIEW_REQUIRED ở mục originality.
- Không con số nào ở đây bảo đảm YouTube bật kiếm tiền.

## Chuẩn bị EP002 (ADR 0013)
- Kế hoạch: 3 chính sách × 12 seed, 100 NPC, 720 tick; 36 run để kết luận và 2 run cho thế giới của EP001. Trọng số, seed và ngưỡng nằm trong `registration.json`, SHA-256 `e850e19bd711d721f4a8c858eb008933679c21c8026bd35118c2ddb82f747a8d`, commit `231439c`.
- Có đủ thống kê yêu cầu: nguyên nhân gục, số cư dân từng gục, thời gian nằm gục, quãng đường, khả năng tiếp cận tài nguyên, mức cạnh tranh. Số lần gục khớp chẩn đoán VS2 trên các run đã có.
- Ba kết luận tách rời: kỹ thuật, giả thuyết, tiềm năng câu chuyện. Giả thuyết không được hỗ trợ vẫn được giữ và báo cáo.
- Lệnh chạy từ chối khi chưa có file phê duyệt; đã thử và bị từ chối.
- Để thử code, hai chính sách mới đã chạy trên bản đồ nhỏ tự dựng và một run kỹ thuật 30 dân, 60 giờ, seed 100. Seed này không thuộc danh sách đăng ký. Chưa seed đăng ký nào được chạy với hai chính sách mới.
- Quy tắc STORY_POTENTIAL là **mới**, chưa được duyệt: PASS khi kỹ thuật đạt và ít nhất một cư dân trong thế giới EP001 có số phận khác, chứng minh bằng sự kiện đã lưu. Quy tắc này dễ đạt; nó chỉ cho biết có tư liệu, không cho biết câu chuyện hay.

## 7. Hạn chế và technical debt
1. Mỗi manifest chỉ đọc một run. Tập so sánh ba chính sách cần bước VS4c của ADR 0012.
2. Điểm nghĩa chưa hiệu chuẩn: TEST001 kể chuyện khác mà vẫn 0,413. Một lý do là claim không phân biệt ô nước với ô thức ăn.
3. Đồng hồ và vệt sáng của thức ăn vẫn dùng màu xanh nước. Heatmap và biểu đồ suối chỉ có cho nước. Chưa có proof cho máu giảm do đói.
4. Mới thử 30 và 100 dân, bản đồ 64x64, 8 đến 12 cảnh.
5. Cut cũ không lưu bảng màu và lấy từ `production/series.json`. Đổi bảng màu sau này có thể đổi hình khi vẽ lại chúng.
6. Test cần `data/vs1` tự bỏ qua khi không có dữ liệu đó, ví dụ sau khi clone mới.
7. `test_episode` mất khoảng 2 phút. Tốc độ của hai chính sách mới với 100 dân chưa đo.
8. Module gốc của EP001 và `FROZEN_CLAIMS` còn trong code.

## 8. Git
- Baseline: `83fa5f0`, tag `vs4.1-baseline`. Code VS4.1 và đăng ký EP002: `231439c`. Báo cáo nằm ở commit ngay sau đó.
- Trên GitHub: thư mục `ProjectGenesis/` của `zebraoffersp/ytb`. Video không nằm trong Git.

## 9. Đề xuất VS4.2
1. Duyệt quy tắc STORY_POTENTIAL và cho chạy EP002 đúng như đã đăng ký.
2. Báo cáo đủ 36 run, kể cả khi giả thuyết không được hỗ trợ. Dừng để người dùng xem.
3. Chỉ khi người dùng chọn làm tập: cho manifest đọc nhiều run (VS4c), phân biệt loại tài nguyên trong claim, sửa màu thức ăn.
4. Chưa viết kịch bản hay tạo giọng EP002 trước bước 2.
