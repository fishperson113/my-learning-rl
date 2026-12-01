# Changelog Mô phỏng Thiên Đạo

Workbook lưu bảng tổng hợp các lượt thử. Báo cáo thô và checkpoint được lưu cục bộ trong `results/`, `data/` và `checkpoints/`.

## 2026-12-02 — Playtest core 1.4.0 trước khi train lại Thiên Đạo

- **Mục tiêu.** Một quyết định phù hợp phải có cơ hội cải thiện hệ sinh thái trên cùng trạng thái và ngân sách can thiệp. Dùng policy luật tay làm mốc để đánh giá policy học sau này.
- **Core đem đi playtest.** Utility AI 1.4.0 dùng quan sát cục bộ và tính cách theo cá thể. Thú săn mồi có thể săn thú ăn cỏ, người phàm và tu sĩ. Tu sĩ cần đủ linh khí và tiến độ tu luyện để đột phá. Chỉ Dẫn cộng điểm cho phương án đi theo hướng Thiên Đạo chỉ định, áp dụng trên một cá thể. [Hợp đồng core](docs/core-contract.md#utility-ai-và-chỉ-dẫn-140)
- **Mốc CPU local.** Qua 12 seed và 400 tick mỗi lượt, Idle có thú săn mồi trung bình 60 tick. Kiến tạo gần mồi đạt 308 tick và còn thú săn mồi ở 11/12 lượt cuối. Kiến tạo kèm Chỉ Dẫn đạt 306 tick với cách dùng đã thử. Kiến tạo đơn thuần dùng gần 15 hành động mỗi lượt. Playtest CPU (`results/utility-ecology-local.json`)
- **Đối chứng thả một đàn.** Mỗi cặp dùng cùng snapshot và trạng thái RNG, thả cùng ba con và rút cùng lượng linh khí. Vùng gần có trung vị tối đa một bước đường khô tới vị trí có thể đánh mồi. Ở vùng xa, cả ba con cách vị trí đánh mồi 4–8 bước. Sau khi thả, Thiên Đạo để yên 50 tick. [Script playtest](scripts/check_utility_ecology.py)
- **Seed kiểm tra 1420–1435.** Cấu hình ứng viên đầu dùng 12 linh khí lúc sinh, hấp thụ 100% phần linh khí còn lại của mồi và phí cường hóa 2. Mỗi lượt rút 48 linh khí. Tìm được 14 cặp hợp lệ, hai seed 1421 và 1424 thiếu cặp. Tại tick 30, thả gần còn cá thể gốc ở 12/14 cặp, thả xa 0/14. Tới tick 50, thả gần còn 5/14, thả xa 0/14. Nhóm gần hạ 52 con mồi và nhóm xa hạ 0. Kết quả từng cặp (`results/utility-playtest-holdout.json`)
- **Lượt dài trên 6 seed khác (1436–1441).** Idle, Kiến tạo gần mồi khi thú săn mồi biến mất và Kiến tạo kèm Chỉ Dẫn giữ thú săn mồi lần lượt 87,3, 348,7 và 344,5 tick trên 400. Có thú săn mồi cuối lượt lần lượt ở 0/6, 4/6 và 3/6 seed. Cả ba policy đều còn cây, thú ăn cỏ, người phàm và tu sĩ cuối cả 6 lượt. Kiến tạo dùng trung bình 368 linh khí/lượt và còn 51 người phàm cuối lượt, so với 64,8 ở Idle. Kiến tạo kèm Chỉ Dẫn rút trung bình 432 linh khí cho việc tạo đàn. Chỉ Dẫn đổi 168/520 quyết định được quan sát và chưa cải thiện thời gian hiện diện theo policy đã thử. Kết quả lượt dài (`results/utility-playtest-policy-validation.json`)
- **Kiểm tra tín hiệu học trong `HeavenEnv` với phí cường hóa 2.** Cả 28 hành động tạo đàn đều hợp lệ và cùng rút 48 linh khí. Qua 5 quyết định, reward mặc định cộng dồn trung bình là 3,550 khi thả gần, 3,269 khi thả xa và 3,332 khi để yên. Thả gần vượt thả xa ở 10/14 cặp. Tăng điểm đa dạng và giảm phạt tuyệt chủng giải thích gần như toàn bộ chênh lệch trung bình. Qua 40 quyết định trên 6 seed 1436–1441, Kiến tạo gần mồi đạt reward trung bình 29,09, heuristic hiện tại đạt 27,91 và Idle 26,10. Kiến tạo gần mồi thắng Idle ở cả 6 seed và heuristic ở 5/6. Đối chiếu thả một đàn (`results/utility-playtest-reward-validation.json`) · So policy trong Gymnasium (`results/utility-playtest-policy-return.json`)

### Các hướng đã thử

Các ô gần và xa ghi số cặp còn ít nhất một cá thể gốc sau 10 / 30 / 50 tick, trên 10 cặp từ 12 seed 1400–1411. Chi phí đã gồm 12 linh khí phí Kiến tạo.

| Linh khí lúc sinh | Hấp thụ từ mồi | Phí cường hóa | Chi phí 3 con | Gần | Xa |
|---:|---:|---:|---:|---|---|
| 4 (chuẩn) | 50% | 2 | 24 | 9 / 0 / 0 | 0 / 0 / 0 |
| 8 | 50% | 2 | 36 | 9 / 9 / 0 | 0 / 0 / 0 |
| 12 | 50% | 2 | 48 | 9 / 8 / 0 | 10 / 0 / 0 |
| 4 | 75% | 2 | 24 | 9 / 9 / 0 | 0 / 0 / 0 |
| 8 | 75% | 2 | 36 | 9 / 8 / 0 | 0 / 0 / 0 |
| 12 | 75% | 2 | 48 | 9 / 9 / 0 | 10 / 0 / 0 |
| 12 | 75% | 1 | 48 | 9 / 9 / 0 | 10 / 0 / 0 |
| 12 | 100% | 2 | 48 | 9 / 9 / 8 | 10 / 0 / 0 |

Từng thử riêng giảm phí cường hóa từ 2 xuống 1, và nâng bộ chỉ số lên 6 linh khí lúc sinh, 36 HP, 8 công, 3 thủ. Cả hai giữ được phần lớn đàn gần ở tick 10, rồi về 0/10 ở tick 30 và 50. Mở Lối và tùy chọn bơm thêm linh khí lúc sinh vẫn là ý tưởng để đánh giá nếu gặp giới hạn mới trong playtest. Dữ liệu quét (`results/utility-release-calibration.json`) · Thử nghiệm ban đầu (`results/utility-ecology-local.json`)

**Thử độ nhạy trên lại 14 cặp 1420–1435.** Mỗi phương án chỉ đổi một thông số. Tại tick 50, cấu hình 12/100%/2 giữ được 5/14 đàn gần. Giảm linh khí lúc sinh xuống 8 đạt 5/14 với chi phí 36. Tăng lên 16 đạt 3/14 với chi phí 60. Giảm hấp thụ xuống 90% đạt 2/14 với chi phí 48. Giảm phí cường hóa xuống 1 đạt 11/14, thêm 6 cặp thành công và không mất cặp vốn thành công. Cả năm cấu hình đều đạt 0/14 đàn xa ở tick 50. Kết quả độ nhạy (`results/utility-playtest-sensitivity.json`)

**Xác nhận trên seed 1450–1473.** Có 23 cặp hợp lệ, seed 1466 thiếu cặp. Cùng chi phí 48 linh khí để tạo ba con, ở tick 50 mức cường hóa 1 giữ được 17/23 đàn gần và 0/23 đàn xa. Mức 2 đạt 15/23 và 0/23. Mức 1 thêm hai cặp thành công trên seed mới và giữ được cả 15 cặp thành công của mức 2. Cả hai mức đạt 19/23 đàn gần và 0/23 đàn xa ở tick 30. Lợi thế chọn vị trí rõ hơn hiệu quả giảm phí cường hóa. Đối chứng hai mức phí (`results/utility-playtest-mana-confirmation.json`)

**Thử policy chỉ đảo blueprint trên 4 seed 1480–1483.** Với mức cường hóa 1, policy đổi preset thú săn mồi ở cả 40 quyết định mỗi lượt. Cả 160 lần đổi đều miễn phí. Có 128 lần đổi khi loài đang vắng mặt. Reward trung bình đạt 25,57, so với 27,51 của Idle. Policy thắng Idle ở 1/4 seed và còn thú săn mồi cuối lượt ở 0/4, so với 2/4 của Idle. Chênh lệch hiện diện trung bình chỉ 4,5 tick trên 400. Giữ số lần đảo preset và số lần Kiến tạo làm chỉ số đánh giá PPO. Đối chiếu policy đảo preset (`results/utility-playtest-preset-policy.json`)

### Chốt cấu hình thử PPO trên Colab Pro

- **Kịch bản thử.** Bật Utility AI, sinh thú săn mồi với 12 linh khí, hấp thụ 100% phần linh khí còn lại của mồi và trả 1 linh khí khi cường hóa. Kiến tạo ba con theo preset chuẩn rút 48 linh khí. [Cấu hình đã chốt](configs/utility-playtest-scenario.json)
- **Xác nhận cấu hình cuối trên 6 seed 1474–1479.** Qua 400 tick trong `HeavenEnv`, Kiến tạo gần mồi khi loài biến mất thắng Idle về reward ở 6/6 seed, trung bình 30,01 so với 26,70. Thú săn mồi hiện diện 352,8 tick so với 80,5, còn cuối lượt ở 4/6 so với 0/6. Policy rút trung bình 328 linh khí/lượt. Tất cả 12 lượt đều chạy đủ 400 tick và còn cây, thú ăn cỏ, người phàm và tu sĩ ở cuối. Đây là vòng lặp có can thiệp định kỳ. Kiểm tra cấu hình cuối (`results/utility-playtest-mana1-policy-validation.json`)
- **Mốc chuyển bước.** Có đối chứng cho thấy chọn vị trí thay đổi cơ hội sống của đàn với cùng ngân sách. Chạy PPO thử với trọng số reward hiện tại và checkpoint mới vì đặc tả kịch bản đã đổi. Đánh giá trên cùng seed ngoài tập train với Idle và baseline Kiến tạo gần mồi. Ghi kèm return, tick còn thú săn mồi, chi phí can thiệp và tần suất đảo preset. Theo dõi thêm mật độ người phàm. Quyền Chỉ Dẫn được đánh giá ở tầng core vì môi trường PPO chưa có ID hành động tương ứng. Chưa bắt đầu train.
- **Phạm vi chốt game design.** Giữ core và cấu hình hiện tại cho pilot trên bản đồ đã thử. Nếu PPO giữ đàn kém hơn baseline, kiểm tra vị trí, thời điểm Kiến tạo và ngân sách nó sử dụng. Nếu return cao mà đàn thường xuyên biến mất, đối chiếu lại các thành phần reward. Chỉ mở lại luật khi đối chứng cho thấy điểm nghẽn nằm ở core. Dùng [skill playtest cân bằng feature](.agents/skills/feature-balance/SKILL.md) để lặp lại phép thử khi thêm luật, quyền năng hoặc thực thể.

## 2026-12-01 — Chương 03 · PPO với blueprint

- **Run Kaggle.** Train 51.200 quyết định với seed 42, core `1.2.0`, môi trường `1.1.0` và 4 worker CUDA. Đã chuyển checkpoint, cấu hình hiệu năng, kết quả đánh giá và dữ liệu transition vào thư mục lưu trữ (`data/kaggle/blueprint-51200-527bd11c/`).
- **Đánh giá trên 5 seed (1000–1004).** Return trung bình của PPO là **61,97**, Idle **59,83** và Heuristic **56,14**. PPO thắng mỗi baseline ở 3/5 seed và dùng ít hơn Heuristic khoảng **59% linh khí** mỗi episode. PPO vẫn can thiệp ở cả 100 quyết định mỗi episode. Cần thêm seed để đánh giá độ ổn định của chênh lệch return.
- **Hành vi trên 16 episode PPO trong dữ liệu transition.** PPO sửa blueprint ở **1.394/1.600 quyết định**. Có **1.170 lần** nó đảo lại preset của cùng loài ngay ở quyết định kế tiếp. Phần lớn lượt sửa nhắm vào thú săn mồi. Loài này chỉ xuất hiện trong **1,6%** số trạng thái quan sát, và PPO không tạo thêm cá thể thú săn mồi trong các episode này. Preset chỉ áp dụng cho cá thể sinh sau, nên số lần chỉnh blueprint không đo được mức phục hồi của quần thể.
Số liệu theo seed, thống kê hành vi và mã kiểm tra toàn vẹn file (`results/chapter-03-blueprint-51200-analysis.json`)

### Bước tiếp theo tại thời điểm chạy Kaggle

1. Chạy lại **đánh giá checkpoint hiện tại** trên thêm seed chưa dùng để train. Cho PPO, Idle và Heuristic chạy cùng seed và kịch bản. Ghi return, số tick còn thú săn mồi, số cá thể sinh mới, số lần đảo preset ở quyết định kế tiếp và linh khí tiêu hao.
2. Nếu PPO vẫn đảo preset nhiều và quần thể thú săn mồi vẫn suy giảm, đối chiếu thời điểm đổi preset với các lần sinh mới và từng thành phần reward. Dùng kết quả để xác định cần thử chỉnh reward hay chi phí hành động trước khi train lại.
3. Khi đã có kết quả tham chiếu trên các chỉ số này, chạy ablation có và không có JEPA với cùng tập seed và ngân sách huấn luyện.
