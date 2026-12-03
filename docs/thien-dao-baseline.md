# Baseline Thiên Đạo cho thung lũng

Thiên Đạo quan sát thế giới mỗi năm lượt core. Mỗi quyết định có thể tác động vào một vùng hoặc để thế giới tự vận hành. Bản đồ, sinh sản và hành vi cá thể đều do cùng core chạy ở hai nhánh so sánh. Người điều phối dùng thông tin mà môi trường cung cấp tại thời điểm quyết định.

## Điều muốn dạy

- Khi thế giới tự nuôi được các quần thể, chờ và quan sát. Một tỷ lệ loài cố định hoặc tỷ lệ bấm các quyền năng giống nhau không phải mục tiêu sinh thái.
- Khi nhiều dân đói, ưu tiên một làng có kho thiếu và còn thức ăn có thể huy động trong vùng. Sau một lần cứu trợ, chờ và đánh giá lại.
- Khi đàn hươu nhỏ đang giảm nhanh và còn áp lực săn mồi, thử bảo vệ thế hệ tiếp theo. Khi đàn phục hồi, trả đặc tính về mức thông thường. Nếu đàn cạn, chọn vùng còn thức ăn và ở xa sói để tái thả.
- Chỉ tái thả sói vào vùng có mồi khi đàn hươu đủ lớn và đang ổn định hoặc hồi phục. Khi dân số làng xuống sát mức biến mất, ưu tiên vùng có khả năng nuôi người mới.

## Phép đối chứng

Chạy hai nhánh cùng seed suốt 500 lượt: đứng yên và điều phối. Mỗi nhánh có 100 quyết định. Ghi số lần phải cứu, số khoảng thời gian hươu/sói/dân chạm mức nguy cấp, mức đói, các loài còn sống cuối kỳ và khả năng tự duy trì sau can thiệp. Quan sát số cây, thức ăn và các biến động qua nhiều giai đoạn. Chi phí sử dụng quyền và khoảng nghỉ giữa hai lần cứu là một phần của kết quả.

Trước khi dùng seed xác nhận mới, cố định core và cách điều phối. Chỉ chuyển tới bước train nếu các phép thử chứng minh tài nguyên sinh sản hữu hạn, tác động có thể thực thi và bảo toàn linh khí, đồng thời có ví dụ tái lập được về ngăn suy sụp hoặc đưa quần thể trở lại. Đánh giá cả trường hợp đứng yên tốt hơn. Các seed hữu hạn chỉ dùng quyết định sẵn sàng thử nghiệm, không chứng minh ổn định vô thời hạn.

Lượt xác nhận dùng hai thung lũng bình thường (734109, 366241), một thung lũng khởi đầu thiếu đàn sói (821095) và một thung lũng mất đàn hươu (492817). Trước khi chạy, đặt mốc cho POC: không có quyết định sai hoặc lệch tổng linh khí; đứng yên ít nhất 80/100 quyết định ở mỗi bản đồ; thế giới thường có trường hợp hươu, sói và dân tự tồn tại qua 500 lượt; điều phối khôi phục được loài bị thiếu tới cuối kỳ trên cả hai tình huống thiếu đàn. Đối chiếu reward của hai nhánh với số liệu quần thể để phát hiện trường hợp thưởng sai hướng.

Xem từng quyết định bằng `python -m scripts.guide_valley --seed 527341 --output results/steward-527341.json`. Mỗi hàng lưu tình trạng trước/sau, lý do, quyền đã dùng, vùng và chi phí. Khi huấn luyện sau này, dùng baseline này làm đối chứng và có thể dùng log làm ví dụ. Điểm thưởng cần phản ánh khả năng hồi phục và chi phí, không mặc định sao chép mọi hành động của baseline.

Sau khi bổ sung phản ứng khi hươu gặm trụi lá, giữ nguyên các tiêu chí trên và kiểm tra thêm hai seed thường 721004, 355291, seed thiếu sói 816457 và seed thiếu hươu 498263.
## Tư liệu thực địa và phép thử theo khoảnh rừng

Horsley, Stout và deCalesta theo dõi rừng trong 10 năm ở bốn mật độ hươu. Họ đo cây non, chiều cao và thành phần loài. Một thân cây còn đứng có thể đã mất hầu hết lượng lá vừa tầm hươu. Bản POC vì thế đo riêng số cây sống, phần ăn còn lại và số ô còn ít nhất ba đơn vị lá. [Nghiên cứu rừng cây lá rộng](https://research.fs.usda.gov/treesearch/21530)

Trên đảo St. Matthew, sau 22 năm sinh khối địa y sống mới bằng khoảng 10% đảo đối chứng. Ở một số ô đồng cỏ ẩm Serengeti, McNaughton lại ghi nhận năng suất sinh trưởng có thể tăng khi bị gặm. Hai kết quả cho thấy cần phân biệt lượng thực vật còn tại một thời điểm, tốc độ mọc và loại thảm phủ. Cây trong game gộp nhiều loại thực vật. Mức nghỉ 12 lượt và mức màu của lớp phủ là quyết định thiết kế. [Klein, 1987](https://doi.org/10.2307/3898732) · [McNaughton, 1979](https://doi.org/10.1086/283426)

Krebs và cộng sự tách tác động của thức ăn và thú săn mồi trong một thí nghiệm dài hạn trên thỏ rừng. Ta tách tương tự khi thử cơ chế. Phép thử hai khoảnh bỏ sói để quan sát riêng việc thiếu lá. Phép thử thung lũng giữ cả sói, dân cư và địa hình. [Krebs và cộng sự, 1995](https://www.zoology.ubc.ca/~krebs/papers/122.pdf)

Hai khoảnh có cùng đất, linh khí, tuổi cây và bốn gốc sống. Một con kênh giữ 24 con hươu ở một phía. Lượt 12, phía có hươu còn 0 đơn vị thức ăn trên cây, phía kia còn 48. Cả đàn vẫn sống. Đến lượt 32, 23 con đã chết đói. Lượt 64, phía từng trụi lá có 70 đơn vị so với 84 ở phía được bảo vệ. Mỗi phía đều có bảy ô đủ lá. Lượt thử cho thấy phản hồi có độ trễ ở địa phương. Độ ẩm, mất đất do xói mòn và thay thế loài thực vật còn ngoài phạm vi của POC.

![Diễn biến hai khoảnh](art/grazing-response.png)

Chạy lại bằng `python -m scripts.audit_browsing`. [Khoảnh rừng khi lá cạn](art/summer-browse-pressure.png) · [Cùng khoảnh rừng khi lá hồi](art/summer-browse-recovery.png)
## Xác nhận trước pilot PPO

Mỗi hàng dưới đây là cùng bản đồ chạy hai lần trong 500 lượt. Các cột quần thể theo thứ tự hươu / sói / phàm nhân. Phàm nhân lên tu sĩ được tính sang nhóm khác.

| Seed và tình huống | Tự vận hành | Thiên Đạo | Số lần dùng quyền / 100 | Tổng thưởng tự chạy → điều phối |
|---|---:|---:|---:|---:|
| 355291, bình thường | 54 / 3 / 1 | 62 / 5 / 1 | 5 | 236,1 → 240,2 |
| 721004, bình thường | 87 / 1 / 2 | 76 / 5 / 3 | 2 | 304,0 → 289,0 |
| 816457, thiếu sói | 218 / 0 / 1 | 180 / 19 / 13 | 4 | 154,2 → 313,5 |
| 498263, thiếu hươu | 0 / 0 / 7 | 83 / 9 / 7 | 4 | 170,9 → 226,7 |

Cả tám lượt chạy bảo toàn linh khí và mọi quyết định đều hợp lệ. Hai loài bị thiếu đã duy trì được tới cuối kỳ sau can thiệp. Trên seed 721004, đứng yên kiếm nhiều điểm hơn dù cuối kỳ có ít sói và phàm nhân hơn. Reward tích lũy trong cả tập. Vì vậy, khi so sánh model cần giữ cả chuỗi số liệu về thời gian nguy cấp và kết quả cuối kỳ. Seed 355291 chỉ còn một phàm nhân dù đã cứu trợ, cùng 12 tu sĩ Kim Đan ở nhánh điều phối. Khả năng duy trì làng qua nhiều thế hệ vẫn là điểm yếu. Bốn bản đồ đủ mở pilot PPO theo tiêu chí đã định. [Quyết định, chi phí và số liệu từng seed](valley-2.4-evidence.json)
## Thử Thiên Đạo chủ động

Mục tiêu thiết kế thử nghiệm là khoảng 15–35 quyết định có tác động trong 100 cơ hội khi thung lũng có nhu cầu. Đo số khẩu phần thật được chuyển và lượng linh khí tăng ngay tại cây thiếu lá còn đất tốt. Giữ chi phí của quyền và theo dõi riêng hươu, sói, dân còn sống sau 500 lượt. Thăm dò seed 355291. Xác nhận trên 910231 (thường), 910232 (thiếu sói), 910233 (thiếu hươu), cùng một seed chạy tự nhiên, luật cũ và luật mới.

Trong lượt thăm dò 355291, 30/100 quyết định dùng quyền. Cùng seed đã chạy 5 lần với luật trước. Trên ba seed mới, luật chủ động dùng 38, 40 và 40 lần. Nhịp này cao hơn khoảng 15–35 dự kiến. Giữ kết quả vì mỗi lần tiếp tế đều chuyển lương thật ở vùng có dân cần ăn. Cân bằng linh khí chọn vùng có ít nhất ba cây thiếu lá còn dinh dưỡng và xác nhận linh khí tăng ngay sau quyền. Lượng khí tăng tại cây đo được tác động trực tiếp, sản lượng lá về sau còn phụ thuộc dinh dưỡng và sức gặm. Cả chín nhánh xác nhận giữ nguyên tổng linh khí và mọi quyết định đều hợp lệ.

| Seed | Tình huống | Số quyền cũ → mới | Lương vào kho cũ → mới | Hươu / sói / phàm nhân cuối kỳ (cũ → mới) |
|---|---|---:|---:|---|
| 910231 | Bình thường | 2 → 38 | 24 → 316 | 76 / 10 / 3 → 57 / 3 / 8 |
| 910232 | Thiếu sói | 3 → 40 | 24 → 333 | 70 / 26 / 17 → 103 / 8 / 10 |
| 910233 | Thiếu hươu | 5 → 40 | 24 → 318 | 66 / 1 / 7 → 73 / 5 / 13 |

Trên seed 910232, thưởng hai cách gần ngang nhau. So sánh phân bố từng loài và diễn biến trước khi kết luận về model. Lần xác nhận này dùng cùng hàm thưởng cho cả ba nhánh. Trong 118 lần dùng quyền của baseline mới có 94 lần tiếp tế, 20 lần điều khí, 4 lần tái thả thú. Đây là baseline cho pilot RL, còn thiên về an sinh làng. Lớp hiển thị live của Summer mặc định chạy baseline. Truyền `--idle` sau dấu `--` của engine để so trên cùng seed. [Số liệu theo seed, chi phí và hiệu quả](active-steward-evidence.json)


## Quyết định giáng Thiên Kiếp

Thăm dò 355291, xác nhận 811201, 811202 và 811203. Điều phối tối đa 500 lượt mỗi thung lũng. Khi cùng một tu sĩ hút sinh lực dân hoặc đốt làng ít nhất hai lần trong ba quyết định gần nhất, thử giáng nếu chính họ là người quyền theo vùng sẽ đánh. Ở cơ hội đầu tiên, so cùng trạng thái và RNG với bỏ qua, rồi để hai nhánh tự chạy thêm 30 lượt. Đếm vụ gây hại, tổn thất lương, số phàm nhân và danh tính người bị đánh. Ngoài phép thử ngắn, đối chiếu luật có/không sét trong toàn bộ 500 lượt.

Trong lượt đầu ở seed 811203, dù nhánh có sét giảm sáu vụ gây hại và còn thêm 21 phàm nhân, reward lại thấp hơn 0,816. Đặt phí hậu quả −0,35 cho mỗi vụ hút sinh lực hoặc đốt làng xảy ra, áp dụng ở cả hai nhánh. Kiểm tra thêm seed mới 712804 sau khi cố định trọng số.
Ở lượt làng nhỏ được dựng để thử quyền, có tám người ban đầu, gồm một người được khởi tạo ở cảnh giới Trúc Cơ. Tới quyết định thử, người số 3 đã hút sinh lực người số 4 hai lần. Nạn nhân đã chết và làng còn sáu phàm nhân. Từ đúng trạng thái đó, để mặc trong 30 lượt khiến làng bị đốt, mất 16 lương và còn 0 phàm nhân. Giáng một lần vào số 3 rồi đứng yên cho kết quả sáu phàm nhân, làng không bị đốt. Bài thử tái lập ở `tests/test_steward_tribulation.py`.

| Seed xác nhận | Lần giáng | Hút sinh lực (kiêng sét → có sét) | Đốt làng | Dân cuối lượt 500 |
|---|---:|---:|---:|---:|
| 811201 | 2 | 7 → 8 | 5 → 4 | 17 → 16 |
| 811202 | 1 | 6 → 3 | 3 → 1 | 11 → 25 |
| 811203 | 2 | 10 → 6 | 4 → 2 | 6 → 27 |

Tại lần giáng đầu, hai trong ba cặp không chênh số dân hoặc số vụ trong 30 lượt. Riêng ở seed 811203, sét giúp tránh một lần đốt làng và còn thêm một phàm nhân. Kết quả ở lượt 500 gồm cả quyết định về lương và sinh vật sau khi thế giới đã rẽ nhánh. Seed thăm dò 355291 không giáng lần nào. Khi vùng có nhiều tu sĩ, Thiên Kiếp hiện đánh người đầu tiên theo thứ tự core. Baseline bỏ qua nếu người này không có lịch sử gây hại lặp lại. Hạn chế này cần được tính đến khi đọc số lần ra tay.

Phép thử lạm dụng trên seed 712804 cho thấy đánh ngay khi có thể được 292,735 điểm dù giáng 20 lần, trong khi chính sách kiềm chế đạt 275,548. Bổ sung chi phí −1,5 nếu đích sét không có vụ gây hại đã chứng kiến trong cửa sổ trước đó. Giữ nguyên quyền và kiểm tra lại seed này cùng seed giữ riêng 811204, cả ba nhánh 500 lượt.

Sau khi sửa, ở 712804 kiềm chế giữ 275,548 điểm, còn giáng tất cả giảm xuống 268,735. Ở seed mới 811204, luật tay giáng 4 lần đúng mục tiêu gần đây và đạt 281,685; khóa sét đạt 276,004; đánh mọi khi có thể giáng 28 lần được 228,804. Dân cuối kỳ lần lượt 4, 5 và 4. [Nhật ký các cặp thử](tribulation-evidence.json).

## Khi Thiên Đạo rút tay

Để kiểm tra vai trò giới hạn của người điều phối, chạy luật tay đến lượt 250 rồi chọn đứng yên đến hết lượt 500. Trên seed 811203, lúc rút tay có 30 phàm nhân và 15 sói, cuối kỳ còn 19 phàm nhân, 2 sói và 8 làng. Trên seed 811204, từ 14 phàm nhân và 12 sói xuống 0 ở cả hai nhóm, trong khi 15 tu sĩ Kim Đan vẫn sống. Nếu tiếp tục điều phối trên cùng seed thì cuối kỳ còn 4 phàm nhân và 3 sói. Hai bản đồ minh họa hai đường diễn biến. Cần truy nguyên sự chuyển cảnh giới, chết đói và mất nguồn mồi khi đánh giá nguyên nhân cụ thể.

Dùng [nguyên tắc thiết kế Thiên Đạo](../.agents/skills/thien-dao-stewardship/SKILL.md) khi thay đổi quyền hạn của cư dân hoặc mục tiêu của agent. Tần suất tiếp tế cao là tín hiệu để điều tra khả năng tự xoay xở của làng. Một quần thể tự suy tàn cũng có thể là kết quả hợp lý của thế giới.

## Baseline sau cập nhật san khí

Giữ full làm mốc mặc định. Biến thể food_distress đợi có người đói để tiếp tế, giúp giảm số lần can thiệp nhưng hụt 46,82 điểm so với full trên seed kiểm tra riêng 811206. Nhật ký ghi lượng khí đến đất, vào tu sĩ và vào kiếp bên cạnh phí dùng quyền. [Bảng 27 lượt, ca rút tay và các đối chứng riêng](../results/baseline-transit/README.md).
