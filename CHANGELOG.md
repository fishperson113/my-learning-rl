# Changelog Mô phỏng Thiên Đạo

## Một ô đường tự hình thành · 09/12/2026

- [Video seed 102 ở zoom chơi](docs/art/natural-road-102.mp4) theo ô (68,37) từ đất thành lối mòn ở lượt 9. Dân 965 lấy một đơn vị đá từ kho ở lượt 232 và lát ô này ở lượt 270. Đến lượt 552, dân 1163 tay không chọn tuyến vòng 8 bước, đi qua chính ô đó ở lượt 556 và tới kho ở lượt 558.
- [Replay và đối chứng ở thời điểm rẽ](docs/art/natural-road-102.zip) cho thấy đường tắt 6 bước vẫn thông. Khi chỉ tính thời gian đi, đường tắt có chi phí 19 so với 23 của đường vòng. Khi cộng nguy hiểm, đường vòng còn 28,56 so với 29,72 của đường tắt. Giữ nguyên nguy hiểm nhưng đặt mọi mặt đường cùng tốc độ cũng khiến dân chọn lại đường tắt.

- [Replay ở zoom chơi, seed 3404](docs/art/natural-road-3404.mp4) giữ khung máy tại ô (18,37). Thế giới gieo theo cấu hình làng có tài nguyên và Thiên Đạo tự động. Ô bắt đầu là đất, có người đi qua ở các lượt 9, 73, 76, 79 và hiện lối mòn ở lượt 79. Dân 1060 lấy một đá ở kho (18,40) lúc 328, chở tới (18,37) lúc 334 và lát xong lúc 335.
- Cũng người 1060 đi tay không từ (19,38) ở lượt 398 qua (18,38), (18,37) rồi tới (18,36) ở lượt 399. Đối chứng từ cùng trạng thái, chỉ tắt tính thời gian mặt đường của người này, đi qua (19,37), (19,36) rồi tới cùng đích ở lượt 400. Hai tuyến đều dài ba ô. [Replay, log vận chuyển đá và vị trí đối chứng](docs/art/natural-road-3404.zip).

## Dân tay không cũng chọn đường theo thời gian · 09/12/2026

- Phàm nhân dùng cùng bộ tính thời gian đi bộ khi ra ruộng, tới mỏ, chở hàng, tìm thức ăn, gặp gia đình hoặc tìm nơi trú. Quyết định đi làm mang theo ô đích để có thể chọn đường vòng. Khi chạy trốn, dân dùng cùng ngân sách di chuyển trên các bước giúp tăng khoảng cách an toàn. Trong 240 lượt tự nhiên của seed 3404, replay có 330 lượt đi làm, 329 lượt tìm thức ăn, 13 lượt chạy trốn, 5 lượt gặp gia đình và 3 lượt tìm chỗ trú dùng cơ chế này. Linh khí bảo toàn.
- Scene vẽ vai đường liên tục, đất nâu và từng hàng đá sáng so le. Hai bước trong một lượt lưu hướng rẽ theo cách biểu diễn được trên bộ đệm GPU độ chính xác thấp. [Ảnh ở cùng thời điểm](docs/art/empty-walk-detour-3404.jpg).
- [Video A/B](docs/art/empty-walk-detour-3404.mp4) trên địa hình và mỏ của seed 3404. Đặt sẵn một trại thiếu đá, một người tay không và sáu ô lát lệch một hàng trong khoảng đất thoáng. Cả hai nhánh bắt đầu từ cùng trạng thái. Dân 415 tự chọn việc tới mỏ (53,9) từ (48,9). A tính theo bước đi cũ, 5 ô đất trong 5 lượt. B đi 6 ô lát rồi bước vào mỏ, 7 ô trong 4 lượt. Tính tới lúc đặt chân lên mỏ, chưa tính lượt khai thác. [Hai replay và tọa độ theo lượt](docs/art/empty-walk-detour-3404.zip) · [Luật thế giới, dòng 68](learning-rl.xlsx).

## Lối mòn, đường lát và chuyến lương · 08/12/2026

- Phàm nhân đi bộ trên đất cỏ để lại dấu chân. Lối mòn giảm dần khi ít người qua lại. Làng đã xây có thể mở việc lát ô thường dùng trong phạm vi kho. Người thợ nhận một đá thật từ kho rồi chở tới ô thi công. Nếu bỏ hàng, đá nằm lại trên đất. Nền đã lát giữ chỗ để cây không mọc lại.
- Khi đưa hàng về kho hoặc chở đá tới công trường đường, dân cân nhắc thời gian đi, địa hình, vách và nguy hiểm. Giá đi một ô đất / lối mòn / đường lát là 4 / 3 / 2, với 4 điểm thời gian mỗi lượt đi. Replay giữ các ô trung gian kể cả khi người đi qua hai ô trong một lượt. Chạy làng có vật liệu bằng `--settlement-resources`, thêm `--no-roads` để tắt toàn bộ cơ chế ngay từ khi gieo thế giới. [Workbook, Luật thế giới dòng 68](learning-rl.xlsx).
- [Video A/B ở zoom chơi](docs/art/food-road-ab-3404.mp4) theo đúng người 393, seed 3404. Ô (77,40) đã có lối mòn ở lượt 43. Một người khác nhận đá ở lượt 114 và lát xong ở lượt 117. Hai nhánh tách ngay sau khi lấy 12 lương ở lượt 189, giữ nguyên mặt đường và lệnh Thiên Đạo. A dùng di chuyển cũ, B di chuyển theo mặt đường. Cả hai đi (78,41) → (78,40) → (77,40) → kho (77,39). B giao ở 192, A ở 193. Trong 22 chuyến phàm nhân qua đường lát có thể ghép cùng lượng lương đã giao, 18 bằng nhau, 3 sớm hơn một lượt, 1 sớm hơn hai lượt. Thế giới B chạy 600 lượt có 6 ô lát và bảo toàn linh khí. [Hai replay và trace từng chuyến](docs/art/food-road-ab-3404.zip).

## Dân chọn đất dựng từng căn nhà · 08/12/2026

- Làng đã xây kiểm tra số phàm nhân làm việc với kho mỗi bốn lượt. Nhà chung có một suất, mỗi căn mới thêm hai suất. Khi thiếu chỗ, làng chọn đất trống trong 2–5 bước đường bộ, gần kho và người làm. Nền tránh ruộng, mỏ, cây, nhà khác và mặt nước. Người xây phải tới đúng ô, kho chi 3 gỗ và 1 đá cho mỗi căn. Replay lưu tọa độ từng căn. Xem sheet **Luật thế giới**, dòng 67. Dòng 68 ghi đề xuất lối mòn và đường lát cho lần thử sau.
- [A/B ở zoom chơi](docs/art/village-growth-ab-3404.mp4) giữ nguyên seed 3404, kho (77,39), thời tiết và chính sách Thiên Đạo. A chạy với `--no-housing`, B hoàn thành ba căn tại (77,41), (77,35), (78,36) ở lượt 122, 179, 236. Tổng linh khí không đổi trong 290 lượt chung của hai bản. Đây là số căn được dựng, chưa đo tác động lên tuổi thọ hay sinh sản.
- [Bản đồ có chú thích](docs/art/world-atlas-3404.jpg) và [video toàn cảnh](docs/art/world-tour-3404.mp4) theo cùng một thế giới ở nhiều thời điểm. Có hang núi, đất yêu ở đồng bằng, đàn thú, kho làng, tiếp lương, thiên kiếp và hai tông môn thực sự hoàn thành ở lượt 339 và 393. [Replay 420 lượt để tự kéo camera](docs/art/world-3404-replay.zip). Tái lập với `python scripts/run_idle_world.py --seed 3404 --settlement-resources --steward --ticks 420 --replay-out runs/valley-3404.jsonl`.

## Dân khảo sát đất khi lập làng · 08/12/2026

- Scene live dùng làng xây bằng tài nguyên. Khi đủ dân tụ họp, nhóm chọn nền và ruộng dựa vào đường đi, làng lân cận, gỗ đá và độ phì. Tùy chọn scene `--classic-villages` mở lại chế độ làng cũ. Sheet **Luật thế giới**, dòng 66 ghi quy tắc.
- A/B bốn seed ở lượt 100 cho tổng cộng 7 làng hoàn tất ở mỗi bản, nhưng phân bố giữa các seed thay đổi. [Thiết kế, nguồn tham khảo và số liệu từng seed](docs/village-siting.md) · [Ảnh cùng khu dân cư, seed 16](docs/art/village-siting-16.png).

## Nền rừng theo Wave Function Collapse · 08/12/2026

- Thung lũng mới trong Summer dùng bốn mức nền từ đồng trống tới lớp mùn rừng dày. Mỗi ô kề cạnh chỉ được chênh một mức. Mảng rừng cũ xác định phạm vi, một số lõi rừng được ghim theo seed. Bộ sinh chọn ô còn ít lựa chọn nhất và lan ràng buộc sang bên cạnh. Chỉ chạy lúc gieo thế giới. [Ví dụ Sudoku và tile trong video RPG Studio](https://www.youtube.com/watch?v=fyppjcJ5ySQ) · [Mô hình tiled WFC của Maxim Gumin](https://github.com/mxgmn/WaveFunctionCollapse).
- Core dùng nền vừa sinh để tính độ phì khởi đầu của đất. Replay ghi lớp nền đã giải. Để tái lập A/B, chạy `python scripts/run_idle_world.py --seed 16 --ticks 100 --replay-out runs/wfc-b.jsonl` và thêm `--legacy-forest` với đường dẫn khác cho A. Môi trường RL có thể chọn `resource-valley-v2`; preset v1 tái lập các thí nghiệm trước.
- Trên 12 seed (1–8, 16, 71, 3404, 947600), số cạnh ngang/dọc chênh trên 34 điểm nền rừng giảm từ 163–282 xuống 0 ở mỗi seed. [Ảnh A/B seed 16 tại 36 px/ô](docs/art/forest-wfc-16.png). Luật ghi trong sheet **Luật thế giới**, dòng 65.

## Điểm kẹp khi di chuyển thú · 06/12/2026

- [Art Bible](learning-rl.xlsx) đã cập nhật nhịp A20–A22 và A24 theo scene hiện tại. Dòng 154–157 ghi điểm kẹp cho hươu, sói, cách đo cho loài mới và các replay dùng để duyệt ở zoom chơi.

- Đặt đầu ngón tay ngang lưng theo hình thể hươu và sói trong atlas. Thú hoàn tất nhịp chân đang chạy rồi giữ tư thế khi được nhấc. Sau tiếp đất, sprite dùng lại nhịp frame của chính cá thể để nối với chuyển động thường.
- [Video A/B ở 36 px/ô](docs/art/wildlife-hand-ab-16.mp4) gồm hai lần chạy riêng trên seed 16. Ở lượt thứ nhất Thiên Đạo nhấc hươu 350, ở lượt thứ hai nhấc sói 386. Hai vế mỗi cảnh phát cùng log, cùng góc máy.

## Bàn tay đưa sinh vật về đất · 06/12/2026

- Bàn tay hạ xuống, khép ngón ở nguồn, nhấc sinh vật lên rồi chở qua bản đồ. Khi ngón mở ở đích, sinh vật rơi xuống, chùng người khi chạm đất rồi mới nối lại chuyển động trong replay. Scene và công cụ quay cùng ẩn sprite đang được cầm để sinh vật chỉ hiện ở một nơi.
- [A/B seed 16 ở zoom chơi](docs/art/creature-hand-ab-16.mp4) theo người dân 390 từ (19, 28) đến (17, 41), tới cả bước đầu tiên sau khi được thả.

## Nhấc lương và giao vào kho · 06/12/2026

- Bàn tay chạm quai giỏ tại ô cấp lương trước khi nhấc. Bóng giỏ đi dọc mặt đất trong lúc chở. Tới kho, tay dừng trên cao, mở ngón rồi giỏ rơi xuống và nảy nhẹ. [A/B seed 16, cùng góc máy](docs/art/food-hand-delivery-ab-16.mp4) theo lần chuyển 12 lương từ ô (16, 25) về làng ở (12, 25).

## Nhịp chuyển vật liệu và phản ứng trong replay · 06/12/2026

- Địa hình bị ngón tay sửa có một đợt trồi và lắng cục bộ. Mép nước cho vòng bọt sáng, đất khô cho bụi trầm màu. Các hiệu ứng atlas dùng chung của quyền năng, sinh thái và làng có nhịp nở rồi ổn định. Dăm gỗ và đá bật sau tiếp xúc, mưa chạm đất trước khi lan vòng.
- [Replay A/B seed 947600](docs/art/staged-terrain-ab.mp4) cho thấy nét tạo nước và nâng đất từ cùng bản ghi core.
- [Bốn cảnh A/B seed 16](docs/art/world-reactions-four-ab-16.mp4) ghi lại dân chặt cây (0–4 giây), khai đá (4–8 giây), mưa rơi (8–12 giây) và Thiên Đạo tiếp tế (12–16 giây) ở zoom 36 px/ô. Đoạn tiếp tế là bản trước lần chỉnh nhịp nhấc giỏ và giao vào kho.

## Kiểm tra chung trên GitHub · 06/12/2026

- Mỗi push và pull request chạy Ruff và pytest trên Windows với nhóm PPO từ lockfile. Git hook và GitHub Actions dùng chung script kiểm tra.

## Hợp nhất kiến trúc và các bước kiểm tra · 06/12/2026

[Bản đồ trong README](README.md#kiến-trúc-dự-án) nối workbook, code và cách kiểm tra theo từng hệ thống. Từ mốc này, ghi bàn giao ngay trong mục changelog của lần giao việc. [Quy tắc trước khi sửa](AGENTS.md) cũng là nội dung hook nạp khi bắt đầu phiên. Git kiểm tra phần đã stage bằng Ruff trước commit và chạy bộ test Python trước push.

**Mốc gameplay gần nhất.** Sau khi gom tìm đường và thời tiết (`81210b1`), có thể kiểm lại tuyến qua băng từ sheet **Thiết kế hành vi địa hình**, [test đổi đường](tests/test_valley_weather.py) và [replay seed 16](docs/art/ice-crossing-routes-16.mp4). Chạy `uv run --locked --inexact pytest -q tests/test_valley_weather.py -k "same_mortal_and_deer_goals or stranded_on_thinning_ice"`. Với PPO, [pilot lịch sử](docs/training-pilot.md) và [A/B checkpoint trên thung lũng](docs/art/ppo51-current-ab.mp4) là hai thí nghiệm riêng.

## Tổ chức ngữ cảnh để tiếp tục dự án · 06/12/2026

- [Bản đồ repo](README.md#kiến-trúc-dự-án) nối bốn nhóm công việc với các sheet đang dùng, mã nguồn và cách kiểm tra. Bản bàn giao ban đầu lấy đường qua sông đóng băng làm ví dụ để lần từ luật đến test và replay cùng seed.

## Gom logic tìm đường và khai báo thời tiết · 06/12/2026

- Tìm thức ăn, bờ an toàn, đích dẫn đường và tuyến vận hàng dùng chung phép duyệt ô trong `god_model/core/navigation.py`. Giữ thứ tự xét các bước có cùng khoảng cách và đường import cũ của `nearby_paths`.
- Các thông số thời tiết nằm trong `god_model/core/weather_rules.py`. Menu, HUD và lớp khí tượng của Summer Engine tra chung `runtime/weather_display.gd` cho tên, biểu tượng và mã shader. Comment tại hai bảng nêu rõ cách bổ sung loại mới và giữ các chỉ số mà replay, artwork và RL đang dùng.
- Replay seed 16 có Thiên Đạo và tài nguyên làng cho kết quả giống từng byte trong 200 lượt trước và sau thay đổi.

## Lối tắt qua sông đóng băng · 06/12/2026

- Phàm nhân, hươu và thú săn dùng độ dày băng hiện tại khi chọn đường. Có thể vào ô nước từ 12/24 mức băng, hoặc 14/24 khi nhiệt độ trên 1 °C. Tuyến tìm thức ăn và tuyến vận hàng được tính lại theo mặt sông. Địa hình nước giữ nguyên cho sinh thái và xây dựng.
- Khi đã đứng trên băng đang mỏng, AI ưu tiên tìm bờ bằng những ô băng còn liền nhau, có xét vách và cây chắn. Băng tan hết trước khi thoát vẫn có thể gây chết trong nước.
- [Replay cùng nhánh sông, seed 16](docs/art/ice-crossing-routes-16.mp4). Hai lượt đối chứng có cùng người, hươu, cây thức ăn và địa hình chuẩn bị trước; chỉ đổi độ dày băng ban đầu. Cả hai chọn đường 2 bước khi băng dày và 4 bước men bờ khi băng mỏng. Không dùng lệnh dẫn đường.

## Bão hồi sức, gió cuốn vật và sông đóng băng · 06/12/2026

- Thay giai đoạn tan bắt buộc trong mười lượt cuối. Cùng một tâm bão tiếp tục hút, tản và di chuyển cho đến khi cạn khí hoặc Thiên Đạo đổi trời. Cửa sổ theo mùa vẫn quyết định lúc bão mới có thể hình thành.
- Bụi, tuyết và giông có lõi gió xoáy chuyển động theo sức bão. Gió đủ mạnh cuốn được mảnh gỗ và xác thú nhẹ gần tâm; chúng mang theo thức ăn và linh khí, có thể được khai thác hoặc phân hủy tại chỗ mới.
- Băng mặt nước tích theo nhiệt độ thực ở từng ô, lên từ bờ trước, che dần gợn nước, hạn chế bốc hơi và tan dần khi ấm lên. Tuyết phủ trên đất và băng trên sông có dự trữ riêng.
- [Replay bão qua hai vùng giàu khí](docs/art/storm-rich-poor-rich-16.mp4) · [Replay cùng khúc sông qua đông–xuân](docs/art/winter-river-thaw-16.mp4). Replay bão dùng dải cạn chuẩn bị trước và hai mảnh gỗ đặt để quan sát. Replay sông gọi tuyết một lần ở lượt 750 để theo dõi cả tuyết phủ và băng tan.

## Tâm bão trôi theo gió · 06/12/2026

- Mỗi đợt giông, bão tuyết hay bão bụi nhận một hướng gió theo seed. Tâm bão di chuyển một ô mỗi lượt, mang theo dự trữ và vùng hút 5 × 5. Ở biên bản đồ gió đổi hướng. Hơi tụ và hạt bụi/tuyết trong replay dùng cùng hướng di chuyển.
- Trong thời gian còn hút được khí, bão tản khoảng 1/16 dự trữ mỗi lượt về phía sau. Khi vào vùng nghèo khí, bão có thể yếu đi trước giai đoạn tan. Replay ghi riêng lượng hút vào, lượng trả ra và vị trí trước/sau.
- [Một cơn bão bụi đi từ vùng giàu sang vùng cạn](docs/art/windborne-dust-storm-16.mp4). Seed 16 tự sinh bão vào lượt 83. Để quan sát ranh giới, ở lượt 82 chuyển khí tự do của các ô x ≥ 53, y < 33 sang tám hàng phía nam, bảo toàn tổng 1.085.773. Bão đạt 127 khí, giảm còn 99 khi vẫn hoạt động, sau đó tan hết ở lượt 108.

## Linh khí nuôi bão theo mùa · 05/12/2026

- Giông sét hình thành vào hạ–thu, bão tuyết vào đông và bão bụi vào xuân–đông. Mỗi hiện tượng cần hút được ít nhất 24 linh khí quanh tâm bão. Sức bão theo lượng khí đang giữ, tối đa 180. Khí phóng xuống theo sét và khí còn lại khi bão tan đều về lại bản đồ.
- Mức tuyết tích, tốc độ khô đất, mưa giông, tốc độ trao đổi khí và hình ảnh bão phản ánh cường độ. Menu Thiên Đạo và quyền hành trong môi trường học cùng kiểm tra mùa. Môi trường thời tiết 2.9 bổ sung quan sát sức bão.
- [Replay seed 16 qua ba mùa và đối chứng khí thưa](docs/art/seasonal-qi-storms-seed16.mp4). Trong 700 lượt tự chạy, tổng khí luôn là 1.085.773. Cùng bão bụi và cùng tổng khí, giới hạn lượng khí tự do tại vùng phát sinh còn hai đơn vị mỗi ô trước khi bão tới làm đỉnh bão giảm từ 180 xuống 50.

## Chồi mùa đông, vụ lúa và tầm nhìn trong sương · 05/12/2026

- Hươu có thể gặm chồi đã tích từ thu. Cây bị gặm ra lá chậm hơn vào xuân. Hạt trên ruộng tích từ đất, chín rồi mới được thu. Hình ruộng trong replay thể hiện giai đoạn của vụ đang trồng.
- Tu sĩ mất dấu đối thủ xa trong sương; những viên đạn đã phóng vẫn tiếp tục bay. Gió và giông tăng trao đổi linh khí giữa các ô, sương và tuyết làm chậm. Phí đổi trời, khí trời và khí trong sinh vật dùng chung ngân sách.
- [Đối chiếu wiki, kiểm tra ba seed và replay](docs/seasonal-interactions-audit.md).

## Ngủ đông của cây và rà soát hệ sinh thái · 05/12/2026

- Cây lá rộng và tre có biến thể được core ghi vào replay. Cây lá rộng rụng lá dần cuối thu, dùng dáng trơ cành trong đông và ra lá lại vào xuân. Lá rụng đi vào nguồn hữu cơ. Tán trơ hết cung cấp thức ăn và chỗ chắn rét cho hươu.
- Ngày sáng thay đổi theo mùa, nhiệt đất trễ hơn nhiệt không khí, tuyết làm chậm trao đổi nhiệt. Mưa dưới ngưỡng đóng băng bổ sung tuyết. Xác và mùn phân giải chậm trong đất lạnh. Đất lạnh chặn thu hoạch và nảy mầm. Baseline quan sát tiềm năng ra lá và nhiệt vùng rễ khi chọn đổi trời.
- Sửa việc dân ở cấu hình không dùng kho vật liệu mất máu ngay cả khi vừa dùng bữa cuối đủ khẩu phần. Các nhóm vẫn tuân theo luật đói và luật linh khí của mình.
- [Rà soát toàn mô phỏng và số liệu ba seed × 820 lượt](docs/seasonal-interactions-audit.md) · [Replay seed 3404 cùng góc làng](docs/art/winter-canopy-audit-3404.mp4).


## Nhận diện mùa ở zoom chơi và sinh tồn qua đông · 05/12/2026

- Cỏ xuân có hoa thấp, cỏ hạ thành búi lá cao, thu có cụm lá đồng rụng, đông còn cuống khô. Tán phụ dùng cùng mùa với tán chính. Tre giữ nhiều lá hơn cây lá rộng. Các luống ruộng có chồi, lá, bông trĩu hoặc gốc rạ riêng.
- [Bốn mùa cùng góc làng, seed 3404](docs/art/village-four-seasons-3404.mp4). Bốn nhánh từ một trạng thái làng, cùng giờ, cùng trời quang và không có tuyết. Nhãn mùa hiện sau ba giây.
- Hươu kiếm thêm một bữa dự trữ vào thu. Khi rét ở nơi trống, con non và cá thể đi trên tuyết dày tiêu thêm khẩu phần thường xuyên hơn. Cặp sói đủ tuổi và năng lượng cần nhiều thức ăn dự trữ hơn để sinh con ngoài mùa xuân.
- A/B 96 lượt đầu đông trên seed 16, 71, 3404. Hai nhánh giữ cùng khí hậu, cây, ruộng và Utility AI trú ẩn. Bật chi phí rét và ngưỡng sinh sản theo mùa đưa số hươu chết đói từ 47/9.438 lên 55/9.608 lượt-cá thể. Số sói con từ 6 còn 3. Dấu và độ lớn của thay đổi quần thể cuối kỳ phụ thuộc seed.


## Bốn mùa và thời tiết toàn thung lũng · 05/12/2026

- Quyền biến đổi thời tiết áp dụng toàn bản đồ. Búng tay chọn trời quang, nhiều mây, mưa, giông, sương mù, gió mạnh, nắng nóng hoặc tuyết. Thời tiết tự nhiên có trọng số theo bốn mùa. Một ngày kéo dài 96 lượt, một mùa hai ngày.
- Nhiệt độ phụ thuộc mùa, ánh sáng và thời tiết. Tuyết tích rồi tan thành độ ẩm, cây và ruộng phản ứng với rét, nóng và hạn. Đất ẩm sẫm màu, tuyết phủ theo mảng mặt đất, cỏ và tán cây đổi sắc, gió lay cỏ. Ruộng của làng có các dáng theo mùa, tuyết và khả năng thu hoạch.
- Utility AI cân nhắc trú ẩn dưới cây hoặc ở làng, hoạt động săn, vận lương và tu luyện theo điều kiện. Thiên Đạo có thể hạ nhiệt, dập cháy hoặc làm tan tuyết khi có dân đói. Bản ghi phiên trước vẫn hiển thị mưa cục bộ.
- [Video cùng cánh đồng qua bốn mùa](docs/art/global-seasons-3404.mp4). Seed 3404 chạy 631 lượt, đủ tám trạng thái trời và giữ tổng linh khí 1.045.173. Tuyết giữa hè và lần gọi trời quang tiếp theo là hai can thiệp chủ động ở lượt 220 và 240.
- A/B ghép cặp từ cùng trạng thái ở lượt 10, theo dõi 18 lượt. Số lượt-cá thể thú ăn cỏ trú ẩn tăng từ 0 lên 193 (3404), 72 lên 243 (16) và 74 lên 189 (71). Khả năng thu hoạch trên các ruộng đã khảo sát về 0 ở cả ba nhánh tuyết.


## Thời tiết thung lũng và vòng đời cây · 05/12/2026

- Thế giới mới trong scene có ngày đêm, mưa tự nhiên theo seed và đất giữ ẩm. Mưa giải phóng khoáng trong ngân sách đất hiện có, dập tán đang cháy và giảm sức thiêu đốt của sét. Ánh sáng và độ ẩm cùng giới hạn lượng lá mọc lại.
- Thêm quyền Cầu mưa vào hotbar và baseline Thiên Đạo. Auto xét cây cháy, độ ẩm, thức ăn và linh khí địa phương. Replay ghi vùng mưa, nguồn mưa và ánh sáng để tua lại đúng thời điểm.
- [Mưa và ngày đêm ở seed 3404](docs/art/valley-weather-3404.mp4). Trong 110 lượt baseline gọi mưa năm lần. Tổng linh khí giữ ở 1.045.173.
- [Một cú máy theo cụm cây mẹ 317](docs/art/tree-life-continuous-3404.mp4). Cây con nảy mầm ở lượt 39. Kịch bản dời khí ra ngoài cụm ở lượt 82, san khí ở lượt 90, cây hồi xanh ở lượt 101. Nhánh đối chứng vẫn héo tại cùng thời điểm.

## Hạt rời tán cây mẹ · 05/12/2026

- Khi replay ghi nhận cây sinh con, hạt rời mép tán mẹ, chao sang ô cây con rồi chạm đất trước lúc mầm nhú. Đường bay dùng đúng cặp ID trong sự kiện sinh. Cây sinh từ linh khí vẫn nảy mầm tại chỗ.
- [A/B cùng seed 3404 ở zoom chơi](docs/art/tree-seed-flight-ab.mp4). Cây 317 sinh cây 579 ở lượt 39.

## Cây lan hạt và lá rụng · 05/12/2026

- Khi core ghi nhận cây mới từ hạt hoặc từ linh khí, replay bắt đầu bằng mầm hai lá, chuyển sang cây non, rồi mở tán dần trong 40 lượt hiển thị. Cây có sẵn lúc tạo thế giới giữ nguyên dáng ban đầu.
- Khi tán chuyển sang héo hoặc trơ cành, lá tách ra, chao ngang và rơi xuống. Hồi xanh dùng chuyển tiếp cũ.
- [Video A/B ở zoom chơi](docs/art/tree-seedling-leaves-ab.mp4). Seed 3404 ghi nhận cây 317 sinh cây 579 ở lượt 39. Đoạn sau theo dõi cụm cây héo ở seed 16.

## Tán cây héo và hồi xanh · 05/12/2026

- Cả năm dáng cây chuyển dần giữa tán đầy, bị ăn, héo và trơ cành theo trạng thái của từng cây. Các cụm lá đổi màu lệch nhịp trong một lượt hiển thị. Cây còn sống xanh lại khi core ghi nhận hồi phục, kể cả khi xem lại hoặc tua replay.
- [A/B cùng cụm cây seed 16](docs/art/tree-canopy-ab.mp4). Cây bắt đầu héo ở lượt 7, trơ cành ở lượt 15. Thiên Đạo san khí ở lượt 20. Một số cây bắt đầu hồi ở lượt 22 và xanh đầy ở lượt 26.

## Cây đổ sau khi chết · 05/12/2026

- Thay bước nhảy từ cây đứng sang khúc gỗ bằng hoạt ảnh 16 khung trải qua hai lượt hiển thị. Gốc giữ tại chỗ, thân nghiêng rồi hạ xuống, mảnh vụn rơi và gỗ hiện dần. Năm dáng cây có đủ bốn trạng thái tán ban đầu. Cây bị ngập vẫn dùng hoạt ảnh riêng theo mép nước.
- [A/B cùng replay ở seed 16](docs/art/tree-fall-ab.mp4). Ba cây chết vì kiệt khí ở lượt 28. Hai bên trùng hình trước và sau chuyển tiếp.

## Bảng màu toàn cảnh · 05/12/2026

- Áp bảng màu OKLab cho địa hình, công trình, sinh vật và hiệu ứng khi chơi trực tiếp hoặc xem replay. Giữ độ sáng và sắc của sương linh khí, đạn phép và sét. Trạng thái khô héo, chết và hồi phục bám dữ liệu thực của thế giới.
- [Bảng A/B bảy cảnh](docs/valley-palette-ab.md) và [video cùng replay, cùng camera](docs/art/valley-palette-ab.mp4).

## HUD biểu tượng · 05/12/2026

- Thu gọn thanh quyền năng và các nút điều khiển. Biểu tượng căn giữa trong ô vuông, nhóm địa hình hiện ngay trên quyền đang chọn. Bản đồ mở rộng tới mép trên màn hình.
- Rê chuột hoặc nhấn giữ để đọc công dụng. Chạm ngắn thực thi, nhấn giữ rồi thả chỉ đóng tooltip. Số tốc độ phát và dữ liệu trong bảng thống kê vẫn đọc được.
- [Ảnh ở zoom chơi](docs/art/heaven-manual-hotbar.png).

## Thiên Đạo trong scene chơi · 05/12/2026

- Chuyển Tự động / Thủ công trong cùng thế giới. Thiên Đạo tự động dùng baseline luật tay. Ở chế độ thủ công, dân và hệ sinh thái vẫn hoạt động trong lúc người chơi chọn một trong tám quyền từ thanh dưới bản đồ. Lệnh mới có hiệu lực từ kỳ quyết định tiếp theo.
- Chuột và cảm ứng dùng chung cách chỉ vùng, chọn sinh vật và đặt đích. Nét địa hình đi thẳng hoặc rẽ một góc vuông, bút tròn đổi từng ô khi đi qua. Nước, đất cao, đồng cỏ và linh mạch đều vẽ được. Độ cao và đường đi cập nhật trong core.
- [Hotbar trong scene](docs/art/heaven-manual-hotbar.png) · [Replay bốn nét trên seed 947600](docs/art/terrain-brush.mp4). Replay cũ vẫn giữ cách trình diễn theo dữ liệu đã ghi.

## Thiên Đạo vuốt đất tạo hồ · 05/12/2026

- Bàn tay hạ xuống, lướt theo các ô thực sự đổi thành nước rồi nhấc lên. Nước lan từ nét vuốt ra hai mép. Tán cây rút đi và gỗ hiện dần khi nước tới gốc. Hoạt ảnh dùng bốn lượt hiển thị trên đồng hồ replay; core vẫn giải quyết quyền tại lượt thi triển.
- [A/B cùng seed 947600, lượt 10, cùng 71 ô đất đổi thành nước](docs/art/god-lake-swipe-ab.mp4).

## Đối chứng checkpoint PPO 51.200 · 05/12/2026

Chạy checkpoint PPO 51.200 trên core 72f715b, thung lũng tài nguyên với năm seed 947600–947604. Mỗi seed có ba nhánh cùng trạng thái đầu, tối đa 400 quyết định và 2.000 lượt. Điểm trung bình PPO 919,0, Thiên Đạo 978,2, Thiên Đạo giới hạn cùng bộ quyền 939,0. PPO đổi đặc tính thú ăn cỏ 1839 lần. Còn sói cuối kỳ ở 5/5 seed PPO và 2/5 seed Thiên Đạo. PPO tái thả sói từ số 0 trong 52 quyết định. [Báo cáo theo seed](results/ppo51-current-paired.json) · [Nhật ký quyết định](results/ppo51-current-decisions.zip) · [Replay A/B](docs/art/ppo51-current-ab.mp4).

## Vân nước Voronoi · 05/12/2026

- Hai mạng Voronoi tuần hoàn 128 × 128 trượt lệch nhau theo khúc sông. Nơi giao nhau có hai mức phản sáng; gợn chậm sát bờ vẫn theo đồng hồ replay. [A/B một lớp và hai lớp, cùng khúc sông](docs/art/river-overlap-ab.mp4) · [Tham khảo của Stalwart Fox](https://www.youtube.com/shorts/lF_oc6Tq0iU).

- Dòng sáng đi men theo đường giữa hai bờ của sông thung lũng. Giữa dòng trôi nhanh hơn, mép nước xuất hiện gợn ngắn và chậm hơn. Đồng hồ replay điều khiển cả hai lớp. [So chuyển động trước và sau](docs/art/river-current-ab.mp4) · [Tham khảo kỹ thuật định hướng dòng của Catlike Coding](https://catlikecoding.com/unity/tutorials/flow/directional-flow/).

- Mặt sông có những đường phản sáng ngắt quãng, trôi theo dòng và biến dạng theo đồng hồ replay. Dải nước nông có nét sáng rõ hơn; lá sen và bờ giữ nguyên điểm neo. [A/B cùng khúc sông, seed 3406](docs/art/river-voronoi-ab.mp4).

## Vân địa hình và một đường vận lương tự nhiên · 05/12/2026

- Áp dụng cách chiếu sáng bề mặt trong [How I made my pixel world look 3D](https://www.youtube.com/watch?v=ocnVGLwuaIQ). Normal map liền mép lấy vân từ atlas đồng cỏ, kết hợp hướng dốc địa hình và năm mức sáng. [Cùng khung hình trước và sau](docs/art/meadow-relief-ab.jpg).
- Phu ghi nhận nguồn đạn đã khiến mình bỏ lương. Thiên Đạo theo dõi lượt hút, lượng khí và ô thực sự bị hút cạn. Khi còn hút mạnh gây héo cây, giáng kiếp cần đánh đúng thủ phạm. San khí phục hồi cần một vùng đã ngừng hút, còn cây thiếu khí, có dưỡng chất và có khí để chuyển. Sét chạm đất để lại ngọn lửa ngắn tại điểm đánh.
- Sàng 71 seed tự nhiên đến 300 lượt, chạy hai nhánh của seed 3406 đến lượt 410. Lượt 199 phu bỏ 12 lương, lượt 208 yêu tu mất lãnh địa, lượt 218 dân thu 12 lương mới. Về sau một ma tu khác đốt cùng làng ở lượt 380 và 387. Nhánh can thiệp giáng kiếp ở lượt 390. Nhánh đứng ngoài vẫn thấy thủ phạm tại vùng này ở lượt 409. Cả hai nhánh ghi nhận hai lần đốt làng. Vùng quay không có tông môn. [Replay 23,5 giây](docs/art/supply-corridor.mp4) · [Dữ liệu, danh sách seed và đối chứng](docs/art/supply-corridor-replay.zip).

## Đường vận chuyển, giao tranh và hậu quả thiên kiếp · 05/12/2026

- Phu vận phải chạy khỏi vị trí vì giao tranh sẽ bỏ kiện tại ô vừa rời. Kiện giữ loại, số lượng và khí kèm theo. Người khác có thể thu hồi và giao kho theo luật vận chuyển sẵn có. Người phu còn nhớ nơi làm việc. Camera và replay nhận ra lúc bỏ hàng, thu hồi vật tư và lúc sói đáp tiếng hú.
- Sét thật từ quyền giáng kiếp hoặc sóng độ kiếp làm nhân chứng nhìn thấy trong phạm vi cục bộ giật mình ở lượt kế. Dân trong làng hoặc tông môn có chỗ trú. Sét chạm đất làm sém phần lá ăn được trên cây tại tâm và bốn ô kề. Một phần lá thành tro bổ sung dưỡng chất ở gốc, cây cần thời gian hồi tán. Sóng được đỡ vẫn có thể gây hoảng, chỉ sóng xuyên thủ mới làm sém lá.
- Đối chứng với core `350d8cc`, seed 3417. Sau bốn lượt của kịch bản giao tranh, trước thay đổi hai phu vẫn mang 3 và 1 gỗ. Ở bản mới, cả 4 gỗ còn trên mặt đất. Ở nhánh giáng kiếp sớm, một phu nghe động, chạy một ô và bỏ 1 gỗ. Trong seed 16, một cú giáng kiếp làm hai tán cây mất tổng 20 lá, cộng 10 dưỡng chất vào đất. Trong hai nhánh đứng ngoài và san khí, cùng vạt rừng còn 0 và 5 cây ở lượt 53.
- Quay trực tiếp trong Summer ở zoom chơi. Đoạn dựng làng dùng thế giới gieo tự nhiên 3404. Vị trí mở màn của trận đánh và khu rừng được bố trí để so hậu quả trên cùng điều kiện. [Phim 38,5 giây](docs/art/world-interactions.mp4) · [Sáu replay, số liệu đối chứng và lịch quay](docs/art/world-interactions-replays.zip).

## Sói lạc đàn tìm bạn theo tiếng hú · 05/12/2026

- Đưa tiêu chí thiết kế vào README và sheet **Tổng quan**. Khi tham khảo game hoặc video, theo một chuỗi tương tác giữa thế giới, cư dân, phe phái, Thiên Đạo và cách người xem đọc diễn biến qua hình, âm thanh, HUD và camera. Kết quả cân bằng thuộc về phép thử policy của Thiên Đạo.

- Trace sáu thế giới tự chạy qua 1.000 lượt. Trước thay đổi, ở 3414, 3421, 3430 và 3432, cả 44 con non đều đến tuổi trưởng thành nhưng chỉ 30 con từng sinh con. Lứa cuối xuất hiện ở lượt 534, 436, 314 và 206. Hai đàn còn lại tiếp tục sinh tới lượt 1.000 và 986.
- Khi sống cách các cá thể trưởng thành khác ít nhất 12 lượt và đã đủ điều kiện sinh sản, sói có thể đáp tiếng hú theo một đường qua địa hình. Tầm tìm bạn thông thường là 12 bước, tầm tiếng hú tối đa 24 bước. Replay ghi vị trí nguồn tiếng và bước đi thực tế. Thiên Đạo có thể quan sát hoặc can thiệp khi tình thế xấu đi.
- Sau 1.000 lượt, số sói ở sáu seed 3401, 3403, 3414, 3421, 3430 và 3432 lần lượt là 13, 11, 13, 0, 25 và 4. Cả sáu thế giới còn hươu. Hai seed bổ sung 3451 và 3452 cho hai diễn biến khác nhau, một nơi hết sói và một nơi còn 27 sói cùng 13 hươu.
- Cùng seed 3421, ở bản mới một con chọn theo tiếng hú ở lượt 491, một con non sinh ở lượt 497, rồi chết đói ở lượt 605. Sói cuối cùng chết đói ở lượt 655. Giữ kết quả này như một tình huống để Thiên Đạo cân nhắc. Đã thử cả quay về hang sinh, tăng khẩu phần con non, đi tìm bạn tự do và tiếp cận cá thể sắp sẵn sàng. [Các nhánh thử, sự kiện và số liệu từng seed](results/wolf-replacement-ab.json) · [Workbook](learning-rl.xlsx).

## Chỉ số dùng chung cho Utility AI, giao tranh và replay · 05/12/2026

- Khi cân nhắc một đòn đánh, Utility AI lấy sức đòn và chi phí linh khí từ cùng công thức mà giao tranh dùng khi ra đòn. Kiếm và đạn khí giữ sức đòn lúc xuất chiêu. Khi trúng, core ghi đúng số HP mục tiêu thực mất và cả số HP người đánh mất do phản đòn.
- Replay hiển thị kết quả ở vị trí hai bên lúc tiếp xúc, kể cả khi mục tiêu đã chết và bị gỡ khỏi bản đồ. Trong cảnh kiểm tra bằng Summer, hươu còn 4 HP mất 4, sói mất 3 do phản đòn. Đạn chạm vách hiện là bị chặn. Replay cũ vẫn mở được.
- Chạy lại hai phiên bản trên bốn seed qua tổng cộng 2.800 lượt, gồm một thế giới có ba lần san khí. Trạng thái, quyết định và sự kiện từng lượt khớp sau khi loại các trường bổ sung để vẽ đòn đánh. Cả hai ghi 779 lần tiếp xúc. Trận tu sĩ riêng ở seed 3417 cũng khớp cả 33 lượt, với 8 đòn trúng, 37 đòn hụt và 45 HP thực mất. [Dữ liệu đối chứng](results/combat-stat-parity.json) · [Workbook, sheet Thú săn dài hạn](learning-rl.xlsx).

- Đối chiếu thêm 16 cặp với baseline sinh thái ở 120 mốc. Cả 120 mốc khớp về số sói và hươu, quyết định của sói, nguyên nhân tử vong và hoạt động săn. Tại lượt 1.000, hai trong sáu seed còn cả sói và hươu ở cả hai phiên bản.

## Bãi săn, nuôi con và vật che khuất · 05/12/2026

- Truy nguyên số lần hạ mồi trên ba seed 3401–3403. Ở lượt 300, bản trước đợt sửa này ghi 309 đòn của sói và 156 mục tiêu bị sói hạ; mốc lịch sử `b354059` ghi 362 đòn và 180 mục tiêu. Tỷ lệ hạ trên số đòn xấp xỉ một nửa ở cả hai. Đến lượt 600, tổng mục tiêu bị hạ đảo chiều thành 211 và 191. Trên 9 seed hiện hành có 6.008 quyết định đứng yên khi bụng rỗng. Trong seed 3403 hai con chết ở vùng không còn đường tới hươu, trong khi bốn con khác chết ở vùng có hươu. [Trace, số liệu từng seed và từng 100 lượt](results/predator-survival-long-ab.json).
- Khi đói, sói dò đường mới bằng ký ức riêng. Khi no, bãi săn quen là nơi nó thực sự ăn được. Ở bãi có nhiều sói trưởng thành, bố mẹ xét phần ăn còn dự trữ hoặc thịt còn trên ô trước khi nuôi con. Chỉ đòi thật nhiều thức ăn trên mọi bãi làm nhiều đàn mất khả năng thay thế sói già. Bản đã biết tìm đường và nhớ bãi ăn nhưng vẫn nuôi con theo ngưỡng cũ làm hươu biến mất ở seed 3421 trước khi hết 900 lượt. Đã lưu cả hai phương án trong báo cáo.
- A/B 600 lượt, cùng 9 seed và để Thiên Đạo đứng ngoài. Hai loài cùng còn mặt ở 3 → 8 thế giới, số sói chết đói 65 → 28, số mục tiêu bị sói hạ 595 → 683. Cả 9 thế giới còn hươu. Trong sáu cặp 1.000 lượt, đối chứng mất sói ở cả sáu. Bản mới còn cả hai loài ở 3401 và 3403. Bốn seed 3414, 3421, 3430 và 3432 còn hươu sau khi mất sói. Ở 3421 con sói cuối chết già. Có thêm cặp dùng cùng lịch san khí ở 3411 và kiểm tra bảo toàn khí ở mọi lượt. [Workbook, sheet Thú săn dài hạn](learning-rl.xlsx).
- Thử cả tiếng hú tập hợp bạn ghép và giữ liên lạc giữa hai bố mẹ sau khi sinh. Mỗi phương án cứu được một số đàn, nhưng gọi bạn ghép thông thường hoặc bám theo bạn đều chỉ còn cả hai loài ở 6/9 seed tại lượt 600. Gọi riêng khi cô lập khiến seed 3430 hết hươu tại lượt 1.000. Giữ làm nhánh thử. Trong đối chứng riêng trên seed 3421, Thiên Đạo dời một trong hai con sói cuối tới bạn ghép ở lượt 501. Quyền năng tốn 16 khí, có con non ngay lượt đó, đàn vẫn mất trước lượt 700.
- Địa hình cao che tầm nhìn của hươu, tu sĩ và người chứng kiến giao tranh. Đạn gặp vách dừng ở mặt tới và trả khí tại đó. Cùng đường bắn, chèn vách làm sát thương từ 4 về 0, nhân chứng phía khuất tiếp tục việc đang làm. Trên đồng trống vẫn có 4 sát thương. Cả hai trường hợp trả đủ 3 khí.
- Ghi thiết kế chỉ số vào workbook sau khi đối chiếu video của Queble. Dùng chỉ số gốc theo loài hoặc cảnh giới, trạng thái riêng từng cá thể và công thức chung cho quyết định lẫn kết quả thực. Khi nhiều kỹ năng cùng sửa một chỉ số, ghi rõ nguồn, thời hạn và phép cộng hoặc nhân. Linh khí, thức ăn và sinh khối tiếp tục có nơi chứa và giao dịch đo được. [Tham chiếu về chỉ số gốc và hiện tại](https://www.youtube.com/watch?v=vsBb9921GfA&t=299s).

## Hành vi quanh địa hình · Kết quả A/B ngày 05/12/2026

- Thử các phương án riêng rồi ghép chúng trên 9 cặp seed thung lũng, mỗi thế giới chạy đủ 300 lượt. Có thêm 3 cặp dùng cùng lịch san khí. Mỗi lượt đều kiểm tra tổng linh khí và đường di chuyển qua vách, gốc cây. [Dữ liệu từng seed và các vòng thử](results/valley-behavior-ab.json) · [Workbook, sheet Thiết kế hành vi địa hình](learning-rl.xlsx).
- Khi có nhiều đường ngắn ngang nhau, hươu chọn bước thoáng hơn. Tỷ lệ quay ngay về ô trước trong cùng trạng thái giảm từ 5,78 xuống 5,42 trên 100 bước. Thú săn có thể lần theo tiếng chân từ ô hươu vừa rời và mất tầm nhìn qua vách. Tổng thú săn còn sống sau 300 lượt giảm từ 117 xuống 96, số con mồi chết vì bị săn giảm từ 540 xuống 503. Cả 9 thế giới vẫn còn thú săn.
- Khi nguồn gỗ hay đá ưu tiên có đường vòng về kho, dân tính thêm quãng chở hàng. Trong tình huống mỏ gần nhưng đường về xa, dân chọn được mỏ giao thuận hơn và giữ đá trên người nếu đường bị chặn. Qua 9 seed, tổng gỗ giao về là 547 → 540, đá 381 → 396, lương thực 15.154 → 14.984. Giữ cách chọn nguồn lương trước đây sau khi thử mở rộng sang cả thực phẩm.
- Thêm độ trễ của tải gỗ khi người khuân hãm lại, và của thân trên khi thú đổi hướng. [Video A/B ở zoom chơi](docs/art/valley-secondary-motion-ab.mp4). Đối chiếu 3 trận tu sĩ riêng ghi được 246 bước đội hình và 0 cặp đồng minh đổi chỗ trong cửa sổ 3 lượt. Giữ quy tắc giãn đội hình hiện tại.

## Thiết kế thử nghiệm hành vi quanh địa hình · 05/12/2026

- Sheet **Thiết kế hành vi địa hình** trong [workbook](learning-rl.xlsx) đối chiếu ba video với core ở mốc `b354059`. Các mục dưới đây đang ở trạng thái đề xuất, chờ chạy A/B.
- Ưu tiên hươu lách qua đồng loại ở chân vách, dân chọn nguồn theo chi phí giao về kho, rồi thú săn điều tra vị trí phát tiếng khi mất dấu. Thử chuyển động phụ của tải gỗ và đầu thú trên cùng replay. Chỉ thử giãn đội hình tu sĩ khi trace ghi nhận tranh chỗ.
- Thiết kế phép thử ghép cặp seed 3401–3403, tách từng thay đổi và ghi cả lượt kết thúc sớm. Đối chiếu đường đi, giao hàng, sinh tồn và bảo toàn linh khí trước khi cân nhắc cập nhật baseline. Sheet có liên kết đến từng đoạn tham chiếu và điều kiện giữ hoặc loại mỗi phương án.

## Cao nguyên, triền dốc và thân cây

- Thung lũng sinh theo cụm có lớp cao độ riêng trong replay. Ô thấp, triền và mặt cao nguyên mang giá trị 0, 1 và 2. Các loài có thể đi cả hai chiều qua bậc một cấp. Chênh hai cấp tạo vách. Cao độ đứng yên khi linh khí và loại đất thay đổi.
- Gốc cây chặn một cạnh đông hoặc tây theo ID; những cạnh còn lại cho phép tiếp cận lá và gỗ. Bộ tìm đường xét vách và thân cây. Tia dò chuyển động kiểm tra cả hai cạnh ở góc chéo, kể cả khi thú săn tăng tốc. Quy tắc hiện áp dụng cả cho bước đi của tu sĩ có hoạt ảnh bay.
- Bộ hình relief_landmarks gồm hai kiểu vách đá phân tầng, hai mặt dốc đất lẫn sỏi và hai gốc cây lộ rễ, dùng cùng vị trí với cơ chế cản.
- [Phim ở zoom chơi](docs/art/relief-obstacles.mp4) gồm thí nghiệm có đối chứng cùng seed 3401 và một cảnh dân sinh trong seed 3402. Cùng vị trí hươu và cây, hươu cần 7 bước trên đồng, 13 bước khi phải lên dốc.
- Soát 45 lượt ở mỗi seed 3401–3403, đối chiếu đoạn di chuyển với vách và thân cây, kiểm tra bảo toàn tổng linh khí. Replay cũ tiếp tục dùng địa hình phẳng.

## Bố cục cảnh quan ở zoom chơi

- Nới tán cây ở rìa rừng, tăng bề ngang và chiều cao của sống núi. Ruộng và móng công trình chiếm diện tích lớn hơn trên màn hình. Vị trí gốc cây, mỏ, kho và sản lượng vẫn do core xác định.
- Cỏ nền phủ cả những mảng trước đây gần trống. Bụi thấp lớn và cụm phụ nhỏ lệch tâm bám theo tọa độ thế giới. Sân làng giữ nền sáng với mảng đất mòn ngắt quãng để người xem theo được việc vận chuyển.
- [So sánh bố cục ở làng, rìa rừng và đồng bằng](docs/art/valley-composition-ab.mp4). Hai phía dùng replay 3401, cùng góc máy và 36 pixel mỗi ô.

## Dân làng, săn mồi và san khí ở zoom chơi

- Dân lấy đà trước nhát chặt hoặc bổ, hạ vai lúc dỡ hàng. Dăm gỗ và mảnh đá bật ra sau khi công cụ chạm. Sửa hiệu ứng xuất hiện sớm hơn thời điểm tiếp xúc.
- Thú săn nén chân rồi vồ theo hướng con mồi. Con bị thương còn sống giật theo hướng va chạm. Chuyển động kết thúc ở vị trí do mô phỏng ghi lại.
- Dòng san khí có mép trước sáng, đuôi mảnh và độ đậm theo khối lượng. Khi khí đi tiếp qua ô kế bên, màn sương giữ độ hiện để mắt theo được đường đi.
- [Phim A/B seed 3401](docs/art/living-valley-ab.mp4) dùng chung một replay, 36 pixel mỗi ô và cùng nhịp phát ở từng cặp. Dân số 407 đốn và giao 3 gỗ, thú 379 săn con 341, rồi Thiên Đạo chuyển 698 khí ở lượt 30. Đây là thay đổi hiển thị.

## Đọc ý định giao tranh ở zoom chơi

- Mốc đối chứng: seed 3417. Cần nhìn ra người ép góc, người mất thế và phản ứng của người đứng gần. Đối chiếu các lượt bằng cùng bố cục và tốc độ.

- Lượt 1 thêm đường chéo vào sườn trống. Lượt 2 cho người sống sót sau nhát kiếm lùi hoặc giữ thế một lượt. Lượt 3 giữ bước chân dưới đất và chỉ báo động lúc bắt đầu chạy. Lượt 4 cho camera bắt cả hai người khi vào thế, ưu tiên pha đối thủ mất đất.
- Ba seed 3417, 3418, 3419 chạy 33 lượt mỗi seed. Bản cuối có 8 bước lùi sau đòn kiếm. Với seed 3417, 34 lượt chạy tránh nguy hiểm chỉ cần 8 lần hiện dấu chấm than.
- [Cùng góc máy để so với bản trước](docs/art/ep-suon-nhuong-the.mp4) · [Cảnh do camera chọn](docs/art/ep-suon-camera.mp4).

## Tu sĩ chịu đòn và lách người

- Tu sĩ trúng đòn giật vai theo hướng lực và hồi thế trên chân trụ. Vài giọt máu bật ra khi thực mất HP. Khi né, tu sĩ hạ trọng tâm và nghiêng theo bước thoát. Có thể bật lại số sát thương và chữ HỤT trong bảng thống kê.
- [Cùng trận seed 3417, ở zoom chơi và tắt chữ kết quả](docs/art/ne-va-trung-don.mp4).

## Điểm chạm của kiếm và chưởng

- Đòn trúng phát lóe tại ô va chạm, bắn mảnh sáng theo hướng đòn và hiện số sát thương thực. Đòn hụt tách hai nét khí rồi tan. Khi replay ghi nhận mục tiêu đã rời ô đúng lượt đó, hiện thêm chữ HỤT.
- [Xem cùng trận seed 3417 ở zoom chơi](docs/art/trung-va-hut.mp4).

## Xuất chưởng nhanh

- Giữ khuôn mặt, tóc và áo gốc qua toàn bộ động tác. Tu sĩ phát lực ở khung thứ tư trong tám khung. Khí tụ thành hai vòng cung, lóe ở lòng bàn tay, rồi tách thành đầu đạn và vệt khí.
- Kiếm tu mở chân, kéo kiếm ra sau vai rồi lao theo đường chém. Vệt kiếm vẽ thành cung thuôn và bụi bật ra ở gót chân.
- Kiếm khí đi tối đa bốn ô mỗi lượt. So với hai ô trước đây, đạn qua quãng trống nhanh hơn và vẫn kiểm tra va chạm từng ô.
- [Trận mới ở zoom chơi](docs/art/xuat-chuong.mp4) và [cận cảnh so tốc độ](docs/art/xuat-chuong-ab.mp4). Seed 3417, 19 lượt đầu trong tám giây ở bản mới.

## Kiếm quyết và chưởng pháp

- Tu sĩ hình người có hai động tác riêng theo tám hướng. Khi phóng khí, nhân vật thu tay rồi đẩy chưởng. Khi đánh gần, tu sĩ ghìm chân sau, rút kiếm và chuyển trọng tâm sang chân trước. Replay chọn hướng từ ô đã ngắm và giữ thế thủ giữa hai lần xuất chiêu.
- [Cả trận ở zoom chơi](docs/art/kiem-quyet-chuong-phap.mp4) và [đối chiếu trước/sau](docs/art/kiem-quyet-doi-chieu.mp4) dùng cùng dữ liệu seed 3417.

## Giao tranh tán khai

- [Trận thử ở zoom chơi](docs/art/giao-tranh-tan-khai.mp4), seed 3417. Hai bên mở trận cách tám ô, đồng đội cách ba ô. Tu sĩ đánh xa giữ khoảng trống còn người dùng kiếm áp sát trước khi vung. Cả hai kiểu ra đòn đều có thể hụt.
- Kiếm khí bay thẳng tối đa hai ô mỗi lượt, chạm tu sĩ địch đầu tiên trên đường hoặc trả khí vào đất khi hết tầm. Trong 33 lượt có 2 phát trúng, 29 phát hụt, 5 nhát kiếm trúng và 10 nhát hụt.

## Bộ pháp và thiên lôi

- [Đoạn thử 34 giây ở zoom chơi thường](docs/art/bo-phap-va-thien-loi.mp4). Sáu ngoại hình người và tu sĩ có pose ba phần tư riêng, có mặt nghiêng, gáy, nút đai và tay chân gần/xa. [Xem vòng bước bốn hướng](docs/art/buoc-cheo-45.gif).
- Trận nhóm từ Trúc Cơ có chọn chỗ đứng, giãn cánh, bắn kiếm khí vào ô đã ngắm và né đòn. Phàm nhân và động vật thấy giao tranh ở gần sẽ cảnh giới rồi tìm ô an toàn hơn. Mỗi viên kiếm khí giữ phần năng lượng đã phát cho tới khi chạm đất, kể cả khi bắn hụt.
- [Linh mạch nhân gian](docs/art/thien-dao-linh-mach-nhan-gian.mp4) bổ sung trận giao đấu và đoạn dẫn tiếng Việt khi Thiên Đạo chủ động giáng kiếp. Seed 3417 cho 7 lần trúng, 29 lần hụt trong 36 đạn đã tới đích. Lượt 20 quyền thiên kiếp lấy 40 linh khí và kết liễu mục tiêu. Tái lập bằng `python -m scripts.film_formation runs/formation-check.jsonl`.

## Cùng một khu rừng trước và sau san khí

- [Phim giới thiệu mới](docs/art/thien-dao-linh-mach-nhan-gian.mp4) dài 101 giây, dùng chữ và nhạc nền. Camera theo đúng 30 ô từ lúc sáu tu sĩ tụ linh đến hai lần san khí và giai đoạn rút tay. Cùng seed 16, ở lượt 56 nhánh chờ mất cả 8 cây. Nhánh san khí còn 5 cây xanh lại. Đến lượt 80, 3 cây bắt đầu héo trở lại.
- Cây trên đất dinh dưỡng tích hạn khi rễ hết khí. Tán úa và trơ cành trước khi cây chết. Khí đến kịp giúp giảm hạn dần. Cây chết để lại gỗ trong các thế giới bật hệ xác.
- [Bộ bước chéo 45°](docs/art/buoc-cheo-45.gif) cho phàm nhân, tu sĩ, thú và yêu tu. Summer dùng clip ba phần tư khi di chuyển chéo hoặc rẽ qua hai ô vuông góc.
- Tái lập đối chứng bằng lệnh `python -m scripts.film_grove_recovery runs/grove-check --seed 16`.

## Linh mạch nhân gian

- Bản dựng đầu dùng lời kể tiếng Việt và phụ đề, sau đó được thay bằng bản chữ và nhạc ở trên. Ba hồi theo đời sống tự vận hành, kiếp nạn và sự can thiệp của Thiên Đạo. Kịch bản biên giới seed 88 đặt các phe cạnh kho tông môn trước khi chạy. Các trận đánh và lượng khí bị đoạt do mô phỏng quyết định. Cảnh cạn khí và cảnh hồi khí lấy từ các lượt chạy riêng.

## Hồi khí ở thung lũng 42

- [Cạn khí và hồi phục](docs/art/can-khi-va-hoi-phuc.mp4). Replay theo cùng vùng 5 × 5 ô từ 198 khí xuống 0 rồi về 59. Tới lượt 199 vùng còn một cây, so với ba cây lúc đầu.

## Trailer Thiên Đạo

- [Sneak peek · 59 giây](docs/art/thien-dao-sneak-peek.mp4). 14 cảnh từ 7 seed, có nhạc nền riêng. Từ đàn thú ăn lá và xác mồi thành thức ăn, qua dân chở vật liệu dựng làng, đến Thiên Đạo chuyển lương, dời người, giáng sét và san khí trong lúc độ kiếp.

## Theo dấu làng thiếu lương

- [Video đối chứng làng thiếu lương](docs/art/lang-thieu-luong-seed-3703.mp4) đặt ba replay của seed 3703 cạnh nhau, theo nhóm ba người trong 100 lượt sau khi ruộng cạn.

- Lớp Đất và kho hiển thị hàng đang vận chuyển, phần vật liệu còn thiếu và lượng lương khả dụng trên ruộng. Camera có thể trở lại cùng làng sau 12 và 32 lượt để so kho và lượng dân thực giao.
- Thêm thử nghiệm ghép cặp cùng trạng thái, cùng dân và cùng nguồn ngẫu nhiên cho ba lựa chọn chờ, tiếp tế và dời một người.
- [Bản thử Làng thiếu lương](docs/village-choice-lab.html) cho chọn giữ người hoặc giữ làng rồi dự đoán trước khi xem kết quả. [80 nhánh trên 12 seed](docs/village-choice-trials.md) gồm 8 seed theo 100 lượt và 4 seed kiểm tra tới 220 lượt. Trên đất cạn ở nhóm kiểm tra, dời một người tránh được chết đói cho người đó ở cả bốn seed. Dời thêm có điều kiện giúp vùng đến có nhiều dân hơn ở hai seed, bằng ở hai seed.

## Phàm nhân làm việc

- Ba ngoại hình phàm nhân có động tác vung rìu/cuốc/búa, cúi gom, nhấc, giữ, vác, hạ từng loại hàng và ăn. Vụn đá và dăm gỗ bật sau nhịp hạ dụng cụ. Replay ghi thêm bữa ăn thật tại kho và khi hái thức ăn; cảnh cũ vẫn đọc được.
- [So động tác ở zoom chơi, seed 3401](docs/art/villager-work-ab.mp4). So 64 lượt với replay cũ cho cùng thực thể và cùng chuỗi sự kiện cũ.

## Khoảng đứng ngoài trời

- Nhân vật và thú cùng ô có điểm đặt chân riêng, dịch dần giữa hai lượt. Dân vào nhà vẫn ẩn. Hàng đang mang, dấu phe và vòng cảnh giới dùng chung độ lệch với thân nhân vật. So cùng seed 3401 trong 205 lượt: 8.078/20.623 lượt quan sát cá thể ngoài ô làng/tông môn có ít nhất một cá thể khác cùng ô. [So hình đàn bảy con](docs/art/outdoor-crowd-ab.png) · [Replay A/B](docs/art/outdoor-crowd-ab.mp4).

## VFX sinh hoạt và chuyển cảnh giới

- Thêm dăm gỗ, vụn đá, lá thu tại ruộng, ba động tác hạ hàng và bụi chân công trình. Cỡ hiệu ứng theo lượng hàng thật; gộp chuyến cùng ô, cùng vật liệu trong một lượt. Khi thức tỉnh hoặc đột phá, hai nét khí xoáy lên từ chân nhân vật.
- [Clip A/B Summer cùng replay seed 3401](docs/art/settlement-vfx-ab.mp4), 9 cảnh, 13,5 giây. Các cảnh lao động dùng preset có tài nguyên.

## Sinh kế nhiều thế hệ · core 2.8.2

- Hộ phàm nhân có thể gặp nhau, góp đủ khẩu phần từ hai người và làm đất trống quanh ruộng bằng dưỡng chất thật. Người đang nuôi con hoãn thức tỉnh. Công trường tông môn giữ người đi chở hàng khi họ rời vùng sáng lập.
- A/B cùng 16 seed ở lượt 500: số thế giới còn dân tăng từ 3 lên 16; số thế giới dựng xong tông môn từ 11 lên 15. Cùng 6 seed ở lượt 1.000: từ 0 lên 6 thế giới còn dân, 5 thế giới còn làng hoạt động. Giá công trình giữ nguyên. [Số liệu từng seed và các phương án đã thử](docs/settlement-household-trials.md).
- Bổ sung đề xuất hộ pháp tiêu hao khí thật, hình dáng công trường theo lượng hàng và sinh hoạt theo phe vào tư liệu thiết kế và Art Bible. [Tham khảo game tu tiên pixel](docs/pixel-cultivation-references.md).

## Truy vết tông môn và sinh kế · core 2.8.1

- Tu sĩ thăm dò núi, nhớ nguồn gỗ đã thấy và tìm đường chở về kho. Phàm nhân ưu tiên bữa ăn khi sắp đói, nhận khẩu phần đi đường và có thể ăn ngay sản lượng vừa thu. Hai người trưởng thành khác ID mới có thể lập gia đình bằng lương dự trữ ở làng hoặc trại.
- Cùng tám seed, 500 lượt tự vận hành, chính điện tăng từ 2 lên 6 seed. Còn phàm nhân ở 2/8 seed, so với 1/8 khi chỉ sửa nhận dạng cha mẹ và 4/8 ở bản gốc. Giữ nguyên giá xây. [Bảng từng seed và nguyên nhân](docs/settlement-failure-trace.md).

## Kho, vận chuyển và đất định cư · core 2.8

- Preset `resource-valley-v1` cho phàm nhân và tu sĩ lấy gỗ, đá và lương, mang về kho, dựng làng và tông môn, sửa hư hỏng và chuyển vật liệu giữa kho. Người đang đói ăn được lương mang theo. Kho cấp phần ăn cho con khi còn đủ dự trữ. Core ghi hành trang, nguồn hàng, kho, nền, ruộng và vật rơi vào replay. Summer có khung công trường, hàng vác theo người và lớp **Đất và kho**.
- Thử bốn đợt, mỗi đợt 8 cặp seed, mỗi lượt 500 tick, Thiên Đạo đứng ngoài. Các đợt trước lưu riêng: [trại độc lập](docs/settlement-resource-pairs.json), [tính hàng đang chở](docs/settlement-resource-validation.json), [nhớ kho, thăm dò và chia vật liệu](docs/settlement-resource-final.json). Mỗi đợt dùng seed mới nên không suy ra hiệu quả của một thay đổi từ chênh lệch giữa hai đợt.
- [Đối chứng cuối, seed 3401–3408](docs/settlement-family-pairs.json): B tự dựng làng ở 8/8 seed, làng đầu tiên tại tick 22–113. B lập tông môn ở 2/8 seed. Cuối tick 500, A/B còn làng hoạt động ở 5/8 và 5/8 seed, tổng số làng là 12 và 6. Còn phàm nhân ở 7/8 và 4/8 seed; còn tông môn hoạt động ở 7/8 và 1/8 seed. Giữ hệ tài nguyên ở preset chơi riêng trong khi tiếp tục cân bằng sinh kế và hậu cần tông môn. [Luật và cách chạy](docs/settlement-resources.md).

## Thiết kế tài nguyên định cư

- Đặc tả gỗ, đá và lương thực từ nguồn đến kho, nền xây chặn cây, bảo trì và trang trí do cư dân dựng. Đang ở bước thiết kế. [Thiết kế và tiêu chí A/B](docs/settlement-resources.md).
## Thăm dò khi lạc đàn và aura cảnh giới

- Giữ thăm dò cục bộ cho hươu lạc đàn ở thung lũng v2. Trong 48 cặp seed cho mỗi khoảng cách, số lượt ăn được ở 6 ô tăng từ 0 lên 10, ở 7 ô từ 0 lên 1. Cả hai bản ăn được ở cả 48 lượt khi cây cách 2 ô. Trên đất trống cả hai đều chết đói. Ba thung lũng × 120 tick cho tổng 206 và 207 hươu, 27 sói mỗi bản. [Số liệu từng seed](docs/isolated-herbivore-pairs.json).
- Tu sĩ và yêu tộc cùng dùng aura Luyện Khí, Trúc Cơ và Kim Đan. Đòn đánh và phản đòn chi linh khí ghi lượng chi và vị trí vào replay để Summer vẽ xung quanh người xuất chiêu. [Xem ba cảnh giới](docs/art/realm-auras.gif).
- Đối chiếu concept gốc và thêm bốn cụm sen nổi ven bờ. Lớp nền lấy mẫu theo vùng nước nông và để thoáng giữa các cụm. Workbook đã bổ sung luật và tiêu chí art.

## Yêu vương giữ đất và khung hình pixel

- Thung lũng v2 khởi đầu với hai yêu thú Luyện Khí. Chúng lấy khí từ ô xuất hiện, dùng cơ chế tụ linh, đột phá và độ kiếp chung với tu sĩ. Động núi và trại đồng bằng có chủ, vị trí, điều kiện mất đất và sự kiện trong replay. Summer dùng hai dáng thú đã duyệt, dấu cảnh giới chung và hình căn cứ riêng.
- Khung chơi và quay render ở 640×360, hiển thị nguyên lần ở 720p, 1080p và 1440p. Camera căn gốc bản đồ theo pixel của khung render. Cảnh thường dùng 24 px/ô, cận cảnh dùng 32 px/ô. Cơ sở chọn độ phân giải là [Game Dev Secrets: Resolution!](https://www.youtube.com/shorts/y_TwL5IfPxA).
- [A/B cùng seed 1504 trong Summer](docs/art/spirit-beasts/yao-domains-ab.mp4). Chạy cùng layout v2, không can thiệp Thiên Đạo, ba seed × hai cấu hình × 100 tick. Ở bản B, mỗi seed lập một động và một trại. Số lãnh địa còn giữ cuối kỳ lần lượt là 2 (1504), 0 (9023), 1 (829103). Cả sáu lượt bảo toàn linh khí. Đây là kiểm tra tích hợp ngắn hạn.

## Camera hệ sinh thái và tỉ lệ cảnh

- Camera chấm điểm những gì đang xảy ra trong thung lũng, gồm săn mồi, giao đấu tu sĩ, đột phá và kết quả độ kiếp. Replay có thể lấy khung trước hai tick. Khi hai quyền năng tác động xa nhau, camera có thể lùi để thấy cả hai bàn tay.
- Khung cận dùng 48 pixel mỗi ô trên viewport 960 pixel, tương đương khoảng 20 ô theo chiều ngang. Cảnh vùng dùng 34 pixel mỗi ô. Cập nhật tỉ lệ nhân vật, thú, cây, làng và tông môn cùng mật độ cụm cỏ. [Quy tắc camera](docs/ecosystem-camera.md).

## Hai quyền năng trên cùng một nhịp

- Thiên Đạo luật tay của thung lũng xét công việc thứ hai ở vùng khác trên cùng quan sát. Core xử lý hai lệnh trước khi tiến hệ sinh thái một tick. Mỗi lệnh ghi hành động và kết quả riêng trong replay, tính phí riêng và hiện một bàn tay tại nơi tác động.
- Seed 829103 qua 220 tick có 32 lần can thiệp tại 8 vùng, gồm 10 tick làm hai việc. Hai làng nhận mỗi nơi 12 lương thực trong cùng tick 105 và tick 120. PPO vẫn dùng không gian hành động đơn.

## Hai giới hạn sinh tồn của sinh linh phàm trần

- Kiểm chứng riêng việc dùng khí bù đói trên tám seed mới (829100–829107), cùng các luật khác, Idle 500 tick. Tách hai nguồn làm tăng số hươu chết đói trên 7/8 seed (trung bình 35,4 → 64), nhưng số hươu cuối lượt tăng trên bốn seed và giảm trên bốn seed. Trên bốn seed đầu, bỏ sói sáng lập làm đàn ở tick 250 tăng từ trung bình 99,75 lên 191,25. Trong 2.547 lần sinh ở nhánh tách đói, 361 lần xảy ra tại bãi còn dưới ba khẩu phần mỗi hươu trong bán kính hai ô. Giữ hai giới hạn sinh tồn độc lập. [Đối chứng luật đói](docs/herd-survival-pairs.json) · [Đối chứng sói](docs/herd-no-pack-control.json).

- ~~Dùng linh khí bù khẩu phần còn thiếu ở hươu và sói~~. Trong hệ sinh thái dùng sinh khối, thiếu khẩu phần làm mất máu. Hươu và sói chết sau 20 tick liên tiếp ở mức linh khí 0, kể cả khi vẫn đủ thức ăn. Phần linh khí vượt sức chứa của thú và phàm nhân trở về ô chúng đang đứng.
- A/B Idle, ba seed, mỗi seed khởi đầu với 38 hươu. Sau 150 tick, đàn cũ/mới lần lượt là 77/72, 66/69 và 94/88. Trên seed 811203 ở tick 500, số chết đói tăng từ 17 lên 81 nhưng số sinh cũng tăng từ 289 lên 366. [Dữ liệu đối chứng](docs/mortal-survival-ab.json).

## San khí qua lớp khí chung

- San khí tiến một ô mỗi tick, có thể tản dọc đường và được hút qua cùng cơ chế tụ linh thường. Rìa mây vươn thêm một ô. Trong kỳ độ kiếp, trần hút cố định mỗi tick là 9 cho mây và 4 cho tu sĩ. Mây tích điện mở kiếp cũng chịu trần này. Ở vùng giao nhau, cả hai lấy khí từ cùng trạng thái ô. Replay ghi từng đoạn thật qua ô. Baseline xét lượng có thể tới vùng kiếp trong nhịp sắp tới.

## Trọng số tụ linh trong thiên kiếp

- Tu sĩ và kiếp dùng trọng số đối xứng từ tâm tới rìa khi chia dòng san khí và tranh khí gần tu sĩ. Mây lấy khí mở kiếp theo cùng hướng ưu tiên ở rìa. Nhật ký san khí ghi số kiếp đang hoạt động khi thi phép.

## Baseline sau cập nhật san khí

- Kiểm tra đủ 24 biến thể hành động của môi trường. So sánh Idle, full và biến thể food_distress trên 27 lượt cùng bản đồ theo seed. Giữ full làm mặc định sau đối chứng riêng. Nhật ký san khí ghi bốn lượng gửi, tới đất, vào tu sĩ và vào kiếp. [Kết quả](results/baseline-transit/README.md).

## San khí và hút giữa đường

- Tu sĩ và thiên kiếp đang hoạt động chia nhau linh khí khi dòng san khí đi qua tầm tụ linh. Đất nhận lượng còn lại. Replay ghi đường đi, vị trí bị hút và lượng mỗi bên thu.
- Dải mây thay cho các xoáy điểm. Độ rộng, độ đậm và thời gian tan phụ thuộc lượng khí thực chuyển. Art Bible A30 cập nhật quy tắc này.

## San khí theo nguồn và đích

- Bỏ khung vuông và màn màu phủ vùng san khí. Replay mới ghi mức tăng giảm của từng ô ngay sau khi phân phối. Cảnh chọn các ô đại diện trong từng cụm để vẽ hạt rời nguồn, dải khí chuyển hướng và xoáy lắng ở đích. Replay cũ thiếu dữ liệu vẫn hiện bàn tay thi phép.

## Phi hành của tu sĩ

- Scene và replay hiển thị tu sĩ tự bay hoặc ngự kiếm khi di chuyển sang ô kề. Mỗi người giữ cùng kiểu bay qua các lần phát. Áo và vệt khí kéo về sau, bóng nằm dưới đất.
- Ba ngoại hình có đủ bốn hướng và các đoạn cất cánh, lướt, đáp đứng, đáp ngồi. Chuỗi bay nhiều ô chỉ cất cánh một lần. Các khung mới dùng chung atlas thực thể.

## Hình dáng mây và sét độ kiếp

- Bốn dáng mây có chuyển động riêng theo tu sĩ và cảnh giới. Mây tụ cao trên đầu, nở theo khí còn lại và tách ra khi kiếp kết thúc.
- Sáu đường sét phân nhánh, mỗi đường tám khung. Các đợt liên tiếp đổi đường đánh; năng lượng đòn quyết định độ rộng và quầng sáng chạm hộ thể. Cùng replay luôn cho cùng biến thể.

## Độ kiếp theo từng đợt

- Mây giữ một quỹ linh khí được tính trong tổng năng lượng thế giới. Trong tối đa ba đợt sét, mây và tu sĩ chia phần linh khí có thật tại mỗi ô. Gần thân thuận cho hộ thể; vành ngoài thuận cho mây. Tu sĩ tăng sức hút trong nhịp nghỉ và có thể dùng phần dự trữ dư để đánh tản mây.
- Hộ thể tiêu khí để đỡ từng đòn; khí đã dùng và sét đã hóa giải trở về đất. Tu sĩ vượt kiếp hấp thụ đòn cuối. Khi tu sĩ chết, phần mây còn lại tan về đất. Thiên phạt chủ động vẫn là đòn kết liễu riêng.
- Hai cặp dự trữ ban đầu (tu sĩ/mây) 42/50 và 50/42 đều có cả kết quả sống và chết trong kiểm thử đối chứng một ô nguồn và vùng nguồn rộng; mọi lượt bảo toàn tổng linh khí.

## Đột phá, ổn định khí tức rồi mới giáng kiếp

- Thay trình tự thử kiếp trước khi lên cảnh giới. Tu sĩ nhận cảnh giới mới ngay, bùng hào quang rồi ngồi ổn định. Thung lũng dành một chu kỳ quyết định cho giai đoạn này. Sức kháng của cảnh giới cũ được dùng khi cơ thể còn đang ổn định.
- Mỗi lần thăng cảnh chỉ xét xác suất một lần theo seed: chính đạo và tu sĩ chưa phân phe 30%, ma đạo 60%. Chỉ người có điềm kiếp mới có mây đen kéo tới. Sét lấy khí thực trong vùng khi kiếp đến hạn.
- Thiên Đạo có thể dùng phép san khí hiện có trong khoảng báo trước. Baseline cân nhắc tăng sức kiếp đối với tu sĩ có hành vi gây hại gần đây khi ước tính lượng khí tăng ở vùng tụ linh. Phép vẫn chịu phí phân phối cũ.
- Thêm atlas pixel cho ba ấn cảnh giới, hào quang bùng nở và mây giông; replay giữ tư thế ngồi trong thời gian ổn định.

## Kiếp đột phá tự nhiên (phiên bản trước)

- Thung lũng bật kiếp khi tu sĩ thực sự chọn đột phá. Sét rút linh khí tự do trong tầm tụ linh. Lực sét bằng phần nguyên của mật độ trung bình chia bốn khi lên Trúc Cơ, chia hai khi lên Kim Đan. Nếu lực bằng 0, tu sĩ tiến cảnh bình thường.
- Dự trữ nhân sức kháng của cảnh giới hiện tại quyết định sống chết. Người vượt kiếp hấp thụ lượng khí đã rút. Nếu thất bại, khí của sét phân tán về đất, phần dự trữ theo xác khi cơ chế xác được bật. Quyền Thiên phạt của agent tiếp tục hạ mục tiêu khi thi triển hợp lệ.
- Replay ghi lực sét, dự trữ, vị trí, hai cảnh giới và kết cục trong sự kiện `breakthrough_trial`. Thử nghiệm ba seed 7, 42, 93 trong 100 lượt tự vận hành mỗi seed ghi nhận 17 lần vượt kiếp, 3 lần tử vong.

## Sườn đồi tụ linh

- Đất chuyển dần giữa hai mức linh khí đo được. Lá rơi khi hươu thực sự ăn cây trong cảnh trực tiếp và replay mới. Khung quay cố định giúp đối chiếu hai lần chạy cùng seed.
- Kịch bản `scripts/film_hillside.py` ghi hai replay 48 lượt từ cùng trạng thái. Chỉ một nhánh nhận phép san khí ở lượt 28. Video theo dõi bãi ăn của hươu và đếm số ô hết khí trong cùng vùng 7 × 7.

## Phản ứng khi tụ linh và tiếp tế

- Scene trực tiếp và replay mới từ trình chạy thung lũng ghi từng ô đóng góp linh khí. Vệt cong đi từ ô nguồn về tu sĩ, đậm theo lượng thực rút. Bản ghi cũ vẫn dùng hoạt họa tu luyện sẵn có.
- Khi tiếp tế, bàn tay nhấc bó lương từ nguồn góp nhiều nhất rồi hạ xuống kho. Bó lương nảy nhẹ và cỏ ở điểm chạm rạp xuống nếu kho nằm trên đất cỏ.

## Soi địa hình trên bản đồ

- Bấm **Soi ô** hoặc **I**, rồi rê chuột để đọc địa hình, linh khí và thức ăn tại ô khi bản ghi có dữ liệu tương ứng. Khung quay sạch tự ẩn nhãn.

## Bàn tay Thiên Đạo giữ cả hai thao tác vận chuyển

- Khôi phục chuyển lương thực vào kho làng song song với nhấc–thả thực thể. Khi làng cần ăn, baseline ưu tiên tiếp tế nếu đủ thực phẩm trong vùng. Mỗi thao tác cần 16 linh khí ở vùng đích.

## Hoạt ảnh nhấc–thả và Art Bible

- Áp dụng A11–A14 cho bàn tay hai ngón: ép nhẹ khi kẹp, giữ ngắn trước khi nhấc, tăng tốc và hãm theo cung, nén 12% khi chạm đất rồi hồi 4%. Pivot chân giữ tiếp xúc và bóng co dưới thân khi lên cao. Đồng hồ replay điều khiển toàn bộ nhịp.
- Workbook cập nhật nhịp pose, spritesheet tay, quyền Di chuyển thực thể và sự kiện entity_moved. Hỗ trợ làng được giữ làm tham chiếu cho replay cũ.

## Bàn tay di chuyển thực thể · core 2.7.0

- Trong thung lũng, ~~Hỗ trợ làng~~ được thay bằng Di chuyển thực thể. Tay kẹp hai ngón nâng và thả một phàm nhân, tu sĩ, thú ăn cỏ hoặc thú săn mồi. Phí vùng đích là 16 khí; ID và tài nguyên trên người được giữ lại.
- Core nhận ID và ô thả cụ thể. PPO chọn loại và vùng đích; bộ điều khiển chọn ô khô gần tâm vùng và cá thể gần nhất ở ô khác. Replay lịch sử vẫn đọc được sự kiện tiếp tế cũ.


## Thất bại khi tu sĩ giữ toàn bộ linh khí · core 2.6.0

- Trong thung lũng, chốt thua ngay cuối tick đầu tiên mà tổng năng lượng dương, khí tự do bằng 0 và toàn bộ năng lượng đang thuộc các tu sĩ sống. Ghi khung hình cuối và lý do `qi_locked_in_cultivators`; kết thúc cả quyết định PPO đang chạy dở.
- Sau khi chốt, mọi quyền năng đều khóa, kể cả Đổi bản thể vốn miễn phí. Replay và trình xem live giữ lại khung cuối. Các kịch bản lịch sử có thể bật luật qua `rules.heaven_lockout_loss`.


## Tụ linh theo vùng · core 2.5.0

- Thung lũng dùng tầm tụ linh 3: tâm và hai vòng, tối đa 13 ô. Quy tắc tầm dựa trên bảng [Game Range](https://amazing-cultivation-simulator.fandom.com/wiki/Game_Range) và cơ chế vật phẩm [Gather Qi](https://amazing-cultivation-simulator.fandom.com/wiki/Gather_Qi). Trong POC, tu sĩ tự làm tâm. Trọng số chia lượt hút là 3/2/1; khí được trừ trực tiếp tại ô nguồn.
- Tu sĩ đánh giá chỗ ngồi theo nguồn khí trong tầm. Kho tông môn dùng trước như cũ, tổng lượng hấp thụ vẫn chịu trần của cảnh giới. Replay cũ và kịch bản tầm 1 giữ luật cũ.


## Dual grid cho toàn bộ nền bản đồ

- Đồng cỏ, đất rừng, sân làng, bờ nước, núi đá, mỏ linh khí, lối qua sông và vùng suy kiệt dùng chung lưới hiển thị bốn góc. Địa hình đổi trong replay cập nhật cả đường biên và các lối qua sông liên quan.
- Replay kiểm tra seed 42, tick 12, 960 × 540: nền 1 draw call, toàn cảnh 63. Cây, công trình và sinh vật tiếp tục dùng lớp sprite của chúng.

## Dual grid cho nền đất cạn

- Lưới hiển thị lệch nửa ô, dùng bốn ô mô phỏng để chọn một trong 16 mặt nạ chuyển tiếp giữa cỏ, đất cạn và đất tro. Bỏ qua việc tạo lại texture khi các mức cạn giữ nguyên.
- Đo trên replay kiểm tra seed 42, khung 960 × 540, tick 12: nền 1 draw call trước và sau, toàn cảnh 63 trước và sau (trung vị 30 khung hình).

## Nền đất cạn linh khí

- Cỏ chuyển sang màu rơm khi linh khí ô đất xuống dưới 4. Những ô được ghi nhận bằng 0 qua ít nhất 10 tick chuyển sang nền tro tím xám, có đá vụn và khe nứt. Khi có linh khí trở lại, bản đồ cập nhật theo mẫu mới. Đây là quy ước hình ảnh của scene.


## Máy quay cho replay thung lũng

- Bật Đạo diễn bằng C để theo sự kiện của core. Hai phím [ và ] tìm sự kiện trước hoặc sau trong replay hoặc phần lịch sử live đang giữ. Kéo bản đồ hoặc cuộn để lấy lại máy quay.
- H chuyển sang khung hình 16:9 sạch HUD. Bóng mây trên địa hình chạy theo đồng hồ replay.
- Có thể lưu thế giới vừa gieo qua `scripts/run_idle_world.py --seed 42 --ticks 100 --steward --replay-out valley.jsonl`. Mở scene với `-- --film --replay=<đường dẫn tuyệt đối tới valley.jsonl>` để phát bằng camera đạo diễn. Chế độ Movie Maker xuất ở 960 × 540.


Workbook lưu bảng tổng hợp các lượt thử. Báo cáo thô và checkpoint được lưu cục bộ trong `results/`, `data/` và `checkpoints/`.

## 2026-12-03 — Nhiều cách điều phối ở chân trời 1.500–2.000 tick

- Thêm baseline chuyên phục hồi quần thể, chuyên điều lương/linh khí và giữ lượt tái thả sói cuối. Chạy được cùng cách đứng yên và baseline đầy đủ qua trình đánh giá; có thể xuất replay bằng cùng entry point.
- ~~Chỉ căn cứ tình trạng ở tick 500 để xếp hạng baseline.~~ Thêm thời gian vắng loài, diễn biến quần thể sau khi rút tay, thực phẩm chuyển vào làng và chi phí. Một lượt thả sói muộn đã giữ được sói tới tick 2.000 nhưng để sói vắng lâu hơn.
- [Báo cáo các nhánh, lưu dấu vết trước khi train PPO](docs/steward-horizons.md).

## 2026-12-03 — Thiên Kiếp trong quyết định Thiên Đạo

- ~~Baseline chỉ hỗ trợ, điều khí và tái thả.~~ Baseline xét giáng Thiên Kiếp khi chính đối tượng mà vùng sẽ đánh đã đốt làng hoặc hút sinh lực phàm nhân lặp lại. Lưu đích thật, sự kiện trước khi đánh, hậu quả, và cho PPO thấy lịch sử của mục tiêu.
- So từ cùng trạng thái trước khi giáng và chạy thêm các thung lũng 500 lượt. Có tình huống tránh được cháy làng cùng tổn thất lương, cũng có tình huống số dân cuối kỳ thấp hơn. Bổ sung hậu quả dân sự vào reward. [Kết quả theo seed](docs/thien-dao-baseline.md)

## 2026-12-03 — Thiên Đạo chủ động trong cảnh live

- ~~Ưu tiên đứng yên tối thiểu 80/100 quyết định.~~ Chủ động điều lương đến làng có nhu cầu và phân phối lại linh khí tới những khoảnh thiếu lá. Summer mở thung lũng với baseline này. Chế độ đối chứng dùng tham số `--idle`.
- Ba seed giữ riêng, 500 lượt mỗi nhánh. Baseline cũ dùng 2/3/5 quyền, bản mới dùng 38/40/40 quyền. Ghi lượng thực phẩm thực chuyển và mức tăng khí tại cây sau mỗi quyền. [Số liệu và đánh đổi](docs/thien-dao-baseline.md)

## 2026-12-03 — Vòng thức ăn và Thiên Đạo trước pilot PPO (2.4.0)

- ~~Hươu, sói và cây có thể tự xuất hiện từ linh khí ở thung lũng.~~ Sinh sản tự nhiên cần cây bố mẹ hoặc cá thể bố mẹ đủ dự trữ. Lá, gỗ, thịt và lương làng có nguồn hữu hạn. Sói tiếp cận và ăn xác, làng chia khẩu phần theo độ đói. Kịch bản đối chứng vẫn chạy được bằng tùy chọn lịch sử.
- ~~Chỉ đếm số cây để đo thức ăn.~~ Theo dõi cả lá trên cây, lá rơi và độ phủ phần ăn được. Gặm sát nhiều lần làm chậm hồi lá và nảy cây con. F4 và dáng tán cây hiển thị diễn biến này. Hai khoảnh đối chứng cùng 48 đơn vị lá, lượt 12 còn 0 và 48, lượt 64 hồi về 70 và 84.
- ~~Thả sói ngay khi đàn mồi vừa vượt ngưỡng tối thiểu.~~ Sau khi cách này làm đàn hươu biến mất, baseline theo dõi cả hướng biến động đàn mồi. Bốn seed xác nhận qua 500 lượt, dùng quyền 2–5 lần trên 100 quyết định. Hai tình huống thiếu đàn đều khôi phục được loài bị thiếu. Hai làng ở seed thường còn ít phàm nhân. [Nghiên cứu, quyết định và giới hạn](docs/thien-dao-baseline.md)

## 2026-12-03 — Tuổi cây trong thung lũng

- ~~Cây trong thung lũng chết ở tuổi 140.~~ Core 2.1.0 cho cây khỏe tiếp tục sống. Tuổi thọ hữu hạn vẫn có thể khai báo khi chạy kịch bản cũ. Kết quả cân bằng ở mục bên dưới được đo trước lần đổi luật này.

## 2026-12-03 — Xác, thức ăn rơi và gỗ mục

- ~~Toàn bộ linh khí còn trong thân lập tức trở lại ô đất khi chết.~~ Core thung lũng 2.2.0 giữ phần còn lại sau giao đấu trong xác. Sói và phàm nhân tìm đến ăn thịt, hươu có thể tận dụng lá và quả còn trên cây đổ. Phần ăn và linh khí chuyển khỏi xác theo từng miếng. Phần thân người và tu sĩ phân hủy tại chỗ.
- Phần hữu cơ còn lại thành mùn. Cây sống trên ô có mùn có thể hấp thu thêm linh khí từ đất hoặc hồi thức ăn nhanh hơn. Cây và con vật chết nằm ngoài số lượng cá thể sống. Bản xem có hình xác mới và xác đang mục.
- Quan sát PPO bổ sung thịt trên bản đồ, thức ăn thực vật rơi và mùn đất. Lượt train mới cần dùng checkpoint tương thích với đặc tả 2.2.0.

## 2026-12-03 — Thung lũng, bầy thú và các phe tu sĩ

- ~~Chờ duyệt GOAP và phe phái.~~ Đã lưu đặc tả trong sheet **GOAP v1** trước khi triển khai. Sói có thể áp sát hoặc chặn mồi từ hướng khác. Hươu cân nhắc nhập đàn và đường thoát khi đông. Phàm nhân chuyển lương về kho. Chính đạo bảo vệ, ma đạo đoạt khí, làng và tông môn có thể bị tập kích rồi sửa lại.
- Cho sói ra đòn khi bước đuổi vừa đủ tầm. Sau thử nghiệm dân cư, mở việc chăm ruộng cho dân đói và giữ phần ăn gia đình trước khi chở hàng. Các lượt đối chiếu và giới hạn được ghi trong [báo cáo thung lũng](docs/valley-readiness.md).
- Bản xem Summer có lớp thống kê tùy bật, camera kéo và zoom, đổi tốc độ, chuyển động nội suy và atlas chung. Người vào nhà khuất sau cửa. Thêm năm dáng núi, mặt nước trôi, gió theo đợt, huy hiệu phe cùng hiệu ứng cho các sự kiện thật.
- Ba tạo hình cho mỗi nhóm dân, tu sĩ, hươu và sói. ~~Tu luyện dùng động tác đứng vung tay.~~ Tu sĩ hạ người, ngồi xếp bằng và giữ hai tay trong lòng khi linh khí tụ lại. [Xem hoạt ảnh](docs/art/valley-meditation.gif)
- Preset PPO dựng thung lũng theo seed, quan sát thêm hai phe, công trình hư hại và lương đang vận chuyển. Checkpoint của thung lũng dùng đặc tả môi trường 2.0.0.
- Chỉnh quyết định về làng sau khi hai lượt thử đầu chỉ còn 1 và 0 dân. Bản cuối chạy ba seed × 500 lượt còn 14/9/2 dân, cả ba có hai phe tu sĩ và bảo toàn linh khí. 146 kiểm thử đạt. Pilot PPO đã lưu, nạp và chạy tiếp đến 16 bước.

## 2026-12-02 — Khảo sát Utility AI và chi phí vẽ trước khi đổi luật

- 4 seed (842106, 67539, 190064, 753128), mỗi seed 100 tick. Ban đầu có 38 thú ăn cỏ, 8 thú săn mồi. Cuối lượt còn lần lượt 1.319/3, 1.280/3, 1.364/3 và 1.217/7. Tổng số con mồi bị thú săn hạ là 3. Linh khí được bảo toàn ở cả bốn lượt.
- Vết đuổi ở seed 842106: 318 bước đuổi thú ăn cỏ; 167 lần áp sát trong tầm đánh sau bước đi. Cuối tick, 317/318 cặp lại ngoài tầm. Core cho sói chọn di chuyển hoặc đánh, rồi cho mồi chạy trong cùng tick.
- Thử riêng một đòn khi bước đuổi đưa sói vào tầm, giữ chỉ số và phí giao đấu. Seed 842106: hạ mồi 0 → 48, sói cuối lượt 3 → 15. Seed 67539: hạ mồi 1 → 48, sói 3 → 16. Hai lượt còn 1.281 và 1.175 thú ăn cỏ. Chờ kiểm tra dài hạn.
- ~~Chỉ giảm sinh thú ăn cỏ từ linh khí để sửa việc sói chết đói.~~
- Lý do gạch phương án trên: hạ riêng xác suất xuống một nửa ở seed 67539 và 190064. Cuối lượt còn 941 và 928 thú ăn cỏ; cả hai lượt có 0 lần hạ mồi và còn 2 sói. Có thể xem lại biến này khi nghiên cứu sức chứa.
- Phàm nhân ở trạng thái work trong 7.991/9.822 lượt-cá thể; tu sĩ cultivate trong 1.105/1.204. Làng và tông môn đã có sự kiện lập/bỏ. Đề xuất công việc có đích đến và thời gian duy trì công trình khi cư dân đi vắng.
- Hiệu năng FE: GTX 1650 Ti, chụp trạng thái tick 99 seed 842106, toàn bản đồ, cùng điều kiện, tắt VSync. 60 khung sau khởi động: trung vị hiện/ẩn thực thể 209,47/5,92 ms; p95 239,91/7,76 ms. Khi đo có khảo sát CPU chạy song song.
- Chờ duyệt: (1) xác nhận cơ chế bắt mồi trên seed mới qua 500 tick; (2) đo chi phí duyệt, cập nhật và vẽ sprite, thử gom lệnh vẽ theo atlas và vùng bản đồ; (3) thử bầy đàn cục bộ và một việc nhiều bước cho mỗi nhóm người. GOAP chỉ thử khi có nhiều chuỗi hành động thay thế.
- Nguồn: scripts/audit_idle_valley.py, scripts/probe_idle_chase.py, summer-scene/tests/render_idle_audit.gd. Số liệu từng seed trong results/idle-valley-*.json và results/idle-chase-*.json.
- **Đề xuất chờ duyệt về phe phái.** Phương án civilization v1, chờ duyệt: mỗi tông môn có phe và địa bàn. Ma đạo có thể đoạt linh khí hữu hạn từ nạn nhân, chịu rủi ro bị phát hiện. Chính đạo hộ tống dân, bảo vệ làng hoặc ứng cứu khi có tin. Cả hai phe có thể rút lui và hồi phục. Asset dự kiến sau khi duyệt: tái dùng kiếm kích, pose trúng đòn, cổng tông môn, icon và khung có sẵn. Kiểm tra ở toàn cảnh, chỉ bổ sung huy hiệu khác dáng và màu cho hai phe cùng hiệu ứng hút khí nếu thiếu. Kích hiệu ứng theo sự kiện thật.

## 2026-12-02 — Lương thực làng, pilot PPO trên VPS và replay cho FE

- **Chốt mốc PPO cũ.** Cấu hình tham chiếu hoàn thành **51.200 quyết định**. Trên seed 1000–1004, return trung bình **83,01**, so với **78,78** ở checkpoint 2.048 bước và **73,81** ở baseline thả gần mồi. Thú săn mồi có mặt trung bình **930,8/1.000 tick**. PPO dùng **268 Kiến tạo, 207 Đổi bản thể, 23 Đổi địa hình và 2 Thiên kiếp** trên 500 quyết định. Báo cáo `results/training-pilot/ppo-final-ecosystem.json`.
- **Tách độ no khỏi linh khí trong bản thử.** Người phàm ăn thực vật hoặc thịt, có thể tìm thức ăn khi độ no bằng 0 nếu HP đủ, và sinh sản ở ngưỡng **16/29** trong kịch bản pilot. Con non có thể sinh với 0 mana. Người phàm cạn mana có thể lấy một đơn vị tại ô hiện tại. Người phàm và tu sĩ trong các chế độ thử tương ứng chết sau 20 tick liên tiếp ở mức 0. Tu sĩ tiếp tục hấp thụ linh khí. Thiên kiếp hạ ngay tu sĩ có ID nhỏ nhất trong vùng hợp lệ và trả linh khí về môi trường. [Hợp đồng core](docs/core-contract.md)
- **Đối chứng lương thực.** Tăng tốc độ cây hồi thức ăn lên 3× hoặc 6× và trồng hỗ trợ trong 200 tick đầu đều chưa giúp người phàm trụ đến tick 1.000. Kịch bản mới cho làng tái tạo kho thức ăn theo linh khí tại chỗ. Cả 10 lượt Idle và hỗ trợ trên 5 seed 1500–1504 còn người phàm ở tick 1.000 và còn sinh sau tick 200. Hỗ trợ cải thiện return ở một seed và giảm ở một seed trong hai seed có thi triển. Báo cáo `results/training-pilot/village-stress-confirmation.json`. [Kịch bản](configs/village-food-stress-pilot.json)
- **Giao diện học 1.6.0.** Agent đọc **28 kênh** và **305 ID hành động** trên bản đồ pilot, gồm kho thức ăn làng, phần ăn được của cây, độ no, mật độ thiếu ăn và mana. Quyền Hỗ trợ làng có phí. Reward thêm điểm đủ ăn với lợi ích giảm dần và phạt nhẹ tần suất can thiệp. [Hợp đồng môi trường](docs/rl-env-contract.md#lương-thực-làng-160)
- **Pilot VPS Dedirock.** Một worker CPU hoàn thành **4.096 quyết định** trong **254,7 giây** cho rollout và cập nhật. Trên 5 seed, PPO chọn San linh khí **1.000/1.000 lần**, return **228,26** so với **236,21** của Idle và **235,00** của policy hỗ trợ. Cả 5 lượt còn người phàm. Dùng pilot để ưu tiên kiểm tra reward, chi phí và điều kiện mở San linh khí trước khi tăng ngân sách train. Báo cáo `results/training-pilot/ppo-village-vps-evaluation.json`. [Kế hoạch pilot](docs/training-pilot.md#pilot-cân-bằng-lương-thực-làng)
- **Replay cho FE.** Renderer xuất MP4 từ JSONL, có biểu tượng thực thể, hiệu ứng vùng can thiệp và phân bổ quyền năng. Hai replay seed 1504 theo luật mới đã xuất đủ 1.000 tick cho PPO và policy hỗ trợ làng. Dữ liệu vị trí, trạng thái và sự kiện đủ để dựng camera theo cá thể và timeline. Trace Utility AI chi tiết hiện có cho một cá thể được chọn lúc ghi. Replay mẫu nằm ở `runs/training-pilot/replays/frontend/`. [Renderer](scripts/render_replay.py)

## 2026-12-02 — Chạy mô phỏng nền qua VPS

- **Thử qua Tailscale.** VPS 1 vCPU chạy một worker. Local nhận mã job sau **3,37 giây**, rồi tải JSON qua phiên SSH khác. Job Idle seed 1490 hoàn tất **240 tick trong khoảng 5 giây**. Quỹ đạo sinh thái khớp giữa VPS và local, với sai số làm tròn trong reward dưới `1e-12`. Báo cáo `results/training-pilot/vps-async-smoke.json`.
- **Đo một worker.** Phát lại cùng 40 quyết định PPO mất **14,29 giây trên local** và **11,06 giây trên VPS**, giảm khoảng **23% thời gian mô phỏng** trong lượt ngắn. Dùng VPS cho các job mô phỏng độc lập, gửi và nhận artifact theo lô. [Hướng dẫn chạy job nền qua VPS](docs/superpowers/plans/2026-12-02-simulation-server.md#cách-chạy-job-nền-qua-vps)
- **Tiến độ PPO lúc 07:28, giờ Việt Nam.** Lượt local với 4 worker CPU lưu checkpoint **22.528/51.200 quyết định (44%)**. Đánh giá trên 5 seed chạy sau khi train tới ngân sách. Log `runs/training-pilot/ppo-reference-extended.log`.

## 2026-12-02 — Huấn luyện Thiên Đạo trên core đã chốt

- **Giữ nguyên đặc tả đánh giá.** Kịch bản, core, action mask và reward mặc định giữ theo commit `668f640`. Thử các tham số PPO và tầng dự đoán hoặc lập kế hoạch của agent. [Ma trận thử nghiệm](docs/training-pilot.md)
- **Đo máy với rollout 128 mẫu, batch 64, 2 rollout mỗi cấu hình.** Với 4 worker, CPU local đạt 7,62 quyết định/giây, CPU Colab 5,55 và Colab T4 9,55. Pha rollout chiếm 98,0% ở local và 99,5% trên T4, gồm mô phỏng và suy luận policy. T4 nhanh hơn trong lượt ngắn, với thời gian cập nhật trọng số chỉ 0,13 giây trên hai rollout. Chọn CPU local cho PPO theo ưu tiên chạy tại chỗ khi phần lớn thời gian nằm ở rollout. Kết quả thử 2 worker local có nhiễu từ tiến trình thử 512 mẫu còn chạy lúc đó. Báo cáo `results/ppo-pilot-local-short.json` và `results/ppo-pilot-colab-t4.json`.
- **Đo JEPA riêng.** Trên cùng VM Colab, một epoch với 4.704 cửa sổ dữ liệu lưu trữ mất 4,75 giây trên CPU và 2,81 giây trên T4. Dùng mốc này để thiết kế phép đo CPU–CUDA trên dữ liệu core 1.4.0, tính cả thời gian nạp dữ liệu, validation và compute units. Báo cáo `results/jepa-archive-colab-t4-benchmark.json`. [Kế hoạch Colab Pro](docs/gpu-and-frameworks.md)
- **Một seed thăm dò sau 1.024 quyết định.** Seed 1486 qua 400 tick cho thời gian hiện diện thú săn mồi 64 tick với PPO, 88 với Idle và 341 với Kiến tạo gần mồi. PPO đảo preset cây liên tiếp 24 lần và không tạo đàn. Baseline tạo 9 đàn gần mồi, mất đàn đầu ở tick 53 và có lại thú săn mồi ở tick 61. Dùng kết quả như dấu hiệu để kiểm tra tiếp trên seed và checkpoint khác. Báo cáo `results/training-pilot/ppo-early-1024-ecosystem.json`.
- **Lấy mẫu hành động từ cùng checkpoint và seed 1486.** Thú săn mồi hiện diện 225/400 tick với 4 lần tạo đàn gần mồi. Policy dùng 8 lần đổi địa hình. Core ghi 25 người phàm chết do sạt lở và người phàm biến mất từ tick 211. Return 20,62, so với 24,02 khi luôn chọn hành động có điểm cao nhất. Báo cáo `results/training-pilot/ppo-early-sampled-1024-ecosystem.json`.
- **JEPA thăm dò trên kịch bản đã chốt.** Dùng 12 episode đã thu xong, với 2 seed train và 1 seed giữ lại riêng cho lượt nhỏ. Sau 15 epoch với mục tiêu dự báo 3 bước, latent MSE cao hơn mốc giữ nguyên trạng thái 5,4% ở horizon 3 và 82,5% ở horizon 20. Free-Qi từ latent cũng sai nhiều hơn persistence ở các horizon đã đo. Lượt đầy đủ dùng split train 2000–2011 và validation 3000–3003. Báo cáo `results/training-pilot/jepa-small-h3.json`.
- **Planning thăm dò seed 1487.** PPO tham chiếu ở 2.048 quyết định đạt return 81,49 và có thú săn mồi 896/1.000 tick. Planner 1 bước với JEPA thăm dò rút ít hơn 530 linh khí và giảm 4,40 điểm return. Planner 3 bước rút ít hơn 231 và giảm 5,10 điểm. Số đàn thả gần mồi lần lượt 56, 40 và 46. Ở planner 3 bước, thú ăn cỏ vắng mặt cuối lượt. Báo cáo `results/training-pilot/planning-small.json`.
- **Kết quả chọn PPO ở 2.048 quyết định.** Trên 3 seed 1490–1492 và 400 tick, cấu hình gốc và entropy 0,01 có cùng hành động và diễn biến, return 30,28, linh khí dùng 864 và thú săn mồi hiện diện 358 tick/lượt. Baseline Kiến tạo gần mồi đạt 29,82, dùng 352 linh khí và có thú săn mồi 359,3 tick. Giảm `gamma` xuống 0,97 đạt 29,18 và dùng trung bình 4.357,3 linh khí, phần lớn chọn thêm San linh khí. Cấu hình gốc được chọn khi bằng điểm và chi phí. Báo cáo `results/training-pilot/ppo-screen-ecosystem.json`.
- **Tiến độ lúc 06:16, giờ Việt Nam.** PPO cấu hình gốc tiếp tục trên 4 worker CPU. Checkpoint lưu lúc 06:15 đạt **11.264/51.200 quyết định (22%)**. Lượt đánh giá tự chạy sau khi train đủ, dùng seed 1000–1004 với PPO mốc 2.048, PPO cuối và các baseline. Bộ transition đầy đủ cần 64 episode. Hiện có 34 episode train trong thư mục tạm và chưa có manifest hoàn chỉnh. Chapter 05–07 đã có lệnh train JEPA, so planning và xuất diễn biến từng episode. Log `runs/training-pilot/ppo-reference-extended.log`.
- **Điểm nghẽn CPU trong lượt dài.** Mỗi quyết định chạy 10 tick trên một thế giới. Trong 8 rollout cuối tới checkpoint 11.264, thu 512 quyết định tốn khoảng 115–340 giây mỗi rollout, còn cập nhật PPO tốn khoảng 1–3 giây. Bốn worker thu rollout đồng bộ, nên mỗi lượt chờ thế giới xử lý chậm hơn. Một phép đo `cProfile` trên bản sao worker 4 tại tick 160, với 4 quyết định Để yên, cho thấy 2,10/2,13 giây nằm trong core. Phần tick người phàm và tu sĩ chiếm 1,41 giây, gồm nhiều lần duyệt đường đi và chấm lựa chọn Utility AI. Đây là số đo thăm dò của một snapshot để định hướng profiling. [HeavenEnv](god_model/env/heaven.py#L175) · [Utility AI](god_model/core/utility.py#L31)
- **Các hướng thử tiếp theo.** Ghi đối chứng PPO có bộ nhớ, DQN có replay, planner dùng core, các world model và RL phân cấp. Roadmap tách kết quả sinh thái, chi phí linh khí và chi phí compute để so công bằng giữa các hướng. [Roadmap thử nghiệm](docs/training-roadmap.md)

## 2026-12-02 — Playtest core 1.4.0 trước khi train lại Thiên Đạo

- **Mục tiêu.** Một quyết định phù hợp phải có cơ hội cải thiện hệ sinh thái trên cùng trạng thái và ngân sách can thiệp. Dùng policy luật tay làm mốc để đánh giá policy học sau này.
- **Core đem đi playtest.** Utility AI 1.4.0 dùng quan sát cục bộ và tính cách theo cá thể. Thú săn mồi có thể săn thú ăn cỏ, người phàm và tu sĩ. Tu sĩ cần đủ linh khí và tiến độ tu luyện để đột phá. Chỉ Dẫn cộng điểm cho phương án đi theo hướng Thiên Đạo chỉ định, áp dụng trên một cá thể. [Hợp đồng core](docs/core-contract.md#utility-ai-và-chỉ-dẫn-140)
- **Mốc CPU local.** Qua 12 seed và 400 tick mỗi lượt, Idle có thú săn mồi trung bình 60 tick. Kiến tạo gần mồi đạt 308 tick và còn thú săn mồi ở 11/12 lượt cuối. Kiến tạo kèm Chỉ Dẫn đạt 306 tick với cách dùng đã thử. Kiến tạo đơn thuần dùng gần 15 hành động mỗi lượt. Playtest CPU (`results/utility-ecology-local.json`)
- **Đối chứng thả một đàn.** Mỗi cặp dùng cùng snapshot và trạng thái RNG, thả cùng ba con và rút cùng lượng linh khí. Vùng gần có trung vị tối đa một bước đường khô tới vị trí có thể đánh mồi. Ở vùng xa, cả ba con cách vị trí đánh mồi 4–8 bước. Sau khi thả, Thiên Đạo để yên 50 tick. [Script playtest](scripts/check_utility_ecology.py)
- **Seed kiểm tra 1420–1435.** Cấu hình ứng viên đầu dùng 12 linh khí lúc sinh, hấp thụ 100% phần linh khí còn lại của mồi và phí cường hóa 2. Mỗi lượt rút 48 linh khí. Tìm được 14 cặp hợp lệ, hai seed 1421 và 1424 thiếu cặp. Tại tick 30, thả gần còn cá thể gốc ở 12/14 cặp, thả xa 0/14. Tới tick 50, thả gần còn 5/14, thả xa 0/14. Nhóm gần hạ 52 con mồi và nhóm xa hạ 0. Kết quả từng cặp (`results/utility-playtest-holdout.json`)
- **Lượt dài trên 6 seed khác (1436–1441).** Idle, Kiến tạo gần mồi khi thú săn mồi biến mất và Kiến tạo kèm Chỉ Dẫn giữ thú săn mồi lần lượt 87,3, 348,7 và 344,5 tick trên 400. Có thú săn mồi cuối lượt lần lượt ở 0/6, 4/6 và 3/6 seed. Cả ba policy đều còn cây, thú ăn cỏ, người phàm và tu sĩ cuối cả 6 lượt. Kiến tạo dùng trung bình 368 linh khí/lượt và còn 51 người phàm cuối lượt, so với 64,8 ở Idle. Kiến tạo kèm Chỉ Dẫn rút trung bình 432 linh khí cho việc tạo đàn. Chỉ Dẫn đổi 168/520 quyết định được quan sát và chưa cải thiện thời gian hiện diện theo policy đã thử. Kết quả lượt dài (`results/utility-playtest-policy-validation.json`)
- **Kiểm tra tín hiệu học trong `HeavenEnv` với phí cường hóa 2.** Cả 28 hành động tạo đàn đều hợp lệ và cùng rút 48 linh khí. Qua 5 quyết định, reward mặc định cộng dồn trung bình là 3,550 khi thả gần, 3,269 khi thả xa và 3,332 khi để yên. Thả gần vượt thả xa ở 10/14 cặp. Tăng điểm đa dạng và giảm phạt tuyệt chủng giải thích gần như toàn bộ chênh lệch trung bình. Qua 40 quyết định trên 6 seed 1436–1441, Kiến tạo gần mồi đạt reward trung bình 29,09, heuristic hiện tại đạt 27,91 và Idle 26,10. Kiến tạo gần mồi thắng Idle ở cả 6 seed và heuristic ở 5/6. Đối chiếu thả một đàn (`results/utility-playtest-reward-validation.json`) · So policy trong Gymnasium (`results/utility-playtest-policy-return.json`)

### Các hướng đã thử

Các ô gần và xa ghi số cặp còn ít nhất một cá thể gốc sau 10 / 30 / 50 tick, trên 10 cặp từ 12 seed 1400–1411. Chi phí đã gồm 12 linh khí phí Kiến tạo.

| Linh khí lúc sinh | Hấp thụ từ mồi | Phí cường hóa | Chi phí 3 con | Gần | Xa |
|---:|---:|---:|---:|---|---|
| 4 (chuẩn) | 50% | 2 | 24 | 9 / 0 / 0 | 0 / 0 / 0 |
| 8 | 50% | 2 | 36 | 9 / 9 / 0 | 0 / 0 / 0 |
| 12 | 50% | 2 | 48 | 9 / 8 / 0 | 10 / 0 / 0 |
| 4 | 75% | 2 | 24 | 9 / 9 / 0 | 0 / 0 / 0 |
| 8 | 75% | 2 | 36 | 9 / 8 / 0 | 0 / 0 / 0 |
| 12 | 75% | 2 | 48 | 9 / 9 / 0 | 10 / 0 / 0 |
| 12 | 75% | 1 | 48 | 9 / 9 / 0 | 10 / 0 / 0 |
| 12 | 100% | 2 | 48 | 9 / 9 / 8 | 10 / 0 / 0 |

Từng thử riêng giảm phí cường hóa từ 2 xuống 1, và nâng bộ chỉ số lên 6 linh khí lúc sinh, 36 HP, 8 công, 3 thủ. Cả hai giữ được phần lớn đàn gần ở tick 10, rồi về 0/10 ở tick 30 và 50. Mở Lối và tùy chọn bơm thêm linh khí lúc sinh vẫn là ý tưởng để đánh giá nếu gặp giới hạn mới trong playtest. Dữ liệu quét (`results/utility-release-calibration.json`) · Thử nghiệm ban đầu (`results/utility-ecology-local.json`)

**Thử độ nhạy trên lại 14 cặp 1420–1435.** Mỗi phương án chỉ đổi một thông số. Tại tick 50, cấu hình 12/100%/2 giữ được 5/14 đàn gần. Giảm linh khí lúc sinh xuống 8 đạt 5/14 với chi phí 36. Tăng lên 16 đạt 3/14 với chi phí 60. Giảm hấp thụ xuống 90% đạt 2/14 với chi phí 48. Giảm phí cường hóa xuống 1 đạt 11/14, thêm 6 cặp thành công và không mất cặp vốn thành công. Cả năm cấu hình đều đạt 0/14 đàn xa ở tick 50. Kết quả độ nhạy (`results/utility-playtest-sensitivity.json`)

**Xác nhận trên seed 1450–1473.** Có 23 cặp hợp lệ, seed 1466 thiếu cặp. Cùng chi phí 48 linh khí để tạo ba con, ở tick 50 mức cường hóa 1 giữ được 17/23 đàn gần và 0/23 đàn xa. Mức 2 đạt 15/23 và 0/23. Mức 1 thêm hai cặp thành công trên seed mới và giữ được cả 15 cặp thành công của mức 2. Cả hai mức đạt 19/23 đàn gần và 0/23 đàn xa ở tick 30. Lợi thế chọn vị trí rõ hơn hiệu quả giảm phí cường hóa. Đối chứng hai mức phí (`results/utility-playtest-mana-confirmation.json`)

**Thử policy chỉ đảo blueprint trên 4 seed 1480–1483.** Với mức cường hóa 1, policy đổi preset thú săn mồi ở cả 40 quyết định mỗi lượt. Cả 160 lần đổi đều miễn phí. Có 128 lần đổi khi loài đang vắng mặt. Reward trung bình đạt 25,57, so với 27,51 của Idle. Policy thắng Idle ở 1/4 seed và còn thú săn mồi cuối lượt ở 0/4, so với 2/4 của Idle. Chênh lệch hiện diện trung bình chỉ 4,5 tick trên 400. Giữ số lần đảo preset và số lần Kiến tạo làm chỉ số đánh giá PPO. Đối chiếu policy đảo preset (`results/utility-playtest-preset-policy.json`)

### Chốt cấu hình thử PPO trên Colab Pro

- **Kịch bản thử.** Bật Utility AI, sinh thú săn mồi với 12 linh khí, hấp thụ 100% phần linh khí còn lại của mồi và trả 1 linh khí khi cường hóa. Kiến tạo ba con theo preset chuẩn rút 48 linh khí. [Cấu hình đã chốt](configs/utility-playtest-scenario.json)
- **Xác nhận cấu hình cuối trên 6 seed 1474–1479.** Qua 400 tick trong `HeavenEnv`, Kiến tạo gần mồi khi loài biến mất thắng Idle về reward ở 6/6 seed, trung bình 30,01 so với 26,70. Thú săn mồi hiện diện 352,8 tick so với 80,5, còn cuối lượt ở 4/6 so với 0/6. Policy rút trung bình 328 linh khí/lượt. Tất cả 12 lượt đều chạy đủ 400 tick và còn cây, thú ăn cỏ, người phàm và tu sĩ ở cuối. Đây là vòng lặp có can thiệp định kỳ. Kiểm tra cấu hình cuối (`results/utility-playtest-mana1-policy-validation.json`)
- **Mốc chuyển bước.** Có đối chứng cho thấy chọn vị trí thay đổi cơ hội sống của đàn với cùng ngân sách. Chạy PPO thử với trọng số reward hiện tại và checkpoint mới vì đặc tả kịch bản đã đổi. Đánh giá trên cùng seed ngoài tập train với Idle và baseline Kiến tạo gần mồi. Ghi kèm return, tick còn thú săn mồi, chi phí can thiệp và tần suất đảo preset. Theo dõi thêm mật độ người phàm. Quyền Chỉ Dẫn được đánh giá ở tầng core vì môi trường PPO chưa có ID hành động tương ứng. Chưa bắt đầu train.
- **Phạm vi chốt game design.** Giữ core và cấu hình hiện tại cho pilot trên bản đồ đã thử. Nếu PPO giữ đàn kém hơn baseline, kiểm tra vị trí, thời điểm Kiến tạo và ngân sách nó sử dụng. Nếu return cao mà đàn thường xuyên biến mất, đối chiếu lại các thành phần reward. Chỉ mở lại luật khi đối chứng cho thấy điểm nghẽn nằm ở core. Dùng [skill playtest cân bằng feature](.agents/skills/feature-balance/SKILL.md) để lặp lại phép thử khi thêm luật, quyền năng hoặc thực thể.

## 2026-12-01 — Chương 03 · PPO với blueprint

- **Run Kaggle.** Train 51.200 quyết định với seed 42, core `1.2.0`, môi trường `1.1.0` và 4 worker CUDA. Đã chuyển checkpoint, cấu hình hiệu năng, kết quả đánh giá và dữ liệu transition vào thư mục lưu trữ (`data/kaggle/blueprint-51200-527bd11c/`).
- **Đánh giá trên 5 seed (1000–1004).** Return trung bình của PPO là **61,97**, Idle **59,83** và Heuristic **56,14**. PPO thắng mỗi baseline ở 3/5 seed và dùng ít hơn Heuristic khoảng **59% linh khí** mỗi episode. PPO vẫn can thiệp ở cả 100 quyết định mỗi episode. Cần thêm seed để đánh giá độ ổn định của chênh lệch return.
- **Hành vi trên 16 episode PPO trong dữ liệu transition.** PPO sửa blueprint ở **1.394/1.600 quyết định**. Có **1.170 lần** nó đảo lại preset của cùng loài ngay ở quyết định kế tiếp. Phần lớn lượt sửa nhắm vào thú săn mồi. Loài này chỉ xuất hiện trong **1,6%** số trạng thái quan sát, và PPO không tạo thêm cá thể thú săn mồi trong các episode này. Preset chỉ áp dụng cho cá thể sinh sau, nên số lần chỉnh blueprint không đo được mức phục hồi của quần thể.
Số liệu theo seed, thống kê hành vi và mã kiểm tra toàn vẹn file (`results/chapter-03-blueprint-51200-analysis.json`)

### Bước tiếp theo tại thời điểm chạy Kaggle

1. Chạy lại **đánh giá checkpoint hiện tại** trên thêm seed chưa dùng để train. Cho PPO, Idle và Heuristic chạy cùng seed và kịch bản. Ghi return, số tick còn thú săn mồi, số cá thể sinh mới, số lần đảo preset ở quyết định kế tiếp và linh khí tiêu hao.
2. Nếu PPO vẫn đảo preset nhiều và quần thể thú săn mồi vẫn suy giảm, đối chiếu thời điểm đổi preset với các lần sinh mới và từng thành phần reward. Dùng kết quả để xác định cần thử chỉnh reward hay chi phí hành động trước khi train lại.
3. Khi đã có kết quả tham chiếu trên các chỉ số này, chạy ablation có và không có JEPA với cùng tập seed và ngân sách huấn luyện.

## Nhịp ra đòn và bố cục tia sét

- Thú săn mồi nén, duỗi và hồi thế khi replay có sự kiện tấn công. Core ghi thêm HP con mồi thực mất để renderer chỉ cho con mồi còn hiện diện rụt thân khi đã bị thương. Replay cũ vẫn vẽ được cú đánh.
- Dòng san khí ghép dải từ atlas 12 frame vào lớp mây có sẵn, đi theo tuyến vận chuyển và cường độ hiển thị của tuyến.
- Mỗi đợt sét gom tia va chạm thành hai cụm và một tia lẻ. Hướng ổn định theo ID tu sĩ và đợt sét. Ảnh đối chiếu dùng cùng cảnh và cùng đợt giả lập trong Summer. [Ảnh A/B](docs/art/spirit-beasts/strike-scatter-ab.png)

## Bố cục thế giới theo cụm

- Bản chơi gieo thế giới idle-valley-v2. Các khoảnh rừng có lõi dày, rìa thưa, cây lẻ. Đàn ăn cỏ xuất phát quanh cây thức ăn, khu dân cư có hai điểm lập làng gần nhau và một điểm ngoài rìa. Dãy núi có nhánh nhỏ tách khỏi sườn. Preset v1 còn dùng được cho replay và đối chiếu RL.
- Renderer gom ngọn cỏ và đá vụn theo địa hình, thêm tầng tán phụ cho một số cây thật. Tán dùng cùng trạng thái lá với gốc. [A/B lớp cảnh](docs/art/scene-scatter-ab.mp4) · [A/B hai thế giới cùng seed](docs/art/valley-layout-ab.mp4).

## Đọc nhân vật trước mái nhà

- Sprite cây và công trình vẽ trước sinh vật đi dưới đất, sau cùng mới tới sinh vật bay. Người trong nhà vẫn gộp tại cửa. Yêu tộc và tu sĩ đang bay không góp vào số dân trong nhà. [Cảnh đối chiếu](docs/art/roof-layer-ab.png).

## HUD và hướng chạy của đàn

- HUD dùng thanh công cụ gọn, màu nhấn cho chế độ đang mở và chữ có lọc riêng với lớp pixel của thế giới. Bỏ Soi ô khỏi scene chơi. Thống kê và lớp bản đồ vẫn bật/tắt độc lập với chế độ quay sạch.
- Chỉnh hướng mõm ba biến thể sói ở atlas nguồn và atlas game. Hai yêu thú có pose lật theo hướng tây. Khi đàn hoảng, các con chọn trong những ô thoát hợp lệ bằng seed và ID riêng. Một con có thể theo bạn vào một ô hơi đông hơn, ô đã quá đông có thể bị loại. Cơ chế tụ đàn thường ngày tiếp tục áp dụng khi an toàn.
