# Hợp đồng môi trường Thiên Đạo

Môi trường `1.0.0` bọc core `1.0.0`. `HeavenEnv.environment_spec()` xuất cấu hình, thứ tự kênh, danh sách ID hành động, trọng số và giới hạn episode. Lưu đặc tả này cùng báo cáo hoặc checkpoint để kiểm tra tương thích.

## Quan sát và hành động

Observation là `float32[C,H,W]`. Thứ tự kênh là bốn kênh one-hot địa hình, linh khí tự do, dòng chảy, cây, thú ăn cỏ, thú săn mồi, người phàm, Luyện Khí, Trúc Cơ, Kim Đan, làng, tông môn và Thiên Đạo. Mật độ ô có `n` thực thể được mã hóa thành `n/(1+n)`. Các lớp năng lượng chia cho tổng linh khí ban đầu. Dòng chảy và lớp Thiên Đạo có dấu.

ID `0` luôn là để yên. Các cụm ID tiếp theo theo thứ tự giáng kiếp, san linh khí, kiến tạo cây, kiến tạo thú ăn cỏ, kiến tạo thú săn mồi, kiến tạo người phàm, đổi thành nước và đổi thành núi. Mỗi cụm duyệt vùng 3×3 theo thứ tự hàng và thu nhỏ vùng ở biên. `action_masks()` trả mảng boolean cùng thứ tự. Nếu ID trong miền nhưng đang bị khóa, môi trường thực thi để yên và ghi `invalid_action`.

Mỗi bước dùng một quyết định ở tick đầu và chạy đủ K tick. K lấy từ cấu hình core, mặc định 10. Sau 100 quyết định, episode bị cắt ngắn. Nếu cả bốn loài sinh thái cùng vắng mặt trong 5 quyết định liên tiếp, episode kết thúc do sụp đổ.

## Phần thưởng

Các thành phần được trả riêng trong `info`.

| Thành phần | Giá trị | Trọng số mặc định |
|---|---|---:|
| Đa dạng | Tỷ lệ hiện diện của bốn loài sinh thái và ba cảnh giới | 1 |
| Lưu chuyển | Tổng dòng khuếch tán ròng đi vào các ô, trung bình mỗi tick và chia cho tổng linh khí ban đầu | 0,25 |
| Tập trung | Tổng độ lệch tuyệt đối khỏi trung bình linh khí tự do, chia hai lần tổng linh khí ban đầu | −0,5 |
| Tuyệt chủng trong bước | Tỷ lệ trong bốn loài có mặt ở đầu bước và vắng ở cuối bước | −1 |
| Can thiệp | Linh khí rút khỏi vùng để thực thi hành động, chia tổng linh khí ban đầu | −0,25 |

## Baseline CPU

Chạy `uv run python scripts/evaluate_baselines.py`. Hai chính sách dùng chung kịch bản và seed đánh giá 1000–1004, dành riêng khỏi train. Chính sách luật tay ưu tiên kiến tạo loài đã biến mất, sau đó san vùng có chênh lệch cao. Báo cáo JSON lưu từng episode và đặc tả môi trường.

## Giao diện blueprint 1.2.0

Khi bật blueprint, bổ sung năm kênh `blueprint_<loài>` ở cuối observation. Mỗi kênh ghi 0 cho `standard` và 1 cho `resilient`. Hành động `modify_blueprint` được nối sau các ID cũ, sắp theo loài, preset rồi vùng. Mask khóa loài chưa bật và preset hiện hành. Đổi preset hợp lệ có `intervention_energy = 0`. Mask và chi phí kiến tạo dùng lượng linh khí lúc sinh của preset hiện hành.

Để thử kịch bản này, dùng `--scenario configs/blueprint-scenario.json` trong script baseline, train PPO và thu transition. Trong NB03, đặt `SCENARIO_PATH = "configs/blueprint-scenario.json"`. Luật mới dùng đặc tả môi trường riêng, nên cần checkpoint PPO được train cho phiên bản này.
