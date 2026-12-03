# Hợp đồng môi trường Thiên Đạo

Môi trường `1.0.0` bọc core `1.0.0`. `HeavenEnv.environment_spec()` xuất cấu hình, thứ tự kênh, danh sách ID hành động, trọng số và giới hạn episode. Lưu đặc tả này cùng báo cáo hoặc checkpoint để kiểm tra tương thích.

## Quan sát và hành động

Trong thung lũng, policy luật tay có thể gọi `step(primary, companion=secondary)` để tác động hai vùng trong tick đầu của cùng một bước. `info["casts"]` ghi từng lệnh đã thực hiện kèm sự kiện; phí và tần suất tính cả hai. PPO tiếp tục gửi một ID rời rạc qua `step(action)`. [Kết quả kiểm chứng đa nhiệm](regional-stewardship.json).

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

## Quan sát thức ăn và mana 1.5.0

Kịch bản có phần ăn được của cây, độ no riêng cho người phàm hoặc chế độ tu sĩ dùng mana nối sáu kênh theo ô vào cuối observation:

| Kênh | Giá trị |
|---|---|
| `plant_food` | Lượng thức ăn còn trên cây chia cho sức chứa thức ăn |
| `mortal_satiety` | Độ no trung bình của người phàm, chia cho mức no tối đa |
| `mortal_hungry` | Mật độ người phàm còn độ no không quá ba tick tiêu hao, mã hóa thành `n/(1+n)` |
| `mortal_mana` | Mana người phàm giữ trong ô chia cho tổng linh khí thế giới |
| `cultivator_mana` | Mana tu sĩ giữ trong ô chia cho tổng linh khí thế giới |
| `mana_depletion` | Tỷ lệ thời gian cạn mana trên thời gian chịu đựng cao nhất trong ô |

Ô trống và chỉ số chưa bật dùng giá trị 0. Kênh mật độ người phàm có sẵn giúp phân biệt ô trống với ô có người ở mức no 0. Checkpoint cũ dùng thứ tự và số kênh khác, nên kịch bản này cần train checkpoint mới.

## Lương thực làng 1.6.0

Khi bật `cultivators.village_food_growth`, làng có kho lương thực riêng. Mỗi tick, làng tạo tối đa mức cấu hình và cần tám đơn vị linh khí tự do trong ô cho mỗi đơn vị sản lượng khả dụng. Thu hoạch chỉ giảm kho thức ăn. Sức chứa bằng tám lần mức tái tạo.

Observation nối kênh `village_food`, là tỷ lệ kho còn lại theo ô. Hành động `support_village` chọn làng ít lương thực nhất trong vùng, chỉ mở khi kho còn không quá một tick sản lượng tối đa. Hỗ trợ thêm ba tick sản lượng vào kho, thu phí can thiệp và trả phí đó về lưới linh khí chung.

Reward bổ sung `food_security` với trọng số 1. Gọi `c` là tổng tỷ lệ độ no trên ngưỡng sinh sản của từng người phàm, mỗi tỷ lệ tối đa 1, và `n` là số người phàm. Điểm đủ ăn là `c / (24 + c) - 0.15 * (n - c) / max(12, n)`. Lợi ích của việc thêm người đủ ăn giảm dần khi quần thể tăng, và người còn thiếu ăn ảnh hưởng trực tiếp đến điểm. Hành động can thiệp nhận thêm `intervention_frequency` với trọng số −0,03.
## Môi trường Thiên Đạo 2.4.0

Preset `configs/valley-ppo-stewardship.json` tạo năm nhóm seed theo phần dư khi chia năm, gồm ba nhóm bình thường, một nhóm mất đàn sói và một nhóm mất đàn hươu. Cứ năm lượt có một quyết định. Quan sát gồm thức ăn còn trên cây, thức ăn rơi, thịt xác, mùn, dinh dưỡng, số lượt cây còn nghỉ sau khi bị gặm và xu hướng hươu, sói, dân. Cứu trợ làng lấy thức ăn có sẵn trong vùng. Reward cộng sức sống của nhóm yếu nhất và độ phủ nguồn thức ăn, có phí can thiệp. Mục tiêu huấn luyện là điều phối theo giai đoạn. So sánh PPO với cả đứng yên và baseline đã chạy trên cùng seed. Checkpoint cần khớp đặc tả môi trường. [Kết quả và giới hạn](thien-dao-baseline.md)
Bản điều phối chủ động dùng quyền hỗ trợ theo nhu cầu của dân trong vùng có kho thiếu, và điều khí vào cụm cây còn dinh dưỡng nhưng thiếu lá. Thông tin trả về sau quyết định có `intervention_effect.food_added` hoặc `intervention_effect.qi_gain_at_depleted_trees` khi quyền tương ứng được thực hiện trong thung lũng. Số thứ hai đo thay đổi tức thì trên các ô cây đã chọn trước khi mô phỏng chạy tiếp. [So sánh với đứng yên và luật cũ](thien-dao-baseline.md)
## Bản 2.5.0 của môi trường thung lũng

Kênh `strike_target_harm` đánh dấu ô của đúng người mà Thiên Kiếp theo vùng sẽ đánh. Giá trị bằng số vụ hút sinh lực phàm nhân hoặc đốt làng của người đó trong ba quyết định gần nhất, giới hạn ở ba, rồi chia ba. Trở về 0 khi lịch sử hết hạn, mục tiêu chết hoặc đổi sang người chưa gây hại. Luật tay đòi ít nhất hai vụ. Quyền theo vùng và chi phí vẫn theo core 2.4.0. Sau khi giáng, nhật ký quyết định trả về `intervention_effect.target_id`. PPO cần khởi tạo với đặc tả mới.
Thành phần reward `civilian_harm` đếm số vụ `demonic_drain` và `village_burn` thực sự xảy ra trong khoảng quyết định, trọng số −0,35. Chi phí sét, giá trị quần thể và phần thưởng về lương tiếp tục được tính riêng.
Nếu Thiên Đạo giáng vào tu sĩ không có vụ hút sinh lực dân hoặc đốt làng nào trong ba quyết định trước, thành phần `unwitnessed_strike` chịu chi phí −1,5. Đánh giá theo đúng mục tiêu trước hành động. Lịch sử của một tu sĩ khác trong cùng vùng không thể biện minh cho lần giáng đó.
