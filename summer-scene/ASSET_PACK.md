# Thiên Đạo · Bộ asset v2

Scene `res://asset_preview.tscn` trong Summer Engine. Phím **1–7** phát quyền năng, **A** đổi động tác thú, **D** đổi hướng, **E** thử VFX sinh thái, **R** duyệt sự kiện mẫu từ replay, **Q** bật/tắt lớp linh khí và **Space** tạm dừng. Rê chuột lên ô để xem giá trị linh khí gốc.

## Sprite và quyền năng

`assets/art/manifest.json` mô tả khung 64×64, điểm neo chân (32, 52), lọc nearest, các hướng, tốc độ, vòng lặp và frame tác động. Hai sprite LPC được ghép lớp, đổi bảng màu và đóng gói lại. Người phàm có thêm pose làm việc và ăn. Hươu và sói dùng lại dáng và màu prop từ concept, có sáu clip bốn hướng, gồm đứng yên, đi, chạy, ăn, đánh và ngã. Clip đứng của tu sĩ dùng pose trung tính nhích nhẹ một pixel và clip ngã LPC dùng chung một hướng. Bóng chân được tách thành texture riêng.

Bảy VFX chạy một lần gồm Thiên kiếp, Kiến tạo, San linh khí, Đổi địa hình, Đổi bản thể, Hỗ trợ làng và Chỉ Dẫn. Thiên kiếp dùng lõi trắng viền tím cùng hiệu ứng va chạm tại điểm đánh. Manifest lưu khóa sự kiện để trình phát gắn từng VFX vào đúng tick.

Atlas sinh thái có 12 VFX, gồm chạm đòn, sinh trưởng, sinh từ linh khí, chết, thức tỉnh, đột phá, tỏa khí, cây đổ, lập hoặc bỏ làng và tông môn. Dùng `attack` để kích clip đánh và đặt VFX tại mục tiêu. Dùng `death` để phát clip chết đúng một lần theo ID. Các state `hunt` và `fight` dùng pose chờ trong lúc chưa có sự kiện tấn công.

## Shader và dữ liệu linh khí

Shader gồm lớp mật độ linh khí theo ô, quầng linh khí cục bộ, mặt nước, sét Thiên kiếp, tán cây đung đưa theo lưới pixel và hiệu ứng sprite (viền, chớp va chạm, tan biến). Lớp mật độ lấy 11 mốc từ replay `1504-food-support` (tick 200–300). Các mức hiển thị dùng chung ngưỡng 150, 160, 172 và 260 để màu giữa các tick có thể so sánh. Gallery thử VFX trực tiếp hoặc lấy sự kiện, tick và tọa độ thật từ 12 mẫu replay. Đồng hồ của bảng mật độ và phần thử VFX vận hành độc lập. Trình phát replay đầy đủ vẫn cần nối các atlas và VFX vào timeline.

## Nguồn

- `assets/art/LPC_CREDITS.csv` lưu tác giả, URL và lựa chọn giấy phép của từng lớp nguồn. Manifest ghim phiên bản nguồn LPC. Các lớp có giấy phép CC BY-SA 3.0 được sử dụng theo CC BY-SA 3.0. Các lớp chỉ có lựa chọn OGA-BY trong hai nhóm này được sử dụng theo OGA-BY 3.0.
- `../docs/art/asset-sheet-source-v1.png` là nguồn của sáu đạo cụ, dựa trên concept Thiên Đạo. Tile, VFX và shader được tạo trong dự án. Có thể tái tạo atlas bằng `../scripts/build_summer_asset_pack.py`.
- Có thể truyền `--replay runs/training-pilot/replays/frontend/1504-food-support.jsonl` để tái tạo mẫu sự kiện cùng atlas.

## Bộ chiến đấu và UI

Mở `res://frontend_preview.tscn` để thử tám kỹ năng. Bấm vào ô kỹ năng hoặc dùng **1–8**. Phím **D** đổi hướng, nút **Đổi cảnh giới** kiểm tra viền nhận diện, **Space** dừng/phát và thanh kéo xem từng khung hình.

- `assets/frontend_manifest.json` nối khóa kỹ năng với icon, clip nhân vật, pose từng khung, VFX, điểm neo và khung chạm. Bộ mẫu gồm Kiếm kích, Trọng trảm, Khí tiễn, Sóng linh khí, Hộ thể, Lướt bước, Hồi khí và Đỡ đòn. Animator dùng atlas nhân vật hiện có và có clip dự phòng để thay nhân vật về sau. `attack` là ánh xạ mẫu từ core.
- Bộ UI có 28 icon 16×16 cho kỹ năng, quyền năng, tài nguyên và thao tác replay. Tám texture 9-slice dùng chung cho panel, tooltip, nút thường/rê/nhấn/focus/vô hiệu và rãnh thanh. Demo dùng chúng cho inspector, thanh sinh lực/linh khí, khay kỹ năng và thanh tua thử.
- Be Vietnam Pro Regular và SemiBold, nguồn Google Fonts, được nhúng cùng giấy phép SIL OFL 1.1 tại `assets/ui/fonts/`.
- Tái tạo icon, khung và VFX bằng `python scripts/build_summer_frontend_kit.py` từ repo gốc.

Demo dùng chỉ số mẫu và một tu sĩ LPC. Bộ kỹ năng là dữ liệu trình diễn FE. Sát thương, hồi chiêu gameplay và phát theo toàn bộ timeline cần sự kiện từ core. Art Bible trong workbook quy định palette, typography, trạng thái điều khiển và hợp đồng animation dùng chung.

## Lớp bản đồ

Mở `res://overlay_preview.tscn`. Dùng **F1–F5** hoặc nút để chọn Thế giới, Linh khí, Dòng khí, Sinh thái hoặc Tu sĩ. Bấm lại lớp đang chọn để tắt. **Q** đổi giữa cảnh thường và lớp gần nhất, **Esc** tắt và bỏ ghim, **←/→** đổi mốc replay. Rê lên ô để đọc số gốc hoặc bấm để ghim. Thực thể có nút bật/tắt riêng.

- Mỗi chế độ chỉ tô một trường dữ liệu. Màu nằm dưới thực thể và ô chọn. Điểm mất/nhận khí dùng dấu −/+ vì `flow` là thay đổi thuần tại ô. Tỷ lệ mặc định 56% với khoảng chỉnh 20–75%.
- `frontend_manifest.json` chứa khóa lớp, icon, phím, đơn vị, màu, ngưỡng và chú giải. Ngưỡng hiện tại là thang đọc demo cho replay seed 1504. Chúng được giữ cố định khi chuyển qua 11 mốc tick 200–300.
- Tái tạo dữ liệu bằng `python scripts/build_summer_frontend_kit.py --replay runs/training-pilot/replays/frontend/1504-food-support.jsonl`. Demo đọc snapshot và chưa nối vào trình phát replay đầy đủ.

### UI primitive

- Tám PNG 16×16 dưới `assets/ui/` dùng lề 4 px cho 9-slice. Với Control, chọn `StyleBoxTexture` và đặt texture margin mỗi cạnh bằng 4. Với khung độc lập, dùng `NinePatchRect` và đặt patch margin tương ứng. Giữ phần nội dung cách mép theo layout của từng widget. Dùng nearest cho texture pixel.
- `mask_disc.png` và `mask_inset.png` là mask alpha 16×16. Shader `assets/shaders/ui_alpha_mask.gdshader` lấy alpha từ một texture mask riêng và có cờ đảo. Dùng cho texture độc lập hoặc texture đã tách riêng khỏi atlas. Với panel chữ nhật, dùng `clip_contents`; bản đồ demo cắt cả sprite và vùng texture tại biên.
- Giữ các mask, khung, icon và font là asset riêng để tái dùng cho tab, tooltip, avatar, panel cuộn và HUD mới. Art Bible quy định cách dùng và kiểm tra khi kéo giãn.

## Thứ tự hiển thị trong replay

Nền đất, đá, núi và sào huyệt → xác và lương thực → cây và công trình → sinh vật ngoài trời → sinh vật bay → dấu trạng thái, quyền năng và HUD. Trong từng nhóm sprite, sắp theo chân rồi ID. Phàm nhân và tu sĩ dưới đất đứng trong ô cửa được gộp vào nhà. Tu sĩ bay qua ô cửa và yêu thú ở ngoài vẫn hiển thị.

Atlas yêu tộc hiện có hai loài, mỗi loài một hình đứng và một hình ngồi. Hang núi và trại đồng bằng có hai hình riêng. Vệt móng, khí đạn và khiên đã có mẫu, trong khi replay chủ yếu dùng sự kiện attack chung. Bộ hoạt họa đi, đánh, ngã đủ hướng cho từng yêu thú vẫn thiếu. [So mái nhà trong Summer](../docs/art/roof-layer-ab.png)
