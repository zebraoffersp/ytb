# Phân vai

Vai trò chỉ mô tả việc đã xảy ra trong run, không phải tính cách hay động cơ. Ngoại hình và giọng nói không có trong dữ liệu.

| NPC | Vai trò | Ghi chú | Bằng chứng | Cuối run |
| --- | --- | --- | --- | --- |
| npc-083 | Tâm điểm | Mọi cảnh. | tick 461, seq 76856: npc-083 MOVE [54, 16] → [54, 15], mục tiêu water tại (52,13)<br>tick 480, seq 78810: npc-083: máu 1 → 0, đói 66, khát 100<br>tick 487, seq 80574: npc-083 REST; máu 4, đói 24, khát 60<br>tick 503, seq 82140: npc-083: máu 1 → 0, đói 88, khát 95<br>tick 720, seq 109720: npc-083 REST; máu 0, đói 100, khát 100 | máu 0 |
| npc-030 | Người lấy phần cuối của suối thứ tư, rồi tặng nước | Hai việc cách nhau 12 giờ. Dữ liệu không cho biết lý do, nên lời kể chỉ nêu cả hai sự kiện. | tick 473, seq 78150: npc-030 GATHER water tại (54,21); ô còn 0<br>tick 485, seq 80312: npc-030 GIFT 1 water cho npc-083 | máu 100 |
| npc-097 | Người lấy phần cuối của suối thứ năm và của hai suối khác mà 083 đang đi tới | Không có chủ đích nào được ghi nhận; đây là cạnh tranh tài nguyên. | tick 477, seq 78523: npc-097 GATHER water tại (54,22); ô còn 0<br>tick 489, seq 80692: npc-097 GATHER water tại (54,21); ô còn 0<br>tick 497, seq 81511: npc-097 GATHER water tại (55,18); ô còn 0 | máu 38 |
| npc-060 | Người lấy phần cuối của suối thứ ba và của ô suối nơi 083 gục | Như trên. | tick 469, seq 77762: npc-060 GATHER water tại (50,19); ô còn 0<br>tick 503, seq 82199: npc-060 GATHER water tại (53,16); ô còn 0 | máu 87 |
| npc-086 | Người tặng nước lần hai | Lấy nước từ chính ô suối nơi 083 nằm, một giờ sau tặng 1 đơn vị. | tick 632, seq 99154: npc-086 GATHER water tại (53,16); ô còn 0<br>tick 633, seq 99256: npc-086 GIFT 1 water cho npc-083 | máu 100 |

## Xuất hiện không nêu tên
| NPC | Vai trò | Bằng chứng |
| --- | --- | --- |
| npc-051 | Lấy cạn suối đầu tiên; lời kể không nêu tên | tick 463, seq 77134: npc-051 GATHER water tại (52,13); ô còn 0 |
| npc-063 | Lấy cạn suối thứ hai; lời kể không nêu tên | tick 465, seq 77352: npc-063 GATHER water tại (50,11); ô còn 0 |
| npc-035 | Đi tới cùng suối đầu tiên; lời kể không nêu tên | tick 463, seq 77118: npc-035 MOVE [53, 16] → [53, 15], mục tiêu water tại (52,13) |

## Có trong nhóm nhân vật VS1 nhưng không dùng
| NPC | Lý do |
| --- | --- |
| npc-057 | Có trong nhóm nhân vật VS1 vì một lần tranh thức ăn ở tick 313, trước câu chuyện này 148 giờ. |
| npc-075 | Có trong nhóm nhân vật VS1 vì trò chuyện ở tick 77 đến 83; không liên quan tới chuỗi sự kiện này. |
