# VS4.4: nhiều thế giới trong một tập
Bước 1 của ADR 0015. Trạng thái: đã làm, **chờ người dùng duyệt**. Chi phí 0 USD; không chạy simulation mới, không gọi Cloud AI hay ElevenLabs, không sửa engine.

## Đã làm
| Yêu cầu | Ở đâu |
|---|---|
| Manifest nhiều run (v2), v1 giữ nguyên | `backend/episode/manifest.py`, `spec/episode/episode_manifest_v2.schema.json` |
| World Registry: mỗi thế giới được so với database của nó | `backend/episode/registry.py` |
| Bằng chứng liên run, số tổng hợp tính lại từ từng dòng | `backend/story/worlds.py` |
| Chuyển cảnh, camera, HUD và kiểm tra riêng cho từng thế giới | `backend/cinema/cut.py`, `backend/cinema/verify.py`, `backend/cinema/gate.py`, `backend/cinema/produce.py`, `frontend/src/cinema/stage.ts`, `frontend/src/cinema/hud.ts` |

Pipeline chung không chứa tên tập, cư dân hay chính sách nào; một test tìm các chuỗi đó. Dữ liệu của bản thử nằm trong `backend/tests/fixtures/episodes/test002_three_worlds.json`.

## Bản thử kỹ thuật (TEST002)
29,2 giây, A → B → C → A, không có giọng đọc. File ở `artifacts/vs4/test002-exact/preview_silent.mp4` (không nằm trong Git vì là video). Ảnh trích, phụ đề, bản đồ bằng chứng và kết quả gate ở `artifacts/evidence/VS4.4/preview/`.

| Cảnh | Thế giới | Nội dung | Phạm vi |
|---|---|---|---|
| 1 | A | Ba thế giới cùng trạng thái đầu; 083 đi tới suối gần nhất | ba run, một run |
| 2 | B | Giờ 50, cùng ô và cùng nhu cầu, 083 chọn suối khác với A | hai run |
| 3 | C | Ít người gục hơn ở 12 trên 12 đảo khác, median ít hơn 32 người | 12 seed |
| 4 | A | 083 gục 3 lần trong A, 0 lần trong B | hai run |

Render chính xác hai lượt: 877 khung hình có mã ảnh giống hệt. Bảy trong chín kiểm tra PASS. Hai kiểm tra còn lại, âm thanh và khớp phụ đề, là BLOCKED vì không có giọng đọc.

## Kiểm tra
| Trường hợp bắt buộc | Kết quả |
|---|---|
| Sai run ID, seed, chính sách, phiên bản, checksum, hash, khoảng tick | bị từ chối |
| Sai tick của sự kiện; bằng chứng của thế giới khác | bị từ chối |
| Số tổng hợp sai, thiếu cặp seed, dòng thừa, luật khác | bị từ chối |
| Trộn một thế giới với 12 seed, thiếu tên thế giới, nói nguyên nhân hoặc nói khái quát | bị từ chối |
| Giá trị còn sót của thế giới trước: 14 kiểu hỏng trên khung hình | đều bị phát hiện |
| Một run như trước | kịch bản EP001 và cut trùng từng byte |
| EP001 dựng lại ở chế độ chính xác | 0 trên 3.367 khung hình khác; âm thanh đã giải mã, phụ đề và **file video cuối cùng trùng từng byte** với bản đã khóa. Một file phụ, `ambience_ducked.wav`, khác ở phần đuôi: 5386240 và 5386560 mẫu, giống nhau trong 112.21 giây đầu. Đây là lỗi P1 đã biết |
| EP001 và 38 run của EP002 | 772 và 149 checksum không đổi; archive và 38 database khớp commit đã khóa |
| Toàn bộ test | backend 664/664, chạy theo bốn phần (hai test tài liệu ban đầu hỏng vì chưa có báo cáo này, chạy lại đã qua); Playwright 12/12 |

Log ở `artifacts/evidence/VS4.4/logs/`.

## Giới hạn
- **Editorial Gate chưa nhận tập nhiều thế giới.** Brief chỉ ghi được một run, `series.json` chỉ có thế giới chính. Một tập như vậy hiện bị từ chối; cần làm trước khi EP002 qua gate.
- Từ cấm về nguyên nhân và khái quát là danh sách mẫu. Người duyệt vẫn phải đọc câu chữ. Nhãn chính sách ("nearest spring") cũng do người viết, máy không chứng minh được.
- Đồng hồ ghi "Day 3, Hour 1" trong khi câu nói "hour fifty". Cả hai đúng, nhưng người xem có thể thấy lệch. Nên chọn một cách nói khi viết EP002.
- Phụ đề có thể ngắt dòng giữa "World" và "A".
- Các thế giới trong một tập phải cùng kích thước, cư dân và độ dài.
- Manifest v2 cho tối đa 12 cảnh. Tập trên 120 giây phải ghi tin nhắn duyệt của người dùng.
- Lỗi P1 của `ambience_ducked.wav` vẫn mở, phải sửa trước VS4.6.
