# Làm việc tiếp với Mô phỏng Thiên Đạo

Đọc [bàn giao gần nhất](docs/tiep-tuc.md) rồi chọn dòng phù hợp bên dưới. [Workbook](learning-rl.xlsx) giải thích thiết kế và tiêu chí. [Changelog](CHANGELOG.md) ghi những gì đã triển khai. Dùng mã nguồn và kết quả chạy ở phiên bản đang xét để xác nhận hành vi hiện tại.

| Công việc | Sheet cần tra | Điểm vào và cách kiểm tra |
|---|---|---|
| Sinh thái, di chuyển và Utility AI | Thực thể & hệ sinh thái · GOAP v1 · Luật thế giới | [Core](god_model/core/), [luật mô phỏng](docs/core-contract.md), [chạy thế giới theo seed](scripts/run_idle_world.py). So cùng seed, thời lượng và quyền can thiệp. |
| Quyền năng và baseline Thiên Đạo | Linh khí & Thiên Đạo · Năng lực Agent | [Triết lý can thiệp](.agents/skills/thien-dao-stewardship/SKILL.md), [policy điều phối](god_model/env/steward.py), [thử nghiệm nhiều thời lượng](docs/steward-horizons.md). Đối chiếu hành động với thay đổi tài nguyên và kết quả sau can thiệp. |
| Scene, animation và replay | Art Bible · Asset · Mapping log → render | [Kiến trúc frontend](docs/frontend-architecture.md), [hướng dẫn Summer](summer-scene/AGENTS.md), [runtime](summer-scene/runtime/). Khi sửa hình ảnh, phát lại cùng dữ liệu ở cùng góc máy và zoom chơi. |
| Môi trường RL và đánh giá checkpoint | RL - Thành phần & luật · Tiến độ pilot | [Hợp đồng môi trường](docs/rl-env-contract.md), [môi trường thung lũng](god_model/env/valley.py), [so checkpoint với baseline trên core hiện tại](scripts/compare_checkpoint_valley.py). Ghi rõ checkpoint, seed và cấu hình khi báo kết quả. |

## Khi sửa và bàn giao

- Giữ quyết định của từng sinh vật trong phạm vi nó cảm nhận được. Nếu sửa tương tác sinh thái, theo dấu nguyên nhân ở core trước khi đổi chỉ số hay policy.
- Gom logic khi đã thấy lặp lần thứ ba và các nơi gọi có cùng quy tắc. Khi mở rộng một bảng luật hoặc module dùng chung, ghi cách bổ sung trường hợp mới ngay tại điểm mở rộng.
- Cập nhật sheet liên quan khi thiết kế hoặc tiêu chí thay đổi. Ghi thay đổi đã giao cùng bằng chứng vào changelog. Khi điểm tiếp tục dịch chuyển, thay nội dung bàn giao bằng mốc mới, phép kiểm tra có thể chạy lại và việc thực sự còn mở.
