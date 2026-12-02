# Thung lũng trước lượt train Thiên Đạo

Preset `configs/valley-ppo-v1.json` tạo bản đồ 88 × 52 mới từ seed khi reset. Bản xem trực tiếp và môi trường PPO dùng chung hàm dựng thế giới. Bản xem chạy với hành động Thiên Đạo là `none`.

## Vì sao sói đói khi hươu ở ngay bên cạnh?

Ở seed 842106, có 167 bước đuổi đưa sói vào tầm đánh. Theo thứ tự xử lý cũ, hươu được chạy trước khi sói ra đòn tiếp theo. Trong 100 lượt, sói không hạ được con nào. Cho phép ra đòn khi vừa tiếp cận đưa số lần hạ lên 48 trong cùng điều kiện.

Đối chiếu tiếp theo chạy 500 lượt trên hai seed khác. Ba chế độ đều dùng hành vi dân cư cũ. Mỗi ô ghi theo thứ tự **luật cũ / đánh khi áp sát và bầy đàn / thêm GOAP**. Số lần hạ tính suốt 500 lượt, quần thể tính ở cuối lượt.

| Seed | Sói hạ mồi | Sói còn sống | Hươu còn sống | Sói chết đói trong cả lượt |
|---|---:|---:|---:|---:|
| 30126 | 3 / 330 / 313 | 2 / 41 / 35 | 367 / 652 / 545 | 161 / 147 / 140 |
| 60231 | 2 / 402 / 288 | 1 / 39 / 26 | 448 / 734 / 808 | 149 / 177 / 131 |

Sói săn được và duy trì qua nhiều thế hệ. GOAP tạo được cách tiếp cận khác nhau cho hai con sói cùng nhắm một con mồi, và giúp hươu cân nhắc đường thoát về phía đàn. Trong hai seed, thêm GOAP làm giảm số lần hạ mồi so với đánh khi áp sát và bầy đàn. Cả hai bản mới đều còn nhiều hươu hơn bản cũ ở cuối kỳ. Tổng linh khí giữ nguyên trong cả sáu lượt. Dùng `scripts/check_idle_wildlife.py` để chạy lại.

## Quyết định của từng cá thể

Utility chọn nhu cầu hiện tại. Khi có nhiều cách thực hiện, các hành động GOAP mô tả điều kiện, chi phí và kết quả dự kiến. Core kiểm tra lại mục tiêu và thực hiện đúng bước trên bản đồ. Cách làm tham khảo bài *Three States and a Plan* của Jeff Orkin. Các tình huống nghi binh, sơ tán và hộ tống nằm trong phần thiết kế thử sau của workbook. [Bài trình bày tại GDC](https://gdcvault.com/play/1013459/Three-States-and-a-Plan)

## Hình ảnh nhập định

Khi vào trạng thái tu luyện, ba biến thể tu sĩ có bốn hình hạ người xuống ngồi xếp bằng, rồi tám hình giữ tư thế và tụ khí, đủ bốn hướng. Đã kiểm tra trong Summer cả ba biến thể khi mới nhập định và khi tiếp tục ngồi. [Hoạt ảnh phóng đại](art/valley-meditation.gif) · [Ảnh trong scene kiểm tra](art/summer-valley-meditation.jpg)

## Thời gian vẽ trong Summer

GTX 1650 Ti, tắt VSync, cùng góc nhìn ở seed 842106, 60 khung đo cho mỗi trường hợp. Với cảnh đông ở lượt 99, trung vị hạ từ 326,02 xuống 2,40 ms, p95 từ 338,46 xuống 3,19 ms. Ở cảnh thưa ban đầu, trung vị từ 47,64 xuống 2,48 ms. Phép đo này giữ nguyên trạng thái trò chơi để đo riêng chi phí vẽ.

Khi chạy trực tiếp từ lượt 2 tới 70, 8.539 khung cho trung vị 3,62 ms và p95 6,63 ms. Riêng các khung chuyển sang trạng thái mới có p95 32,32 ms và có một khung vượt 50 ms trong lượt đo. Vì thế đôi khi vẫn thấy khựng lúc nhận trạng thái mới. [Toàn cảnh thế giới](art/summer-living-valley.jpg)

## Kiểm tra đường train

Ba thung lũng bật toàn bộ luật mới đã chạy đủ 500 lượt mỗi seed, với Thiên Đạo đứng yên. Trong vòng đầu, hai seed 527341 và 592403 chỉ còn lần lượt 1 và 0 phàm nhân, đều mất hết làng. Hai tình huống kiểm thử cho thấy dân đói bỏ qua ruộng trống dù có thể đi tới và dân đủ no bỏ qua đường đến làng có người để lập hộ. Sau khi thêm lựa chọn trở về làng có tính rủi ro quãng đường, chạy lại cùng hai seed và thêm một seed giữ riêng:

| Seed | Phàm nhân / làng | Tu sĩ / tông môn | Hươu / sói | Tập kích tông môn | Đốt làng | Đoạt khí |
|---|---:|---:|---:|---:|---:|---:|
| 527341 | 14 / 4 | 11 / 3 | 554 / 23 | 12 | 3 | 15 |
| 592403 | 9 / 3 | 23 / 7 | 627 / 21 | 4 | 2 | 8 |
| 431182 | 2 / 1 | 17 / 5 | 527 / 21 | 2 | 1 | 5 |

Bảng ghi số cá thể và công trình ở cuối kỳ, số sự kiện cộng dồn qua 500 lượt. Seed 527341 đi từ 7 dân / 1 làng ở lượt 300 lên 14 / 4 ở lượt 500, có 1 lần sửa làng và 4 lần sửa tông môn. Seed giữ riêng 431182 còn 2 dân, cho một tình huống thiếu người nghiêm trọng để đánh giá can thiệp. Cả 1.500 lượt đều giữ tổng linh khí và không có tác động của Thiên Đạo. Trong 26 ca chết đói của seed 527341 qua 290 lượt, 10 người đang chở lương công. Luật hiện tại dành lương đó cho kho làng. Có thể đối chiếu tác động của quyền hỗ trợ làng trong những tình huống này. Chạy lại bằng `python scripts/audit_civilization.py --goap --full-ecosystem --seeds 527341 592403 431182 --ticks 500`.

MaskablePPO trên CPU, seed 41391, chạy 8 quyết định, lưu checkpoint, nạp lại và chạy tiếp tới 16. Quan sát có 32 lớp × 52 × 88 ô, chia 40 vùng tác động và 761 lựa chọn kể cả đứng yên. Mỗi quyết định chạy 5 lượt core.

Trên hai seed giữ riêng 193621 và 380547, checkpoint thực hiện 12/12 quyết định hợp lệ, quan sát nằm trong miền đã khai báo, reward hữu hạn và tổng linh khí giữ nguyên. Cả 12 đều là sửa blueprint khi lấy hành động có xác suất cao nhất. Pilot xác nhận đường train và nạp lại checkpoint hoạt động. Chất lượng điều hòa và sự đa dạng quyền năng cần đo sau một lượt train dài, so với chính sách đứng yên và heuristic trên cùng seed.

Một thử nghiệm tách riêng trên seed 22451 khởi tạo thung lũng với 0 phàm nhân. Quyền tạo phàm nhân xuất hiện trong mặt nạ hành động, tạo được 3 người sau một quyết định. Tổng linh khí trước và sau đều bằng 1.017.714.
