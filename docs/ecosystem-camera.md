# Máy quay quan sát hệ sinh thái

## Cách chọn cảnh trong demo

Mỗi tick, camera lấy ứng viên từ sự kiện có tọa độ hoặc thực thể xác định được. Một cuộc giao đấu chỉ nhận điểm giao đấu tu sĩ khi cả hai phía đều là tu sĩ. Kết quả độ kiếp có 10 điểm, đột phá 9, giao đấu tu sĩ hoặc một đợt sét 8, lập tông môn 6, giáng kiếp chủ động 5 và một cuộc săn thành công 2. Hành động thường ngày có thể trôi qua phía sau. Khi có hai lần thi triển gần nhau về thời gian nhưng xa nhau trên bản đồ, camera có thể lấy khung rộng bao cả hai vị trí.

Giữ một cảnh khoảng 10 tick. Trong khoảng giữ, sự kiện mới phải cao hơn ít nhất 4 điểm mới được ngắt. Giảm 4 điểm khi cùng loại vừa xuất hiện trong 28 tick. Replay được nhìn trước 2 tick cho cảnh từ 8 điểm, còn camera trực tiếp chỉ dùng sự kiện đã tới. Mỗi lần thi triển đang diễn có đồng hồ, vị trí và hiệu ứng riêng. Bản quay mẫu chạy 4 tick mỗi giây, các quyền năng liên tiếp có thể chồng thời gian hoạt họa.

## Cơ sở thiết kế

He, Cohen và Salesin mô tả các quy tắc quay gắn với tình huống, tổ chức thành trạng thái để chọn góc nhìn. Áp dụng vào thung lũng, cuộc đấu cần thấy hai người, độ kiếp cần thấy người và mây, còn can thiệp cách xa nhau cần khung rộng. Việc tách chọn sự kiện, bố cục và chuyển động máy cũng phù hợp với cách phân chia bài toán của Burelli. Các mức điểm và thời gian trên là lựa chọn thử nghiệm của dự án. [The Virtual Cinematographer](https://grail.cs.washington.edu/wp-content/uploads/2015/08/he-1996-tvc.pdf) · [Implementing Game Cinematography](https://vbn.aau.dk/ws/files/212227117/camon.pdf)

## Kế hoạch tiếp theo

1. **Theo một sự việc từ đầu đến cuối.** Gom đột phá, tụ mây, từng đợt sét và kết quả theo ID tu sĩ. Gom các đòn giao đấu theo cặp tu sĩ. Cho điểm theo mức hiếm, số cá thể bị ảnh hưởng và kết cục. Giữ hai đối thủ trong khung khi họ di chuyển. Tạo ứng viên theo vùng cho các diễn biến chậm như đồng cỏ trụi dần, đàn di cư hoặc làng mất kho rồi hồi phục.
2. **Cho nhiều lệnh thực thi trong cùng một tick.** Thử trước bằng policy luật tay gửi danh sách lệnh vào các vùng khác nhau. Mỗi lệnh có ID riêng, ghi tác động và lượng khí thực chi. Kiểm tra tổng ngân sách trên cùng trạng thái đầu tick. Nếu hai tay cùng lấy một thực thể hoặc cùng dùng một phần khí thì phân xử xác định, ghi rõ lệnh bị bỏ. Replay cũ một lệnh vẫn đọc được. Sau khi kiểm chứng mới quyết định cách biểu diễn cho PPO.
3. **Kiểm chứng bằng replay.** Trên nhiều seed, đo số lần cắt mỗi phút, tỷ lệ cảnh bắt được thời điểm va chạm, tỷ lệ thấy cả hai nhân vật hoặc các bàn tay và thời gian dành cho từng loại sự kiện. Xem riêng cảnh có hai sự việc ở hai đầu bản đồ. Ưu tiên kết quả độ kiếp đang diễn ra, dùng toàn cảnh hai tay khi cả hai còn nhìn thấy đủ lâu. Kiểm tra cả tua, tạm dừng và nhảy về trước khi bàn tay xuất hiện.

## Bản quay kiểm chứng

Seed 829103, 220 tick, policy Thiên Đạo luật tay và core sau thay đổi sinh tồn. Video chọn sáu đoạn theo thứ tự thời gian từ bản quay của camera tự động. Dữ liệu ghi nhận hai tu sĩ giao đấu ở tick 116, tu sĩ Kim Đan 338 vượt qua ba đợt sét ở tick 156. Các bàn tay chồng hình từ những lệnh thật ở các tick kế tiếp. Trong bản quay đầu, bước 2 ở trên còn là thiết kế.

## Đa nhiệm trong thung lũng

Thiên Đạo luật tay có hai tay. Mỗi kỳ quyết định, nó chọn việc chính rồi xét những nhu cầu còn lại trên cùng bản đồ. Tay thứ hai có thể tiếp tế, di chuyển một sinh vật hoặc san khí tại một vùng độc lập. Hai kho cùng thiếu lương cũng có thể nhận hai chuyến. Core áp dụng theo thứ tự xác định trước khi hệ sinh thái tiến một tick, kiểm tra và ghi phí cho từng tác động. Nếu điều kiện của lệnh sau mất hiệu lực, replay ghi lý do bỏ lệnh. Viewer đọc các mục trong trường casts và tạo hiệu ứng riêng. Checkpoint PPO cũ tiếp tục ra một hành động mỗi kỳ.

Seed 829103, 220 tick: 32 lệnh, 8 vùng đích, 10 tick có hai lệnh; vùng được dùng nhiều nhất nhận 8 lệnh. Ở tick 105 và 120, hai kho mỗi nơi nhận 12 lương thực trong cùng nhịp. Tổng linh khí giữ ở 1.058.939. Video kiểm chứng ở runs/concurrent-heaven/hai-ban-tay.mp4.
