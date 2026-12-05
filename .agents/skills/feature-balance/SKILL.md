---
name: feature-balance
description: Playtest and document balance changes in Mô phỏng Thiên Đạo. Use for new entities, ecology and Utility AI rules, divine powers, action costs, observations or rewards that may affect whether a Thiên Đạo policy can succeed.
---

# Playtest cân bằng feature

## Xác định phép thử

Khi dùng video tham khảo để thiết kế hành vi cá thể, đánh giá thông tin mà cá thể có tại chỗ, hành động nó thực hiện được và hậu quả người xem có thể lần theo. Ghi quần thể cuối lượt làm dữ liệu cho Thiên Đạo. Một seed mất loài vẫn hợp lệ nếu chuỗi quyết định và nguyên nhân tử vong giải thích được kết quả.

Ghi quyết định mà feature tạo ra, khi nào nó đáng dùng và biến nào cần đổi. Chọn trước chỉ số chính, mốc tick, chênh lệch tối thiểu có ý nghĩa và dấu hiệu tác dụng phụ. Ví dụ, khi thử Kiến tạo thú săn mồi, đo còn ít nhất một cá thể gốc sau 50 tick, theo dõi mức rút linh khí và kiểm tra các quần thể khác qua lượt dài. Chọn mốc theo feature và nhịp quyết định của Thiên Đạo.

## Chạy đối chứng trên CPU

1. Dùng cùng bản đồ, seed và snapshot (gồm RNG) trước lúc hai nhánh tách nhau. Khi so hai cách dùng một quyền năng, giữ cùng số lần, số đối tượng và chi phí thực tế nếu thiết kế cho phép. Khi thử một luật hoặc mức chi phí mới, giữ policy và điều kiện ban đầu giống nhau, rồi ghi riêng chi phí phát sinh. Giữ các can thiệp sau đó giống nhau nếu phép thử chỉ nhắm đến quyết định đầu.
2. So hành động luật tay đúng ngữ cảnh với lựa chọn kém hơn hoặc sai thời điểm. Dùng Idle để đo xu hướng tự nhiên khi cần. Ghi số cặp hợp lệ, lý do bỏ cặp, kết quả theo seed và số cặp mà mỗi nhánh thắng. Dùng bộ seed thăm dò để chọn cấu hình, sau đó xác nhận cấu hình đã chọn trên seed mới.
3. Chạy thêm một lượt dài có nhịp can thiệp hợp lý. Kiểm tra bất biến của core như bảo toàn tổng linh khí, số tick quần thể hiện diện, sinh và chết, loài khác và tổng chi phí. Đọc cả diễn biến giữa lượt lẫn trạng thái cuối. Tách các nhánh độc lập nếu chạy song song và đặt đường dẫn báo cáo riêng cho mỗi nhánh.
4. Với quyền năng dành cho PPO, thử qua `HeavenEnv` bằng policy luật tay. Xác nhận state liên quan xuất hiện trong observation, action có trong action space và mask hợp lệ tại snapshot. Xem cả reward tổng và từng thành phần. Đối chiếu hành vi lặp rẻ hoặc miễn phí với Idle nếu nó có thể chiếm phần lớn quyết định.

## Chốt nơi cần sửa

| Quan sát | Việc tiếp theo |
|---|---|
| Vi phạm bất biến, hoặc cả lựa chọn tốt và lựa chọn kém đều thất bại lặp lại | Tìm điểm nghẽn trong core, ví dụ chi phí, đường đi, nguồn sống hoặc kết quả hành động. Thử chỉnh một biến trước khi chạy lại đối chứng. |
| Core có lựa chọn hiệu quả, nhưng môi trường thiếu thông tin cần thiết hoặc mask khóa lựa chọn đó | Kiểm tra observation, action space và mask của `HeavenEnv`. |
| Core cho kết quả tốt với policy luật tay, nhưng reward thường xếp hành vi kém cao hơn | Đọc các thành phần reward, đánh giá mức độ lặp lại và đối chiếu trên seed mới trước khi đổi trọng số. |
| Có hành động hiệu quả trên seed mới, lượt dài đạt các chỉ số bảo vệ và reward có tín hiệu tương ứng | Cố định kịch bản, core, đặc tả môi trường và reward cho pilot. So agent với Idle và baseline luật tay trên cùng seed đánh giá. Kiểm tra cách agent chọn hành động và dùng ngân sách nếu nó hụt baseline. |

Chốt trong phạm vi kịch bản và chỉ số đã chạy. Ví dụ, thú săn mồi có thể tiếp tục cần Thiên Đạo tái thả. Nếu agent đạt return cao mà hệ sinh thái vẫn hụt chỉ số chính, xem lại độ phù hợp của reward.

## Lưu để lần sau dùng lại

Lưu báo cáo JSON theo từng lượt trong `results/` kèm cấu hình, phiên bản core và môi trường, seed, policy, mức phí, số liệu chính và cách tái lập. Ghi các hướng đã thử, kể cả phương án bị loại, lý do chọn và điều kiện xem xét lại vào [changelog](../../../CHANGELOG.md) và [workbook](../../../learning-rl.xlsx). Tách dữ liệu chọn tham số, dữ liệu xác nhận và seed đánh giá PPO. Đối chiếu [hợp đồng core](../../../docs/core-contract.md) và [hợp đồng môi trường](../../../docs/rl-env-contract.md) khi đụng tới hành động hoặc cơ chế mới.

Từ thư mục repo, lệnh này kiểm tra nhanh đối chứng thả thú gần và xa trên hai seed. Dùng bộ seed xác nhận đã định trước khi đánh giá feature.

```sh
uv run python scripts/check_utility_ecology.py --mode releases --scenario configs/utility-playtest-scenario.json --seeds 1450 1451 --workers 2 --output results/feature-balance-smoke.json
```
