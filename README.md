# Mô phỏng Thiên Đạo

## Kiến trúc dự án

[Workbook](learning-rl.xlsx) giữ quyết định thiết kế. Mỗi dòng bên dưới nối một phần thiết kế với hệ thống thực thi và cách quan sát kết quả. [Changelog](CHANGELOG.md) giữ mốc bàn giao và bằng chứng của từng thay đổi.

Trong game trực tiếp, [scene](summer-scene/runtime/replay_game.gd) gửi lựa chọn Auto hoặc lệnh tay qua [kết nối tới Python](summer-scene/runtime/idle_link.gd). [Tiến trình mô phỏng](scripts/run_idle_world.py) cập nhật thế giới. Khi xem lại, scene đọc các bản ghi qua [cùng bộ giải mã](summer-scene/runtime/replay_source.gd). Vì vậy, sửa luật ở core, sửa cách chọn quyền năng ở policy, và sửa cách thể hiện kết quả ở scene.

| Công việc | Sheet cần tra | Điểm vào và cách kiểm tra |
|---|---|---|
| Sinh thái, di chuyển và Utility AI | Thực thể & hệ sinh thái · GOAP v1 · Luật thế giới | [Core](god_model/core/), [luật mô phỏng](docs/core-contract.md), [chạy thế giới theo seed](scripts/run_idle_world.py). So cùng seed, thời lượng và quyền can thiệp. |
| Quyền năng và baseline Thiên Đạo | Linh khí & Thiên Đạo · Năng lực Agent | [Triết lý can thiệp](.agents/skills/thien-dao-stewardship/SKILL.md), [policy điều phối](god_model/env/steward.py), [thử nghiệm nhiều thời lượng](docs/steward-horizons.md). Đối chiếu hành động với thay đổi tài nguyên và kết quả sau can thiệp. |
| Scene, animation và replay | Art Bible · Asset · Mapping log → render | [Kiến trúc frontend](docs/frontend-architecture.md), [hướng dẫn Summer](summer-scene/AGENTS.md), [runtime](summer-scene/runtime/). Khi sửa hình ảnh, phát lại cùng dữ liệu ở cùng góc máy và zoom chơi. |
| Môi trường RL và đánh giá checkpoint | RL - Thành phần & luật · Tiến độ pilot | [Hợp đồng môi trường](docs/rl-env-contract.md), [môi trường thung lũng](god_model/env/valley.py), [so checkpoint với baseline trên core hiện tại](scripts/compare_checkpoint_valley.py). Ghi rõ checkpoint, seed và cấu hình khi báo kết quả. |
| Dữ liệu học, JEPA và planning | RL - Thành phần & luật · Tiến độ pilot | [Dữ liệu chuyển trạng thái](god_model/data/transitions.py) → [world model](god_model/world_model/) → [planning](god_model/planning/). Đối chiếu phiên bản môi trường, dữ liệu và seed khi so kết quả. |

Mô phỏng để cư dân, bầy thú và các phe tự đưa ra quyết định. Người chơi hoặc agent đóng vai Thiên Đạo, chọn một tác động hữu hạn rồi quan sát hệ quả khi rút tay. Khi đề xuất thay đổi mechanic, quyền năng hoặc bài học RL, dùng [nguyên tắc thiết kế Thiên Đạo](.agents/skills/thien-dao-stewardship/SKILL.md).

### Kiểm tra khi phát triển

GitHub tự chạy **Project checks / Ruff and pytest** cho mỗi push và pull request, dùng Python của repo và cài cả nhóm PPO. [Workflow](.github/workflows/quality.yml) và hook trước push trên máy cùng gọi [một bộ lệnh kiểm tra](scripts/check_quality.sh). Xem kết quả trong tab Actions hoặc ngay trên pull request.

Trên checkout mới, chạy `uv sync --locked --inexact` rồi `git config --local core.hooksPath .githooks`. Nếu có làm PPO, thêm `--group ppo` vào lệnh sync. Git kiểm tra khoảng trắng và chạy Ruff trên nội dung Python đã stage. Trước push, Git chạy Ruff và pytest trên checkout hiện tại. Bộ luật Ruff tập trung vào lỗi cú pháp, tên chưa định nghĩa và biểu thức dễ gây sai kết quả.

Codex đọc [quy tắc trước khi sửa](AGENTS.md) khi vào phiên và nhắc lại trước thao tác sửa bằng patch, commit hoặc push. Khi Codex báo hook mới, mở `/hooks` trong CLI để xem và tin cậy hai hook của repo.

## Tiêu chí thiết kế cho toàn bộ game

Đọc một thế giới qua những việc xảy ra nối tiếp nhau. Một vùng bị rút khí có thể đổi nơi tu luyện, nguồn thức ăn, tuyến vận lương và lý do hai phe tranh đất. Câu hỏi thiết kế là người chơi có nhận ra điều gì đã đổi, ai có thể phản ứng, và tác động của Thiên Đạo còn lại gì sau khi rút tay. Mỗi seed có quyền đi đến một kết cục riêng.

| Phần game | Khi đối chiếu với video tham khảo hoặc xem replay |
|---|---|
| Bản đồ, vật cản, linh khí, đất và sinh vật | Theo một vùng qua thời gian. Dòng khí, đường đi, tăng trưởng, tiêu thụ và phân hủy phải để lại hậu quả tại các nơi liên quan. |
| Utility AI, GOAP, cư dân và xã hội | Theo một nhu cầu qua nhiều người. Chẳng hạn khi làng thiếu lương, ai biết chỗ lấy, ai chở được, ai ăn và ai phải rời đi? |
| Tu luyện, tông môn, yêu tộc và giao tranh | Theo nguồn lực hai bên tranh và hậu quả sau trận. Địa hình, nhân chứng, đòn trượt, bên rút lui và đất bị bỏ lại đều có thể đổi câu chuyện. |
| Thiên Đạo và RL | So chờ, ra tay và rút tay ở cùng thời điểm. Đánh giá thời cơ, phạm vi, chi phí và tác động dây chuyền. Mất đàn, mất làng hay chiến tranh là những trạng thái để Thiên Đạo quyết định. |
| Hình ảnh, chuyển động, âm thanh, HUD, camera và replay | Ở zoom chơi, theo được dấu hiệu, hành động và hậu quả. Camera có thể trở lại một địa điểm để thấy nó đổi ra sao. Dữ liệu chi tiết nằm trong lớp xem thêm. |

A/B cùng seed giúp truy nguyên hậu quả của một thay đổi. Khi thử một mechanic, ưu tiên kiểm tra luật có nhất quán không và người chơi có hiểu thế giới hơn không. Khi thử một policy Thiên Đạo, mới đánh giá nó điều hòa được thế giới đến đâu.

Mở [Làng thiếu lương](docs/village-choice-lab.html) từ bản tải về để thử dự đoán, so các lựa chọn của Thiên Đạo và theo dấu dân làng. [Báo cáo thử nghiệm](docs/village-choice-trials.md) có kết quả theo seed và lệnh tái lập.

Dùng Python 3.11 và `uv sync` để tạo môi trường notebook. Notebook hiện chứa mục tiêu và bài tập cần triển khai. Dependencies mô hình sẽ được thêm ở chương sử dụng.

## Thứ tự triển khai và freeze

1. Triển khai chương 00 và 01 trước. Bật thành phần theo thứ tự linh khí → cây → thú ăn cỏ → thú săn mồi → người phàm → tu sĩ. Chỉ thêm nhóm kế tiếp sau khi kiểm tra nhóm hiện tại.
2. Freeze core khi đạt các tiêu chí trong [hợp đồng core](docs/core-contract.md). Ghi nhận mốc freeze và phiên bản core trước khi triển khai Gymnasium.
3. Chốt hợp đồng môi trường RL ở chương 02 trước khi train. Lưu đặc tả và phiên bản cùng checkpoint.
4. Chạy baseline và PPO trước khi thu dữ liệu JEPA và thử planning. Đánh giá các policy trên cùng bộ seed tách khỏi train.

Core chương 00–01 được freeze ở phiên bản `1.0.0`. Chạy `uv run python scripts/check_core.py` để đối chiếu [cấu hình tham chiếu](configs/core-reference.json).

[Kịch bản cận chiến ô kề](configs/adjacent-melee-scenario.json) bật core `1.1.0` bằng cờ `rules.melee_range = 1`. So vị trí tạo thú gần và xa mồi bằng `uv run python scripts/check_predator_balance.py --melee --birth-energies 4 8 12 16 20 24 28 32`.

[Kịch bản blueprint](configs/blueprint-scenario.json) bật core `1.3.0` và là mặc định của NB03. Đổi preset miễn phí và điều chỉnh mức linh khí cần cho cá thể sinh sau. Dùng checkpoint PPO được huấn luyện với đặc tả mới. Đặt `SCENARIO_PATH = None` để chạy kịch bản tham chiếu cũ.

Khi thêm thực thể, sửa luật sinh thái hoặc đổi quyền năng của Thiên Đạo, dùng [skill playtest cân bằng feature](.agents/skills/feature-balance/SKILL.md). Kịch bản đã chốt cho lượt PPO thử nằm ở [utility-playtest-scenario.json](configs/utility-playtest-scenario.json). Xem các đối chứng và quyết định trong [changelog](CHANGELOG.md).

## Chương 00. Core mô phỏng headless

- **Mục tiêu**. Xây lưới linh khí int64, thứ tự tick, RNG tách luồng và kiểm tra bảo toàn năng lượng.
- **Notebook**. [00_core.ipynb](notebooks/00_core.ipynb)
- **Package**. `god_model/core/`.

## Chương 01. Hệ sinh thái và Utility AI

- **Mục tiêu**. Bật từng nhóm thực thể theo cấu hình, thêm Utility AI tu sĩ, kiểm tra sức khỏe thế giới và hoàn tất mốc freeze core.
- **Notebook**. [01_utility_ai.ipynb](notebooks/01_utility_ai.ipynb)
- **Package**. `god_model/core/`.

## Chương 02. Môi trường RL và baseline

- **Mục tiêu**. Bọc core bằng Gymnasium. Chốt reset/step, observation nhiều lớp, action loại × vùng, action mask và các thành phần reward. Đo baseline đứng yên và luật tay trên cùng bộ seed.
- **Notebook**. [02_rl_env.ipynb](notebooks/02_rl_env.ipynb)
- **Package**. `god_model/env/`.
- **Kiểm tra trên CPU**. Chạy `uv run python scripts/evaluate_baselines.py` hoặc notebook chương 02. [Hợp đồng môi trường](docs/rl-env-contract.md).

## Chương 03. PPO

- **Mục tiêu**. Train PPO có action mask, đo trên bộ seed đánh giá và lưu checkpoint có thể resume.
- **Notebook**. [03_ppo.ipynb](notebooks/03_ppo.ipynb)
- **Package**. `god_model/rl/`.
- **Train trên Kaggle**. Gắn Dataset chứa `god-model-src.zip`, import `03_ppo.ipynb`, bật GPU và Internet để cài dependencies nếu cần. Với `DEVICE = "auto"` và `N_ENVS = "auto"`, NB03 đo CPU/CUDA với 1, 2 và 4 môi trường khi quota CPU cho phép. Nó lưu `ppo-calibration.json` và dùng cấu hình có nhiều quyết định/giây nhất. Có thể đặt `DEVICE = "cuda"` để chỉ thử GPU, hoặc điền cả hai thông số để bỏ qua bước đo.
- **Ngân sách**. Train mặc định 51.200 quyết định với 512 mẫu mỗi rollout và ghi checkpoint mỗi 8.192 quyết định. Mạng của lượt train chính khởi tạo từ seed train. Đánh giá cuối dùng seed 1000–1004.
- **Output từng lượt**. NB03 in dòng `PPO output` với thư mục `ppo-runs/<id>` dưới `/kaggle/working`. Thư mục đó chứa checkpoint, báo cáo calibration, báo cáo PPO và ZIP transition. Chạy lại tạo thư mục mới và giữ các lượt cũ để đối chiếu.
- **Tải file**. Cell cuối NB03 hiện link cho các file đã ghi. Nếu Kaggle trả về 404 cho link trực tiếp, tải file tương ứng từ tab **Output** trong thư mục ở dòng `PPO output`.
- **Tiếp tục train**. Giữ `ppo-v1.zip` của lượt cần tiếp tục. Khi mở phiên mới, gắn Dataset chứa checkpoint và điền `RESUME_FROM` bằng đường dẫn file đã mount. Giữ seed và cấu hình môi trường. Chế độ `auto` đọc loại thiết bị và số worker từ checkpoint, kể cả checkpoint cũ dùng một worker. `STEPS` là số quyết định chạy thêm.
- **Kiểm tra GPU**. NB03 in thiết bị của trọng số tại `[PPO device]`, tên GPU tại `[PPO CUDA]`, rồi tách thời gian thu rollout và cập nhật mạng tại `[PPO timing]`. Game loop vẫn chạy trên CPU. Notebook dùng PyTorch CUDA của Kaggle nếu đáp ứng yêu cầu SB3 và lấy phiên bản thư viện RL từ `configs/requirements-kaggle-ppo.txt`.
- **Kiểm tra nhanh trên CPU**. `uv run --group ppo pytest -q tests/test_ppo.py`. Train local bằng `uv run --group ppo python scripts/train_ppo.py`.
- **Đo throughput**. `uv run --group ppo python scripts/benchmark_ppo.py` thử các cấu hình của máy với cùng 512 mẫu mỗi rollout. Thêm `--device cuda` để chỉ đo GPU.
- **Pilot trên kịch bản Utility AI**. Dùng `--scenario configs/utility-playtest-scenario.json` trong script benchmark, train và thu transition. Xem biến thể PPO, JEPA và seed tại [kế hoạch pilot](docs/training-pilot.md).

## Chương 04. Dữ liệu transition

- **Mục tiêu**. Thu transition từ baseline và PPO. Lưu seed, phiên bản môi trường và thông tin nguồn policy.
- **Notebook**. [04_transitions.ipynb](notebooks/04_transitions.ipynb)
- **Package**. `god_model/data/`.
- **Thu trên CPU**. `uv run python scripts/collect_transitions.py --zip` thu policy đứng yên, luật tay và lấy mẫu hành động hợp lệ. Thêm `--group ppo` sau `uv run` và `--checkpoint <file.zip>` sau tên script để thu thêm PPO từ checkpoint.
- **Kaggle**. Notebook chương 03 mặc định thu transition sau train và xuất `transitions-<training_steps>.zip` cùng checkpoint và báo cáo PPO trong thư mục của lượt chạy. Có thể chạy notebook chương 04 riêng để thu lại từ cùng checkpoint.
- **Định dạng**. Mỗi file NPZ là một episode. Với `T` hành động, `observation`, `action_mask` và `total_energy` có `T+1` mốc. Chuyển trạng thái thứ `t` là `observation[t], action[t], observation[t+1]`. `manifest.json` lưu đặc tả môi trường, thứ tự cột reward, nguồn policy, seed theo tập và SHA-256 từng file. Đọc bằng `numpy.load(path, allow_pickle=False)`.

## Chương 05. World model JEPA

- **Mục tiêu**. Huấn luyện encoder và predictor trên trạng thái lưới. Kiểm tra rollout, sụp biểu diễn và probe tổng năng lượng.
- **Notebook**. [05_jepa.ipynb](notebooks/05_jepa.ipynb)
- **Package**. `god_model/world_model/`.
- **Train từ transition**. `uv run --group ppo python scripts/train_jepa.py --dataset data/transitions --checkpoint checkpoints/jepa-h3.pt --train-horizon 3 --device auto`. Báo cáo đi cùng checkpoint so dự báo 1, 3, 5, 10 và 20 quyết định với persistence.

## Chương 06. Planning với world model

- **Mục tiêu**. Dùng world model để tính trước hành động, so sánh reward và chi phí can thiệp với PPO thuần.
- **Notebook**. [06_planning.ipynb](notebooks/06_planning.ipynb)
- **Package**. `god_model/planning/`.
- **So planning với PPO**. Dùng `scripts/evaluate_planning.py` với `--ppo` và `--jepa` trỏ đến hai checkpoint cùng đặc tả môi trường. Thêm `--replay-dir` để lưu JSONL theo seed và policy.

## Chương 07. Đánh giá và tương thích

- **Mục tiêu**. Chạy hồi quy với seed cố định, kiểm checkpoint cũ khi tắt feature mới và xuất log JSONL của episode đánh giá.
- **Notebook**. [07_evaluation.ipynb](notebooks/07_evaluation.ipynb)
- **Package**. `god_model/eval/`.
- **Đọc diễn biến từng lượt**. Dùng `scripts/evaluate_ecosystem.py` với `--ppo ten=checkpoints/ppo-v1.zip` để so checkpoint với các baseline trên cùng seed. Thêm `--replays` để lưu JSONL phục vụ phát lại.

## Chạy trên Kaggle

Dùng `uv run python scripts/pack.py` để tạo `dist/god-model-src.zip`. Upload ZIP này vào một Kaggle Dataset, tạo version mới mỗi khi cập nhật code rồi gắn Dataset vào notebook. Có thể upload nguyên ZIP hoặc nội dung đã giải nén. Import [00_core.ipynb](notebooks/00_core.ipynb) vào Kaggle và chạy với CPU. Cell đầu tự tìm mã nguồn trong `/kaggle/input`. Nếu gắn nhiều bản, đặt `SOURCE_DATASET` thành đường dẫn mount của bản cần dùng. Log được ghi vào `/kaggle/working`.

[01_utility_ai.ipynb](notebooks/01_utility_ai.ipynb) chạy kịch bản hệ sinh thái tham chiếu từ cùng Dataset nguồn.

Khi có dữ liệu đầu vào, chạy `uv run python scripts/pack.py --data <thu-muc-du-lieu>` để tạo thêm `dist/god-model-data.zip`. Giải nén gói dữ liệu, upload nội dung cùng manifest vào Dataset riêng rồi gắn vào notebook. Cell đầu cung cấp `data_root` để đọc file bằng `data_root / "ten-file"`. Đặt `DATA_DATASET` nếu gắn nhiều Dataset dữ liệu. Bản core hiện dùng NumPy có sẵn trong môi trường notebook.

Dùng CPU cho mô phỏng, baseline và hồi quy. Chuyển sang GPU khi train mạng. Tách source, dataset transition và checkpoint khi chuyển giữa các phiên. Lưu trọng số, optimizer, bộ đếm bước, RNG và đặc tả môi trường để resume. Ghi JSONL cho các episode đánh giá hoặc episode được chọn.

## Kết nối Google Colab từ WSL

Dự án trên máy này dùng Google Colab CLI trong WSL Ubuntu với Application Default Credentials (ADC). Kiểm tra kết nối từ PowerShell bằng lệnh sau.

```powershell
wsl.exe -d Ubuntu --cd /mnt/c/workspace/my-learning-rl -- bash -lc 'colab --auth=adc sessions'
```

Trong Ubuntu, chạy `colab --auth=adc sessions` trực tiếp. Với một script Python độc lập, `colab --auth=adc run <script.py>` tạo runtime CPU và tự dừng runtime sau khi chạy. [Tài liệu Google Colab CLI](https://github.com/googlecolab/google-colab-cli)

`configs/` chứa cấu hình thực nghiệm, `scripts/` chứa entry point triển khai theo từng chương, `tests/` chứa kiểm tra hợp đồng. Các thư mục `data/`, `checkpoints/`, `runs/`, `results/`, `dist/` và `downloads/` dành cho đầu ra và dữ liệu cục bộ.
