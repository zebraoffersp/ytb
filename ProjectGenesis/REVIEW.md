# Independent Technical Review — Project Genesis

- **Reviewer**: Independent Technical Reviewer
- **Lead Developer**: Claude Opus 5.6
- **Review Date**: 2026-12-30
- **Reviewed Baseline**: `HEAD` = `84e64f0` (`VS4.3`) + uncommitted working tree changes (`SKILLS-V1.1`, `VS4.4`, 19 modified skills, 2 new skills, `tools/check_skills.py`)
- **Overall Recommendation**: **FAIL (on current dirty working tree / SKILLS-V1.1)** | **PASS WITH CONDITIONS (on committed VS4.1–VS4.3)**

> **Phân biệt phạm vi kiểm chứng trong phiên review này**
> - **Đã chạy kiểm chứng trực tiếp (Executed)**: `tools/check_package.py`, `tools/check_skills.py`, script kiểm tra SHA-256 độc lập cho `EP002-EXPERIMENT` (31 file trong `locked_files` + `amendment.json` + `registration.json` vs `approval.json`) và đối chiếu `video_fingerprint` của `EP001-POLISH` với `production/episode_registry.json`.
> - **Đánh giá tĩnh từ mã nguồn & artifact (Static Review)**: Kiến trúc ADR 0012–0015, `backend/experiments/*`, `backend/episode/*`, `backend/cinema/*`, `backend/editorial/meaning.py`, `frontend/src/cinema/art.ts`, `frontend/scripts/render.mjs`, toàn bộ 26 skill, `AGENTS.md`, `README.md`, báo cáo VS4.1–VS4.3.
> - **Chưa chạy lại được trong môi trường review (Untested in this session)**: Toàn bộ `pytest backend/tests` (448 tests), `npm run build` / Playwright, và chạy lại `verify` trên 38 SQLite DB trong `data/ep002/`. Lý do: `.venv\pyvenv.cfg` trỏ tới `C:\AI\qwen-teacher\tools\python\cpython-3.12.16-windows-x86_64-none\python.exe` (nằm ngoài sandbox workspace nên không gọi được từ môi trường kiểm tra).

---

## 1. Tóm tắt điều hành (Executive Summary)

Nhìn chung, chất lượng kỹ thuật của các mốc đã commit (**VS4.1, VS4.2, VS4.3**) ở mức **cao**:
- `backend/experiments/water.py` thuần số nguyên, tách biệt hoàn toàn khỏi `backend/genesis`, không vi phạm determinism.
- Đối chiếu SHA-256 độc lập xác nhận: `registration.json` khớp `approval.json` (`e850e19bd711d721f4a8c858eb008933679c21c8026bd35118c2ddb82f747a8d`); cả 2 mục trong `amendment.json` (`backend/experiments/ep002.py`, `backend/experiments/analyse.py`) đều khớp `sha256_before` với `experiment_protocol.json` và khớp `sha256_after` với file hiện tại trên đĩa (31/31 locked files khớp).
- `EP001-POLISH` khớp `video_fingerprint` (`0f3f4f447efea033556c90930e7ce2d71f3b961b28bfb89ad9a51625d5611029`) giữa `production/episode_registry.json` và `artifacts/evidence/EP001-POLISH/production/replay_manifest.json`.
- Báo cáo VS4.1 và VS4.2 trung thực về giới hạn (nêu rõ số smoke run bị ghi thiếu 1 lượt trong file protocol đã khóa, nêu rõ B/C dùng nhiều thông tin hơn A, không suy diễn nhân quả ở đoạn tick 50 → 480).

Tuy nhiên, review phát hiện **2 lỗi P0 (Critical)** (chủ yếu ở nhánh `SKILLS-V1.1` chưa hoàn tất và cổng khóa protocol), **5 lỗi P1 (Important)**, và **4 điểm P2 (Improvement)** cùng **3 nghi vấn cần kiểm tra lại bằng chạy thật**.

---

## 2. Phát hiện đã xác nhận (Confirmed Findings)

### P0 — Critical

#### [P0-1] Bộ kiểm tra gói và bộ kiểm tra skill đều đang FAIL trên working tree hiện tại (`SKILLS-V1.1` nửa vời)
- **Trạng thái**: Lỗi đã xác nhận (Executed).
- **Vị trí**:
  - `tools/check_package.py:15`
  - `tools/check_skills.py:92-94, 75-77, 139`
  - `AGENTS.md` (mục `## Skill routing` và dòng 2)
  - `skills/quality-gate/SKILL.md` (tham chiếu tới `skills/manifest.json` chưa tồn tại)
- **Bằng chứng**:
  - Chạy `python tools/check_package.py` thất bại với `AssertionError` tại `assert len(skills) == 24` (hiện đã có 26 skill vì đã tạo `skills/experiment-design` và `skills/youtube-packaging`).
  - Chạy `python tools/check_skills.py` thất bại với exit code `1`:
    - `STRUCTURE FAIL: 5 problems in 26 skills`: `AGENTS.md` chưa route `experiment-design` và `youtube-packaging`; `skills/manifest.json` chưa tồn tại nhưng `skills/quality-gate` đã tham chiếu tới nó; `AGENTS.md` tham chiếu `artifacts/evidence/Mx/report.md` (placeholder).
    - `CONTENT FAIL: 3 problems in 26 skills`: `AGENTS.md` còn chứa `specification at handoff`, `not working code`; `README.md` còn chứa `ADR 0015 mới là đề xuất`.
- **Cách tái hiện**:
  ```powershell
  python tools/check_package.py
  python tools/check_skills.py
  ```
- **Mức độ ảnh hưởng**: Cổng kiểm tra đóng gói repo bị gãy hoàn toàn; bất kỳ agent mới nào đọc `AGENTS.md` sẽ không biết 2 skill mới (`experiment-design`, `youtube-packaging`) và đọc thông tin cũ.
- **Biện pháp sửa đề xuất**:
  1. Hoàn tất đợt `SKILLS-V1.1`: tạo `skills/manifest.json`, cập nhật `AGENTS.md` (bỏ chữ handoff cũ, thêm routing đủ 26 skill, sửa placeholder `Mx`), cập nhật `tools/check_package.py` từ `24` lên `26` (hoặc đồng bộ với `check_skills.py`).
  2. Chạy lại cả `tools/check_package.py` và `tools/check_skills.py` đạt exit code `0` trước khi commit.

---

#### [P0-2] Hàm `check_lock()` trong `backend/experiments/ep002.py` có thể bị vượt qua bởi `amendment.json` không kiểm tra chuỗi hash và không chặn sửa luật/engine
- **Trạng thái**: Lỗi đã xác nhận (Static Review). *(Lưu ý: Đã xác minh độc lập rằng `EP002-EXPERIMENT` hiện tại **không bị ảnh hưởng**, vì cả 2 mục trong `amendment.json` của EP002 đều hợp lệ và chỉ sửa tool `ep002.py` + `analyse.py`.)*
- **Vị trí**: `backend/experiments/ep002.py:101-108`
- **Bằng chứng**:
  ```python
  def check_lock(protocol: Path = PROTOCOL) -> None:
      locked = json.loads(protocol.read_text(encoding="utf-8"))["locked_files"]
      if (amended := protocol.with_name("amendment.json")).is_file():
          locked |= {name: change["sha256_after"] for name, change in json.loads(amended.read_text(encoding="utf-8"))["files"].items()}
      changed = [name for name, digest in locked.items() if sha256(ROOT / name) != digest]
  ```
  Hàm trên có 3 lỗ hổng thiết kế:
  1. Không kiểm tra `change["sha256_before"] == locked.get(name)` — một bản sửa có thể ghi đè bất kỳ file nào mà không chứng minh trạng thái trước đó.
  2. Không cấm amend các file cốt lõi (`backend/genesis/*`, `backend/experiments/water.py`, `registration.json`, `spec/config.default.json`) — trái với tinh thần `skills/experiment-design/SKILL.md` mục 3.3 (*"A repair of the tool must not touch a locked file"* / không được đổi luật thí nghiệm).
  3. Không kiểm tra `amendment.json` đã được duyệt hoặc commit chưa.
- **Cách tái hiện**: Ghi đè `backend/experiments/water.py` trong một bản thử nghiệm cục bộ và thêm entry tương ứng vào `amendment.json` (thậm chí với `sha256_before` sai) → `check_lock()` vẫn trả về PASS mà không báo lỗi.
- **Mức độ ảnh hưởng**: Làm suy yếu cơ chế bảo vệ tính liêm chính khoa học (protocol lock) cho các thí nghiệm tiếp theo (EP003+) nếu dùng lại pattern này.
- **Biện pháp sửa đề xuất**:
  1. Bắt buộc `name in locked` và `change["sha256_before"] == locked[name]`.
  2. Khai báo danh sách file bất khả xâm phạm (không được amend dưới mọi hình thức: `backend/genesis/*`, file policy thí nghiệm, `registration.json`, `spec/config.default.json`).
  3. Thêm unit test trong `backend/tests/integration/test_experiment.py` kiểm tra `amendment.json` sai `sha256_before` hoặc cố sửa file policy phải bị từ chối.

---

### P1 — Important

#### [P1-1] Mâu thuẫn 3 chiều về trạng thái phê duyệt của ADR 0015
- **Trạng thái**: Lỗi đã xác nhận (Static Review + Executed).
- **Vị trí**:
  - `docs/adr/0015-multi-run-episode.md:2`
  - `README.md:13` (và vị trí khác trong `README.md` chứa chuỗi `ADR 0015 mới là đề xuất`)
  - `tools/check_skills.py:139`
- **Bằng chứng**:
  - `docs/adr/0015-multi-run-episode.md:2` ghi: `Status: **proposed**, nothing implemented. Needs the user's approval.`
  - `README.md:13` ghi: `bước 1 đã duyệt, đang làm ở VS4.4, chưa hoàn thành; các bước sau mới là đề xuất`.
  - `tools/check_skills.py:139` đánh dấu chuỗi `ADR 0015 mới là đề xuất` trong `README.md` là lỗi `out of date`, và hiện đã có thư mục `artifacts/evidence/VS4.4/` trên đĩa.
- **Mức độ ảnh hưởng**: Không có nguồn chân lý thống nhất về việc ADR 0015 đã được duyệt bước 1 hay vẫn đang `proposed`. Điều này vi phạm nguyên tắc khóa ADR trước khi triển khai (`AGENTS.md`).
- **Biện pháp sửa đề xuất**: Sau khi người dùng xác nhận phạm vi phê duyệt thực tế của ADR 0015, cập nhật đồng bộ `Status:` trong `docs/adr/0015-multi-run-episode.md`, `README.md`, và `skills/manifest.json` (khi tạo).

---

#### [P1-2] Lỗi crash / tạo output rỗng khi chạy `cinema.produce --workers 1 --check-again`
- **Trạng thái**: Lỗi đã xác nhận (Static Review).
- **Vị trí**:
  - `backend/cinema/produce.py:111`
  - `frontend/scripts/render.mjs:87-90`
- **Bằng chứng**:
  - `produce.py:111`: `_render(work, work / "b", 5199, "--video", "--workers", str(args.workers - 1), *card)`
  - `render.mjs:87-90`:
    ```js
    const workers = Number(options.workers);
    const cuts = Array.from({ length: workers + 1 }, (_, i) => first + Math.round(((last - first) * i) / workers));
    const parts = await Promise.all(cuts.slice(1).map((end, i) => segment(i, cuts[i], end)));
    ```
  - Khi `--workers 1`, lượt render thứ hai gọi `render.mjs --workers 0` → phép chia cho `0` tạo `NaN`, `cuts` chỉ có 1 phần tử `[NaN]`, `cuts.slice(1)` rỗng → `frames.ndjson` rỗng (0 dòng) thay vì render lại bằng 1 worker hoặc báo lỗi đầu vào.
- **Cách tái hiện**: Chạy `python -m cinema.produce ... --workers 1 --check-again`.
- **Mức độ ảnh hưởng**: Mất tính tái lập hoặc gây lỗi khó hiểu khi chạy xác minh trên máy cấu hình thấp với `--workers 1`.
- **Biện pháp sửa đề xuất**: Trong `produce.py`, dùng `max(1, args.workers - 1)` (hoặc `2` nếu `args.workers == 1` để vẫn kiểm chứng tính độc lập phân chia worker); trong `render.mjs`, kiểm tra `if (!Number.isInteger(workers) || workers < 1) throw new Error(...)`.

---

#### [P1-3] `replay_manifest.json` bỏ sót mã nguồn `backend/episode/*` và `backend/story/*` khỏi danh sách provenance `sources`
- **Trạng thái**: Lỗi đã xác nhận (Static Review).
- **Vị trí**: `backend/cinema/produce.py:142`
- **Bằng chứng**:
  ```python
  sources = [p for f in ("backend/cinema", "frontend/src/cinema", "frontend/scripts") for p in sorted((ROOT / f).glob("*.*"))] + [FRONTEND / "replay.html", FRONTEND / "package-lock.json"]
  ```
  Sau ADR 0012 (Generic Episode Pipeline), các module `backend/episode/manifest.py`, `backend/episode/loader.py`, `backend/episode/components.py`, và `backend/story/proof.py` / `narrative.py` trực tiếp tạo staging và kiểm chứng storyboard trong `cinema.produce`, nhưng lại không có mặt trong `sources` của `replay_manifest.json`.
- **Mức độ ảnh hưởng**: Nếu logic dựng staging hoặc kiểm tra proof trong `backend/episode/` thay đổi, `replay_manifest.json` của video xuất ra không ghi nhận SHA-256 của phần code đó, làm giảm tính truy vết (provenance).
- **Biện pháp sửa đề xuất**: Bổ sung `"backend/episode"` và `"backend/story"` vào danh sách thư mục băm `sources` trong `backend/cinema/produce.py:142`.

---

#### [P1-4] Tên file video cuối cùng vẫn bị hardcode thành `civilization_zero_pilot_final.mp4` trong Generic Pipeline
- **Trạng thái**: Lỗi đã xác nhận (Static Review).
- **Vị trí**:
  - `backend/cinema/compose.py:11`
  - `backend/cinema/produce.py:119`
- **Bằng chứng**:
  - `compose.py:11`: `SILENT, AMBIENT, PILOT = "preview_silent.mp4", "preview_ambience.mp4", "civilization_zero_pilot_final.mp4"`
  - Mọi tập mới (EP002, EP003...) dựng qua `--manifest` vẫn bị xuất ra tên file `civilization_zero_pilot_final.mp4` (chứa chữ `pilot` của EP001).
- **Mức độ ảnh hưởng**: Gây nhầm lẫn khi đóng gói nhiều tập song song hoặc kiểm tra artifact giữa EP001 và EP002+.
- **Biện pháp sửa đề xuất**: Cho phép tên file đầu ra lấy từ `episode_id` trong manifest (hoặc dùng tên trung tính như `episode_final.mp4` cho manifest mới, giữ tương thích ngược cho đường dẫn legacy `--staging`).

---

#### [P1-5] `tools/check_skills.py` không hỗ trợ metadata lifecycle mở rộng và tự mâu thuẫn với yêu cầu quản lý vòng đời skill
- **Trạng thái**: Lỗi đã xác nhận (Static Review).
- **Vị trí**: `tools/check_skills.py:61`
- **Bằng chứng**:
  - `tools/check_skills.py:61` ép buộc `set(head) != {"name", "description"}` cho frontmatter của mọi `SKILL.md` (chuyển metadata version/state/adrs sang một file tách rời `skills/manifest.json` hiện chưa được tạo).
  - Trong khi đó, `tools/check_package.py:16` vẫn dùng regex cứng 2 dòng `name` + `description`. Nếu về sau muốn lưu metadata ngay trên frontmatter của từng skill (hoặc giữ ở `skills/manifest.json`), cần chốt một thiết kế duy nhất và đồng bộ cả hai script.
- **Mức độ ảnh hưởng**: Hai công cụ kiểm tra (`check_package.py` và `check_skills.py`) dễ lệch nhau và gây lỗi chặn CI/review.
- **Biện pháp sửa đề xuất**: Chốt rõ phương án (metadata trong `skills/manifest.json` hay trong YAML frontmatter), hoàn thiện `skills/manifest.json` nếu giữ thiết kế hiện tại của `check_skills.py`, và gọi `check_skills.py` từ `check_package.py` (hoặc gỡ bỏ kiểm tra skill trùng lặp trong `check_package.py`).

---

### P2 — Improvement

#### [P2-1] Hằng số seed âm thanh nền (`seed=2026`, `seed=83`) vẫn hardcode trong `backend/cinema/compose.py`
- **Vị trí**: `backend/cinema/compose.py:17-18`
- **Bằng chứng**: `anoisesrc=color=brown:seed=2026` và `anoisesrc=color=pink:seed=83`. (Báo cáo VS4.1 có nhắc seed 83 nhưng bỏ sót việc nhắc seed 2026 cũng trùng seed thế giới EP001.)
- **Đề xuất**: Giữ mặc định `(2026, 83)` để EP001 trùng byte, nhưng cho phép cấu hình qua tham số nếu tập mới cần nền âm thanh khác.

#### [P2-2] `backend/editorial/meaning.py` chưa phân biệt loại tài nguyên trong claim và chưa tách được đồ thị nhân quả ngoài danh sách cứng
- **Vị trí**: `backend/editorial/meaning.py:15, 70-80`
- **Bằng chứng**: Như báo cáo VS4.1 đã tự ghi nhận, `TEST001` (về thức ăn) vẫn đạt điểm nghĩa `0.413` so với `EP001` (về nước). Ngoài ra `_stated()` chỉ nhận diện 4 loại check cứng (`redirected`, `thirst_drains`, `rest_blocked_by`, `cannot_walk_or_gather`) — khi sang EP002 (có thêm `chose_by_rule`, `first_difference`, `changed_sides`), phần đồ thị nhân quả sẽ bị mù với các proof mới nếu không mở rộng.
- **Đề xuất**: Khi triển khai ADR 0015, bổ sung mapping cho các proof mới của EP002 và phân biệt `resource` (`water` vs `food`) trong `claim()`.

#### [P2-3] Khoảng trống kiểm thử (Test Gaps)
- **Vị trí**: `backend/tests/integration/test_experiment.py`, `tools/`
- **Bằng chứng**:
  1. `test_experiment.py` (19 test) chưa có test cho `amendment.json` bất hợp lệ (sai `sha256_before`, hoặc cố amend file policy/engine).
  2. Chưa có test tự động cho `tools/check_skills.py` (để đảm bảo bộ kiểm tra contract skill không báo sai false-positive/false-negative).
  3. Chưa có test cho `cinema.produce` với `--workers 1 --check-again`.
- **Đề xuất**: Bổ sung 3 nhóm test trên trong lần sửa kế tiếp.

#### [P2-4] Tính di động của môi trường `.venv` trên Windows
- **Vị trí**: `.venv/pyvenv.cfg:1, 4`
- **Bằng chứng**: `.venv` trỏ vào đường dẫn tuyệt đối ngoài workspace (`C:\AI\qwen-teacher\tools\python\cpython-3.12.16-windows-x86_64-none\python.exe`), khiến lệnh `.\.venv\Scripts\python.exe` thất bại trong môi trường cách ly hoặc khi thư mục `C:\AI\qwen-teacher` thay đổi.
- **Đề xuất**: Ghi rõ trong `skills/windows-dev/SKILL.md` cách kiểm tra và dựng lại `.venv` từ bản Python 3.12 chuẩn khi đổi máy/thư mục.

---

## 3. Nghi vấn cần kiểm tra thêm (Unverified / Suspected Items)

1. **Chưa chạy lại toàn bộ 448 backend tests và 11 Playwright tests trong phiên review này**:
   - Do `.venv` không truy cập được từ sandbox, các kết quả PASS của `pytest` (432 test ở VS4.1, 448 test ở VS4.2) và Playwright hiện mới được xác minh qua log/report lưu sẵn, **chưa được reviewer tự chạy lại độc lập**. Cần chạy lại trên môi trường có Python 3.12 để xác nhận độc lập.
2. **Thư mục `artifacts/evidence/VS4.4/` và bản sao lưu `D:/ProjectGenesis-backup/ep002-2026-12-30`**:
   - `artifacts/evidence/VS4.4/backup_manifest.json` ghi `result: "PASS"` cho 39 DB (~3.91 GB) tại ổ `D:`. Reviewer không có quyền đọc ổ `D:` để xác minh độc lập sự tồn tại và checksum của bản sao lưu ngoài workspace.
3. **Chất lượng hiển thị điện thoại & âm thanh thực tế của `EP001-POLISH`**:
   - `production/episodes/EP001-resident-083/review.json` vẫn ghi `final_video` và `rights_and_policy` đang chờ người dùng duyệt, đồng thời ghi chú bản đồ gục phía đông bắc dày và chưa có kiểm tra thực tế trên màn hình điện thoại bởi con người. Không có bằng chứng tự động nào thay thế được bước nghe/nhìn trực tiếp này.

---

## 4. Kết luận & Kiến nghị dừng chờ quyết định

| Phạm vi | Khuyến nghị | Điều kiện |
|---|---|---|
| **VS4.1 – VS4.3 (đã commit)** | **PASS WITH CONDITIONS** | Dữ liệu thí nghiệm EP002 và khóa protocol sạch (đã xác minh SHA-256 31/31 file). Nên vá `check_lock()` (P0-2), `produce.py` (P1-2, P1-3), `compose.py` (P1-4) trước khi bắt đầu sản xuất EP002. |
| **Working tree hiện tại (`SKILLS-V1.1` / `VS4.4`)** | **FAIL — KHÔNG COMMIT TRẠNG THÁI HIỆN TẠI** | Phải giải quyết P0-1 (`check_package.py` và `check_skills.py` đều đang FAIL) và P1-1 (mâu thuẫn trạng thái ADR 0015) trước khi commit hoặc mở rộng sang code VS4.4. |

**Đã xuất báo cáo này và dừng tại đây — không chỉnh sửa production code, ADR hay dữ liệu mô phỏng. Chờ quyết định của bạn.**
