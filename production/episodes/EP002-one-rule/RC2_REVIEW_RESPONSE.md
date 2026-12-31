# EP002 RC2: trả lời từng phát hiện
Nguồn: `FINAL_EP002_REVIEW.md` (Gemini Neon, bản RC1) và chỉ thị RC2 của chủ dự án, gồm nhận xét của ChatGPT. Thời điểm RC1 là trong `EP002_preview_720p.mp4`; thời điểm RC2 là trong `EP002_RC2_review_720p.mp4`.

"Đã kiểm" nghĩa là có test hoặc có đối chiếu với database. "Đã xem" nghĩa là tôi xem khung hình. Chưa người nào xem trên điện thoại thật.

## Bốn P1

### P1-1. Bảng 100 cư dân biến mất quá nhanh và che bản đồ
| | |
|---|---|
| Vấn đề | RC1 2:10 đến 2:17: đủ bốn dòng trong 0,96 giây; bảng che cụm dấu gục |
| Nguyên nhân | Bản đồ và bảng chung một cảnh. Khoảng dừng sau lời đọc không tính theo lúc bảng hiện đủ, và không kiểm tra nào đo việc này |
| Cách sửa | Cảnh 13 là bản đồ với hai tổng 51 và 31. Cảnh 14 là bảng, lấp cả khung hình. Thời gian đọc (`hold`) không bị rút khi giọng thật chậm hơn |
| RC2 | 2:00 đến 2:08 bản đồ; 2:08 đến 2:25 bảng, đủ bốn dòng từ 2:17 |
| Bằng chứng | Bảng đứng nguyên **7,3 giây** sau khi đủ dòng. 33 + 13 + 18 + 36 = 100, đếm lại từ hai run đã lưu. Mọi dấu gục nằm ngoài hộp số |
| Kết quả | **Đã sửa.** `test_a_table_that_leaves_too_early_is_reported`, `test_the_table_and_the_map_are_two_beats`, `test_no_box_covers_a_marker_of_the_collapse_map`. Test đầu chạy trên bản cắt RC1 và báo đúng 0,96 giây |

### P1-2. Kịch bản như báo cáo
| | |
|---|---|
| Vấn đề | "Median" không giải thích, lặp "with World X's rule" và "on these islands", "resource-selection rule", nhiều mã và giờ |
| Nguyên nhân | Kiểm tra phạm vi bắt mỗi câu nhắc thế giới và nhóm đảo, nên câu nào cũng mang cả hai |
| Cách sửa | Viết lại toàn bộ. Kiểm tra bằng chứng nhận tên "Rule A" khi câu chứng minh điều gì đó về luật ấy. "The middle result, the median". Ngày và giờ chuyển sang hình |
| RC2 | Cả tập; rõ nhất ở 0:00, 0:22 và 1:03 |
| Bằng chứng | Mọi câu sự kiện qua kiểm tra bằng chứng. "These islands" còn ba lần, để giữ phạm vi của số liệu |
| Kết quả | **Đã sửa.** `test_the_script_is_spoken_language`. Độ tự nhiên khi nghe cần người nghe đánh giá |

Khác với đề xuất: "a few residents, typically four" và "nearly half" không dùng, vì số nói ra phải đúng bằng số đã chứng minh. Câu "we can't isolate one single decision" được đổi thành "No single choice was tested alone", đúng với điều thí nghiệm đã làm.

### P1-3. Phép tính của World C thiếu người đang tới
| | |
|---|---|
| Vấn đề | RC1 0:56: 13 − 4 = 9 nhỏ hơn 11 − 1 = 10, trông như luật chọn sai |
| Nguyên nhân | Bảng dùng chung của hai suối chỉ có nước và số bước |
| Cách sửa | Bảng tính bốn dòng, hiện dần theo lời: nước, bước đi, cư dân đang tới (−2 mỗi người), điểm. Suối được chọn có khung |
| RC2 | 0:39 đến 0:52, đủ phép tính từ 0:48. Luật B dùng cùng bảng ở 0:29 |
| Bằng chứng | Xa: 13 − 4 − 0 = **9**. Gần: 11 − 1 − 2 = **8**. Người đang tới là 042, đếm từ database, không giả định. Mức trừ đọc từ policy |
| Kết quả | **Đã sửa.** `test_the_sum_is_worked_out_again_from_the_stored_run` tính lại điểm từ trạng thái đã lưu; `check_study` so từng chữ trong mọi khung hình; proof `outweighed_by_others` xác nhận nếu bỏ phần trừ thì suối gần thắng |

### P1-4. Heatmap của một thế giới sau số liệu của 12 đảo
| | |
|---|---|
| Vấn đề | RC1 1:37 đến 1:51: nhãn World A và chú giải nước nằm cạnh "12 other islands" |
| Nguyên nhân | Biểu đồ chỉ là một hộp trên cảnh đảo; không quy tắc nào cấm trộn phạm vi |
| Cách sửa | Nền trung tính, không nhãn thế giới, chú giải, đồng hồ hay heatmap. Tiêu đề "Across 12 other islands". Hai tỉ lệ thành hai cảnh |
| RC2 | 1:03, 1:19, 1:31 và 2:25 |
| Bằng chứng | Manifest có biểu đồ nhiều đảo trên heatmap bị từ chối ngay khi đọc. `check_world` báo lỗi nếu nhãn thế giới hiện ở đó. COMPUTER SIMULATION có ở mọi khung |
| Kết quả | **Đã sửa.** `test_figures_of_many_islands_never_stand_over_the_data_of_one_world`, `test_the_two_shares_of_trips_are_two_beats`, và một test Playwright |

## P2 và đề xuất của Gemini
| Phát hiện | Cách xử lý | RC2 | Kết quả |
|---|---|---|---|
| P2-1. Lời nói gục khi máu còn 1 | Nguyên nhân: cảnh bắt đầu trước giờ gục. Nay sự kiện gục nằm ngay đầu cảnh | 0:00 | Đã sửa, `test_the_opening_never_shows_health_while_the_words_say_collapse` |
| P2-2. Biểu đồ chấm khó đọc trên điện thoại | 36 chấm thay bằng ba thanh; chữ giải thích tối thiểu 36 px ở 1080p | 1:03 | Đã sửa, đã xem ở 640×360 |
| P2-3. Câu hỏi kết bị lặp; nhãn World B | Nhãn trên hình là "Not tested yet". Nhãn World B **giữ lại** vì cảnh đang chiếu World B; thẻ kết không có nhãn | 2:35 | Sửa một phần, có lý do |
| P2-4. Mốc chương đổi khi có giọng | Sinh từ `cut.json`; việc sinh lại có trong checklist | | Đã làm, phải làm lại sau khi thu |
| 060 xuất hiện đột ngột | Hồi tưởng World A, xem phần dưới | 1:42 | Đã sửa |
| Bỏ thumbnail ONE RULE | Đã bỏ | | Đã sửa |
| UNVERIFIED-1. Hash GitHub khác hash máy | Repo GitHub đặt dự án trong `ProjectGenesis/` nên commit khác hash. Script push so cây thư mục hai bên và chỉ báo thành công khi giống hệt | | Giải thích được |
| UNVERIFIED-2. Reviewer chưa chạy test | Tôi chạy lại toàn bộ cho RC2, xem `RC2_QUALITY_REPORT.md` | | Reviewer độc lập vẫn chưa chạy |
| UNVERIFIED-3. Chưa nghe, chưa xem trên điện thoại | Cần người thật | | **Còn mở** |

## Nhận xét của ChatGPT và chủ dự án
| Yêu cầu | Nguyên nhân ở RC1 | Cách xử lý | RC2 | Kết quả |
|---|---|---|---|---|
| Hook đối lập ngay | Mở bằng ngày và giờ | Hai câu, cắt khớp: 083 gục, rồi 083 khỏe ở cùng ô, cùng giờ | 0:00 đến 0:14 | Đã kiểm, đã xem. Đối lập xuất hiện ở giây 4 |
| Nhãn ngắn | Nhãn mô tả cả luật | NEAREST, STOCK-AWARE, CROWD-AWARE | Mọi cảnh đảo | Đã kiểm |
| Giảm HUD cạnh tranh | HUD giống nhau ở mọi cảnh | Biểu đồ ẩn đồng hồ, nhãn, chú giải; tên cư dân chỉ hiện khi cần | Cả tập | Đã kiểm ở mọi khung hình |
| Cảnh 8 đơn giản, số không hiện sau lời | Mỗi hàng là một đảo | Ba thanh, số hiện đúng chữ được đọc | 1:03 | Đã kiểm |
| Hai nghĩa của số 13 | Hai phạm vi sát nhau | "Across 12 other islands" ở 1:03, "Our original island" ở 2:00 | 1:03 và 2:17 | Đã kiểm |
| Mạch chuyện 060 | Không có cảnh giới thiệu | "That same hour, Resident 060 takes the last water." Sự kiện 82199, cùng suối, cùng giờ | 1:42 đến 1:52 | Đã kiểm. Cảnh dài 9,7 giây thay vì 4 đến 6, vì gồm cả câu về 083 cho người chưa xem EP001 |
| Cây che 060, cảnh tối, nhãn đè nhau | Cây gần máy vẽ đủ đậm; tua nhanh qua ban đêm | Cây che nhân vật mờ đi; ánh sáng ngày cố định | 0:52, 1:52, 2:35 | Đã kiểm nhãn đè ở mọi khung; phần còn lại đã xem |
| Quy tắc thời gian đọc | Chỉ có câu "đứng yên ít nhất 4 giây" | Hướng dẫn trong bốn skill, cảnh báo tự động | | Đã kiểm; bản này không có cảnh báo |
| Câu hỏi kết | Lặp trên hình | Một lần, ghi là chưa thử | 2:43 | `test_the_last_question_is_written_once` |
| Chuẩn bị giọng | | `RC2_TTS_ESTIMATE.md`, `voiceover/README.md` | | Chưa thu |

Câu gợi ý "This time, 083 never collapsed. But 060 did." được giữ ý. Phần "In the original world" thành "In World A", vì người chưa xem EP001 không biết thế giới gốc là gì.
