# Thử Thiên Đạo qua nhiều thế hệ

Đã chạy 30 nhánh trên sáu seed, tổng cộng 43.100 tick. Bốn thế giới dài có đủ năm baseline ở cùng điểm xuất phát. Hai thế giới ngắn và các nhánh rút tay, thả một lần hoặc cấp thêm một chuyến lương giúp đối chiếu các quyết định riêng. Mỗi ô dưới đây là **hươu / sói / phàm nhân** ở cuối kỳ.

| Policy | 821321 · 2.000 | 821322 · 2.000 | 932721 · 2.000 | 932722 · 1.500 |
|---|---:|---:|---:|---:|
| Tự nhiên | 20 / 0 / 0 | 0 / 0 / 10 | 19 / 0 / 41 | 82 / 0 / 0 |
| Quần thể | 23 / 0 / 5 | 12 / 0 / 4 | 11 / 0 / 5 | 7 / 12 / 5 |
| Nguồn sống | 0 / 0 / 0 | 0 / 0 / 17 | 30 / 0 / 0 | 83 / 0 / 6 |
| Đầy đủ | 31 / 0 / 3 | 8 / 0 / 54 | 43 / 6 / 22 | 8 / 8 / 3 |
| Giữ lượt thả sói cuối | 43 / 8 / 4 | 3 / 0 / 16 | 43 / 6 / 22 | 8 / 8 / 3 |

[Bảng tổng hợp 30 nhánh](steward-horizons.json) · [Gói trace có thể lọc bằng Excel](steward-traces.zip)

Giữ nguyên luật thế giới, quyền hạn, reward và baseline ở commit 8ca066b. Ở bốn seed của phép thử đầu, so ba nhánh cùng quá trình khởi tạo. Một nhánh đứng yên, một nhánh điều phối suốt tập, nhánh còn lại điều phối nửa đầu rồi rút tay. Hai nhánh có điều phối phải giống hệt nhau đến mốc rút. Nếu mất quần thể, ghi riêng phàm nhân và các cảnh giới tu sĩ, đồng thời kiểm tra thức ăn và dinh dưỡng trước khi quy nguyên nhân. Theo dõi cả số quyết định loài vắng mặt. Đây là phép thử động lực hệ sinh thái của trò chơi.

| Seed | Trạng thái đầu | Thời lượng | Rút tay ở lượt |
|---|---|---:|---:|
| 821323 | Thiếu đàn sói | 200 | 100 |
| 821324 | Làng chỉ còn hai phàm nhân ban đầu | 200 | 100 |
| 821321 | Thung lũng thường | 2.000 | 1.000 |
| 821322 | Thiếu đàn hươu | 2.000 | 1.000 |

Kiểm tra mỗi khi Thiên Đạo quyết định rằng quyền được phép dùng và tổng linh khí khớp ban đầu. Qua mốc 500, ưu tiên xem liệu đàn vừa tái lập có con cháu tồn tại sau khi ngừng can thiệp, và còn vùng đất nào nuôi được chúng. Một lần cứu thành công ở lượt 200 có thể thất bại ở lượt 2.000. Không dùng các seed này làm bộ đánh giá mù cho PPO.

Tái lập một nhánh bằng `python -m scripts.audit_steward_horizon 821321 normal 2000 1000 results/horizon-821321-1000.json`. Tham số sau thời lượng là lượt bắt đầu đứng yên. Luật tay chỉ thực thi ở các quyết định trước mốc đó.

### Hai quyết định tách riêng

- Ở seed 821322 có 4 sói, 27 phàm nhân và chưa có hươu. Chọn tái thả ở vùng (12, 12) có thức ăn rồi rút tay sau đúng một quyền, tốn 24 linh khí theo cách hạch toán can thiệp. Có 3 hươu sau năm lượt, 5 ở lượt 100 và 7 ở lượt 200. Sói đã biến mất ở lượt 200. Nhánh tự nhiên cũng mất sói và vẫn không có hươu.
- Ở seed 821323, tại lượt 105 còn 20 phàm nhân và 6 sói. Từ cùng lịch sử điều phối đến lượt 100, thử cấp thêm 12 lương đúng một lần rồi rút tay. Đối chứng cũng rút tay nhưng bỏ qua lần cấp ấy. Đến lượt 200, nhánh cấp thêm còn 8 phàm nhân, nhánh bỏ qua còn 14. Kho thực sự nhận được lương, nhưng riêng bản đồ này quyết định cấp thêm không cải thiện kết quả dân số. Số dân cuối kỳ gộp tác động của mọi hành vi về sau.

### Các baseline dùng lại khi đánh giá RL

- **Tự nhiên** (`idle`) quan sát và đứng yên.
- **Quần thể** (`population`) có thể tái lập đàn, dân cư và điều chỉnh đặc tính của thế hệ hươu tiếp theo. Cư dân tự thu xếp lương và các xung đột.
- **Nguồn sống** (`resources`) được điều lương, san linh khí. Khi loài đã biến mất, nhánh này không có quyền tái tạo loài.
- **Đầy đủ** (`full`, tên `heuristic` trong trình so sánh PPO) dùng các quyền của baseline hiện tại, kể cả Thiên Kiếp khi có bằng chứng. Các giới hạn tái thả sói/hươu áp dụng theo cả tập; thử 400 quyết định hữu ích để nhìn ra giới hạn ít xuất hiện trong tập 100 quyết định.
- **Rút tay** dùng bản đầy đủ trong nửa đầu, rồi để các thực thể tự quyết. **Dành lượt thả sói cuối** là phép thăm dò riêng ở seed 821321. Ở nhánh đầy đủ, ba lần thả sói tại lượt 680, 735 và 1.265 lần lượt gặp 64, 68 và 40 hươu. Thử giữ lượt cuối cho đến khi có ít nhất 65 hươu. Các quyền khác vẫn dùng được. Ngưỡng này chọn sau khi đã đọc seed nên chỉ dùng làm giả thuyết.

Bốn baseline chính chạy trên cùng hai thế giới 821321/821322 và kiểm tra thêm ở seed mới 932721 (bình thường, 2.000 lượt) cùng 932722 (mất đàn sói, 1.500 lượt). Mốc 200 ở hai seed khác dùng để đối chiếu tác động sớm. Chuẩn bị dữ liệu cho lần đánh giá PPO sau bằng `python -m scripts.evaluate_ecosystem --scenario configs/valley-ppo-stewardship.json --seeds 932721 --steps 400 --policies idle population resources heuristic reserve_pack --output results/baselines.json`. Preset huấn luyện chọn dạng thung lũng theo seed; để ép đúng tình huống thực nghiệm, dùng `scripts.audit_steward_horizon` với tên kịch bản cụ thể. Thêm `--trace` để ghi cả quyết định đứng yên, lý do, quần thể trước–sau, sự kiện, chi phí và từng thành phần reward.
![Ba nhánh của thung lũng 821321](art/steward-horizon-821321.png)


### Cách đọc nhật ký

Mở `episodes.csv` trong [gói trace](steward-traces.zip) để chọn seed và policy. Lọc cùng hai giá trị trong `decisions.csv` để đối chiếu lượt dùng quyền với những lượt đứng yên. Các tệp `runs/*.json` ghi mốc quần thể, lượng lá trên cây, dinh dưỡng, nhật ký quyền và kết quả cuối kỳ. Với những lượt chạy có `--trace`, trường `decisions` còn chứa quần thể trước và sau **mọi** quyết định, sự kiện, chi phí và reward. Các ô trống ở dòng đứng yên của những lượt ghi gọn là dữ liệu chưa lấy mẫu. Một quyết định dài năm tick; chỉ số vắng mặt được đếm ở cuối mỗi quyết định. Phàm nhân lên tu sĩ được tính sang cảnh giới của họ.

`episodes.csv` gọi mốc ngừng điều phối là `stop`. Với `stop=1000`, quyết định đầu tiên bắt đầu tại tick 1000 đã đứng yên. Bản đồ cụ thể được tạo lại bằng seed và tình huống lưu trong JSON. Phạm vi bằng chứng chỉ gồm các bản đồ và chân trời đã chạy.
### Vì sao phải giữ nhiều mốc

Ở thế giới thường 821321, bản đầy đủ thả đàn sói cuối lúc có 40 hươu. Tới lượt 1.500 còn 15 sói, nhưng tới lượt 2.000 đã hết sói. Bản giữ lượt cuối chờ đến lượt 1.720 với 66 hươu. Cuối kỳ còn 8 sói và 43 hươu. Đổi lại, sói vắng ở **98/400** mốc quyết định, so với **35/400** ở bản đầy đủ. Vì vậy, kết luận phụ thuộc vào việc đang xét khả năng tồn tại cuối kỳ hay thời gian chuỗi săn mồi được duy trì.

Ở thế giới mất đàn hươu 821322, bản đầy đủ dùng cả ba lượt tái thả sói tại tick 425, 470 và 510. Suốt 2.000 tick, sói vắng ở **351/400** mốc. Nhánh chỉ phục hồi quần thể chỉ dùng hai lần, ở tick 445 và 1.135, và sói vắng ở **144/400** mốc. Cả hai đều mất sói cuối kỳ. Việc dùng hết ngân sách từ sớm là một giới hạn quan sát được; riêng các kết quả này chưa tách được tác động của vị trí thả, lượng mồi gần sói và sự cạnh tranh với con người.
### Đọc một trace đầy đủ

Trên seed 932722 khởi đầu thiếu sói, năm nhánh có 300 quyết định mỗi nhánh. Bản quần thể dùng 9 quyền, giữ sói hiện diện ở 298/300 mốc và còn 7 hươu, 12 sói, 5 phàm nhân cuối kỳ. Bản đầy đủ cũng giữ sói hiện diện 298/300 mốc nhưng dùng 121 quyền, trong đó có 97 lần tiếp tế; cuối kỳ còn 8 hươu, 8 sói, 3 phàm nhân. Nhánh nguồn sống dùng 115 quyền và còn 6 phàm nhân. Nhánh này thiếu sói từ đầu đến cuối theo đúng phạm vi quyền. Hai bản đầy đủ và giữ lượt thả cuối cho kết quả giống nhau ở seed này vì chỉ có hai lần tái thả sói.

Thế giới thường 932721 lại diễn biến khác. Bản đầy đủ dùng 156 quyền, cuối kỳ còn 43 hươu, 6 sói và 22 phàm nhân. Nếu để tự nhiên, vẫn còn 41 phàm nhân nhưng mất sói. Đánh giá riêng tính liên tục của chuỗi săn mồi, khả năng tự duy trì làng, chi phí can thiệp và hậu quả sau khi rút tay. Những chỉ số này có thể ưu tiên các policy khác nhau.
### Mốc so sánh cho PPO

Giữ riêng các seed mới cho đánh giá mù. Khi xem agent đã train, đưa cả năm baseline vào cùng bài đánh giá và báo riêng số quyết định có đủ sói, hươu, dân, số lần tác động và lương thực chuyển. Trên hai seed kiểm tra 932721 và 932722, nhánh đầy đủ và nhánh dành lượt thả cuối chọn cùng chuỗi hành động; cả hai chưa dùng đến lượt thả sói thứ ba. Vì thế hai seed ấy không xác nhận ưu thế của ngưỡng 65. Dùng seed 821321 để xem lại điểm rẽ giữa hai luật, rồi kiểm tra ngưỡng trên các seed mới thực sự xảy ra tình huống tương tự.

Chỉ các nhánh ghi chi tiết từng quyết định mới có cột tổng reward trong bảng tổng hợp. Để đối chiếu lại reward ở nhánh khác, chạy lại cùng seed với `--trace`. Các bản chạy dài đo sức bền; số lần dùng quyền ở tập 2.000 tick có 400 cơ hội, còn tập 1.500 tick có 300 cơ hội.

Ở 821322, giữ lượt cuối đến 65 hươu vẫn kết thúc với 0 sói, 3 hươu và 16 phàm nhân. Vì vậy, chưa chọn ngưỡng 65 làm mặc định. Giữ cả hai làm đối chứng.
