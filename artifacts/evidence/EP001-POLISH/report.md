# EP001: báo cáo hoàn thiện hình ảnh
Video: `artifacts/vs3/ep001-v2-polish/EP001_final.mp4` (không trong Git), 112,2 giây, 1920x1080, 30 fps.
SHA-256: 0f3f4f447efea033556c90930e7ce2d71f3b961b28bfb89ad9a51625d5611029. Chưa đăng ở đâu.
Bản trước giữ nguyên ở `artifacts/vs3/ep001-v2-final/`, SHA-256 824218d8….

| Yêu cầu | Đã làm |
|---|---|
| Nghịch lý trong 5 giây đầu | Từ khung hình đầu tiên chỉ có hai nhãn lớn: "083 health: 0" (đỏ) và "Spring water: 1" (xanh) |
| Nhãn COMPUTER SIMULATION trùng | Bỏ nhãn thứ hai ở cảnh 1; nhãn cố định vẫn có ở mọi khung hình |
| Nhãn NPC chồng nhau | Nhãn tự tách ra. Kiểm tra mới: 0 trên 3.367 khung hình có hai khối chữ đè nhau |
| Bớt cảm giác dashboard | Mỗi cảnh chỉ hiện khối cần thiết; NPC phụ chỉ có tên khi được nhắc tới |
| Số liệu khớp phụ đề | 16 mốc gắn vào đúng từ được đọc. Bản cũ lệch từ 1,0 giây sớm tới 3,5 giây trễ |
| Nhận diện cuối video | 2,8 giây: biểu tượng, CIVILIZATION ZERO, "True stories from a simulated island" |
| Điện thoại | Phụ đề, nhãn chính và số lớn đọc được ở cỡ 390x219 (xem dọc). Trục biểu đồ và mốc ngày chỉ cao 5 tới 7 px, không đọc được khi xem dọc; đọc được khi xoay ngang. Chỉ thử bằng ảnh thu nhỏ, chưa thử trên máy thật |
| Giữ audio | Giọng đọc giống hệt từng mẫu; không gọi TTS. Tiếng sự kiện dời theo hình |

## Kiểm tra
Chín kiểm tra kỹ thuật PASS, gồm hai lượt dựng giống hệt. 371 test backend, 11 test trình duyệt PASS. 55 khung hình của bản trước vẽ lại bằng mã mới: giống hệt.
Gate V2 vẫn BLOCKED vì cần người: nguyên bản, ba mục chính sách, duyệt video và quyền.
Kịch bản, thumbnail, database, engine: không đổi.

## Chờ người dùng
Nghe và xem video; duyệt dòng chữ cuối phim; các mục BLOCKED ở trên.
