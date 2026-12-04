# Gỗ, đá, lương thực và đất định cư

**Trạng thái** — POC đã chạy trong core 2.8, preset `resource-valley-v1`. Để xem trực tiếp trong Summer, thêm `-- --idle --settlement-resources` sau các tham số khởi chạy engine. Trong **Lớp bản đồ → Đất và kho**, chọn nền công trình để đọc tồn kho và chuyến hàng. [Ảnh chụp từ replay](art/settlement-hauling.png).

Để ghi một replay mới trên Windows:

```powershell
.venv/Scripts/python.exe scripts/run_idle_world.py --seed 3401 --ticks 500 --settlement-resources --replay-out runs/settlement-3401.jsonl
```

**Luật đang chạy.** Kho trại chứa lương từ trước khi xây xong. Kho gia đình cấp một suất sinh con khi có đủ chi phí và còn dư sáu phần lương. Người vận chuyển có thể ăn lương đang mang khi đói. Một chuyến chở tối đa ba gỗ/đá, hoặc thu đến 12 phần lương. Mức lương cao hơn là thay đổi sau thử nghiệm vì luân phiên lấy hàng, đi đường và giao hàng tiêu tốn nhiều lượt lao động. Người nhận việc biết nguồn trong năm bước, nhớ kho cũ khi về và có thể chở vật liệu thừa từ kho lân cận.

POC dành một ô nền và một ô tiếp cận/ruộng cho mỗi công trình. Việc trồng cây, lan hạt và kiến tạo cây đều xét đất dành chỗ. Nhà cần 6 gỗ + 2 đá, chính điện 10 gỗ + 8 đá. Một người có mặt mới thi công được. Sửa nhà sau 60 tick hao mòn hoặc sau đột kích tốn 1 gỗ + 1 đá. Trại có 35 tick chờ người quay lại. Bỏ đất hoặc công trình ngập sẽ giải phóng nền, để lại tồn kho và thu hồi một phần vật liệu xây. Đất mở lại ngay lúc bỏ công trình trong bản POC. Giếng, hàng rào và đèn đá tiêu thêm 1 gỗ + 1 đá khi có dư.

Để tái lập đối chứng cuối:

```powershell
.venv/Scripts/python.exe -m scripts.audit_settlement_resources --seeds 3401 3402 3403 3404 3405 3406 3407 3408 --ticks 500 --output runs/settlement-family-pairs.json
```

**Kết quả đối chứng cuối.** A dùng cơ chế cũ và có làng từ tick 0. B bắt đầu bằng trại và xây làng ở cả tám seed (tick 22–113, trung vị 53). B có sáu làng hoạt động ở năm seed và một tông môn hoạt động ở một seed lúc kết thúc. Bốn seed còn cả phàm nhân và làng hoạt động. Trên cùng tám bản đồ, A có 12 làng, 13 tông môn hoạt động và 54 phàm nhân; B có 34 phàm nhân. Các lượt B ghi nhận 114 ca sinh phàm nhân và 160 lần sửa làng/tông môn. Cả hai giới đều giao đủ ba mặt hàng. Phép thử kiểm tra sổ gỗ, đá, lương, linh khí và nền cấm cây mỗi tick ở B. [Số liệu từng seed](settlement-family-pairs.json).

Giữ preset thử riêng. Bước cân bằng kế tiếp là truy vết sáu seed chưa xây được chính điện, xác định mỗi công trường thiếu người xây, thiếu gỗ hay thiếu đường giao. Cũng cần đo riêng thế hệ phàm nhân sau đợt khai thác đầu. Các mục dưới đây lưu thiết kế ban đầu và tiêu chí đánh giá.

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

Đợt truy vết 2.8.1 giữ giá hiện tại. Trại làng đang xây có thể cấp lương nuôi con nếu đủ dự trữ và có hai người trưởng thành. Xem [lượt xây đầu, đường giao hàng và số dân từng seed](settlement-failure-trace.md).

Core 2.8.2 thêm đất canh tác quanh ruộng, gia đình tự góp lương, trì hoãn thức tỉnh trong thời gian chăm con và cam kết giao hàng cho công trường đang xây. [Kết quả thử từng luật và kiểm tra 1.000 lượt](settlement-household-trials.md).
