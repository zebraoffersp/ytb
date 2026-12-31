# EP002: renderer và pipeline còn thiếu gì
Kết luận: pipeline hiện nay **chưa làm được EP002**. Mọi tầng, từ manifest tới gate, chỉ biết một run. Phần còn thiếu nằm trong ADR 0015 (`docs/adr/0015-multi-run-episode.md`), mới ở mức đề xuất. Báo cáo này đọc từ code; chưa có thử nghiệm nào.

## Cái đã có
Hòn đảo, nhân vật, camera, nhãn suối, heatmap nước, một vệt đường đi, biểu đồ nhu cầu của một người, bản đồ nơi gục, phụ đề, âm thanh theo sự kiện, và kiểm tra từng khung hình với database.

## Khoảng trống
| # | Tầng | Hiện nay | EP002 cần | Mức |
|---|---|---|---|---|
| G1 | Manifest | `runs` tối đa 1 (`backend/episode/manifest.py`) | 3 run | Chặn |
| G2 | Nhân vật chính | một `hero` cho cả tập | theo 083, rồi 060 | Chặn |
| G3 | Proof `nearest` | từ chối run không theo luật A | proof cho luật B và C | Chặn |
| G4 | Proof so sánh | mỗi câu chỉ chứng minh trong một run | giờ khác đầu tiên, chưa từng gục, 33 và 13, số của 12 seed | Chặn |
| G5 | Phạm vi con số | không có khái niệm này | tách "hòn đảo này" với "12 hòn đảo" | Chặn |
| G6 | Dữ liệu trang | một `replay.json`, một `Replay`, một `Stage` (`frontend/src/cinema/main.ts`) | nhiều run | Chặn |
| G7 | Split-screen | một camera, một thế giới, một HUD | hai ô cùng giờ | Có cách thay: hai cảnh nối tiếp |
| G8 | Biểu đồ | chỉ nhu cầu của một người | 12 seed, ai đổi nhóm, đường số người gục, số phận ba bản | Chặn phần 5, 6 và 8 |
| G9 | Vệt đường đi | một người, một run | hai vệt | Có cách thay: hai cảnh |
| G10 | Kiểm tra khung hình | một `Truth`, một `hero` (`backend/cinema/verify.py`) | từng ô với database của nó; nhãn thế giới bắt buộc | Chặn |
| G11 | Thời lượng | 60 đến 120 giây, viết ở bốn nơi: `narrative.py`, `cut.py`, `gate.py`, `manifest.py` | khoảng 160 giây | Cần người dùng duyệt |
| G12 | Series và gate biên tập | brief có một `run_id`; `series.json` chỉ có thế giới chính | thêm thế giới B và C, kèm thông báo cho người xem | Chặn |
| G13 | Thumbnail | kiểm tra một run | hai run nếu dùng ý tưởng hai nửa | Có cách thay |

ADR 0012 còn quy định một cảnh không trộn hai run. Split-screen trái với điều đó, nên phải sửa bằng ADR, không chỉ thêm code.

## Hai mức sản xuất
| | Mức 1: cắt giữa các thế giới | Mức 2: thêm split-screen |
|---|---|---|
| Cần | G1 đến G6, G8, G10, G12 | thêm G7, G9 |
| Kể được | cả 10 phần | cả 10 phần; phần 1, 4 và 5 rõ hơn |
| Rủi ro | thấp hơn | kiểm tra hai ô cùng lúc là phần khó nhất |

Đề xuất: làm mức 1 trước, có điểm dừng, rồi mức 2.

## Hiệu năng
| | Số đo hoặc ước lượng |
|---|---|
| Dữ liệu replay một run | 12,7 MB, đo ở EP001 |
| Ba run | khoảng 38 MB, ước lượng; ảnh hưởng tới trình duyệt chưa đo |
| Render chính xác EP001 | 751 giây cho 3.367 khung hình, 8 tiến trình, đo |
| EP002 khoảng 160 giây, một ô | khoảng 18 phút mỗi lượt, ước lượng theo số khung hình |
| Nếu 1/3 số khung có hai ô | khoảng 24 phút mỗi lượt, ước lượng với giả định hai ô tốn gấp đôi |

Gate cần hai lượt render.

## Không thiếu
Database của B và C đã có trong `data/ep002/` với checksum trong `artifacts/evidence/EP002-EXPERIMENT/checksums.sha256`. Database không nằm trong Git: mất máy này thì phải chạy lại, và nên được sao lưu trước khi sản xuất.
