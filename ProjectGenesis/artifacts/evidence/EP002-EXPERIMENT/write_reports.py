"""Writes the three reports: prose here, tables from tables.py."""
from pathlib import Path

import tables

HERE = Path(__file__).parent
REPORT = f"""# VS4.2: thí nghiệm cách chọn suối (EP002)
Câu hỏi: ít cư dân gục hơn không, nếu họ không chỉ đi tới suối gần nhất còn nước?

| Kết luận | Trạng thái |
|---|---|
| Kỹ thuật, 36 run đăng ký | **TECHNICAL_PASS** |
| Kỹ thuật, 2 run trong thế giới EP001 | **TECHNICAL_PASS** |
| B so với A | **HYPOTHESIS_SUPPORTED**: ít người gục hơn ở 12/12 seed, median giảm 35,5 người |
| C so với A | **HYPOTHESIS_SUPPORTED**: ít người gục hơn ở 12/12 seed, median giảm 32 người |
| STORY_POTENTIAL | **HUMAN_REVIEW_REQUIRED**: 20/20 điểm tính được, 10 điểm chờ người dùng; xem `story_potential_report.md` |

Ngưỡng đã đăng ký: ít hơn ở ít nhất 10/12 seed, median giảm ít nhất 5 người, thời gian nằm gục không cao hơn. "Gục" nghĩa là sức khỏe về 0. Trong mô phỏng này không ai chết.

## Ba chính sách
Chỉ một thứ khác nhau: suối nào là đích khi cư dân đi tìm nước. Mọi luật, điểm ưu tiên và trạng thái đầu đều giống nhau.
- **A:** suối gần nhất còn nước.
- **B:** suối có `lượng nước - số bước` lớn nhất.
- **C:** như B, trừ thêm 2 cho mỗi người khác đang hướng tới suối đó.

**B và C dùng nhiều thông tin hơn A.** Cả ba đều đọc được mọi suối, nhưng A chỉ hỏi "còn nước không", còn B và C dùng lượng nước chính xác, kể cả ở suối xa. Vì vậy kết quả không có nghĩa "chỉ cần đi xa hơn là tốt". Nó nói về việc chọn suối khi biết còn bao nhiêu nước.

## Từng seed
{tables.seeds()}

"Trừ A" âm nghĩa là ít người gục hơn. Seed 2026 không tính vào kết luận; cột A của nó là run đã lưu của EP001, không chạy lại. Đủ mọi chỉ số từng seed: `per_seed_comparison.csv`.

Nguyên nhân gục theo luật engine: đói từ 90 trở lên trừ 3 sức khỏe mỗi giờ, khát từ 90 trở lên trừ 3, cả hai trừ 6. Bảng ghi thứ nào từ 90 trở lên **ở đúng giờ sức khỏe về 0**. Những giờ trước đó có thể do nguyên nhân khác.

## Mười hai seed: median (min đến max)
{tables.summary()}

"Trừ A" là hiệu tính theo từng cặp seed rồi mới lấy median, nên có thể khác hiệu của hai median. Seed 212 dưới B không có lần gục nào, nên không có độ dài một lần nằm gục. Bước tới nước và thức ăn chỉ đo ở người chưa gục, mỗi ngày một lần. "Nước tiêu thụ" gồm cả nước có sẵn trong túi lúc đầu.

## Đọc kết quả
**Đã chứng minh.** Trong mỗi seed, hai run có cùng trạng thái đầu và cùng engine xác định, chỉ khác luật chọn suối. Mọi khác biệt giữa hai run vì thế là hệ quả của luật đó. Ở cả 26 cặp, mọi hành động ở giờ đầu tiên khác nhau được tính lại đúng từ trạng thái chung.

**Quan sát được, chưa kiểm chứng riêng.** Dưới B và C:
- mỗi lần lấy được gần đủ 2 đơn vị nước (1,95 so với 1,66);
- gần như không còn chuyện suối cạn trước khi tới nơi (median 0 so với 431);
- số suối cạn trung bình giảm từ 16% xuống khoảng 3%;
- cư dân đi nhiều hơn và lấy được nhiều thức ăn hơn.

Một cách giải thích hợp lý là ít chuyến đi phí hơn thì còn nhiều giờ hơn để tìm thức ăn. Thí nghiệm này không tách riêng từng bước đó.

**Khác với dự đoán đã ghi.** ADR 0013 viết rằng tác động nhỏ hoặc không có là kết quả dễ xảy ra, và cách chọn nước không thể trực tiếp bớt các lần gục do đói. Thực tế số lần gục chỉ do đói cũng giảm, median từ 24 xuống 7,5 (B) và 10,5 (C).

**Vẫn còn người gục.** Dưới B có từ 0 đến 28 người mỗi seed, dưới C từ 1 đến 27. Lợi ích không chia đều: trong thế giới EP001, 33 người không còn gục dưới B, nhưng 13 người khác chưa từng gục ở A lại gục. Dưới C là 29 và 11. Trong nhóm mới gục dưới B có 060 và 097, hai cư dân xuất hiện trong EP001.

**C không tốt hơn B.** C ít người gục hơn B ở 3 seed (201, 210, 211), nhiều hơn ở 9 seed. So sánh này chỉ để mô tả, không có kết luận đăng ký.

## Resident 083 trong thế giới EP001
| | A (EP001) | B | C |
|---|---|---|---|
| Số lần gục | 3, ở tick 480, 494, 503 | 0 | 0 |
| Giờ nằm gục | 226 | 0 | 0 |
| Sức khỏe thấp nhất | 0 | 100 | 100 |
| Khát cao nhất, đói cao nhất | 100, 100 | 65, 70 | 60, 61 |
| Tick 720: sức khỏe, đói, khát | 0, 100, 100 | 100, 20, 10 | 100, 24, 0 |
| Vị trí ở tick 480 | (54, 23), phía đông | (8, 28), phía tây | (21, 30), giữa đảo |
| Bước đi | 207 | 286 | 248 |
| Trao đổi, quà, nói chuyện | 4, 2, 4 | 4, 0, 4 | 1, 0, 2 |

- **Khác nhau lần đầu ở tick 50**, với cả B và C. Lúc đó 083 ở cùng một ô, có cùng nhu cầu như ở A (sức khỏe 100, đói 16, khát 5). Hai suối đang xét có lượng nước giống nhau ở mọi phiên bản: ô 2004 có 10, ô 2070 có 12. A chọn 2004, B và C chọn 2070.
- **Nguyên nhân của lựa chọn đó đã chứng minh:** đặt luật B hoặc C vào đúng trạng thái của A, không đổi gì khác, là ra ngay hành động kia.
- Thế giới xung quanh đã khác từ tick 7 (B) và tick 4 (C) do quyết định của người khác. Vì vậy số phận của 083 là hệ quả của việc **mọi người** đổi luật, không phải của riêng lựa chọn ở tick 50.
- Đoạn đường từ tick 50 tới tick 480 chỉ là quan sát. Hai con đường tách xa dần: 083 ở vị trí khác A trong 93% số giờ.
- Hai món quà nước trong EP001, từ 030 ở tick 485 và từ 086 ở tick 633, không xảy ra dưới B và C.
- Không ai cứu 083. Dưới B và C, 083 chưa từng gục.

Timeline từng giờ, lộ trình, nhu cầu và mọi tương tác: `resident_083_comparison.json`. Bằng chứng có nhãn: `causal_evidence.json`.

## Sự cố và sửa chữa
1. **Bộ giám sát dừng sau 31 giây.** Nó đo dung lượng đúng lúc SQLite xóa một file tạm. 11 run đã khởi động là tiến trình riêng và chạy hết bình thường. Tôi sửa phép đo, ghi vào `amendment.json`, commit và push trước khi đọc bất kỳ kết quả nào, rồi chạy 27 run chưa bắt đầu. **Không run nào chạy lại.**
2. **Bảng tổng hợp lỗi vì seed 212 không có lần gục nào.** Tôi sửa sau khi đã có kết quả. Phép đo, ngưỡng và rubric không đổi.

Không run nào FAIL, crash hay timeout.

## Kiểm tra
- Cả 38 run qua `verify`: chuỗi hash, trạng thái dựng lại từ sự kiện, và chạy lại engine.
- `cross_check.txt`: đếm lại bằng SQL thuần khớp 39/39 run; 13/13 seed có trạng thái đầu giống nhau.
- Chính sách A qua đường chạy mới cho đúng hash đã lưu của seed 42, 7 và 2026.
- 448 test backend PASS. `backend/genesis` không đổi so với tag `vs4.1-baseline`. File EP001 không đổi.

## Smoke run trước đó
Test chạy A, B, C và C lần nữa với 30 dân, seed 100, 60 giờ, kịch bản scarcity. Nhật ký phiên cho thấy 5 lượt trước khi khóa protocol. File protocol ghi 4, thiếu một lượt; tôi không sửa file đã khóa. Từ lúc khóa tới nay có thêm 3 lượt. Các run này chỉ cho biết test đạt hay không; không so sánh chính sách nào được in ra. Chúng không tính vào 38 run.

## Giới hạn
- Chỉ đúng cho kịch bản balanced, 100 cư dân, 30 ngày, bản đồ 64x64. Số người gục vẫn đang tăng ở cuối run trong thế giới EP001 (B: 23 ở tick 600, 30 ở tick 720), nên chưa biết sau 30 ngày thì sao.
- Chưa tách được phần nào do biết lượng nước, phần nào do đi xa hơn.
- Trọng số 1 và 2 là lựa chọn trước, chưa thử giá trị khác.

## Hướng kể chuyện trung thực, nếu người dùng chọn làm tập
"Cùng hòn đảo, cùng cư dân, đổi một quy tắc." 083 không gục trong hai phiên bản kia, nhưng 060 và 097 lại gục dưới B. Câu chuyện không nên nói 083 được cứu, không nên gọi B là lời giải, và phải nói rõ cư dân của B biết lượng nước ở từng suối.
"""

STORY = """# STORY_POTENTIAL của EP002
**Trạng thái: HUMAN_REVIEW_REQUIRED.** Phần tính được: 20/20. Tổng có thể: 20 đến 30.

| Tiêu chí | B | C | Cách chấm |
|---|---|---|---|
| Khác biệt số phận nhân vật | 5 | 5 | tính từ dữ liệu |
| Bằng chứng nhân quả (cần ít nhất 3) | 5 | 5 | tính từ dữ liệu |
| Ảnh hưởng cộng đồng | 5 | 5 | tính từ dữ liệu |
| Yếu tố bất ngờ | chờ | chờ | **HUMAN_REVIEW_REQUIRED** |
| Giá trị phân tích mới (cần ít nhất 3) | chờ | chờ | **HUMAN_REVIEW_REQUIRED** |
| Khả năng minh họa trực quan | 5 | 5 | tính từ dữ liệu; đẹp hay không do người xem quyết định |

## Vì sao được điểm
- **Số phận:** trong thế giới EP001, 46 cư dân (B) và 40 cư dân (C) có số phận khác so với A. 083 gục 3 lần ở A, không lần nào ở B và C, và khác cả ở tick 720.
- **Nhân quả:** hai run giống hệt nhau tới một giờ xác định; mọi hành động của giờ đó tính lại được; quyết định khác đầu tiên của 083 có nguyên nhân đã thử; các lần gục có nguyên nhân lưu sẵn; số phận khác là hệ quả của luật theo thiết kế.
- **Cộng đồng:** median thay đổi 35,5 người (B) và 32 người (C), cùng chiều ở 12/12 seed.
- **Trực quan:** 083 ở nơi khác trong 93% số giờ, có lúc cách nhau 64 bước (B); hai suối đầu tiên cách nhau 3 bước nên nằm chung một khung hình.

## Cách đọc điểm này
- Năm điểm nhân quả **không** nghĩa là đã biết từng bước vì sao ít người gục hơn. Phần giữa vẫn là quan sát.
- Rubric tính được đã chạm trần ở mọi mục, nên không phân biệt được B với C.
- Rubric khóa trước khi chạy và không đổi sau đó.

## Cần người dùng chấm
| Điểm | Yếu tố bất ngờ | Giá trị phân tích mới |
|---|---|---|
| 0 | không có gì bất ngờ | không có gì mới |
| 1 | đa số người xem đoán được | lặp lại EP001 với số khác |
| 2 | một chi tiết bất ngờ | có số mới, không có hiểu biết mới |
| 3 | kết quả chính bất ngờ với người đã xem EP001 | trả lời câu hỏi mở của EP001 bằng 12 cặp seed |
| 4 | kết quả chính ngược với lời khuyên hiển nhiên | thêm: chỉ ra luật thay đổi được gì và không thay đổi được gì |
| 5 | thay đổi cách hiểu EP001 | thêm: hiểu biết đúng cả ngoài hòn đảo này |

Gợi ý của tôi, **không tính vào điểm**: bất ngờ 3, vì chính người viết ADR đã dự đoán tác động nhỏ; phân tích mới 4, vì số lần gục do đói cũng giảm và lợi ích không chia đều.

Kết quả cuối theo điểm của người dùng:
- phân tích mới dưới 3: **FAIL**, bất kể tổng điểm;
- phân tích mới từ 3 trở lên và tổng 23 đến 24: **PASS**;
- phân tích mới từ 3 trở lên và tổng từ 25: **STRONG_PASS**.

Quy tắc cũ trong bản đăng ký (có ít nhất một cư dân có số phận khác) cũng đạt. Nó chỉ cho biết có tư liệu và không quyết định.
"""

BENCH = f"""# Benchmark VS4.2
| | Dùng | Giới hạn |
|---|---|---|
| Thời gian chạy 38 run | khoảng 3 phút: khoảng 60 giây trước khi sửa bộ giám sát, 122,8 giây sau đó | 90 phút |
| Một run lâu nhất | 50,3 giây | 600 giây |
| Dung lượng | 3,85 GB lúc cao nhất, 3,81 GB database | 10 GB |
| Chi phí Cloud AI và TTS | 0 USD | 0 USD |

Máy 28 luồng, 9 run cùng lúc. Thời gian từng run đo khi máy đang chạy song song, nên không phải tốc độ của một run chạy riêng. Khoảng 60 giây đầu là ước lượng từ giờ của file, vì bộ giám sát đã dừng.

{tables.benchmark()}

B và C chậm hơn A khoảng 20% ở bước mô phỏng và lưu (median). Thời gian không nằm trong tiêu chí của thí nghiệm. Database nằm ở `data/ep002/`, không có trong Git; SHA-256 của từng file ở `checksums.sha256`.
"""
for name, text in {"experiment_report.md": REPORT, "story_potential_report.md": STORY, "benchmark_report.md": BENCH}.items():
    (HERE / name).write_text(text, encoding="utf-8", newline="\n")
