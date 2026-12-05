# So sánh màu toàn cảnh

[Video hai cột, 29 giây](art/valley-palette-ab.mp4). A dùng màu gốc, B dùng bảng màu OKLab. Trong từng cặp, hai bên dùng chung tệp replay, tọa độ máy quay, tỷ lệ hiển thị và thời điểm. Mỗi cột giữ nguyên khung 640 × 360 của game. Số liệu là trung vị số màu RGB khác nhau trên ảnh gốc trước nén, lấy mẫu mỗi 12 khung ở tốc độ 24 khung/giây.

| Giây bắt đầu | Cảnh | Seed | A (màu/khung) | B (màu/khung) |
| ---: | --- | ---: | ---: | ---: |
| 0 | Rừng kiệt khí và hồi phục | 16 | 21903 | 5011 |
| 7.5 | Nước chảy sát bờ | 3406 | 12035 | 3308 |
| 10.5 | Tu sĩ giao tranh | 3417 | 16611 | 3809 |
| 15 | Thiên Đạo vẽ nước | 947600 | 11056.5 | 2205 |
| 19 | Làng và vận lương | 3404 | 17683 | 4040.5 |
| 22 | Đàn thú trong rừng | 3401 | 13849.5 | 4267 |
| 25 | Thiên kiếp | 16 | 22705.5 | 4692.5 |

Trong cảnh đầu, cụm theo dõi có tám cây. Thiên Đạo bắt đầu san khí ở lượt 20. Ba cây chết ở lượt 28. Đến lượt 32, cả năm cây còn sống đã ra khỏi trạng thái hạn theo bộ đếm của core. Màu tán lấy từ trạng thái lá đã ghi trong replay.

Bản dùng trong game giữ các bậc màu của gỗ, đá, đất và cây trong cùng bảng với màu cảnh giới, linh khí và thiên kiếp của Art Bible. Mức pha tối đa là 66%. Màu lam, ngọc và tím sáng được pha nhẹ hơn để giữ sắc của sương và phép. Chữ, icon HUD và lớp dữ liệu định lượng dùng màu nhận diện gốc. Phép thử đo độ gom màu. Khả năng nhận ra sự kiện nhanh hơn cần được kiểm bằng người chơi.
