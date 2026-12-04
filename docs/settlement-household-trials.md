# Sinh kế phàm nhân và công trường tông môn · 2.8.2

Dùng cùng địa hình, quần thể đầu và seed với bản A tại d689279. Mỗi cặp đều bật hệ tài nguyên, Thiên Đạo đứng ngoài, làng tốn 6 gỗ + 2 đá, chính điện tốn 10 gỗ + 8 đá. Mốc “dựng được” là lần đầu có sự kiện hoàn thành. Một người còn sống cuối lượt có thể là người cuối cùng. Khi xét độ bền còn cần đọc dân số theo thời gian và số làng đang hoạt động.

## Các hướng đã thử

1. **Gia đình tự góp lương.** Hai người trưởng thành ở cạnh nhau có thể góp đủ lương cho trẻ và giữ lại ít nhất bốn bữa mỗi người. Kho đủ dự trữ vẫn có thể nuôi con theo luật cũ. Trong bốn seed chẩn đoán, hai seed còn dân sau 500 lượt.
2. **Giữ cam kết công trường.** Người đã nhận công trường tông môn tiếp tục việc đó khi đi xa. Hàng đang được chở tới giúp giữ nền. Chỉ số còn dân vẫn là 2/4, cùng ba seed dựng được chính điện, nhưng ở 3407 chính điện sớm hơn 48 lượt. Giữ luật này để công việc đang thực hiện có điểm đến nhất quán.
3. **Canh tác quanh ruộng.** Cho dùng đất bằng, có dưỡng chất, còn trống trong phạm vi ba ô tính theo khoảng cách Manhattan từ ruộng. Người phải tới tận nơi; thu hoạch vẫn rút dưỡng chất khỏi đất thật, có thể chở vào kho hoặc ăn ngay khi thiếu bữa. Cả bốn seed chẩn đoán còn dân. Trên tám seed mới còn dân ở 7/8 và lập tông môn ở 8/8. Ở 3551 và 3552 dân vẫn hết trước mốc 1.000.
4. **Đi gặp người trong tầm nhìn.** Khi cả hai có dự trữ và không vướng chăm con, một người đi tới người kia nếu đủ lương cho đường đi. Trên bốn seed dài 3551, 3552, 3561, 3562, số dân cuối lần lượt là 5, 0, 0, 1.
5. **Thức tỉnh theo hoàn cảnh.** Trong preset tài nguyên, điều kiện xét thức tỉnh là đã trưởng thành, có ít nhất bốn bữa và đã hết thời gian chăm con. Dùng xác suất thức tỉnh cũ khi đủ điều kiện. Bốn seed dài trên còn 11, 1, 35 và 15 phàm nhân; cả bốn đều có tu sĩ và dựng được chính điện. Seed 3552 còn một người và hết làng hoạt động, vẫn là một kết cục mong manh.

## Tái lập

Dùng cùng lệnh ở hai phiên bản với các danh sách seed 3401–3408, 3511–3518 (500 lượt), 3551, 3552, 3561, 3562 và 3601, 3602 (1.000 lượt). Ví dụ:

    python -m scripts.audit_settlement_resources --seeds 3601 3602 --ticks 1000 --output runs/settlement-check.json

Chọn các dòng enabled=true cho A lẫn B. Đối soát mỗi lượt của bản B kiểm tra tổng linh khí, cân đối gỗ/đá đã lấy, lương đã thu/đã tiêu/tồn, đá nguyên khai và cây mọc trên nền dành cho công trình. Tệp [kết quả theo seed](settlement-household-runs.json) ghi số phàm nhân mỗi 100 lượt, lượt xây đầu và với phép đo bằng sổ kho còn có số làng/tông môn hoạt động ở cuối lượt. Các seed dùng lựa chọn luật và hai seed cuối để kiểm tra độc lập được ghi riêng.

## Bản giữ lại

| Bộ seed | Mốc | Seed còn dân A → B | Seed từng hoàn thành chính điện A → B |
|---|---:|---:|---:|
| 3401–3408 | 500 | 2 → 8 / 8 | 6 → 8 / 8 |
| 3511–3518 | 500 | 1 → 8 / 8 | 5 → 7 / 8 |
| 3551–3552, 3561–3562 | 1.000 | 0 → 4 / 4 | 2 → 4 / 4 |
| 3601–3602, xác nhận cuối | 1.000 | 0 → 2 / 2 | 2 → 2 / 2 |

Còn làng hoạt động ở 5/6 seed dài. Hai seed xác nhận cuối còn 38 và 35 người, 6 và 2 làng hoạt động. 3517 dựng tông môn được ở bản A nhưng chưa dựng ở bản B trong 500 lượt. Giữ bản B cho preset tài nguyên POC. Giá xây và xác suất thức tỉnh khi đủ điều kiện như bản A. Hai seed xác nhận cuối là mẫu nhỏ, chưa đo cân bằng dưới tác động chủ động của Thiên Đạo hoặc vượt mốc 1.000.
