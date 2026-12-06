# Nền frontend Thiên Đạo

### Nhịp phản ứng ở zoom chơi

Chọn một điểm tiếp xúc mà người chơi nhìn được. Cho chuyển động chính đạt đỉnh ở đó, rồi để phản ứng của vật liệu đến sau và lắng xuống. Trong [short của Cobo Makes Games](https://www.youtube.com/shorts/lOTBILVcLJ8), bọt báo trước đất trồi, bờ tung nước rồi cỏ và đá mới lộ. Áp dụng theo vật liệu và theo thời gian replay. Nét vẽ Thiên Đạo đẩy đất dưới ngón tay, giọt mưa chạm đất rồi lan vòng, dăm gỗ rời thân sau nhát chặt. Giao tranh đã có nhịp lấy đà, tiếp xúc và giật lùi riêng. Khi thêm hiệu ứng mới, giữ vị trí và thời điểm trúng đích do core ghi nhận.

[A/B hai nét vẽ trên cùng seed 947600](art/staged-terrain-ab.mp4), cùng camera ở 33 pixel mỗi ô. A nằm bên trái, B bên phải.

[Kiến trúc dự án](../README.md#kiến-trúc-dự-án) nối phần hiển thị dưới đây với core, policy và workbook.

Mở dự án `summer-scene` và chạy mặc định. `game.tscn` gieo thế giới 88×52 ô và chạy trực tiếp bằng core Python. **Space** dừng/phát, **←/→** nhảy một tick, **↑/↓** chỉnh tốc độ từ 0,25× đến 4×. Mức 1× là 2 tick/giây. Lăn chuột để zoom, kéo chuột phải để dịch camera và **Home** để đặt lại khung xem. **F1–F5** và **Q** đổi lớp bản đồ, **B** mở bảng thống kê. Scene làng, bộ thử asset và bộ thử chiến đấu vẫn mở riêng.

| Thành phần | Trách nhiệm |
| --- | --- |
| `god_model/core` | Chạy mô phỏng, sắp thứ tự cập nhật, phát trạng thái và sự kiện. |
| `runtime/replay_source.gd` | Đọc JSONL 1.1, dựng lại địa hình và giữ keyframe gần nhất khi tick không có dữ liệu lớp. |
| `runtime/replay_clock.gd` | Giữ tick, pha nội suy, tạm dừng và tua. Khi chạy liên tục, chuyển tick theo thứ tự. Tua dựng trạng thái tại đích và bỏ các hiệu ứng trước đó. |
| `overlay_preview.gd` | Vẽ bản đồ, thực thể, lớp phủ và HUD. Trong game, thao tác phát/dừng và tua phát tín hiệu cho đồng hồ. |
| `runtime/replay_effects.gd` | Chọn VFX từ khóa sự kiện, tìm tọa độ trong tick hiện tại hoặc tick liền trước và chạy atlas theo thời gian replay. |
| `runtime/replay_game.gd` | Nối nguồn replay, đồng hồ và hai phần hiển thị. |

`configs/` lưu dữ liệu simulation. `assets/art/manifest.json` và `assets/frontend_manifest.json` lưu metadata cho sprite, VFX, HUD, lớp phủ và kỹ năng. Art Bible là tài liệu thiết kế.

Muốn xem replay khác, đặt `replay_path` của scene hoặc chạy engine với đối số người dùng `-- --replay=C:/path/to/episode.jsonl`. Reader hiện nạp các tick của một episode vào RAM. Chạy `uv run python -m scripts.build_summer_demo_replay` để tạo lại replay demo bằng core Python và kịch bản 32×20. Demo ghi các lần san khí theo lịch cố định. Bảng thống kê đếm các hành động thực thi đến tick đang xem.

Khung xem chính 960×640. Cùng một ô logic, nhân vật chiếm ít diện tích hình hơn làng và tông môn. Đỉnh núi được vẽ thành cụm trên địa hình đá, với tỷ lệ và vị trí thay đổi. Zoom chỉ tác động trình bày. Khay lớp phủ và bảng thống kê mặc định ẩn để đất, sông và thực thể có không gian hiển thị. [Tham chiếu bố cục kiểm tra theo yêu cầu của Better Jev Wins](https://dan-or-daniel.itch.io/better-jev-wins)

Video của Jonas Tyroller gợi ý giữ hệ thống tự chứa, nối bằng mã mỏng, quản lý dữ liệu riêng và để simulation quyết định thứ tự thời gian. Trong dự án này, Python giữ luật và Summer đọc replay. Thêm hành vi mới theo nhu cầu cụ thể. Khi đã gặp cùng một mẫu lần thứ ba, xem lại cách dùng trước khi rút thành thành phần chung. [Best Code Architectures For Indie Games](https://www.youtube.com/watch?v=8WqYQ1OwxJ4)


## Thế giới tự vận hành

Mở game.tscn để gieo thung lũng 88 × 52 bằng seed mới. Bản chạy local dùng Python trong .venv của repo. Summer yêu cầu từng tick qua loopback, mặc định Thiên Đạo tự điều phối. Chế độ Manual nhận lệnh tay, còn `--idle` khởi chạy với chế độ tự điều phối đã tắt. Màn hình hiện seed; dùng --seed=<số> sau dấu -- của engine để chạy lại. --replay=<đường dẫn> mở chế độ xem log cũ. Khi chạy trực tiếp, timeline giữ 48 tick gần nhất.

Lăn chuột quanh vị trí muốn quan sát, giữ chuột phải để kéo và Home để xem toàn bản đồ. Đất rừng và sân làng đánh dấu vùng khởi tạo. Cây, thú, công trình và dân số tiếp tục đổi theo core. Chạy thử độc lập bằng python scripts/run_idle_world.py --seed 842106 --ticks 100 trong môi trường dự án.

Bản xem chọn ngoại hình theo ID, giữ pivot chân khi đổi hành động. Ba mẫu tu sĩ có clip ngồi xuống và clip ngồi tụ khí theo bốn hướng. Tọa độ bản đồ quyết định dáng núi; thời gian mô phỏng điều khiển chuyển động mặt sông, gió và vòng thở.

Dùng `python scripts/build_summer_valley_cast.py` để dựng lại các biến thể, hoạt ảnh và atlas từ các sheet gốc đã đóng gói. Danh mục frame nằm ở `summer-scene/assets/art/world_entity_atlas.json`. Bản xem chuẩn bị trạng thái mới trên luồng nền rồi chuyển bộ đệm cho renderer. [Ảnh trong Summer và kết quả đo](valley-readiness.md)
