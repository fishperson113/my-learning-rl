---
name: simulation-game-feel
description: Dùng khi thiết kế sprite, hiệu ứng hoặc duyệt replay của Thiên Đạo để người xem nhận ra nguồn tác động, hướng chuyển động và kết quả ở zoom chơi thực tế.
---

# Hoạt họa cho người quan sát hệ sinh thái

1. Chọn một câu hỏi mà khán giả cần trả lời khi tắt HUD. Với cú vồ là ai lao tới và con mồi có bị thương hay không. Với san khí là vùng nào nhả khí và dòng còn lại đi đâu. Lấy vị trí, nhịp chạm, lượng khí và kết quả từ cùng sự kiện replay. Khi dựng mẫu riêng, ghi rõ các giá trị giả lập.
2. Đặt pose theo chân trụ hoặc điểm nắm. Cho trọng tâm lùi nhẹ trước khi lao, dồn khoảng cách vào nhịp phát lực, rồi hãm và hồi thế bằng ease-out. Phóng đại vai và chân đủ để đọc được ở zoom thường. Giữ mặt, kiếm, bàn chân trụ và silhouette nhận diện được. Đo khoảng dịch theo pixel hiển thị ở zoom đó.
3. Chọn dấu hiệu theo nguyên nhân. Bụi theo chân tiếp đất, vệt theo đà, vòng theo mặt khiên, phản ứng thân theo HP thực mất. San khí dùng dải có bề rộng và mép tan theo lượng còn vận chuyển sau từng điểm hút. Tô màu, cắt mask và giảm hạt trước khi thêm sprite mới. Camera đang quan sát nhiều nơi thì ưu tiên chuyển động ngay tại chủ thể.
4. Duyệt A/B với cùng actor, đường đi, kết quả, camera, tốc độ và nền. So một nhóm thay đổi mỗi lượt. Ở khung lấy đà, chạm và hồi thế, kiểm tra neo chân, thứ tự tín hiệu, hiện tượng cắt mép và dấu trúng giả khi hụt. Ghi rõ phần nào đã đo trên video, phần nào cần người xem hoặc replay thật xác nhận.

Tra cứu quy tắc của dự án trong sheet Art Bible của learning-rl.xlsx. Tham chiếu thiết kế và các mẫu trước ở docs/art/spirit-beasts/design.md.

## Cụm và khoảng trống

Khi nhiều nét cùng mô tả một sự kiện, thử gom vài nét thành cụm, chừa khoảng trống và giữ một chi tiết lẻ. Lấy hướng cụm từ ID sự kiện để hình ổn định qua các frame. Đây là quyết định bố cục của renderer. Đàn thú, nguồn linh khí và đích va chạm vẫn dùng tọa độ của core. Khi duyệt, giữ số nét, nhịp và nền giống nhau giữa A/B rồi nhìn ở zoom chơi. Nếu các nét nhập làm một, giảm số nét hoặc nới khoảng cách trong cụm. [Minh họa gốc của Satoshi Kurusu](https://x.com/kurususatoshi/status/2057813676883861953)

Với cả bản đồ, phân biệt vật trang trí và đối tượng có tài nguyên. Cỏ nền, đá vụn và tầng tán có thể tạo mảng bằng renderer. Vị trí gốc cây có thức ăn, đàn thú, địa hình và điểm lập làng phải bắt nguồn từ bộ gieo thế giới. Duyệt riêng hai clip ở zoom chơi, một clip dùng chung replay để so lớp hình, một clip dùng cùng seed và hai bộ gieo để so bố cục thật.
