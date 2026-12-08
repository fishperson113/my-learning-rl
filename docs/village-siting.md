# Dân chọn đất lập làng

Một cụm dân đủ người có thể khảo sát đất ngay lúc lập trại. Thuật toán dùng khoảng cách đi bộ qua địa hình. Hai nhóm đứng gần nhau qua một con sông vẫn có thể phục vụ hai vùng riêng nếu chưa có lối đi giữa hai bờ.

## Những ý dùng từ RPG Studio

- Video về phân bố cây minh họa Voronoi bằng vùng phục vụ của các cửa hàng và dùng bước Lloyd để điều chỉnh vị trí. Trong game, mỗi làng đã có giữ nguyên vị trí. Nhóm dân mới khảo sát khu vực trong năm bước đường bộ, bỏ những ô làng khác phục vụ gần hơn hoặc bằng nhau. Gỗ và đá góp trọng số khi tính tâm vùng. Dân chỉ được dời nền tối đa hai bước từ chỗ tụ họp. [Voronoi và Lloyd](https://www.youtube.com/watch?v=Klt3yR8oPS8)
- WFC phù hợp với ràng buộc giữa các ô nền rừng. Đối với việc lập làng, điều kiện đủ dân, đường chở vật liệu và đất canh tác đã cho ta dữ liệu trực tiếp để chọn chỗ. [Wave Function Collapse](https://www.youtube.com/watch?v=fyppjcJ5ySQ)
- Video về Perlin noise và sprite stacking lần lượt xử lý địa hình ban đầu và cách vẽ chiều sâu. Hai kỹ thuật này nằm ngoài thay đổi về quyết định của dân trong lượt này. [Perlin noise](https://www.youtube.com/watch?v=EciDnHELCWQ) · [Sprite stacking](https://www.youtube.com/watch?v=F4S5JbfKS6A)

## Quan sát trong simulation

Mỗi nền làng cần một ô làm ruộng kề cạnh, cùng phía vách, không bị công trình hay thân cây chiếm. Trong các ô phù hợp quanh cùng nền, dân ưu tiên đất phì hơn. Giá xây, vận chuyển và điều kiện hoàn tất làng vẫn theo hệ tài nguyên. Đơn vị quy hoạch hiện tại là một nền làng kèm ruộng.

| Seed | Làng từng hoàn tất tới lượt 100 (A / B) | Làng từng hoàn tất tới lượt 300 (A / B) |
|---|---:|---:|
| 16 | 2 / 0 | 6 / 4 |
| 71 | 1 / 2 | 5 / 5 |
| 3404 | 3 / 5 | 5 / 6 |
| 947600 | 1 / 0 | 5 / 6 |

Tới lượt 300, cả hai bản đều có 21 sự kiện hoàn tất làng. Tổng số sự kiện bỏ địa điểm (gồm cả trại chưa xây xong) là 9 ở A và 3 ở B. Tổng linh khí bảo toàn suốt cả tám lượt chạy. Bốn seed chưa đủ để khẳng định dân sẽ bỏ trại ít hơn trên mọi địa hình.

A lập trại tại chỗ tụ họp. B khảo sát vùng phục vụ. Cả hai dùng cùng nền rừng, cùng seed, cùng giá xây và chạy tự nhiên. Ở seed 71, B còn ghi nhận một lần dân chọn nền mới ở lượt 84. [Ảnh A/B seed 16, cùng góc máy và thời điểm](art/village-siting-16.png)

Để tái lập, chạy lệnh sau cho B rồi thêm `--legacy-village-sites` và đổi tên file đầu ra cho A.

```powershell
uv run --locked --inexact python scripts/run_idle_world.py --seed 16 --ticks 100 --settlement-resources --replay-out runs/village-b.jsonl
```
