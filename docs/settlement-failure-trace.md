# Vì sao công trường thiếu hàng và làng mất dân

Đối chứng là **hai bản đều bật hệ tài nguyên**, cùng seed 3401–3408, chạy 500 lượt với Thiên Đạo đứng ngoài. Bản trước sửa là commit `4626427`. Chạy lại cả tám seed tái hiện đúng thời điểm dựng làng và tông môn, số dân sinh ra và số phàm nhân còn sống đã công bố. Giá làng 6 gỗ + 2 đá, giá chính điện 10 gỗ + 8 đá, mỗi lần sửa 1 gỗ + 1 đá.

## Sáu seed thiếu chính điện ở bản trước

| Seed | Trace công trường |
|---|---|
| 3401 | Ba nền. Nền đầu nhận 9/9 đá đã lấy, không thu hoặc nhận gỗ. Hai nền có nguồn gỗ gần nhất lần lượt cách ít nhất 16 và 12 bước trong các mẫu; nền còn lại không thấy gỗ trong 16 bước. |
| 3403 | Một nền mở ở lượt 120, bỏ ở lượt 174. Có đá cách một bước, gỗ cách chín bước, không có chuyến lấy hoặc giao; bốn trong sáu mẫu không có thợ hợp lệ trong năm bước. |
| 3405 | Năm nền. Chỉ nền đầu nhận đá, đủ cả 9 đơn vị đã lấy. Không có chuyến gỗ nào. Bốn nền có nguồn gỗ gần nhất cách 10–16 bước, một nền không có nguồn trong bán kính đo. |
| 3406 | Có tu sĩ đạt điều kiện cảnh giới trong 359 lượt; không có nền tông môn. |
| 3407 | Có tu sĩ đạt điều kiện cảnh giới trong 42 lượt; không có nền tông môn. |
| 3408 | Có tu sĩ đạt điều kiện cảnh giới trong 373 lượt; không có nền tông môn. |

Khoảng cách ở đây là số bước đi được trên đất, có xét nước cản đường. Trace lấy mẫu lúc đặt nền và mỗi mười lượt trong lúc chờ xây. Nguồn tính cả cây có thể đốn, gỗ rơi và phần kho khác có thể chia. Mốc 16 là giới hạn đo của công cụ; “không thấy” chỉ áp dụng trong phạm vi đó. Sự kiện lấy và giao được ghi ở mọi lượt. [Trace gốc](resource-trace-before.json)

Ở 3406, 3407 và 3408, tu sĩ đủ cảnh giới lần lượt có 510, 7 và 335 lượt ra quyết định cá nhân. Trong cả ba seed, **không lần nào AI đưa hành động lập tông môn vào danh sách lựa chọn**. Các lượt độ kiếp hoặc ổn định khí tức có thể giữ nhân vật bận suốt lượt; đạt cảnh giới sớm chưa bảo đảm có người đi tìm núi. Luật cũ chỉ chấm mục tiêu lập tông môn khi đã thấy địa hình thích hợp; nó thiếu việc đi thăm dò khi chưa thấy núi. [Trace lựa chọn](resource-baseline-decisions.json)

## Bốn seed mất hết phàm nhân ở bản trước

| Seed | Ban đầu | Sinh | Thức tỉnh thành tu sĩ | Chết đói | Chết già | Ca chết đói có kho còn lương trong 5 bước |
|---|---:|---:|---:|---:|---:|---:|
| 3402 | 27 | 5 | 5 | 27 | 0 | 16 |
| 3403 | 27 | 0 | 6 | 21 | 0 | 14 |
| 3407 | 27 | 16 | 12 | 28 | 3 | 20 |
| 3408 | 27 | 0 | 3 | 24 | 0 | 17 |

Số dư bằng 0 ở cả bốn dòng. Dân thức tỉnh vẫn sống ở thời điểm chuyển nhóm. Số lương lân cận được đọc cuối lượt xảy ra cái chết, tại vị trí cuối đã ghi của người đó. Đây là bằng chứng về khả năng tiếp cận theo địa hình; rủi ro trên đường, HP và việc người khác lấy lương vẫn ảnh hưởng đến khả năng ăn được.

Trong 100 ca chết đói của bốn seed này, quyết định cá nhân cuối cùng là đi làm việc tài nguyên 56 lần, đứng yên 35 lần, chạy trốn 8 lần và ăn lương kho 1 lần. Core cũ còn trừ HP khi người ăn vừa đủ khẩu phần cuối từ độ no; cùng lượng lương đó lấy từ hàng đang mang thì tránh được sát thương. Test hồi quy kiểm tra trực tiếp ca một người còn 1 HP và đúng một khẩu phần.

## Các thay đổi đã thử

- Tu sĩ đủ cảnh giới có thể thăm dò khi chưa thấy núi. Khi đang xây mà thiếu gỗ, người đi lấy hàng có thể đi xa hơn, nhớ vị trí cây từng thấy và tìm đường về kho đã biết. Tầm nhìn tìm vật liệu mới vẫn là năm bước. [Trace sau sửa thăm dò và ưu tiên ăn](resource-trace-scouting.json).
- Người thiếu bữa ưu tiên nguồn ăn gần và chỉ lĩnh khẩu phần đi đường khi có mặt tại kho còn lương. Sửa lỗi mất HP dù đã ăn đủ. Đồng thời sửa phép so bạn đời theo ID: bảng thực thể có thể trả về hai đối tượng Python khác nhau cho cùng một người. Trong thử nghiệm này, cả tám seed lập được tông môn nhưng cả tám đều hết phàm nhân ở lượt 500. [Trace sau sửa khẩu phần và ID cha mẹ](resource-trace-rations.json).
- Cho hai phàm nhân trưởng thành nhìn thấy nhau quay về làng đã xây để dùng khoản lương dành cho gia đình. Khi khẩn cấp, phàm nhân có thể ăn phần vừa thu tại ruộng, trừ sản lượng và dưỡng chất qua cùng phép thu hoạch. Sinh con vẫn cần hai ID khác nhau và lương thực thật.

Trong tệp trace, mỗi dòng `outcomes` ghi lượt, ID, nguyên nhân chết, tuổi, độ no trước lượt, lương kho và lá ăn được trong năm bước. Mỗi dòng `sites.*.samples` ghi lượt, gỗ trong kho, đá trong kho, khoảng cách tới nguồn gỗ, khoảng cách tới nguồn đá và số thợ hợp lệ trong năm bước. Số lượt trong báo cáo bắt đầu từ 1.

## Kết quả lượt cuối

Bản B cho phép lấy khẩu phần cho chuyến khứ hồi từ kho và dùng lương thật ở trại đang xây để nuôi con. Đối chứng C giữ nguyên bản A, chỉ sửa việc nhận dạng bạn đời theo ID. Bảng ghi lượt hoàn thành chính điện đầu tiên và số phàm nhân còn sống sau 500 lượt. Dấu gạch là chưa hoàn thành.

| Seed | Chính điện A → B | Dân A | Dân C | Dân B |
|---|---|---:|---:|---:|
| 3401 | — → 246 | 11 | 0 | 4 |
| 3402 | 336 → 192 | 0 | 0 | 0 |
| 3403 | — → — | 0 | 0 | 0 |
| 3404 | 116 → 295 | 13 | 3 | 0 |
| 3405 | — → 180 | 6 | 0 | 0 |
| 3406 | — → 234 | 4 | 0 | 0 |
| 3407 | — → 279 | 0 | 0 | 4 |
| 3408 | — → — | 0 | 0 | 0 |

Cả tám thế giới B đều dựng được làng. A/C/B ghi nhận lần lượt 189/164/126 ca chết đói. Số sinh và số lượt thức tỉnh cũng thay đổi, nên tổng số ca chết đói không đo được xác suất chết của từng người. So với C, B còn người ở hai seed thay vì một, nhưng mất nhóm từng sống ở 3404. Làng tự duy trì dân số vẫn là vấn đề mở. Giữ hệ tài nguyên ở preset thử nghiệm. Hai seed còn thiếu chính điện đều đã mở công trường. Ở 3403 có nền nhận 9 đá nhưng chỉ 3 gỗ. Trong 500 lượt, 3403 mở 11 nền và 3408 mở 19 nền. Lượng gỗ giao cộng dồn cao nhất ở một nền lần lượt chỉ là 4 và 1, trong khi mỗi chính điện cần 10. Cần kiểm tra việc chọn nền gần gỗ và giữ người đi lấy hàng trước khi thay giá.

[Bản A](resource-trace-before.json) · [Đối chứng chỉ sửa ID](resource-trace-identity-control.json) · [Bản B](resource-trace-camp.json) · [Đối soát hàng hóa](resource-ledger-recheck.json). Các thử nghiệm trung gian gồm [hẹn về làng](resource-trace-family.json) và [khẩu phần khứ hồi](resource-trace-trip.json). Tái chạy bằng python -m scripts.trace_resource_failures runs/check.json ở thư mục gốc. Đây là các seed chẩn đoán đã dùng trong lúc sửa, chưa phải mẫu độc lập.
