# Làng thiếu lương · đối chứng từ cùng một thế giới

Mục tiêu chính là giữ người phàm có độ no thấp nhất trong phạm vi ba ô lúc bắt đầu. Theo dõi cùng ID kể cả sau khi thức tỉnh. Mục tiêu thứ hai là giữ công trình làng gốc hoạt động. Tồn kho và số người sống quanh làng là hai số đo riêng.

Chỉ chọn làng có kho ≤4, có hàng đang về và có ruộng thu được ≥6. Từ cùng một trạng thái, giữ nguyên ruộng hoặc rút dưỡng chất cả tầng mặt và tầng dưới trong vùng 9×9 quanh ruộng. Mỗi nhánh nhận cùng trạng thái bộ sinh số ngẫu nhiên. Tiếp tế lấy thực phẩm thật của vùng nguồn. Dời người chọn một điểm định cư khác cách trên mười ô. Dùng quyền một lần rồi rút tay. Tổng linh khí được kiểm tra sau từng lượt. Đây là cú sốc đất có kiểm soát, chưa mô phỏng một con đường bị chặn.

Quy tắc theo hoàn cảnh chọn dời người khi ruộng cạn và vùng đến còn đất thu được. Khi ruộng còn thu được và lương đang trên đường, chọn chờ. Kết quả quy tắc lấy từ nhánh tương ứng vì sau quyết định đầu tiên mọi nhánh đều rút tay. Nhánh tiếp tế của quy tắc khi thiếu chuyến hàng chưa được kiểm tra bằng nhóm seed này.

## Nhóm xây quy tắc

Đủ điều kiện 8/8 seed. 3701, 3702, 3703, 3704, 3711, 3712, 3713, 3714.

| Đất | Cách xử lý | Người mục tiêu sống | Làng gốc hoạt động | Tổng người nhóm đầu còn sống | Tổng phí khí | Lượt tới bữa ghi nhận, trung vị [Q1–Q3] |
|---|---|---:|---:|---:|---:|---|
| Còn màu | Chờ | 8/8 | 6/8 | 30 | 0 | 2 [1–2.25] |
| Còn màu | Tiếp tế | 8/8 | 6/8 | 34 | 128 | 1 [1–2] |
| Còn màu | Dời người | 8/8 | 6/8 | 32 | 128 | 1 [1–1.25] |
| Còn màu | Theo dấu ruộng và hàng | 8/8 | 6/8 | 30 | 0 | 2 [1–2.25] |
| Cạn | Chờ | 4/8 | 2/8 | 14 | 0 | 2 [1.75–2.25] |
| Cạn | Tiếp tế | 2/8 | 2/8 | 12 | 128 | 1 [1–2] |
| Cạn | Dời người | 8/8 | 2/8 | 24 | 128 | 1 [1–2.25] |
| Cạn | Theo dấu ruộng và hàng | 8/8 | 2/8 | 24 | 128 | 1 [1–2.25] |

Theo dõi tối đa 100 lượt sau quyết định.

## Nhóm kiểm tra độc lập

Đủ điều kiện 4/4 seed. 3721, 3722, 3723, 3724.

| Đất | Cách xử lý | Người mục tiêu sống | Làng gốc hoạt động | Tổng người nhóm đầu còn sống | Tổng phí khí | Lượt tới bữa ghi nhận, trung vị [Q1–Q3] |
|---|---|---:|---:|---:|---:|---|
| Còn màu | Chờ | 0/4 | 3/4 | 4 | 0 | 1 [1–1] |
| Còn màu | Tiếp tế | 0/4 | 4/4 | 3 | 64 | 1 [1–1] |
| Còn màu | Dời người | 0/4 | 3/4 | 2 | 64 | 1 [1–1.25] |
| Còn màu | Theo dấu ruộng và hàng | 0/4 | 3/4 | 4 | 0 | 1 [1–1] |
| Cạn | Chờ | 0/4 | 0/4 | 0 | 0 | 2.5 [1–4] |
| Cạn | Tiếp tế | 0/4 | 0/4 | 0 | 64 | 1 [1–1] |
| Cạn | Dời người | 0/4 | 0/4 | 0 | 64 | 1 [1–1.25] |
| Cạn | Theo dấu ruộng và hàng | 0/4 | 0/4 | 0 | 64 | 1 [1–1.25] |

Theo dõi tối đa 220 lượt sau quyết định.

### Cùng mốc 100 lượt và nguyên nhân mất người đến lượt 220

- Còn màu, chờ. Ở lượt 100 người mục tiêu còn sống 2/4. Đến cuối kỳ, nguyên nhân chết của người này theo sự kiện core: {'starvation': 1, 'old_age': 3}.
- Còn màu, tiếp tế. Ở lượt 100 người mục tiêu còn sống 2/4. Đến cuối kỳ, nguyên nhân chết của người này theo sự kiện core: {'old_age': 3, 'starvation': 1}.
- Còn màu, dời người. Ở lượt 100 người mục tiêu còn sống 3/4. Đến cuối kỳ, nguyên nhân chết của người này theo sự kiện core: {'old_age': 4}.
- Cạn, chờ. Ở lượt 100 người mục tiêu còn sống 1/4. Đến cuối kỳ, nguyên nhân chết của người này theo sự kiện core: {'old_age': 1, 'starvation': 3}.
- Cạn, tiếp tế. Ở lượt 100 người mục tiêu còn sống 2/4. Đến cuối kỳ, nguyên nhân chết của người này theo sự kiện core: {'starvation': 3, 'old_age': 1}.
- Cạn, dời người. Ở lượt 100 người mục tiêu còn sống 3/4. Đến cuối kỳ, nguyên nhân chết của người này theo sự kiện core: {'old_age': 4}.

Với mục tiêu dài hạn, đọc thêm số dân đang sống quanh cả hai điểm trong bảng theo thời gian. Một người có tuổi thọ hữu hạn. Mục tiêu giữ nguyên cá nhân tới cuối kỳ và mục tiêu giữ cộng đồng dẫn tới hai cách đánh giá khác nhau.

## Đọc kết quả trong replay

Seed 3703 trên đất cạn cho thấy đánh đổi rõ. Tiếp tế cho nhóm ăn ở lượt 2, đến lượt 100 làng ngừng hoạt động và mất cả ba người. Dời người cho bữa đầu ở lượt 1 và cả ba còn sống. Chờ cho bữa đầu ghi nhận ở lượt 31 nhưng cũng giữ được cả ba. Đây là kết quả của từng nhánh, chưa xác định được một bữa ăn gây ra kết cục dài hạn.

Mở [Làng thiếu lương](village-choice-lab.html), chọn mục tiêu giữ làng hoặc giữ người, chọn quyền năng và dự đoán. Xem lại cùng seed ở hai chế độ dấu hiệu. Khi thử với người mới, đổi thứ tự hai chế độ giữa người tham gia, dùng seed riêng cho mỗi lượt và đo độ chính xác cùng thời gian phản hồi. Dữ liệu trong bảng là mô phỏng. Chưa đo khả năng đọc nguyên nhân trên người chơi thật.

## Thử điều phối nhiều lần

Ở bốn seed kiểm tra, cứ mười lượt trong 41 lượt đầu, Thiên Đạo kiểm tra lại hai địa điểm. Chỉ dời thêm người thuộc nhóm ban đầu nếu kho ≤4, ruộng gốc chưa thu được, vùng đến còn thu được ≥6 và người đó vẫn ở gần làng. Tối đa ba lần thành công. Sau đó rút tay đến lượt 220.

| Đất | Seed | Số lần dời | Phí khí | Nhóm sống lượt 100, dời một / theo dõi | Dân ở vùng đến lượt 220, dời một / theo dõi |
|---|---:|---:|---:|---:|---:|
| Còn màu | 3721 | 0 | 0 | 4 / 2 | 2 / 5 |
| Cạn | 3721 | 2 | 32 | 2 / 2 | 6 / 8 |
| Còn màu | 3722 | 0 | 0 | 3 / 3 | 0 / 0 |
| Cạn | 3722 | 2 | 32 | 2 / 3 | 0 / 4 |
| Còn màu | 3723 | 0 | 0 | 6 / 6 | 2 / 5 |
| Cạn | 3723 | 2 | 32 | 1 / 1 | 0 / 0 |
| Còn màu | 3724 | 0 | 0 | 6 / 5 | 2 / 0 |
| Cạn | 3724 | 1 | 16 | 1 / 1 | 3 / 3 |

## Tái lập

Từ thư mục dự án, chạy lần lượt trong môi trường Python của simulation.

```sh
python -m scripts.audit_village_choices --seeds 3701 3702 3703 3704 3711 3712 3713 3714 --output docs/village-choice-pairs.json
python -m scripts.audit_village_choices --seeds 3721 3722 3723 3724 --horizon 220 --output docs/village-choice-holdout.json
python -m scripts.audit_village_choices --seeds 3721 3722 3723 3724 --horizon 220 --choices monitor --output docs/village-choice-monitor.json
python -m scripts.publish_village_choices
```

Kết quả chỉ áp dụng cho làng đáp ứng điều kiện chọn mẫu và có vùng đến khả dụng. Bữa ăn được tính từ các sự kiện kho, hái, ăn tại ruộng hoặc ăn hàng đang chở. Lần tự lấy lương gồm cả thu lương cho làng và ăn ở ruộng gần làng. Kho bằng 0 vẫn có thể có người đã ăn. Một chuyến hàng mới rời nguồn cũng có thể chưa giao được.
