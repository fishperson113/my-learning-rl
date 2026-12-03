# Yêu thú, giao đấu và nền nhà

**Bản duyệt thiết kế · 64 px mỗi frame · camera 3/4 từ trên xuống.** Các giá trị dưới đây là mốc để thử trong POC. Bộ hình nằm cạnh tài liệu này. Khi duyệt silhouette và nhịp đòn xong mới nối vào core, replay và Summer.

## Hai loài trong cùng thung lũng

- **Linh lộc sừng ngọc** sống ven rừng ẩm. Thân cao, vó chẻ, sừng rẽ nhánh màu ngọc. Lúc tụ linh nó gập chân, hạ đầu; khí lan từ cỏ quanh móng lên sừng. Nó giữ bãi tụ linh trước kẻ xâm nhập, có thể dùng địa mạch khi còn đủ khí trong đất. Khi địch rời bãi, nó quay lại tu luyện.
- **Miêu yêu tro lửa** có thân thấp, tai nhọn, đuôi lớn chẻ ngọn màu than hồng. Nó rình ở mé rừng, nén chân rồi vồ, lùi về chỗ kín khi bị thương. Khi tụ linh, đuôi cuộn quanh thân và ánh than thu nhỏ theo nhịp thở. Tránh cho cả hai loài chỉ khác màu hoặc dùng tư thế ngồi của con người.
- Yêu thú đã khai linh dùng cùng luật hút khí theo vùng, hao khí, tiến cảnh giới và độ kiếp của tu sĩ. Khí phải lấy từ các ô hoặc kho cơ thể có thật. Giữ trường loài riêng với cảnh giới và phe; phàm nhân, thú thường và yêu thú có vòng đời phân biệt. Xác yêu thú trả sinh khối ăn được, linh khí phân rã theo thời gian.
- Giao đấu phát sinh khi tranh bãi tu, bảo vệ lãnh địa hoặc bị tấn công. Chấm lợi ích ở lại so với rút lui bằng máu, khí dự trữ, đồng minh và đường thoát. Yêu thú được bỏ cuộc và hồi phục. Tu sĩ có thể tự vệ, hộ tống hoặc truy kích trong phạm vi nhìn thấy. Thiên Đạo vẫn có thể đứng ngoài.

## Ngôn ngữ sáu đòn

| Đòn | Ai dùng, khi nào | Giá phải trả | Ba nhịp hoạt họa |
|---|---|---|---|
| Đánh thường | Tu sĩ hoặc yêu thú đã áp sát | Một lượt ra đòn, 0 khí | Lùi vai → chạm ngắn → bụi nhỏ tại điểm trúng |
| Chưởng thể tu | Võ tu áp sát, cần phá thế thủ | Thể lực / thời gian hồi; bản POC dùng nhịp hồi | Hạ trọng tâm → vòng xung lực hổ phách → tay thu lại |
| Vồ | Miêu yêu còn đường đáp đất | Phải có đường trống và ô đáp hợp lệ | Nén chân → lao ngang và vệt móng → bụi ở chân |
| Khí đạn | Tu sĩ hoặc yêu thú muốn giữ khoảng cách | Rút khí trong người lúc phóng | Tụ tại tay hoặc mõm → khối sáng có đuôi → bung khi trúng |
| Ngự kiếm | Kiếm tu có mục tiêu trong tầm | Khí cơ thể nuôi mỗi lần phóng | Kiếm rút về sau vai → lưỡi kiếm dẫn đầu → vết chém cong tan nhanh |
| Địa mạch trào | Linh lộc hoặc pháp tu cạnh vùng giàu khí | Trừ đúng phần huy động trên từng ô nguồn | Bụi và mạch sáng trườn từ nguồn → hội tụ dưới chân địch → đá bật lên |

**Độ mạnh nhìn thấy.** Dùng khí thực chi để điều khiển bề dày dòng, kích thước đạn và vệt đuôi. Dùng HP thực mất sau phòng thủ để điều khiển kích thước lóe, số mảnh và độ giật tại mục tiêu. Đề xuất thử căn bậc hai của từng tỉ lệ so với đòn chuẩn, giới hạn từ 0,6 đến 1,6 lần cho tín hiệu khác 0. Đòn miễn khí vẫn có sức nặng vật lý. Bị chặn hoàn toàn chỉ hiện lóe khiên; hụt thì đạn tắt ở điểm cuối. Có thể có đòn hao nhiều khí nhưng chỉ làm xước máu. Khi nhiều đòn cùng nổ, giữ thân người, vị trí đáp và nguồn khí còn đọc được.

**Replay cần ghi** ID đòn, người dùng, mục tiêu, vị trí đầu/cuối, lúc phát/trúng, ô nguồn và số khí từng ô, khí cơ thể thực chi, HP thực mất và kết quả trúng/chặn/hụt. Với projectile có thời gian bay, mục tiêu chết hoặc di chuyển trước khi đạn tới phải được giải quyết ở core. Hai pha trả phí và giải quyết trúng chỉ chạy một lần mỗi đòn.

## Một mái nhà chỉ chiếm một nền

| Biến thể | Nền giữ chỗ đề xuất | Cửa và khoảng trống |
|---|---|---|
| Nhà dân mái tranh | 2×2 ô | Cửa phía nam và một ô đi bộ trước cửa |
| Kho lương mái ngói | 3×2 ô | Sân nhận hàng bên cửa, bao thóc ở trong sân |
| Võ đường | 3×3 ô | Cửa rộng hướng nam, sân tập dùng chung |
| Tàng kinh các | 3×3 ô | Bậc đá trước sảnh, mái vươn khỏi nền |

Tâm làng hoặc tông môn là địa điểm xã hội. Tách địa điểm đó khỏi các căn nhà thực tế. Chọn đất khô, kiểm toàn bộ nền và ô cửa, có đường đi đến cửa. Khi hai phe cùng xin một lô, giữ chỗ theo thứ tự xác định và để bên sau tìm lô khác. Nhà mới ưu tiên khe đất đủ rộng gần đường và cùng làng. Nếu chưa có đất, hoãn xây. Bản POC dùng một căn đại diện mỗi địa điểm; chỉ mở rộng cụm sau khi thử đọc hình ở cả cỡ cảnh vùng và cận.

**Thứ tự vẽ.** Nền và sân ở dưới. Thân nhà, mái, cây và nhân vật ngoài trời sắp theo chân chạm đất; mái có thể phủ ra ngoài nền. Nhân vật đi trước cửa phải hiện trước thân nhà. Khi qua ngưỡng cửa mới chuyển sang trạng thái trong nhà và ẩn. Khi xuất hiện lại dùng đúng cửa đó. Nếu tán cây hoặc mái che chủ thể camera, thử làm mờ riêng phần che. Mái có thể che về hình ảnh; hai nền và lối cửa phải tách biệt.

## Trình tự duyệt

1. So hai silhouette, tư thế tụ linh và bốn mái nhà ở kích thước chơi. Xem từng đòn ở tốc độ thật; riêng VFX địa mạch phải thấy khí đi từ ngoài vào.
2. Sau duyệt mới đăng ký loại quái, quy tắc dựng nhà và thông điệp giao đấu trong core. Kiểm tra chặn/hụt, cạn khí, bảo toàn năng lượng và hai nhà tranh một lô.
3. Sau đó nối atlas và replay. Thử seed có tụ linh yên bình, tranh bãi, rút lui, xây ở bờ sông và nhiều kỹ năng cùng chạm đích. Mở rộng đủ bốn hướng và biến thể cảnh giới từ các pose đã duyệt.

## Bản duyệt 2 · Tầm đánh, đà và vật liệu VFX

### Hai tham chiếu và quyết định áp dụng

Video của O. and Co. Games minh họa game feel qua nhiều game pixel và có mục “Use Micro Animations”. Áp dụng vào góc nhìn của thung lũng: thử động tác nén người, chân chống và nhịp thu đòn ở kích thước chơi trước khi thêm lóe sáng. Đây là nguyên tắc diễn hoạt; hệ số đà và khoảng cách dưới đây là đề xuất riêng cho POC. [5 Tips for Making Your Game Feel Good](https://www.youtube.com/watch?v=dMxSbS1uWDE)

Trong video của Le Lu, mốc 24:07 vẫn thuộc chương OpenToonz (bắt đầu 23:11); Blender bắt đầu lúc 24:15. Khung hình tham chiếu cho thấy cách làm việc với hình và timeline, sau đó chuyển sang hình khối. Tác giả cũng dẫn công cụ đóng gói kênh texture. Với scene pixel 2D, đề xuất giữ các mask xám, tô màu và biến đổi UV khi vẽ. Sáu strip màu cũ giữ vai trò storyboard để so nhịp. [VFX Texture Creation: The ULTIMATE guide, 24:07](https://www.youtube.com/watch?v=dMthnzpR-eU&t=1447s)

### Ba tầm, một trục năng lượng độc lập

| Nhóm | Điều kiện tiếp xúc đề xuất | Ví dụ | Neo hiệu ứng |
|---|---|---|---|
| Melee | Phải tới điểm tiếp xúc, tầm với tối đa khoảng 1 ô. Vồ có thể lao tới 2 ô trước khi chạm. | Đánh thường, chưởng, vồ | Chân → vai hoặc móng → điểm chạm |
| Ranged ngắn | Hình đánh rời người hoặc mọc tại mục tiêu, tầm thử tới 3 ô | Khí đạn ngắn, địa mạch trào | Tay/mõm hoặc các ô nguồn thực tế → đích |
| Ranged dài | Tầm thử trên 3 tới 6 ô, có thời gian bay và khả năng trượt | Ngự kiếm, khí đạn xa | Điểm phóng → vị trí đang bay → điểm kết thúc |

Một đòn có họ tầm và nguồn năng lượng riêng: thể lực (0 khí), khí trong người hoặc khí từ môi trường. Ví dụ võ tu có thể bọc **cùng một cú chưởng** bằng nội khí; chỉ thêm lõi/vệt ở tay theo khí đã chi. Tầm danh nghĩa giới hạn lựa chọn của AI. Một thanh kiếm đã phóng từ xa vẫn dùng diễn hoạt bay khi đối thủ tiến lại gần.

### Đà đánh gần

Core lưu điểm chống chân, hướng lao, vị trí xuất phát, đường đi hợp lệ, điểm tiếp xúc hoặc vị trí dừng, cùng nhịp hồi. Đà hữu hiệu đề xuất = thành phần vận tốc tiến dọc hướng đánh tại thời điểm chạm, chặn trong khoảng 0–1 theo tốc độ đặc trưng loài. Core mới quyết định có cộng lực hoặc đẩy mục tiêu hay không. Phần nhìn lấy hướng và độ dài vệt từ quãng đường thật. Người đứng tại chỗ vẫn đánh được bằng xoay thân và chuyển trọng tâm.

Mẫu vồ 8 nhịp: nén 2 → duỗi và lao 2 → chạm 1 → đáp, hãm và thu chân 3. Dời neo thân theo đường của core, bóng bám nền, nâng thân khỏi bóng theo cung. Nếu gặp vật cản thì dừng tại vật cản; hụt thì hãm ở ô đáp, chỉ bật bụi. Khi trúng, có thể giữ pose tiếp xúc 1–2 frame hình của hai chủ thể. Đồng hồ thế giới và những bầy khác vẫn chạy.

### Primitive và shader

Atlas mẫu grayscale RGBA, 6 ô 32×32 theo thứ tự từ trái sang phải: lõi, cung chém, dải vuốt nhọn, vòng, mảnh vỡ, nhiễu. RGB trắng/xám và alpha mang độ phủ. Nhiễu dùng làm dữ liệu xám lấy mẫu tại chỗ. Dùng bộ lọc nearest; giới hạn UV trong từng ô để không lẫn ô bên cạnh. Một vật liệu canvas nhận màu, thời gian chuẩn hóa, hướng, kéo dài, ngưỡng tan và opacity. Xếp lớp theo mặt đất → thân → vệt → va chạm. Màu của phe là tham số riêng.

| Ví dụ | Cách phối lại primitive |
|---|---|
| Melee | Cung quay theo vai, dải kéo theo đà, mảnh chỉ xuất hiện ở điểm chạm hoặc mặt đất khi đáp. |
| Khí đạn và ngự kiếm | Cùng dải + lõi. Ép lõi dẹt và thu vệt về sau cho kiếm; dùng lõi tròn và đuôi mềm cho khí đạn. |
| Địa mạch | Dải cong từ các ô thực sự nhả khí, vòng ở đích, mảnh bật khỏi mặt đất; dùng nhiễu làm tan mép. |

### Tỉ lệ và nghiệm thu

Lấy H là chiều cao **phần hình có màu** của người đứng ở cùng zoom. Mẫu thử: lõi khí đạn 0,18–0,32H; cung chém 0,6–1,0H; lóe trúng thường 0,3–0,7H. Đo tầm bay bằng ô bản đồ. Biên độ lõi và đuôi theo căn bậc hai của khí đã rút so với phí chuẩn. Diện tích lóe và số mảnh theo HP thực mất sau phòng thủ. Với khiên chặn hết, bật vòng khiên ngắn; với hụt, bỏ tín hiệu trúng. Độ dày vệt đà lấy riêng từ vận tốc nên một cú vồ 0 khí vẫn đọc được.

1. Duyệt mẫu ở 34 và 48 px/ô, rồi ở toàn cảnh hai tay. Nếu vệt nhỏ dưới một pixel, giản lược chi tiết và giữ lõi; ở cận cảnh phải thấy được chân trước, mặt và đích.
2. Sau duyệt mới nối ba đòn đại diện (vồ, khí đạn, địa mạch) với sự kiện core. So replay ở 0,5×, 1× và 4×. Mỗi đòn chỉ ghi phí và kết quả một lần; vị trí người, đạn và va chạm khớp khi tua.
3. Thử cùng đòn với ba mức khí, cùng khí nhưng trúng/chặn/hụt, hai chủ thể đấu cạnh làng và nhiều cặp đánh đồng thời. Chỉ sau đó bổ sung ngự kiếm và biến thể màu. Bản GIF để duyệt bố cục và nhịp, chưa đo hiệu năng hoặc xác nhận trong engine.

### Nén và giãn trong cú vồ

Mẫu duyệt [A/B cú vồ](pounce-squash-ab.gif) dùng cùng sprite, đường bay và thời điểm tiếp đất ở 34 và 48 px/ô. A giữ nguyên hình. B nén chiều cao 10% khi ghì chân lấy đà, duỗi 5,5% ở lúc bật, nén 8% khi tiếp đất rồi trả về dáng gốc. Chiều ngang bù nghịch đảo để giữ khối. Neo chân trong nhịp lấy đà và tiếp đất. Các mức trên là thông số thử cho linh miêu.

Khi dựng animation chính thức, ưu tiên đổi dáng chân và vai. Với tu sĩ chỉ hạ gối và nghiêng thân nhẹ, giữ hình kiếm và mặt. Quãng lao, va chạm và sát thương lấy từ simulation. Một cú vồ hụt vẫn nén lúc đáp, còn lóe trúng chỉ xuất hiện khi có va chạm. Tham khảo [10 Ways to Improve Game Feel — Design Diary](https://www.youtube.com/watch?v=qCj9CZoAvFY).

### Texture chuyển động cho skill

Đã rà storyboard từ đầu đến cuối bài [VFX Texture Creation — Le Lu](https://www.youtube.com/watch?v=dMthnzpR-eU). Đoạn Krita từ 07:56 minh họa cách xây hình lóe, dải và vòng từ mask đơn sắc. Pixel Composer từ 18:47 cho thấy biến đổi hình bằng node. Phần từ 23:11 đến cuối đi qua vẽ frame, mô phỏng và dựng vật liệu trong engine. Với camera pixel của game, giữ đường bao rõ ở cỡ nhỏ và dùng nhiễu có mảng để làm rã mép.

[Mẫu động](texture-skills.gif) dùng cùng bộ hình với asset trong Summer. Trong assets/art/combat-masks.png, ba ô 48 px lần lượt là vệt móng, khí đạn, vòng chặn. R giữ độ phủ, G giữ lõi sáng, B quyết định thứ tự tan. Gán ảnh vào uniform masks của combat_texture_fx.gdshader trên quad có UV 0–1, chọn shape 0/1/2 và truyền phase 0–1 theo tuổi hiệu ứng trong replay. Hai màu đổi theo nguồn khí. Chọn kích thước theo đà, khí đã tiêu hoặc lượng đỡ tương ứng. Bản flipbook assets/art/combat-texture-fx.png dùng 12 cột thời gian và 3 hàng cùng thứ tự, lọc nearest. Cột cuối trong suốt. Vòng chặn đặt ở mặt khiên khi có sự kiện đỡ đòn. Đây là bộ mẫu art chờ nối sự kiện combat.

### Game feel ở góc nhìn quan sát

Nguồn đối chiếu là [10 Ways to Improve Game Feel của Design Diary](https://www.youtube.com/watch?v=qCj9CZoAvFY). Các mốc trong bảng thuộc video. Cách áp dụng, mức ưu tiên và thông số thử bên dưới là thiết kế của dự án.

| Mốc | Ý trong video | Áp dụng vào scene |
|---|---|---|
| 00:19 | Thử bật/tắt hiệu ứng trong demo Deepnight | Dùng cùng đoạn replay và cùng camera cho A/B. Mỗi lượt chỉ bật thêm một lớp, bắt đầu từ chuyển động thân, sau đó thêm va chạm, cuối cùng mới thêm ánh sáng. Dùng khi duyệt art qua overlay debug. |
| 01:27 | Thân người ra đòn cũng chuyển động | Linh miêu ghì chân sau rồi phóng vai ra trước. Tu sĩ nghiêng thân lúc phóng khí, tay áo tiếp tục trôi một nhịp. Khi bàn tay Thiên Đạo gắp thực thể, hai ngón khép tại điểm nắm rồi vật mới nhấc lên theo sự kiện vận chuyển. |
| 01:52 | Tản hướng đạn | Nếu core ghi nhận nhiều kiếm, dựng từng kiếm theo đường và điểm chạm đã ghi. Với một khí đạn, chỉ cho hạt đuôi xòe nhẹ. Góc hạt lấy theo ID sự kiện để lần tua lại giống nhau. |
| 02:29 | Hạt cho biết chuyển động và nguồn phát | Cú vồ bật bụi tại chân sau. Với san khí, nối các dải mây vào những ô vừa nhả khí. Độ dày giảm dọc dòng tại nơi mây kiếp hoặc tu sĩ thực sự hút được khí. Khi khí chuyển bằng không thì không sinh dải. |
| 03:29 | Ánh sáng làm hiệu ứng chạm được vào cảnh | Thử viền sáng cục bộ trên mái và tán cây nằm sát điểm sét. Mây báo kiếp dùng bóng tối rộng, tia đánh dùng lóe hẹp. Lượng khí thực chi điều khiển độ sáng có giới hạn để vẫn nhìn thấy tu sĩ ở giữa. |
| 04:30 | Va chạm có dấu hiệu riêng trên bề mặt | Khí đạn trúng đất bật bụi ở điểm dừng, chạm khiên tạo vòng hướng ra từ mặt khiên, xuyên thủng mới thêm dấu trúng trên thân. Đạn tan giữa đường thì cho đuôi tắt tại vị trí cuối. |
| 05:25 | Mục tiêu phản ứng sau khi trúng | Mức HP mất điều khiển độ co vai hoặc chớp viền. Đẩy lùi theo đúng vị trí core ghi. Khi sinh vật chết, hạ thân rồi chuyển sang xác tại cùng vị trí để người xem theo được mắt xích thức ăn. |
| 06:51 | Nén và giãn | Dùng mẫu A/B cú vồ ở trên. Giữ chân bám nền, làm rõ vai và đùi. Tu sĩ cưỡi kiếm gập gối lúc hãm, lưỡi kiếm giữ dáng cứng. |
| 07:31 | Vệt và dư ảnh cho chuyển động lao nhanh | Cú vồ dùng bụi nền và một vệt móng ngắn. Ngự kiếm tăng tốc mới kéo vệt từ chuôi theo quãng đường vừa bay. Khi đổi hướng thì vệt cũ tan tại chỗ, khi bay chậm chỉ giữ silhouette. |
| 08:02 | Rung camera | Chỉ thử ở cận cảnh đang theo cú sét lớn, khởi điểm 1–2 pixel màn hình trong 80–120 ms. Khi hai đợt chồng nhau lấy biên độ lớn nhất. Toàn cảnh, kéo bản đồ thủ công và chế độ giảm chuyển động giữ khung ổn định. HUD đứng yên. |

**Cảnh duyệt đầu tiên.** Quay cùng một cú vồ với ba kết quả trúng, chặn và hụt. Người xem tắt HUD cần chỉ được con nào ra đòn, hướng lao và kết quả. Dùng mẫu vệt móng và vòng chặn hiện có. Sau đó quay một ca san khí bất đồng bộ đi qua rìa mây đến tu sĩ. Người xem phải lần được vùng cho khí, đoạn bị hút bớt và phần tiếp tục đi. Cuối cùng cho hai bàn tay hoạt động ở xa nhau khi một tu sĩ đột phá. Giữ quy tắc chọn cảnh trong [thiết kế camera](../../ecosystem-camera.md), kiểm tra ánh sáng và rung tại cận cảnh đã được chọn.

**Duyệt ở tốc độ phát thật.** So ở 34 và 48 px/ô, tại 0,5×, 1× và 4×. Ưu tiên dáng ra đòn và điểm chạm ở khung rộng, cắt hạt vụn trước khi giảm độ rõ của hai tín hiệu này. Khi tạm dừng hoặc tua lại, lấy tuổi hiệu ứng theo thời gian replay. Ba kết quả phải khớp log ở mọi tốc độ. Đối với cảnh đông, so thời gian dựng khung trên cùng máy và cùng đoạn replay khi bật/tắt ánh sáng, hạt và dư ảnh trước khi chốt ngân sách.

### Cảnh giới của yêu tộc

Trong POC, yêu tộc đã khai linh và tu sĩ dùng chung enum Realm của core theo thứ tự Luyện Khí → Trúc Cơ → Kim Đan. Replay dùng các giá trị qi_refining, foundation, golden_core. Giữ hình dáng loài khi vẽ dấu cảnh giới. ~~Ban đầu chỉ là quy tắc thiết kế.~~ Bản v2 gieo hai yêu thú đã khai linh, dùng chung vòng tu luyện và độ kiếp với tu sĩ. Replay nhận diện bằng tribe=yao.


### Yêu vương giữ một cõi

Lấy cảm hứng từ Tây Du Ký. Trên núi đá hoặc mạch khí, yêu thú dựng động. Ở đồng bằng nó dựng trại. Mỗi chủ giữ một căn cứ, giữ khoảng cách Manhattan trên 5 ô với căn cứ khác. Chủ ưu tiên tu tại nhà và quay về khi ở gần. Nó có thể bỏ đất để tự cứu, mất động khi chết, khi địa hình đổi loại hoặc khi đi xa hơn 5 ô. Dấu trên bản đồ lấy từ căn cứ đã ghi trong replay. Cửa hang và mái trại cho biết loại căn cứ ngay trên bản đồ. Hai loại dùng cùng cơ chế giữ đất.
