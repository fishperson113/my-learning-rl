# Trước khi triển khai

Đọc mốc mới nhất trong [changelog](CHANGELOG.md), chọn dòng trong [kiến trúc dự án](README.md#kiến-trúc-dự-án) và tra sheet được chỉ ra. Trước khi sửa, xác định hệ thống chịu trách nhiệm, kết quả cần quan sát và phép thử có thể tái lập trước/sau.

- **Core, Utility AI, quyền năng** — chọn test cho luật đang sửa và giữ cùng seed khi chạy A/B. Theo dấu nguyên nhân ở core trước khi điều chỉnh policy.
- **Scene và asset** — kiểm tra Art Bible, trường dữ liệu replay và cách hiển thị ở zoom chơi. So hai bản bằng cùng log khi chỉ thay hình ảnh.
- **RL** — ghi rõ đặc tả môi trường, checkpoint và bộ seed. Đối chiếu với baseline trên cùng core.
- **Python** — chạy `uv run --locked --inexact ruff check god_model scripts tests` và pytest cho phần vừa sửa. Khi chuẩn bị giao, chạy cả bộ test.
- **Bàn giao** — cập nhật sheet khi quyết định thiết kế đổi. Ghi bằng chứng và điểm còn mở ngay tại mục mới nhất trong changelog. Sửa bản đồ trong README khi trách nhiệm module thay đổi.

Gom logic ở lần lặp thứ ba khi các nơi gọi có cùng quy tắc. Ghi hướng mở rộng ngay tại bảng luật hoặc module đã gom.
