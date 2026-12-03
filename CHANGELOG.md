# Changelog Mô phỏng Thiên Đạo

Workbook lưu bảng tổng hợp các lượt thử. Báo cáo thô và checkpoint được lưu cục bộ trong `results/`, `data/` và `checkpoints/`.

## 2026-12-03 — Nhiều cách điều phối ở chân trời 1.500–2.000 tick

- Thêm baseline chuyên phục hồi quần thể, chuyên điều lương/linh khí và giữ lượt tái thả sói cuối. Chạy được cùng cách đứng yên và baseline đầy đủ qua trình đánh giá; có thể xuất replay bằng cùng entry point.
- ~~Chỉ căn cứ tình trạng ở tick 500 để xếp hạng baseline.~~ Thêm thời gian vắng loài, diễn biến quần thể sau khi rút tay, thực phẩm chuyển vào làng và chi phí. Một lượt thả sói muộn đã giữ được sói tới tick 2.000 nhưng để sói vắng lâu hơn.
- [Báo cáo các nhánh, lưu dấu vết trước khi train PPO](docs/steward-horizons.md).

## 2026-12-03 — Thiên Kiếp trong quyết định Thiên Đạo

- ~~Baseline chỉ hỗ trợ, điều khí và tái thả.~~ Baseline xét giáng Thiên Kiếp khi chính đối tượng mà vùng sẽ đánh đã đốt làng hoặc hút sinh lực phàm nhân lặp lại. Lưu đích thật, sự kiện trước khi đánh, hậu quả, và cho PPO thấy lịch sử của mục tiêu.
- So từ cùng trạng thái trước khi giáng và chạy thêm các thung lũng 500 lượt. Có tình huống tránh được cháy làng cùng tổn thất lương, cũng có tình huống số dân cuối kỳ thấp hơn. Bổ sung hậu quả dân sự vào reward. [Kết quả theo seed](docs/thien-dao-baseline.md)

## 2026-12-03 — Thiên Đạo chủ động trong cảnh live

- ~~Ưu tiên đứng yên tối thiểu 80/100 quyết định.~~ Chủ động điều lương đến làng có nhu cầu và phân phối lại linh khí tới những khoảnh thiếu lá. Summer mở thung lũng với baseline này. Chế độ đối chứng dùng tham số `--idle`.
- Ba seed giữ riêng, 500 lượt mỗi nhánh. Baseline cũ dùng 2/3/5 quyền, bản mới dùng 38/40/40 quyền. Ghi lượng thực phẩm thực chuyển và mức tăng khí tại cây sau mỗi quyền. [Số liệu và đánh đổi](docs/thien-dao-baseline.md)

## 2026-12-03 — Vòng thức ăn và Thiên Đạo trước pilot PPO (2.4.0)

- ~~Hươu, sói và cây có thể tự xuất hiện từ linh khí ở thung lũng.~~ Sinh sản tự nhiên cần cây bố mẹ hoặc cá thể bố mẹ đủ dự trữ. Lá, gỗ, thịt và lương làng có nguồn hữu hạn. Sói tiếp cận và ăn xác, làng chia khẩu phần theo độ đói. Kịch bản đối chứng vẫn chạy được bằng tùy chọn lịch sử.
- ~~Chỉ đếm số cây để đo thức ăn.~~ Theo dõi cả lá trên cây, lá rơi và độ phủ phần ăn được. Gặm sát nhiều lần làm chậm hồi lá và nảy cây con. F4 và dáng tán cây hiển thị diễn biến này. Hai khoảnh đối chứng cùng 48 đơn vị lá, lượt 12 còn 0 và 48, lượt 64 hồi về 70 và 84.
- ~~Thả sói ngay khi đàn mồi vừa vượt ngưỡng tối thiểu.~~ Sau khi cách này làm đàn hươu biến mất, baseline theo dõi cả hướng biến động đàn mồi. Bốn seed xác nhận qua 500 lượt, dùng quyền 2–5 lần trên 100 quyết định. Hai tình huống thiếu đàn đều khôi phục được loài bị thiếu. Hai làng ở seed thường còn ít phàm nhân. [Nghiên cứu, quyết định và giới hạn](docs/thien-dao-baseline.md)

## 2026-12-03 — Tuổi cây trong thung lũng

- ~~Cây trong thung lũng chết ở tuổi 140.~~ Core 2.1.0 cho cây khỏe tiếp tục sống. Tuổi thọ hữu hạn vẫn có thể khai báo khi chạy kịch bản cũ. Kết quả cân bằng ở mục bên dưới được đo trước lần đổi luật này.

## 2026-12-03 — Xác, thức ăn rơi và gỗ mục

- ~~Toàn bộ linh khí còn trong thân lập tức trở lại ô đất khi chết.~~ Core thung lũng 2.2.0 giữ phần còn lại sau giao đấu trong xác. Sói và phàm nhân tìm đến ăn thịt, hươu có thể tận dụng lá và quả còn trên cây đổ. Phần ăn và linh khí chuyển khỏi xác theo từng miếng. Phần thân người và tu sĩ phân hủy tại chỗ.
- Phần hữu cơ còn lại thành mùn. Cây sống trên ô có mùn có thể hấp thu thêm linh khí từ đất hoặc hồi thức ăn nhanh hơn. Cây và con vật chết nằm ngoài số lượng cá thể sống. Bản xem có hình xác mới và xác đang mục.
- Quan sát PPO bổ sung thịt trên bản đồ, thức ăn thực vật rơi và mùn đất. Lượt train mới cần dùng checkpoint tương thích với đặc tả 2.2.0.

## 2026-12-03 — Thung lũng, bầy thú và các phe tu sĩ

- ~~Chờ duyệt GOAP và phe phái.~~ Đã lưu đặc tả trong sheet **GOAP v1** trước khi triển khai. Sói có thể áp sát hoặc chặn mồi từ hướng khác. Hươu cân nhắc nhập đàn và đường thoát khi đông. Phàm nhân chuyển lương về kho. Chính đạo bảo vệ, ma đạo đoạt khí, làng và tông môn có thể bị tập kích rồi sửa lại.
- Cho sói ra đòn khi bước đuổi vừa đủ tầm. Sau thử nghiệm dân cư, mở việc chăm ruộng cho dân đói và giữ phần ăn gia đình trước khi chở hàng. Các lượt đối chiếu và giới hạn được ghi trong [báo cáo thung lũng](docs/valley-readiness.md).
- Bản xem Summer có lớp thống kê tùy bật, camera kéo và zoom, đổi tốc độ, chuyển động nội suy và atlas chung. Người vào nhà khuất sau cửa. Thêm năm dáng núi, mặt nước trôi, gió theo đợt, huy hiệu phe cùng hiệu ứng cho các sự kiện thật.
- Ba tạo hình cho mỗi nhóm dân, tu sĩ, hươu và sói. ~~Tu luyện dùng động tác đứng vung tay.~~ Tu sĩ hạ người, ngồi xếp bằng và giữ hai tay trong lòng khi linh khí tụ lại. [Xem hoạt ảnh](docs/art/valley-meditation.gif)
- Preset PPO dựng thung lũng theo seed, quan sát thêm hai phe, công trình hư hại và lương đang vận chuyển. Checkpoint của thung lũng dùng đặc tả môi trường 2.0.0.
- Chỉnh quyết định về làng sau khi hai lượt thử đầu chỉ còn 1 và 0 dân. Bản cuối chạy ba seed × 500 lượt còn 14/9/2 dân, cả ba có hai phe tu sĩ và bảo toàn linh khí. 146 kiểm thử đạt. Pilot PPO đã lưu, nạp và chạy tiếp đến 16 bước.

## 2026-12-02 — Khảo sát Utility AI và chi phí vẽ trước khi đổi luật

- 4 seed (842106, 67539, 190064, 753128), mỗi seed 100 tick. Ban đầu có 38 thú ăn cỏ, 8 thú săn mồi. Cuối lượt còn lần lượt 1.319/3, 1.280/3, 1.364/3 và 1.217/7. Tổng số con mồi bị thú săn hạ là 3. Linh khí được bảo toàn ở cả bốn lượt.
- Vết đuổi ở seed 842106: 318 bước đuổi thú ăn cỏ; 167 lần áp sát trong tầm đánh sau bước đi. Cuối tick, 317/318 cặp lại ngoài tầm. Core cho sói chọn di chuyển hoặc đánh, rồi cho mồi chạy trong cùng tick.
- Thử riêng một đòn khi bước đuổi đưa sói vào tầm, giữ chỉ số và phí giao đấu. Seed 842106: hạ mồi 0 → 48, sói cuối lượt 3 → 15. Seed 67539: hạ mồi 1 → 48, sói 3 → 16. Hai lượt còn 1.281 và 1.175 thú ăn cỏ. Chờ kiểm tra dài hạn.
- ~~Chỉ giảm sinh thú ăn cỏ từ linh khí để sửa việc sói chết đói.~~
- Lý do gạch phương án trên: hạ riêng xác suất xuống một nửa ở seed 67539 và 190064. Cuối lượt còn 941 và 928 thú ăn cỏ; cả hai lượt có 0 lần hạ mồi và còn 2 sói. Có thể xem lại biến này khi nghiên cứu sức chứa.
- Phàm nhân ở trạng thái work trong 7.991/9.822 lượt-cá thể; tu sĩ cultivate trong 1.105/1.204. Làng và tông môn đã có sự kiện lập/bỏ. Đề xuất công việc có đích đến và thời gian duy trì công trình khi cư dân đi vắng.
- Hiệu năng FE: GTX 1650 Ti, chụp trạng thái tick 99 seed 842106, toàn bản đồ, cùng điều kiện, tắt VSync. 60 khung sau khởi động: trung vị hiện/ẩn thực thể 209,47/5,92 ms; p95 239,91/7,76 ms. Khi đo có khảo sát CPU chạy song song.
- Chờ duyệt: (1) xác nhận cơ chế bắt mồi trên seed mới qua 500 tick; (2) đo chi phí duyệt, cập nhật và vẽ sprite, thử gom lệnh vẽ theo atlas và vùng bản đồ; (3) thử bầy đàn cục bộ và một việc nhiều bước cho mỗi nhóm người. GOAP chỉ thử khi có nhiều chuỗi hành động thay thế.
- Nguồn: scripts/audit_idle_valley.py, scripts/probe_idle_chase.py, summer-scene/tests/render_idle_audit.gd. Số liệu từng seed trong results/idle-valley-*.json và results/idle-chase-*.json.
- **Đề xuất chờ duyệt về phe phái.** Phương án civilization v1, chờ duyệt: mỗi tông môn có phe và địa bàn. Ma đạo có thể đoạt linh khí hữu hạn từ nạn nhân, chịu rủi ro bị phát hiện. Chính đạo hộ tống dân, bảo vệ làng hoặc ứng cứu khi có tin. Cả hai phe có thể rút lui và hồi phục. Asset dự kiến sau khi duyệt: tái dùng kiếm kích, pose trúng đòn, cổng tông môn, icon và khung có sẵn. Kiểm tra ở toàn cảnh, chỉ bổ sung huy hiệu khác dáng và màu cho hai phe cùng hiệu ứng hút khí nếu thiếu. Kích hiệu ứng theo sự kiện thật.

## 2026-12-02 — Lương thực làng, pilot PPO trên VPS và replay cho FE

- **Chốt mốc PPO cũ.** Cấu hình tham chiếu hoàn thành **51.200 quyết định**. Trên seed 1000–1004, return trung bình **83,01**, so với **78,78** ở checkpoint 2.048 bước và **73,81** ở baseline thả gần mồi. Thú săn mồi có mặt trung bình **930,8/1.000 tick**. PPO dùng **268 Kiến tạo, 207 Đổi bản thể, 23 Đổi địa hình và 2 Thiên kiếp** trên 500 quyết định. Báo cáo `results/training-pilot/ppo-final-ecosystem.json`.
- **Tách độ no khỏi linh khí trong bản thử.** Người phàm ăn thực vật hoặc thịt, có thể tìm thức ăn khi độ no bằng 0 nếu HP đủ, và sinh sản ở ngưỡng **16/29** trong kịch bản pilot. Con non có thể sinh với 0 mana. Người phàm cạn mana có thể lấy một đơn vị tại ô hiện tại. Người phàm và tu sĩ trong các chế độ thử tương ứng chết sau 20 tick liên tiếp ở mức 0. Tu sĩ tiếp tục hấp thụ linh khí. Thiên kiếp hạ ngay tu sĩ có ID nhỏ nhất trong vùng hợp lệ và trả linh khí về môi trường. [Hợp đồng core](docs/core-contract.md)
- **Đối chứng lương thực.** Tăng tốc độ cây hồi thức ăn lên 3× hoặc 6× và trồng hỗ trợ trong 200 tick đầu đều chưa giúp người phàm trụ đến tick 1.000. Kịch bản mới cho làng tái tạo kho thức ăn theo linh khí tại chỗ. Cả 10 lượt Idle và hỗ trợ trên 5 seed 1500–1504 còn người phàm ở tick 1.000 và còn sinh sau tick 200. Hỗ trợ cải thiện return ở một seed và giảm ở một seed trong hai seed có thi triển. Báo cáo `results/training-pilot/village-stress-confirmation.json`. [Kịch bản](configs/village-food-stress-pilot.json)
- **Giao diện học 1.6.0.** Agent đọc **28 kênh** và **305 ID hành động** trên bản đồ pilot, gồm kho thức ăn làng, phần ăn được của cây, độ no, mật độ thiếu ăn và mana. Quyền Hỗ trợ làng có phí. Reward thêm điểm đủ ăn với lợi ích giảm dần và phạt nhẹ tần suất can thiệp. [Hợp đồng môi trường](docs/rl-env-contract.md#lương-thực-làng-160)
- **Pilot VPS Dedirock.** Một worker CPU hoàn thành **4.096 quyết định** trong **254,7 giây** cho rollout và cập nhật. Trên 5 seed, PPO chọn San linh khí **1.000/1.000 lần**, return **228,26** so với **236,21** của Idle và **235,00** của policy hỗ trợ. Cả 5 lượt còn người phàm. Dùng pilot để ưu tiên kiểm tra reward, chi phí và điều kiện mở San linh khí trước khi tăng ngân sách train. Báo cáo `results/training-pilot/ppo-village-vps-evaluation.json`. [Kế hoạch pilot](docs/training-pilot.md#pilot-cân-bằng-lương-thực-làng)
- **Replay cho FE.** Renderer xuất MP4 từ JSONL, có biểu tượng thực thể, hiệu ứng vùng can thiệp và phân bổ quyền năng. Hai replay seed 1504 theo luật mới đã xuất đủ 1.000 tick cho PPO và policy hỗ trợ làng. Dữ liệu vị trí, trạng thái và sự kiện đủ để dựng camera theo cá thể và timeline. Trace Utility AI chi tiết hiện có cho một cá thể được chọn lúc ghi. Replay mẫu nằm ở `runs/training-pilot/replays/frontend/`. [Renderer](scripts/render_replay.py)

## 2026-12-02 — Chạy mô phỏng nền qua VPS

- **Thử qua Tailscale.** VPS 1 vCPU chạy một worker. Local nhận mã job sau **3,37 giây**, rồi tải JSON qua phiên SSH khác. Job Idle seed 1490 hoàn tất **240 tick trong khoảng 5 giây**. Quỹ đạo sinh thái khớp giữa VPS và local, với sai số làm tròn trong reward dưới `1e-12`. Báo cáo `results/training-pilot/vps-async-smoke.json`.
- **Đo một worker.** Phát lại cùng 40 quyết định PPO mất **14,29 giây trên local** và **11,06 giây trên VPS**, giảm khoảng **23% thời gian mô phỏng** trong lượt ngắn. Dùng VPS cho các job mô phỏng độc lập, gửi và nhận artifact theo lô. [Hướng dẫn chạy job nền qua VPS](docs/superpowers/plans/2026-12-02-simulation-server.md#cách-chạy-job-nền-qua-vps)
- **Tiến độ PPO lúc 07:28, giờ Việt Nam.** Lượt local với 4 worker CPU lưu checkpoint **22.528/51.200 quyết định (44%)**. Đánh giá trên 5 seed chạy sau khi train tới ngân sách. Log `runs/training-pilot/ppo-reference-extended.log`.

## 2026-12-02 — Huấn luyện Thiên Đạo trên core đã chốt

- **Giữ nguyên đặc tả đánh giá.** Kịch bản, core, action mask và reward mặc định giữ theo commit `668f640`. Thử các tham số PPO và tầng dự đoán hoặc lập kế hoạch của agent. [Ma trận thử nghiệm](docs/training-pilot.md)
- **Đo máy với rollout 128 mẫu, batch 64, 2 rollout mỗi cấu hình.** Với 4 worker, CPU local đạt 7,62 quyết định/giây, CPU Colab 5,55 và Colab T4 9,55. Pha rollout chiếm 98,0% ở local và 99,5% trên T4, gồm mô phỏng và suy luận policy. T4 nhanh hơn trong lượt ngắn, với thời gian cập nhật trọng số chỉ 0,13 giây trên hai rollout. Chọn CPU local cho PPO theo ưu tiên chạy tại chỗ khi phần lớn thời gian nằm ở rollout. Kết quả thử 2 worker local có nhiễu từ tiến trình thử 512 mẫu còn chạy lúc đó. Báo cáo `results/ppo-pilot-local-short.json` và `results/ppo-pilot-colab-t4.json`.
- **Đo JEPA riêng.** Trên cùng VM Colab, một epoch với 4.704 cửa sổ dữ liệu lưu trữ mất 4,75 giây trên CPU và 2,81 giây trên T4. Dùng mốc này để thiết kế phép đo CPU–CUDA trên dữ liệu core 1.4.0, tính cả thời gian nạp dữ liệu, validation và compute units. Báo cáo `results/jepa-archive-colab-t4-benchmark.json`. [Kế hoạch Colab Pro](docs/gpu-and-frameworks.md)
- **Một seed thăm dò sau 1.024 quyết định.** Seed 1486 qua 400 tick cho thời gian hiện diện thú săn mồi 64 tick với PPO, 88 với Idle và 341 với Kiến tạo gần mồi. PPO đảo preset cây liên tiếp 24 lần và không tạo đàn. Baseline tạo 9 đàn gần mồi, mất đàn đầu ở tick 53 và có lại thú săn mồi ở tick 61. Dùng kết quả như dấu hiệu để kiểm tra tiếp trên seed và checkpoint khác. Báo cáo `results/training-pilot/ppo-early-1024-ecosystem.json`.
- **Lấy mẫu hành động từ cùng checkpoint và seed 1486.** Thú săn mồi hiện diện 225/400 tick với 4 lần tạo đàn gần mồi. Policy dùng 8 lần đổi địa hình. Core ghi 25 người phàm chết do sạt lở và người phàm biến mất từ tick 211. Return 20,62, so với 24,02 khi luôn chọn hành động có điểm cao nhất. Báo cáo `results/training-pilot/ppo-early-sampled-1024-ecosystem.json`.
- **JEPA thăm dò trên kịch bản đã chốt.** Dùng 12 episode đã thu xong, với 2 seed train và 1 seed giữ lại riêng cho lượt nhỏ. Sau 15 epoch với mục tiêu dự báo 3 bước, latent MSE cao hơn mốc giữ nguyên trạng thái 5,4% ở horizon 3 và 82,5% ở horizon 20. Free-Qi từ latent cũng sai nhiều hơn persistence ở các horizon đã đo. Lượt đầy đủ dùng split train 2000–2011 và validation 3000–3003. Báo cáo `results/training-pilot/jepa-small-h3.json`.
- **Planning thăm dò seed 1487.** PPO tham chiếu ở 2.048 quyết định đạt return 81,49 và có thú săn mồi 896/1.000 tick. Planner 1 bước với JEPA thăm dò rút ít hơn 530 linh khí và giảm 4,40 điểm return. Planner 3 bước rút ít hơn 231 và giảm 5,10 điểm. Số đàn thả gần mồi lần lượt 56, 40 và 46. Ở planner 3 bước, thú ăn cỏ vắng mặt cuối lượt. Báo cáo `results/training-pilot/planning-small.json`.
- **Kết quả chọn PPO ở 2.048 quyết định.** Trên 3 seed 1490–1492 và 400 tick, cấu hình gốc và entropy 0,01 có cùng hành động và diễn biến, return 30,28, linh khí dùng 864 và thú săn mồi hiện diện 358 tick/lượt. Baseline Kiến tạo gần mồi đạt 29,82, dùng 352 linh khí và có thú săn mồi 359,3 tick. Giảm `gamma` xuống 0,97 đạt 29,18 và dùng trung bình 4.357,3 linh khí, phần lớn chọn thêm San linh khí. Cấu hình gốc được chọn khi bằng điểm và chi phí. Báo cáo `results/training-pilot/ppo-screen-ecosystem.json`.
- **Tiến độ lúc 06:16, giờ Việt Nam.** PPO cấu hình gốc tiếp tục trên 4 worker CPU. Checkpoint lưu lúc 06:15 đạt **11.264/51.200 quyết định (22%)**. Lượt đánh giá tự chạy sau khi train đủ, dùng seed 1000–1004 với PPO mốc 2.048, PPO cuối và các baseline. Bộ transition đầy đủ cần 64 episode. Hiện có 34 episode train trong thư mục tạm và chưa có manifest hoàn chỉnh. Chapter 05–07 đã có lệnh train JEPA, so planning và xuất diễn biến từng episode. Log `runs/training-pilot/ppo-reference-extended.log`.
- **Điểm nghẽn CPU trong lượt dài.** Mỗi quyết định chạy 10 tick trên một thế giới. Trong 8 rollout cuối tới checkpoint 11.264, thu 512 quyết định tốn khoảng 115–340 giây mỗi rollout, còn cập nhật PPO tốn khoảng 1–3 giây. Bốn worker thu rollout đồng bộ, nên mỗi lượt chờ thế giới xử lý chậm hơn. Một phép đo `cProfile` trên bản sao worker 4 tại tick 160, với 4 quyết định Để yên, cho thấy 2,10/2,13 giây nằm trong core. Phần tick người phàm và tu sĩ chiếm 1,41 giây, gồm nhiều lần duyệt đường đi và chấm lựa chọn Utility AI. Đây là số đo thăm dò của một snapshot để định hướng profiling. [HeavenEnv](god_model/env/heaven.py#L175) · [Utility AI](god_model/core/utility.py#L31)
- **Các hướng thử tiếp theo.** Ghi đối chứng PPO có bộ nhớ, DQN có replay, planner dùng core, các world model và RL phân cấp. Roadmap tách kết quả sinh thái, chi phí linh khí và chi phí compute để so công bằng giữa các hướng. [Roadmap thử nghiệm](docs/training-roadmap.md)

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
