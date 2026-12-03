# Gỗ, đá, lương thực và đất định cư

**Trạng thái** — Thiết kế POC. Cảnh nghiệm thu là theo chân được một người từ lúc thấy cây, đốn và vác gỗ về, đến khi khung nhà được dựng. Khi làng mất mùa hoặc cạn vật liệu, người xem cũng phải đọc được nguyên nhân qua replay.

WorldBox cho làng thu tài nguyên để xây, nâng nhà khi đủ vật liệu, có vùng làng và ưu tiên cây mọc ở vùng chưa xây. POC mượn cách đọc cảnh này. Luật cấm cây trên nền công trình là lựa chọn riêng của Thiên Đạo. [Changelog WorldBox, các mục 0.2.90 và 0.8.0](https://www.superworldbox.com/changelog).

## Từ nguồn đến kho

| Tài nguyên | Ai có thể lấy, lấy ở đâu | Dùng vào việc gì |
|---|---|---|
| Gỗ | Phàm nhân hoặc tu sĩ đứng cạnh cây trưởng thành, bỏ thời gian đốn. Mất cây đồng nghĩa mất tán lá ăn được. Phần hữu cơ còn lại đi qua cơ chế tàn dư. | Dựng khung, mái và sửa nhà. |
| Đá | Người hoặc tu sĩ đào ở mặt mỏ tiếp cận được. Mỏ hữu hạn, phân cụm theo seed ở sườn núi. | Xây móng, chính điện và sửa nền. Mỏ cạn giữ hình đã khai thác. |
| Lương thực | Thu hoạch ruộng có dưỡng chất, hái lá ăn được hoặc lấy thịt từ xác. Trừ lượng thật tại nguồn. | Phàm nhân ăn, dự trữ qua mất mùa và cấp khẩu phần cho sinh con. Tu sĩ có thể chở lương cho người, vẫn dùng linh khí để sinh tồn. |

Kho gỗ, đá và lương dùng chung phép lấy, mang, giao và kiểm tra sức chứa. Giữ một nguồn số liệu cho kho lương hiện có, gồm sản lượng ruộng, chia suất theo độ đói, cấp lương cho sinh con và Thiên Đạo chuyển lương. Khi kho đầy, phần dư ở lại nguồn hoặc trên người mang. Lô thức ăn có linh khí phải giữ số khí đi kèm khi đổi chỗ và dùng đường tiêu hóa hiện tại khi ăn. Kho, vật rơi và hành trang đều tính vào tổng khí.

## Dựng và duy trì

1. Điều kiện tụ dân hiện tại mở một trại có điểm tập kết nhỏ. Người sáng lập tông môn vẫn cần đạt cảnh giới và tìm thấy địa mạch. Nhờ điểm tập kết, cư dân có chỗ giao vật liệu ngay trước khi có nhà đầu tiên.
2. Trại phát nhu cầu theo số miệng ăn, chỗ ở và hư hỏng. Từng người dùng utility chọn việc theo đói, nguy hiểm, khoảng cách và nguồn đã nhìn thấy. GOAP nối các bước tới nguồn, khai thác, mang về, giao. Khi hai người tranh phần cuối thì chỉ người lấy được hàng mới có hàng để giao. Người chết giữa đường để lại vật đang mang.
3. Phiếu xây giữ footprint, cửa và lối vào. Chỉ một phiếu được giữ một nền. Thi công theo lượng vật liệu thực giao. Thông số thử ban đầu là nhà làng 6 gỗ + 2 đá, chính điện 10 gỗ + 8 đá, mỗi chuyến tối đa 3 đơn vị. Đo thời gian vận chuyển trước khi chốt giá.
4. Hư hỏng do hao mòn hoặc đột kích tạo việc sửa có chi phí. Thiếu vật liệu lâu ngày khiến công trình lần lượt xuống cấp, ngừng phục vụ, thành phế tích. Khi thiếu lương, ưu tiên cấp khẩu phần. Khi bỏ công trình, xử lý tồn kho một lần, để lại vật liệu có thể thu hồi và giải phóng nền sau khi dọn hoặc phế tích phân rã.

## Quy hoạch và trang trí

Core lưu chủ đất, mục đích và footprint. Ranh làng có thể chứa rừng. Nền nhà, sân đá, lối đi và ruộng đang canh tác chặn cây dại. Dùng chung phép kiểm tra khi tạo thế giới, lan hạt, mọc tự nhiên và khi Thiên Đạo tạo cây. Cây đang đứng phải được đốn trước hoặc chọn nền khác. Ô bỏ hoang mở lại theo điều kiện đất và khí hiện có.

- **Bờ nước** dùng cụm sen, lau và đá theo concept. Sen đã có bốn biến thể trang trí nền theo nước nông, không tạo lương thực trong POC.
- **Làng** có thể dựng giếng cạnh sân và hàng rào quanh ruộng sau khi đủ lương dự trữ và gỗ đá. Giếng là trang trí. Đống gỗ, sọt lương và giàn phơi chỉ hiện theo tồn kho hoặc công việc thực.
- **Tông môn** có thể dựng đèn đá hoặc cờ cạnh lối vào khi đã có chính điện. Chọn biến thể theo seed và ID công trình, để trống cửa và hoãn trang trí khi cần sửa. Lưu kết quả để phát lại cùng cảnh.
- **Giao diện** có lớp quy hoạch bật tắt. Chọn kho để xem ba số tồn và chuyến đang tới. Cảnh bình thường thể hiện khai thác, vác, giao hàng và dựng khung bằng chuyển động.

## Thứ tự triển khai và điều kiện bật mặc định

1. Tách phép nhập/xuất từ kho lương hiện tại. Giữ trường food cho replay, HUD và policy cũ. So cùng seed cho thu hoạch, ăn, sinh con và quyền năng chuyển lương.
2. Thêm mỏ, gỗ thân cây, hành trang và đống hàng. Test tranh nguồn, kho đầy, chết giữa đường, ngập và tải lại. Đối soát lượng đầu vào với nguồn còn lại, tồn, công trình và lượng tiêu hao có lý do. Bảo toàn linh khí ở mọi bước.
3. Gắn phiếu xây vào hai luồng lập làng và lập tông môn. Test hai công trình tranh nền, bốn đường sinh cây, giải phóng nền và mọc lại. Replay ghi nguồn, đích, tài nguyên, số lượng, hoàn thành và hư hỏng.
4. Chạy ít nhất 8 cặp seed × 500 tick, A lập làng như hiện tại, B dùng tài nguyên và quy hoạch. Có vùng đủ vật liệu, thiếu đá, mất mùa và sau đột kích. Đo thời gian tới nhà đầu tiên, số làng/tông môn hoạt động, ngày thiếu lương, chết đói, diện tích rừng và số lần sửa thành công.
5. Chỉ bật mặc định khi sổ tài nguyên và khí khớp, cây mọc trên nền bị chặn bằng 0, vùng đủ nguồn tự hoàn thành cả làng lẫn tông môn và replay chỉ rõ vì sao vùng thiếu nguồn đình trệ. Chạy lại baseline Thiên Đạo trước khi đổi dữ liệu train.
