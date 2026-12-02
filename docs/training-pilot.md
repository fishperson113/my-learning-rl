# Pilot huấn luyện Thiên Đạo

Giữ cố định core 1.4.0, `HeavenEnv` và [kịch bản Utility AI](../configs/utility-playtest-scenario.json) từ mốc `668f640`. Các phép thử thay tham số huấn luyện và phương pháp chọn hành động. Chấm mọi policy bằng reward mặc định của kịch bản.

| Chặng | Phép thử | Đầu ra |
|---|---|---|
| Đo máy | Cùng số quyết định, batch, seed và số worker, đo rollout và cập nhật mạng riêng với CPU local, CPU Colab và CUDA T4 | Throughput, tỷ lệ thời gian rollout, phiên bản PyTorch và thời gian cấp máy |
| PPO | So cấu hình gốc, entropy 0,01 và horizon với `gamma=0.97`. Dùng cùng seed train 42 và cùng ngân sách ở vòng đầu. Cấu hình được chọn tiếp tục đến 51.200 quyết định theo ngân sách trong workbook | Checkpoint có thể resume, reward, chi phí, số lần Kiến tạo và đảo preset |
| Transition | Thu dữ liệu từ Idle, heuristic, hành động ngẫu nhiên hợp lệ và checkpoint PPO tham chiếu ở 2.048 quyết định. Dùng seed train 2000–2011, validation 3000–3003 | NPZ theo episode và manifest có hash, đặc tả môi trường, nguồn policy |
| JEPA | So mục tiêu dự đoán 1 bước và 3 bước. Đo dự đoán ở 1, 3, 5, 10 và 20 bước với persistence, độ phân tán latent, sai số reward và probe linh khí | Checkpoint và kết quả validation theo horizon |
| Planning | So PPO đã train với PPO dùng JEPA để chọn hành động trước 1 và 3 quyết định. Giữ cùng checkpoint PPO, action mask và seed đánh giá | Chênh lệch reward và chi phí theo cặp, diễn biến hệ sinh thái, JSONL phát lại |
| Hồi quy | Xác nhận resume PPO và hợp đồng core, đối chiếu trạng thái đã chốt với `668f640` | Bộ test, đối chiếu diff và báo cáo episode |

Seed 1490–1492 dùng để chọn biến thể. Seed 1000–1004 dành cho bảng đánh giá cuối cùng, cùng Idle, heuristic hiện có và baseline Kiến tạo gần mồi. So sánh ở cùng horizon và ghi kết quả từng seed. Kiểm tra các chỉ số của hệ sinh thái ngoài return, gồm thời điểm loài biến mất hoặc hồi phục, sinh và chết theo nguyên nhân, đột phá, hành động Thiên Đạo và linh khí can thiệp.

Lưu checkpoint riêng theo biến thể trong `checkpoints/`. Đặt tên báo cáo và JSONL theo policy, seed và số bước train trong `results/` hoặc `runs/`. Những lượt cùng ngưỡng bước mới được dùng để chọn biến thể.

Xem [khảo cứu và kế hoạch thử nghiệm tiếp theo](training-roadmap.md) để so model-free, model-based, planning và RL phân cấp trên cùng core.

[Kế hoạch GPU Colab Pro](gpu-and-frameworks.md) ghi cách dùng kết quả calibration để chọn workload GPU và theo dõi compute units.

## Pilot cân bằng lương thực làng

Dùng [kịch bản làng thiếu lương thực lúc đầu](../configs/village-food-stress-pilot.json) và checkpoint riêng cho môi trường 1.6.0. Agent quan sát kho lương thực, độ no và mana theo ô. Quyền hỗ trợ làng cấp một đợt lương thực có phí. Kho của làng tiếp tục tái tạo theo linh khí tại chỗ. [Kịch bản làng thông thường](../configs/village-ppo-pilot.json) dùng để đo độ nhạy của các cơ chế.

Đối chứng dùng Idle và policy luật tay chọn làng còn ít lương thực khi có người đói. Baseline kiểm tra trước năm quyết định trên bản sao của môi trường rồi chỉ hỗ trợ nếu tăng return dự kiến. Nó dừng ở tick 200. Báo cáo ghi số người còn lại, số ca sinh sau khi ngừng hỗ trợ, độ phủ các loài và tổng linh khí qua 1.000 tick.

```powershell
python -m scripts.evaluate_village_support --scenario configs/village-food-stress-pilot.json --seeds 1500 1501 1502 1503 1504 --lookahead 5 --steps 200 --output results/training-pilot/village-stress-confirmation.json
```

Pilot PPO đầu tiên dùng seed train 42 và ngân sách 4.096 quyết định. So checkpoint với hai baseline trên cùng seed đánh giá. Kịch bản có năm tick mỗi quyết định, nên đánh giá 200 quyết định để so với đối chứng. Đọc riêng điểm đủ ăn, số người sinh sau khi dừng hỗ trợ, chi phí và tỷ lệ để yên khi làng đã ổn.

Kết quả đối chứng xác nhận làng có thể tự duy trì qua 1.000 tick, nhưng hỗ trợ sớm có tác động khác nhau theo seed. Dùng pilot ngắn để kiểm tra agent học tính chọn lọc trước khi tăng ngân sách.

```powershell
python -m scripts.train_ppo --scenario configs/village-food-stress-pilot.json --seed 42 --steps 4096 --rollout-steps 512 --batch-size 128 --checkpoint-every 1024 --checkpoint checkpoints/training-pilot/ppo-village-pilot.zip --report results/training-pilot/ppo-village-pilot.json --train-only
```
