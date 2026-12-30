# Báo cáo biên tập: Pilot V2, Resident 083
Ngày 2026-12-30. Người viết: AI. Đây là ý kiến và số đo, không phải phê duyệt.

## Kết luận
V2 trả lời được câu hỏi của tiêu đề, còn V1 thì chưa. Kịch bản đủ bằng chứng để xét duyệt. Chưa có giọng đọc, chưa có người xem, chưa có điểm của người.

**Câu trả lời của tập:** 083 gục trên ô suối còn nước vì muốn uống nước đó thì phải thu thập trước, mà cư dân đã gục thì không thu thập được (cảnh 8).

## Mạch truyện
| Cảnh | Vai trò | Hình mới |
|---|---|---|
| 1 | Nghịch lý và câu hỏi | Vùng sáng quanh 083, thanh tồn kho |
| 2 | Luật cố định; 083 bắt đầu tìm nước với 34 máu | Biểu đồ máu |
| 3 | Suối 5 bước có 2 đơn vị, suối 9 bước có 14; luật chọn suối gần; có người lấy trước | Heatmap, bảng so hai suối, vết đường đi |
| 4–5 | Bốn suối nữa, đều cạn trước khi 083 lấy được | Vết đường đi, thanh tồn kho |
| 6 | Khát làm mất máu; gục thì không đi, không thu thập | Biểu đồ máu và khát |
| 7 | Được cho nước, đứng dậy, gục, lại đứng dậy | |
| 8 | Quay lại hình mở đầu và trả lời | Vùng sáng, thanh tồn kho |
| 9 | Vì sao món quà sau không đủ | Biểu đồ ba chỉ số |
| 10 | 083 không phải ngoại lệ | Bản đồ các lần gục, bảng số |
| 11 | Nước còn lại và câu hỏi cho tập sau | Heatmap toàn đảo, nhãn UNTESTED QUESTION |

11 cảnh, 31 câu, 116,1 giây theo nhịp ước tính 145 từ mỗi phút. Đọc chậm 130 từ mỗi phút thì khoảng 128 giây, vượt giới hạn 120 giây; cần đo lại khi có giọng thật.

## Các con số
| Số | Nghĩa | Thời điểm |
|---|---|---|
| 54 | số **lần** máu về 0, không phải số người | cả run, lần cuối ở ngày 30 |
| 51 | số cư dân khác nhau trong 54 lần đó (083 gục ba lần, 014 hai lần) | cả run |
| 18 | số lần ô bên dưới có thức ăn hoặc nước **ngay lúc gục** | tại từng sự kiện gục |
| 32 | số lần ô đó có thức ăn hoặc nước ở **ít nhất một giờ** khi cư dân còn nằm; gồm 18 lần trên và 14 lần chỉ có sau | từ lúc gục tới khi đứng dậy hoặc hết run |
| 5.613 | nước trên 436 ô suối, không gồm 111 đơn vị đang được mang | sau tick 720 |
| 217 | ô suối có đúng 20 trên 20 đơn vị; 75 ô bằng 0 | sau tick 720 |

**Đổi so với bản đề xuất:** 32 được thay bằng 18. Câu cũ "at some point" đúng nhưng người nghe dễ hiểu là có sẵn lúc gục.

## Quan sát và nguyên nhân
- **Chứng minh được từ luật:** khát từ 90 làm mất máu; gục thì không đi, không thu thập; luật chọn suối gần nhất còn nước, không xét lượng; 083 đổi đích vì suối cũ đã cạn.
- **Chỉ quan sát thấy:** nhiều cư dân cùng tới một suối; 083 không kịp ở năm suối rồi gục; 18 lần gục trên ô có thức ăn hoặc nước.
- **Chưa thử nghiệm:** chọn suối nhiều nước hơn có giúp không; luật hiện tại có làm tăng số lần gục không. Kịch bản chỉ đặt câu hỏi.

## Rà nghĩa từng câu
31 câu tiếng Anh và tiếng Việt được đọc lại với sự kiện gốc: 29 câu có bằng chứng, 2 câu là câu hỏi. Lý do và giới hạn của từng câu nằm trong pilot_v2_evidence.json. Bốn điểm người duyệt nên biết:
1. Ở quyết định đầu tiên có **hai** suối cùng cách 5 bước: suối 083 chọn (2 đơn vị) và một suối 1 đơn vị. Nhãn "Nearest" vẫn đúng nhưng không phải duy nhất.
2. "Two others head there too": 051 đi từ trước, 035 chỉ bắt đầu ở đúng giờ suối cạn.
3. "Recovers" nghĩa là máu trên 0, không phải khỏe hẳn.
4. Trong lúc tìm nước, 083 dùng ba giờ để ăn hoặc nghỉ. Kịch bản bỏ qua; chưa biết các giờ đó có làm thay đổi kết quả không.

## Điểm Gate V2
Chỉ ba tiêu chí được AI chấm, vì chúng đối chiếu được với kịch bản và khung hình: giá trị biên tập 12/15, hình ảnh 12/15, nhất quán series 4/5. Câu chuyện, nguyên bản, giọng và âm thanh, giữ chân khán giả: **không chấm**.

## Nguyên bản
EP001 vẫn là tập đầu, nên không có tập nào để so và cần người quyết định. So với bản V1 của chính nó, kết quả là REVIEW_REQUIRED; số đo nằm trong originality_report.json. Ngưỡng không đổi. Ba loại chứng minh mới được đặt tên để bộ so nhận ra; chúng làm thứ tự sự kiện khác đi một chút nhưng không đổi kết quả.

## Còn thiếu
- Giọng đọc, và ghi chú âm thanh từng cảnh trong storyboard: preview chỉ có một nền sóng gió.
- Thanh tồn kho hơi nhỏ khi xem trên điện thoại.
- Bản đồ các lần gục khá dày ở phía đông bắc.
- Người chưa biết dự án chưa xem thử. Đây là cách duy nhất để biết họ có hiểu hay không.

## Kiểm tra kỹ thuật
Preview: 3.483 khung, 1920×1080, 116,1 giây, có nền sóng gió, không lời. Bảy trong chín mục của cổng kỹ thuật PASS, trong đó hai lượt dựng giống hệt nhau; hai mục về giọng đọc BLOCKED; không mục nào FAIL.
Lượt dựng đầu tiên FAIL ở mục dựng lại (logs/first_render_failed.txt): cỡ nhãn tên và thứ tự hai nhân vật chồng nhau phụ thuộc vào khung vẽ trước. Đã sửa. Nếu dựng lại V1 bằng mã mới, nhãn tên ở cảnh toàn đảo có thể to hơn một chút; video V1 đã lưu không đổi.
