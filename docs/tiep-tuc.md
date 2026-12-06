# Bàn giao gần nhất

**Mốc gameplay ngày 06/12/2026.** Dân và thú có thể chọn đường qua băng dày rồi đổi đường khi băng tan (`8d0f665`). Sau đó phép duyệt ô và các bảng thời tiết được gom lại (`fae4864`), rồi phần scene được dọn và đường import tìm đường được khai báo rõ (`81210b1`). [Changelog](../CHANGELOG.md) ghi nhận replay seed 16 chạy 200 lượt giống từng byte trước và sau lần gom logic.

## Lần theo một hành vi từ thiết kế tới màn hình

1. Tra sheet **Luật thế giới** và **Thiết kế hành vi địa hình** trong [workbook](../learning-rl.xlsx). [Rà soát theo mùa](seasonal-interactions-audit.md) giải thích những tương tác đã được thử.
2. Từ gốc repo, chạy kiểm tra đổi đường khi băng tan bằng môi trường Python của dự án. Hai ca trong [bộ test thời tiết](../tests/test_valley_weather.py) giữ nguyên mục tiêu khi đổi độ dày băng và kiểm tra đường lên bờ của người mắc kẹt.

   ```powershell
   .\.venv\Scripts\python.exe -m pytest -q tests/test_valley_weather.py -k "same_mortal_and_deer_goals or stranded_on_thinning_ice"
   ```

3. Xem [replay khúc sông seed 16](art/ice-crossing-routes-16.mp4) để đối chiếu cách scene thể hiện hai tuyến. Đây là bản quay của mốc đã giao. Khi sửa đường đi, chạy lại core để tạo dữ liệu mới trước khi quay A/B.

## Nếu phiên sau làm việc khác

Chọn hệ thống trong [bản đồ repo](../AGENTS.md). Riêng với RL, [kế hoạch pilot](training-pilot.md) mô tả thí nghiệm lịch sử trên `HeavenEnv`. Để đánh giá lại policy trên thung lũng, dùng [script so checkpoint](../scripts/compare_checkpoint_valley.py) và đối chiếu với [video A/B 51k đã lưu](art/ppo51-current-ab.mp4). Muốn biết một lượt train còn chạy hay đã xong cần kiểm tra log của chính lượt đó.
