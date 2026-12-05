# Hợp đồng core mô phỏng

Trong valley dùng thức ăn hữu hạn, hươu và sói tiêu độ no vào kỳ tiêu hóa. Một kỳ thiếu khẩu phần làm mất một máu. Linh khí nhận khi ăn lá hoặc khai thác xác đến từ ô hoặc xác tương ứng. Cuối tick, khí vượt ngưỡng sinh sản cộng lượng khí tạo con được trả về ô hiện tại. Thú còn 0 khí trong 20 tick liên tiếp sẽ chết vì `mana_depletion`. Phàm nhân dùng khoảng chịu cạn khí trong cấu hình và có thể hồi thụ động nếu kịch bản bật khả năng đó. Tu sĩ dùng luật tu luyện riêng.

**Trạng thái**. Core `1.0.0` được freeze cho chương 00–01. Log JSONL dùng schema `1.1`.

## Hợp đồng đã freeze

- `GridCore(terrain, qi, seed=..., rules=..., trees=..., herbivores=..., predators=..., cultivators=...)` nhận hai lưới cùng kích thước. Tọa độ log dùng `x, y`. Mảng dùng thứ tự hàng. Mã địa hình `0` cỏ, `1` nước, `2` núi, `3` lõi linh mạch. Lõi đặt sẵn có nền núi. Lõi hình thành trong mô phỏng nhớ địa hình trước khi chuyển đổi.
- Linh khí tự do, năng lượng cây, thú, người và kho tông môn dùng số nguyên. Tổng ban đầu phải nằm trong miền int64 không âm. Tạo thực thể ban đầu rút linh khí từ các ô tương ứng. Làng có kho bằng 0. HP, công và thủ là chỉ số combat riêng. Mana là linh khí của thực thể.
- Tick ghi số từ 0. Hành động vùng áp dụng khi tick chia hết cho nhịp quyết định. Thứ tự chính là can thiệp, xử lý sạt lở do can thiệp, khuếch tán đồng thời, biến đổi tự nhiên, rồi lần lượt cây, thú ăn cỏ, thú săn mồi và người. Kho tông môn được kiểm tra và thu sau lượt người. Tranh chấp cùng nhóm theo ID tăng dần, phần dư chia theo hàng.
- `step(action)` nhận `None` hoặc loại `none`, `change_terrain`, `smooth_qi`, `create_species`, `tribulation`. Vùng là `[x, y, w, h]`. Đổi địa hình có `target` là `water` hoặc `mountain`. Kiến tạo có `kind`. Thiên kiếp hạ tu sĩ có ID nhỏ nhất trong vùng khi vùng đủ linh khí để thi triển. Linh khí của mục tiêu và đòn đánh phát tán về môi trường. Hành động vùng không hợp lệ báo lỗi trước khi tiêu linh khí.
- Các cấu hình thực thể kiểm soát những nhóm được bật. Herbivore cần lớp cây và predator cần herbivore. Xác suất thức tỉnh bằng 0 tắt việc sinh tu sĩ. Làng và tông môn có cờ riêng. RNG dùng ba luồng sinh từ cùng seed gồm thế giới, agent và sự kiện.
- Header lưu seed, cấu hình, lưới ban đầu và phiên bản thư viện. Tick luôn có thực thể, sự kiện và thay đổi địa hình. Keyframe có `qi`, `flow` là thay đổi thuần do khuếch tán, `heaven` là độ lệch so với trung bình nguyên và các lớp thực thể được bật. `ecology` lưu tổng linh khí cây, thú và người phàm theo ô. `cultivators` lưu số tu sĩ theo ô. ID thực thể tăng đơn điệu trong episode.

## Tham chiếu freeze

Chạy `uv run pytest -q`, `uv run python scripts/check_grid.py` và `uv run python scripts/check_core.py`. [Bộ cấu hình tham chiếu](../configs/core-reference.json) chứa seed, chuỗi hành động, tổng linh khí, SHA-256, số sự kiện, quần thể và tick/giây. Chương 00 có lượt 10.000 tick trên lưới 32×32. Bộ freeze chạy các lớp theo thứ tự từ linh khí đến tu sĩ và thêm một kịch bản không can thiệp. Hash tham chiếu chuẩn hóa JSON và bỏ metadata phiên bản thư viện khỏi header. File log gốc vẫn ghi metadata đó.

Kịch bản không can thiệp quan sát được cả bảy loại thực thể. Thú săn mồi vắng mặt sau tick 269 trong kịch bản này. Kết quả được lưu cùng bộ tham chiếu để dùng khi đánh giá baseline và can thiệp của Thiên Đạo.

## Trước khi freeze

- Dùng số nguyên int64 cho linh khí. Liệt kê các kho năng lượng và kiểm tra tổng chính xác sau từng tick. Mọi thay đổi phải có chuyển giao tương ứng.
- Chốt schema trạng thái lưới, thứ tự cập nhật, cách phân xử tranh chấp, cờ thực thể và cấu hình cần để tái tạo episode.
- Dùng RNG có seed, tách luồng thế giới, agent và sự kiện. Cùng seed, cấu hình và chuỗi hành động phải cho cùng trạng thái, sự kiện và hash log chuẩn hóa.
- Kiểm tra các nhóm thực thể khi bật tuần tự. Ghi tick/giây theo cấu hình và seed để có số đo hồi quy hiệu năng.
- Lưu cấu hình, seed, chuỗi hành động và kết quả kiểm tra tham chiếu. Ghi phiên bản core tại mốc freeze.

## Sau khi freeze

- Gymnasium và model dùng hợp đồng core đã chốt. Khi chốt observation, action IDs/mask, reward và điều kiện kết thúc ở chương 02, lưu phiên bản môi trường và đặc tả cùng checkpoint.
- Thêm tính năng sau cờ cấu hình. Kiểm tra core với cờ mới tắt bằng dữ liệu tham chiếu. Khi đã có checkpoint, chạy thêm hồi quy với checkpoint cũ và cùng seed.
- Nếu thay đổi luật, Utility AI hoặc hợp đồng môi trường, tăng phiên bản tương ứng và ghi rõ ảnh hưởng đến tái lập và checkpoint.

## Biến thể cận chiến 1.1.0

Đặt `rules.melee_range = 1` trong cấu hình để dùng luật mới. Cận chiến có thể diễn ra cùng ô hoặc giữa hai ô chung cạnh. Mana và linh khí hoàn về ô của từng bên theo bộ phân xử combat dùng chung. Nếu thú săn mồi đã trong tầm đánh thú ăn cỏ, nó có thể tấn công sau trao đổi chất và trước lượt chạy trốn. Con vừa tấn công đã dùng lượt hành động của tick đó. Sát thương vẫn áp dụng hai chiều.

Bản mô phỏng khai báo phiên bản core `1.1.0` khi bật cờ. Gymnasium ghi phiên bản đó trong `core_version` của đặc tả và giữ phiên bản giao diện `env_version` riêng. Cấu hình bỏ cờ hoặc đặt 0 dùng luật và log tham chiếu `1.0.0`.

## Blueprint sinh vật 1.3.0

[Kịch bản blueprint](../configs/blueprint-scenario.json) đặt `rules.blueprints_enabled = true`. Mỗi loài bắt đầu với `standard`. Hành động `modify_blueprint` nhận `kind`, `preset` và `region` để chuyển sang `resilient` hoặc về `standard`. Đổi preset luôn miễn phí và giữ nguyên phân bố linh khí tại lúc áp dụng hành động. Tick ghi preset hiện hành và sự kiện `blueprint_update` với `fee = 0`. Cấu hình cũ có `blueprint_fee` dương vẫn bật blueprint theo luật mới.

| Loài | Thay đổi của `resilient` khi tạo cá thể mới |
|---|---|
| Cây | Linh khí khởi đầu +2, sức chứa +4 |
| Thú ăn cỏ, người phàm | Linh khí khởi đầu +2, HP tối đa +25% làm tròn xuống và tối thiểu +2, công +1, thủ +1 |
| Thú săn mồi | Linh khí khởi đầu +2, HP tối đa +16, công +2, thủ +2 |
| Tu sĩ | Người phàm mới mang blueprint này cần thêm 2 linh khí lúc sinh. Khi thức tỉnh hoặc đột phá, dùng HP tối đa +20% làm tròn xuống và tối thiểu +1, công +1 và thủ +1 theo cảnh giới |

Quá trình sinh rút đúng linh khí khởi đầu theo preset hiện hành từ cha mẹ, ô giàu linh khí hoặc vùng kiến tạo. Kiến tạo tính thêm phí kiến tạo. Cha mẹ phải còn năng lượng sau khi sinh. Đổi preset giữ chỉ số của các cá thể đã có. Người phàm giữ blueprint tu sĩ đã nhận lúc sinh, kể cả nếu Thiên Đạo đổi lại trước khi họ thức tỉnh.

## Utility AI và Chỉ Dẫn 1.4.0

Đặt `rules.utility_ai_enabled = true` trong cấu hình đưa vào `build_world` để dùng Utility AI mới. Seed và ID thực thể xác định độ liều và mức ham tích lũy của từng cá thể. Thú săn mồi có thể chọn thú ăn cỏ, người phàm hoặc tu sĩ dựa trên cơ hội hạ mồi, dự trữ linh khí, khoảng cách và rủi ro. Thú ăn cỏ và người phàm cân nhắc thức ăn và nguy hiểm gần đó. Tu sĩ cân nhắc tìm chỗ tu phù hợp. Đột phá cần đạt ngưỡng linh khí và đủ tiến độ tu luyện.

Tu sĩ cần 12 điểm luyện để lên Trúc Cơ và 24 điểm để lên Kim Đan. Mỗi lượt tu có thể cho tối đa 1 điểm trên cỏ, 2 trên núi và 3 ở lõi linh mạch, tùy lượng linh khí ở ô và kho tông môn. Điểm luyện được giữ khi di chuyển và tính lại từ 0 sau mỗi lần đột phá. Kim Đan ưu tiên bổ sung tới mức dự trữ cần thiết.

Ở tick ra quyết định, Python có thể gọi `core.step({"type": "guide_entity", "entity_id": 12, "target": [5, 3]})`. Thay `12` bằng ID của một cá thể di động đang sống và `[5, 3]` bằng tọa độ ô đất khô trong bản đồ. Dấu chỉ dẫn có hiệu lực trong một nhịp quyết định và cộng tối đa `0.20` vào điểm của bước đi phù hợp. Hành động điểm cao nhất được thực thi. Quyền này hiện dùng được qua `GridCore.step()`.

Dùng `core.trace_utility(12)` để ghi `utility_debug` cho cá thể trong các tick sau. Log chứa tính cách, các lựa chọn cùng điểm gốc, phần cộng từ Chỉ Dẫn, phần cộng cho mục tiêu đang theo đuổi và lựa chọn cuối. `core.trace_utility(None)` tắt ghi điểm. Các tick lưu Chỉ Dẫn còn hiệu lực trong trường `guidance`.
## Thung lũng 2.4.0

Trong kịch bản đất hữu hạn, lá mới cần linh khí hấp thu và dinh dưỡng trên chính ô cây. Khoáng chuyển từ tầng dưới, chất hữu cơ từ mùn. Sinh hạt và bén rễ tiêu hao nguồn dự trữ. Hươu gặm sát lại trong vòng tám lượt khiến cây hoãn ra lá, ra hạt 12 lượt. Replay có thể ghi trạng thái cây bị gặm và lớp thức ăn thực vật theo ô. Xác động vật giữ thịt, xác cây giữ phần thức ăn sót và gỗ mục. Khi trả lại linh khí, core hạch toán cùng nguồn đã trừ. [Phép thử trên hai khoảnh rừng](thien-dao-baseline.md)

## Lớp khí chung và dòng san khí

Sau khi trả phí, mỗi lần san khí đặt hướng chuyển từ các ô dư về các ô thiếu. Dòng đi tối đa một ô kề (kể cả chéo) mỗi tick. Các ô gửi lấy từ lượng khí hiện có trước khi cộng các ô nhận. Ngay khi tới một ô, khí tham gia khuếch tán, nuôi cây và tụ linh bình thường ở đó. Các lần san khí có thể chồng thời gian. Kế hoạch vận chuyển chỉ ghi lượng khí còn có thể dẫn tiếp.

Mây kiếp và người đang độ kiếp cùng đưa nhu cầu trên lượng khí của ô. Tu sĩ ưu tiên gần, mây vươn thêm một ô bên ngoài tầm tu sĩ. Khi độ kiếp, trần bổ sung mỗi tick là 4 khí cho tu sĩ và 9 cho mây. Mây tích điện mở kiếp qua các nhịp hút theo cùng giới hạn. Khi ô thiếu khí, hai bên chia theo nhu cầu và luân phiên phần lẻ. Nhật ký quy phần hút cho dòng theo tỷ lệ khí đang di chuyển trong ô, có làm tròn theo đơn vị nguyên.

Sự kiện `qi_transport` ghi từng đoạn thực đi theo tick và mã lần thi phép. Tại mỗi mốc, lượng gửi cộng dồn bằng lượng tới đích, lượng hai bên hút giữa đường, lượng tản khỏi luồng và lượng đang đi. Lượng tới đích vẫn là khí tự do. Replay cũ dùng đường vẽ từ định dạng sự kiện trước.

## Sự kiện dò âm của thú săn

Trong mô phỏng có thức ăn hữu hạn, sói trưởng thành nhớ mình đã xa các cá thể trưởng thành khác bao lâu. Sau 12 lượt liên tục không có con trưởng thành nào trong tầm đi 12 bước, sói đủ điều kiện sinh sản bắt đầu hú tìm bạn. Hai con đang hú có thể nghe nhau qua một đường đi tối đa 24 bước. Cả hai chọn hành động độc lập qua Utility AI và mỗi lần chỉ tiến một bước. Khi đến gần nhau, tiếp cận và sinh con quay về luật ghép đôi sẵn có. Replay ghi `follow_howl` với `id`, ô đi tới `x, y` và ô phát tiếng đầu lượt `sound_x, sound_y`. Phí sinh sản, khả năng tìm mồi và tuổi thọ theo luật của cá thể. Quần thể vẫn có thể biến mất.

Sói dùng Utility AI trong kịch bản thức ăn hữu hạn có thể chọn `search_ground` khi sắp cạn khẩu phần. Nó thử ô kề đi được và nhớ tối đa 24 vị trí tìm kiếm gần nhất. Khi ăn được thịt, nó ghi nhận ô đang đứng làm bãi ăn riêng. Replay vẫn dùng trạng thái di chuyển cho bước tìm kiếm. Sổ ghi quyết định có thể phân biệt đi tìm, đi dò tiếng và đuổi mồi.

Mỗi sói trưởng thành cân nhắc lượng thức ăn nuôi con theo số sói trưởng thành trong bán kính Manhattan 4 ô (tính cả chính nó ở đầu lượt). Từ bốn con trở lên, sói bố mẹ cần đủ hai khẩu phần trên người, hoặc đạt điều kiện cũ và còn ít nhất một khẩu phần thịt ngay tại ô đứng. Đây là điều kiện quyết định. Việc sinh con vẫn cần một bạn ghép ở cùng ô hoặc ô kề, đủ tuổi, hết thời gian chờ, đủ linh khí và trả thức ăn từ cả hai bố mẹ.

Khi hươu chạy trốn, ô vừa rời phát tiếng cho lượt đó. Thú săn ở bản đồ có cao độ hoặc dùng GOAP có thể nghe trong bán kính Manhattan 3 ô nếu ô phát tiếng nằm trong tập đường đi cục bộ. Dấu âm hết hạn khi tuổi con vật tăng thêm 3 lượt, hoặc bị bỏ khi đã đến nơi hay mất đường tới. Một tiếng mới có thể cập nhật dấu cũ. Khi chọn đi dò, replay ghi `investigate_sound` với `id` của thú săn, `x, y` của bước nó đi và `sound_x, sound_y` của ô phát tiếng. Nhiều bước dò có thể ứng với cùng dấu âm. Ở bản đồ có cao độ, tia nhìn qua vách hai cấp chặn quyết định săn trực tiếp.

## Vật che khuất trong giao tranh

Hươu kiểm tra tầm nhìn trước khi bỏ chạy do thấy thú săn. Trong giao tranh tông môn, vách che mục tiêu và che tầm nhìn của nhân chứng. Khi đạn đã phóng, core kiểm tra từng đoạn đường bay tại thời điểm đạn đi qua. Nếu đạn đụng mặt vách, khí đã chi rơi ở ô cuối đạn đến được. Sự kiện `volley_impact` hoặc `blade_impact` ghi `hit=false`, `damage=0` và trường tùy chọn `blocked_by="terrain"`. Trên đồng trống, đạn vẫn có thể trúng một đối thủ khác đi vào đường bay.

## Chỉ số cá thể và kết quả va chạm

Core tạo máu tối đa, công và thủ từ cấu hình loài hoặc cảnh giới, rồi áp đặc tính thế hệ của cá thể. Mỗi cá thể giữ máu riêng. Khi thức tỉnh, tu sĩ nhận đầy máu theo cảnh giới đầu. Những lần thăng cảnh giới tiếp theo giữ số HP đang thiếu trước khi thăng.

`preview_strike` cho Utility AI đọc sức đòn và lượng khí cần chi ở trạng thái hiện tại. Hàm không đổi máu, linh khí hay RNG. Combat dùng cùng phép tính cho cả hai chiều trước khi áp sát thương đồng thời. Kiếm chiêu và đạn khí giữ sức đòn theo cảnh giới tại lúc phát chiêu. Tại va chạm, lượng máu mất ở mỗi bên giới hạn bởi HP còn lại của người thực sự trúng.

Sự kiện `attack` mới ghi `damage` cho mục tiêu và `counter_damage` cho người khởi đòn, cùng tọa độ của hai bên khi tiếp xúc (`attacker_x/y`, `target_x/y`). Khí thực trả ghi trong `qi_strikes`. Replay có thể dựng cả hai phản ứng kể cả khi mục tiêu chết trước khi chốt khung. Với bản ghi cũ, trình xem dùng các trường sẵn có.
