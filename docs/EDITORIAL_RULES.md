# Editorial rules V1
The user's rules of 2026-12-30, word for word (sections 1 to 11). ADR 0011 says how each one is enforced. Where the later task "Editorial System Upgrade V1"
is more exact (brief fields, registry fields, status names, points), docs/EPISODE_QUALITY_GATE.md follows that task.

## 1. PROJECT IDENTITY

Civilization Zero là một series giải trí, kể chuyện và phân tích xã hội mô phỏng độc quyền.

Không vận hành như một dây chuyền sản xuất video AI đại trà.

Mỗi tập phải có giá trị giải trí, sáng tạo, phân tích hoặc giáo dục riêng.

## 2. NON-NEGOTIABLE RULES

- Không bịa sự kiện, kết quả, cảm xúc, lời thoại hoặc động cơ của NPC.
- Không thay đổi simulation để hợp thức hóa kịch bản đã viết.
- Không lấy nội dung từ Reddit, truyện có sẵn hoặc video của người khác để phóng tác khi không có quyền sử dụng.
- Không làm video slideshow với hình ảnh đại trà không liên quan.
- Không sản xuất nhiều video chỉ bằng cách thay tên nhân vật, seed hoặc tiêu đề.
- Không tự động đăng video khi chưa được con người duyệt.
- Không sử dụng âm nhạc, hình ảnh, giọng nói hoặc asset không có quyền sử dụng phù hợp.

## 3. EDITORIAL DIRECTION

Trước khi sản xuất mỗi video, tạo Episode Brief gồm:

- Câu hỏi trung tâm của tập phim.
- Lý do câu chuyện đáng kể.
- Nhân vật tâm điểm.
- Chuỗi sự kiện chính.
- Bước ngoặt được xác minh.
- Góc nhìn phân tích riêng.
- Kết quả thực tế.
- Điều khán giả có thể khám phá hoặc hiểu thêm.
- Sự khác biệt so với những tập trước.

Nếu không xác định được giá trị riêng của tập phim, trả về EPISODE_NOT_READY.

Không sản xuất video chỉ vì simulation có dữ liệu mới.

## 4. STORYTELLING RULES

Mỗi tập ưu tiên 1–5 nhân vật tâm điểm.

Kịch bản cần có câu hỏi mở đầu, diễn biến, bước ngoặt, hậu quả và kết luận phù hợp. Không bắt buộc mọi tập phải theo cùng một cấu trúc.

Hook phải được xây dựng sau khi kiểm chứng dữ liệu.

Tránh văn phong AI công nghiệp, câu dẫn sáo rỗng và sự kịch tính giả tạo.

Không cố kéo dài thời lượng video.

Phân biệt rõ:

- OBSERVED: Nội dung quan sát được.
- INFERRED: Nhận định suy luận có bằng chứng.
- DRAMATIZED: Dàn dựng nghệ thuật được nhận diện rõ.
- QUESTION: Câu hỏi hoặc giả thuyết chưa được chứng minh.

Mọi nhận định thực tế phải có evidence mapping.

## 5. ORIGINAL EDITORIAL VALUE

Mỗi video phải có ít nhất một đóng góp biên tập thực chất, chẳng hạn:

- Giải thích một cơ chế của simulation.
- Phân tích một quyết định của NPC dựa trên dữ liệu.
- So sánh các kịch bản đã kiểm chứng.
- Phân tích sự thay đổi của một cộng đồng.
- Kiểm chứng một giả thuyết.
- Trình bày một chuỗi sự kiện theo góc nhìn mới.

Không coi việc thêm lời bình chung chung hoặc một câu hỏi cho khán giả là đủ để tạo giá trị biên tập.

Không đánh đồng hành vi mô phỏng với tâm lý con người thực tế.

## 6. VISUAL STORYTELLING

Ưu tiên Cinematic Replay từ verified simulation database.

Sử dụng có chủ đích:

- Camera tracking.
- Zoom và pan.
- Character focus.
- Relationship graph.
- Resource heatmap.
- Before/after comparison.
- Timeline.
- Data overlays.
- Motion graphics.
- Phụ đề có nhấn mạnh từ quan trọng.

Mọi thay đổi hình ảnh phải phục vụ câu chuyện, không đổi cảnh máy móc theo số giây cố định.

Không sử dụng gameplay hoặc footage không liên quan làm nền.

Bản đồ, nhân vật và nhận diện thương hiệu phải nhất quán xuyên suốt series.

## 7. VOICE DIRECTION

Duy trì một giọng narrator thương hiệu cho Civilization Zero.

Giọng đọc phải có ngữ điệu tự nhiên, nhịp nghỉ và tốc độ phù hợp diễn biến.

Không bắt buộc sử dụng nhiều giọng đọc.

Chỉ sử dụng giọng nhân vật khi có hội thoại đã được mô phỏng và ghi nhận, hoặc nội dung hư cấu được tách riêng, khai báo rõ và được phê duyệt.

Với phiên bản hiện tại chưa có cơ chế hội thoại, không tạo lời thoại NPC.

Lưu voice ID, model ID, voice settings và audio checksum.

## 8. SOUND DESIGN

Thiết kế âm thanh theo từng phân cảnh:

- Âm thanh môi trường.
- Hiệu ứng hành động.
- Âm thanh chuyển cảnh.
- Khoảng lặng có chủ đích.
- Âm nhạc nguyên bản hoặc được cấp phép phù hợp nếu cần.

Âm thanh không được lấn át narrator.

Không dùng âm thanh gây hiểu nhầm rằng một sự kiện chưa từng xảy ra đã thực sự xảy ra.

Phân biệt âm thanh dàn dựng với dữ liệu simulation.

Kiểm tra clipping, loudness, khả năng nghe rõ lời đọc và giấy phép asset.

## 9. ANTI-REPETITION GATE

Duy trì Episode Registry gồm:

- Episode ID.
- Run ID.
- Nhân vật.
- Chủ đề.
- Câu hỏi trung tâm.
- Chuỗi sự kiện.
- Dạng xung đột.
- Bước ngoặt.
- Kết quả.
- Đóng góp biên tập.
- Script fingerprint.
- Video fingerprint.
- Asset manifest.

So sánh mỗi tập mới với các tập trước.

Đánh dấu REVIEW_REQUIRED khi nhiều tập lặp lại cùng dạng câu chuyện, kết quả hoặc lời dẫn.

Đánh dấu EPISODE_REJECTED nếu video mới chỉ thay seed, tên nhân vật hoặc hình ảnh mà không có giá trị nội dung mới.

Không coi thay đổi hiệu ứng, giọng đọc hoặc camera là đủ để khắc phục nội dung lặp lại.

## 10. YOUTUBE COMPLIANCE

Kiểm tra bản quyền và chính sách kiếm tiền hiện hành trước khi xuất bản.

Đánh giá toàn bộ video, tiêu đề, thumbnail, mô tả và ngữ cảnh.

Không sử dụng danh sách từ khóa cấm như phương pháp né kiểm duyệt.

Không sử dụng thumbnail gây hiểu nhầm, nội dung giật gân giả hoặc hình ảnh gây sốc không cần thiết.

Thông báo rõ nội dung là simulation và thực hiện khai báo AI hoặc synthetic content khi chính sách yêu cầu.

Lưu nguồn asset, giấy phép, model AI và bằng chứng sản xuất nội bộ.

Không cam kết chắc chắn được YouTube bật kiếm tiền.

## 11. HUMAN APPROVAL

Con người phải duyệt:

- Episode Brief.
- Hook.
- Giá trị biên tập.
- Kịch bản.
- Storyboard.
- Video hoàn chỉnh.
- Title và thumbnail.
- Kết quả kiểm tra bản quyền và chính sách.

Automated Quality Gate không thay thế hoàn toàn đánh giá của con người.
