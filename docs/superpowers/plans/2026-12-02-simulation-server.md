# Kế hoạch chuyển mô phỏng Thiên Đạo sang VPS

> Khi triển khai, dùng superpowers:executing-plans để thực hiện và kiểm chứng từng chặng.

**Mục tiêu** — Chạy các job mô phỏng CPU qua VPS để thu dữ liệu và đánh giá độc lập với lượt huấn luyện hiện tại.

**Kiến trúc** — VPS chạy core Python và `HeavenEnv` headless. Một server Rust có thể trình bày trạng thái job và trao đổi artifact trong tailnet. Máy local chạy pilot PPO theo quy trình hiện tại. Colab Pro dùng hosted GPU runtime, nhận dataset theo file hoặc ZIP và gửi lại checkpoint cùng metrics.

**Công cụ** — Python, Gymnasium, các script pilot đang có, OpenSSH, Tailscale Serve và Rust Axum khi thêm dashboard.

**Đặc tả** — [Hợp đồng HeavenEnv](../../rl-env-contract.md) · [Core](../../core-contract.md) · [Pilot hiện tại](../../training-pilot.md) · [GPU Colab Pro](../../gpu-and-frameworks.md)

## Cấu hình và quyết định triển khai

VPS ở Mỹ có **1 vCPU, 8 GB RAM và HDD 20 GB**, với khoảng **16 GB trống** tại thời điểm kiểm tra. Máy local đã ping được VPS trực tiếp qua Tailscale, ba lần đều **272–273 ms**. SSH qua tailnet hoạt động bằng khóa từ máy local.

Chạy **một job mô phỏng với một worker** trên VPS trong chặng đầu. Các job thu transition hoặc đánh giá theo seed có thể chạy song song với công việc trên máy local. Chọn những job thiếu ở máy local và ưu tiên artifact nhỏ như NPZ, manifest, JSON và checkpoint. Chỉ xuất replay đầy đủ cho các episode cần xem. Đo thời gian hoàn tất trên VPS trước khi giao cả bộ seed cho máy này.

| Đường chạy | Dữ liệu đi qua Tailscale | Quyết định |
|---|---|---|
| Thu transition và đánh giá độc lập | Kịch bản, cấu hình, checkpoint đầu vào và artifact đầu ra | Làm trước bằng CLI hiện có. Phần core và policy suy luận cho job chạy ngay trên VPS. |
| Dashboard theo dõi job | Trạng thái, log theo đoạn và file cần tải | Thêm sau khi đã chạy thành công ít nhất một job qua SSH. |
| PPO gọi mô phỏng qua mạng mỗi quyết định | Mỗi lượt gửi action rồi đợi observation và mask | Xếp sau. Với 4 thế giới và 512 quyết định mỗi rollout có 128 lượt gọi theo batch. Nếu RTT API gần 272 ms, riêng chờ mạng đã xấp xỉ **35 giây mỗi rollout**. |
| Thu trọn rollout với bản policy cố định trên VPS | Một bản policy ở đầu và một batch dữ liệu ở cuối | Hướng nghiên cứu nếu sau này cần tách rollout PPO khỏi learner và benchmark cho thấy còn lợi ích. |

## Điều kiện giữ đúng kết quả

- Chạy cùng commit, cấu hình kịch bản, seed, thứ tự episode và phiên bản môi trường. Ghi mã băm kịch bản, checkpoint và artifact cùng lệnh.
- Với PPO, tách job mô phỏng đánh giá từ checkpoint đã lưu khỏi checkpoint đang được trainer ghi. Đường huấn luyện và resume hiện tại là baseline. [Lưu và resume PPO](../../../god_model/rl/ppo.py#L187)
- Mỗi job dùng thư mục đầu ra riêng. Kết quả chuyển cho Colab có manifest đầy đủ và đối chiếu được checksum. Khi job fail, giữ log và trạng thái để tiếp tục chẩn đoán.
- Đối chiếu action mask, action đã thực thi, reward, quần thể và bảo toàn linh khí. Phân biệt kết thúc episode và cắt vì giới hạn thời gian. Với dữ liệu số qua hai hệ điều hành, ghi mọi sai khác vượt dung sai số đã chọn và đối chiếu trace trước khi dùng kết quả làm mốc. [VecEnv SB3](https://stable-baselines3.readthedocs.io/en/master/guide/vec_envs.html#vecenv-api-vs-gym-api)

## Chặng 1 — Đo và chạy mô phỏng bằng SSH

**Thành phần dùng lại** — [Kịch bản](../../../configs/utility-playtest-scenario.json), [thu transition](../../../scripts/collect_transitions.py), [đánh giá sinh thái](../../../scripts/evaluate_ecosystem.py) và [benchmark PPO](../../../scripts/benchmark_ppo.py).

- [ ] Xác minh fingerprint SSH từ console VPS, thử SSH qua Tailscale và ghi CPU, quota, RAM, đĩa cùng phiên bản Python. Dùng một bộ file nguồn từ commit đã chốt và môi trường Python riêng trên Linux. Cài Torch CPU khi job cần suy luận PPO.
- [ ] Chạy cùng một đánh giá ngắn trên local và trên VPS với `--seeds 1490 --steps 10 --policies idle placement --workers 1`. Ghi return, tick và quần thể cuối. Tăng tới 100 quyết định ở lượt đo tốc độ để có cả đoạn cuối episode.
- [ ] Thu transition thăm dò với `--train-seeds 2000 --validation-seeds 3000 --workers 1 --zip` sang thư mục mới. Đối chiếu manifest, split seed, số episode, checksum và khả năng đọc NPZ. Dùng `--checkpoint` khi muốn thu thêm nhánh PPO từ bản checkpoint tin cậy. Chạy lại bằng tên job khác khi thử phục hồi sau lỗi.
- [ ] So tốc độ một worker trên VPS với một worker trên máy local. Chọn job VPS theo thời gian hoàn tất và khả năng chạy nền. Mức thành công đầu tiên là thu được dataset và báo cáo dùng được trong lúc PPO trên máy local tiếp tục.

### Kết quả phép thử nền ngày 02/12/2026

- Job trả mã và trạng thái `queued` sau **3,37 giây** tính cả kết nối SSH. VPS tiếp tục chạy một worker ở ưu tiên CPU thấp và ghi `succeeded` sau khoảng **5 giây**. Máy local tải báo cáo JSON qua một kết nối khác. Trong lúc thử từ đầu đến cuối, lượt PPO local vẫn cùng tiến trình và log tiến từ 14.848 lên 15.872 quyết định.
- Cùng seed 1490 và policy Idle, VPS chạy **24 quyết định, 240 tick**, return **16,528468**, thú săn mồi có mặt 53 tick, linh khí tổng 28.680 và 0 action không hợp lệ. Quỹ đạo sinh thái khớp với máy local. Các chênh lệch số thực trong reward và return nhỏ hơn `1e-12`. Báo cáo lưu ở `results/training-pilot/vps-async-smoke.json`.
- VPS có Python **3.14.4**, kiến trúc Linux x86-64. Lượt đầu báo thiếu `ensurepip`. Lượt thử thành công đóng gói bằng `uv` với đúng wheel Linux/Python 3.14, khoảng **16 MiB** khi nén cho Gymnasium, NumPy và phụ thuộc. Job dùng gói từ thư mục tạm qua `PYTHONPATH`. Khi triển khai runner lâu dài, lưu một bản dependency cache theo phiên bản Python và checksum để dùng lại giữa các job.
- Đo riêng tốc độ mô phỏng một worker bằng cách phát lại cùng 40 hành động PPO tham chiếu trên seed 1490. Máy local mất **14,29 giây** và VPS mất **11,06 giây** cho 400 tick. VPS giảm khoảng **23% thời gian mô phỏng** trong phép thử này. Observation cuối có cùng SHA-256 và return khớp trong dung sai số thực. Thời gian đo bao gồm bước môi trường, tính riêng với khởi tạo Python, truyền file và cập nhật policy. Đây là mốc của một episode ngắn để chọn job CPU phù hợp cho VPS.

## Cách chạy job nền qua VPS

Chạy các bước dưới đây trong **PowerShell trên máy local**, từ thư mục repo. Lệnh `ssh` và `scp` đi qua Tailscale tới VPS. Mỗi job dùng thư mục riêng, **1 worker** và `nice -n 10`. Sau khi nhận mã job, có thể đóng phiên SSH và kết nối lại để lấy kết quả.

### 1. Kiểm tra SSH và đóng gói trên local

Thay `<host-tailscale>` bằng tên MagicDNS hoặc IP Tailscale của VPS. Dùng khóa SSH đã được cấp trên VPS và host key đã xác minh. Nếu host key của lần test trước nằm trong file riêng, thêm `-o UserKnownHostsFile=<đường dẫn>` vào mảng `$tdSsh`. SSH cần xác nhận Linux x86-64 và Python 3.14 trước khi dùng bundle này.

```powershell
$tdVps = 'root@<host-tailscale>'
$tdSsh = @('-o', 'BatchMode=yes', '-o', 'ConnectTimeout=7', '-o', 'StrictHostKeyChecking=yes')
ssh @tdSsh $tdVps 'uname -m; python3 --version'
if ($LASTEXITCODE -ne 0) { throw 'SSH chưa sẵn sàng' }

$tdStage = Join-Path ([IO.Path]::GetTempPath()) ('thien-dao-vps-' + [guid]::NewGuid().ToString('N'))
$tdDepDir = Join-Path $tdStage 'python-deps'
New-Item -ItemType Directory -Path $tdDepDir -Force | Out-Null
$tdSource = Join-Path $tdStage 'source.tar.gz'
$tdDeps = Join-Path $tdStage 'deps-linux-cp314.tar.gz'

git archive --format=tar.gz "--output=$tdSource" bedf12f god_model configs/utility-playtest-scenario.json scripts/evaluate_ecosystem.py scripts/collect_transitions.py pyproject.toml
if ($LASTEXITCODE -ne 0) { throw 'Tạo gói nguồn thất bại' }
uv pip install --target $tdDepDir --python-platform x86_64-manylinux_2_28 --python-version 3.14 --only-binary ':all:' --link-mode copy 'gymnasium==1.4.0' 'numpy==2.4.6'
if ($LASTEXITCODE -ne 0) { throw 'Đóng gói dependency Linux thất bại' }
tar.exe -czf $tdDeps -C $tdStage python-deps
if ($LASTEXITCODE -ne 0) { throw 'Nén dependency thất bại' }
```

### 2. Gửi gói và khởi chạy nền

Job mẫu đánh giá **Idle trên seed 1490, 24 quyết định**. Launcher đóng stdin, chuyển stdout và stderr vào `job.log`, rồi ghi trạng thái `succeeded` khi đã chạy xong. SSH đối chiếu SHA-256 của hai gói trước khi giải nén.

```powershell
$tdLauncher = Join-Path $tdStage 'run-smoke.sh'
$tdRunner = @'
#!/bin/sh
set -u
cd "$(dirname "$0")" || exit 1

write_status() {
    printf '%s %s\n' "$1" "$(date -u +%FT%TZ)" > status.tmp
    mv status.tmp status.txt
}

if [ "${1:-}" = submit ]; then
    if mkdir submitted 2>/dev/null; then
        write_status queued
        nohup nice -n 10 sh ./run-smoke.sh run </dev/null >job.log 2>&1 &
        printf '%s\n' "$!" > job.pid
    fi
    printf 'job_id=%s pid=%s\n' "$(basename "$PWD")" "$(cat job.pid)"
    exit 0
fi

write_status running
PYTHONPATH="$PWD/python-deps" python3 -B -u -m scripts.evaluate_ecosystem \
    --scenario configs/utility-playtest-scenario.json \
    --workers 1 --steps 24 --seeds 1490 --policies idle --output result.json
code=$?
if [ "$code" -eq 0 ]; then
    write_status succeeded
else
    write_status "failed:$code"
fi
exit "$code"
'@
$tdLf = [string][char]10
[IO.File]::WriteAllText($tdLauncher, ($tdRunner.Replace(([string][char]13 + $tdLf), $tdLf) + $tdLf), [Text.UTF8Encoding]::new($false))

$tdRemote = (@(ssh @tdSsh $tdVps 'mktemp -d /tmp/thien-dao-sim.XXXXXX') -join '').Trim()
if ($LASTEXITCODE -ne 0 -or $tdRemote -notmatch '^/tmp/thien-dao-sim\.[A-Za-z0-9]+$') { throw 'Tạo thư mục job thất bại' }
$tdDest = '{0}:{1}/' -f $tdVps, $tdRemote
scp @tdSsh $tdSource $tdDeps $tdLauncher $tdDest
if ($LASTEXITCODE -ne 0) { throw 'Upload gói thất bại' }
$tdSourceSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $tdSource).Hash.ToLowerInvariant()
$tdDepsSha = (Get-FileHash -Algorithm SHA256 -LiteralPath $tdDeps).Hash.ToLowerInvariant()
ssh @tdSsh $tdVps "cd '$tdRemote' && printf '%s\n' '$tdSourceSha  source.tar.gz' '$tdDepsSha  deps-linux-cp314.tar.gz' | sha256sum --check --status && tar -xzf source.tar.gz && tar -xzf deps-linux-cp314.tar.gz && sh ./run-smoke.sh submit"
if ($LASTEXITCODE -ne 0) { throw 'Chuẩn bị hoặc gửi job thất bại' }
$tdRemote
```

### 3. Kiểm tra và lấy kết quả

Lưu đường dẫn `$tdRemote` để nối lại từ phiên PowerShell khác. Trong phiên mới, đặt lại `$tdVps`, `$tdSsh`, `$tdRemote` và chọn thư mục local cho `$tdStage`. Khi trạng thái là `succeeded`, tải JSON về một đường dẫn riêng. Trạng thái `failed:<mã>` đi cùng lỗi trong `job.log`.

```powershell
ssh @tdSsh $tdVps "cat '$tdRemote/status.txt' && tail -n 30 '$tdRemote/job.log'"
$tdResult = Join-Path $tdStage 'result.json'
scp @tdSsh ('{0}:{1}/result.json' -f $tdVps, $tdRemote) $tdResult
```

Muốn thu transition, dùng launcher tương tự với `scripts.collect_transitions --train-seeds 2000 --validation-seeds 3000 --workers 1 --zip --output transitions` và giữ cùng `--scenario`. Sau khi job xong, tải `transitions.zip` và đối chiếu manifest. Thêm `--checkpoint` khi VPS đã có Torch CPU và checkpoint tin cậy. Đường hiện tại đã kiểm chứng **local → VPS → local**. Trao đổi file **Colab ↔ VPS** nằm ở chặng tiếp theo. [CLI thu transition](../../../scripts/collect_transitions.py)

## Chặng 2 — Giao diện Rust và nhận artifact từ Colab

**Đề xuất cấu trúc khi triển khai** — `services/simulation-dashboard/` chứa ứng dụng Axum, quản lý preset job và dashboard. Thư mục job trên đĩa lưu manifest, log và artifact. Các module Python tiếp tục là nơi chạy mô phỏng.

- [ ] Làm trang danh sách job và chi tiết job gồm preset, seed, trạng thái, log và file đầu ra. Dùng polling theo đoạn log có offset. Chạy Axum trên loopback VPS và đưa giao diện vào tailnet qua Serve. [Axum](https://docs.rs/axum/latest/axum/) · [Tailscale Serve](https://tailscale.com/docs/features/tailscale-serve)
- [ ] Nếu cần nút chạy job, hỗ trợ preset `collect_transitions` và `evaluate_ecosystem` với tham số có kiểu rõ ràng. Thiết lập queue một job hoạt động theo cấu hình VPS hiện tại. Mỗi job có `job_id`, commit, tham số, trạng thái, kết quả và danh sách artifact. Trùng `request_id` trả về cùng job. Làm smoke test submit, đọc log, job lỗi và tải artifact.
- [ ] Từ runtime Colab GPU, kết nối tailnet bằng node tạm thời. Dùng userspace networking khi runtime thiếu TUN. Lấy ZIP đã hoàn tất, xác minh checksum, giải nén vào vùng làm việc của Colab và gửi kết quả sau job bằng ID riêng. Kiểm đường trao đổi bằng file nhỏ trước khi dùng compute units cho một lượt train. [Khóa tạm thời](https://tailscale.com/docs/features/access-control/auth-keys) · [Userspace networking](https://tailscale.com/docs/concepts/userspace-networking) · [Runtime Colab](https://research.google.com/colaboratory/faq.html)

## Chặng 3 — Thử thu rollout từ xa khi có nhu cầu

- [ ] Đo một batch thu trọn rollout trước. VPS nhận checkpoint hoặc bản policy được đóng băng, các seed, số quyết định cần thu và ID phiên bản policy. VPS trả batch cùng phiên bản, observation, action, reward, mask, log probability và value. Lưu riêng dấu kết thúc, cắt theo thời gian và observation cuối để đối chiếu bootstrap của SB3. [Hành vi của VecEnv](https://stable-baselines3.readthedocs.io/en/master/guide/vec_envs.html#vecenv-api-vs-gym-api)
- [ ] Benchmark trong một lượt thí nghiệm riêng. Ghi thời gian core, suy luận, truyền artifact và thời gian cập nhật. Đối chiếu batch từ cùng seed và policy với bản chạy local. Batch trùng ID được trả lại cùng kết quả khi retry. Batch dở hoặc sai phiên bản policy được ghi trạng thái và loại khỏi lần cập nhật.
- [ ] Chọn đường rollout từ xa dựa trên thời gian end-to-end và kết quả sinh thái. Với VPS một vCPU hiện tại, ưu tiên job độc lập. Tăng worker hoặc chuyển một phần PPO sang VPS khi số đo ủng hộ. Có thể thử tối ưu tìm đường và truy vấn thực thể riêng, rồi so trace cùng seed trước khi dùng core tối ưu cho nghiên cứu.

## Kiểm thử trước khi giao job dài

| Tình huống | Kết quả cần xác nhận |
|---|---|
| Máy local mất kết nối lúc VPS đang mô phỏng | Có thể đọc lại trạng thái và log của cùng job sau khi kết nối lại. |
| Colab dừng trong lúc chép artifact | Bản hoàn chỉnh vẫn kiểm được checksum. File tải dang dở nằm ở tên tạm. |
| Hai lần gửi cùng yêu cầu job | Một lần thực thi và một `job_id`. |
| Seed kết thúc sớm hoặc hết 100 quyết định | Báo cáo phân biệt hai trường hợp, ghi đúng số tick và observation kết thúc. |
| HDD gần đầy hoặc job Python lỗi | Dashboard có lỗi và vị trí log rõ ràng. Job tiếp theo có đường dẫn đầu ra riêng. |

Với cấu hình hiện tại, thứ tự triển khai là **SSH smoke → job thu dữ liệu hoặc đánh giá → dashboard → trao đổi artifact với Colab**. Các phương pháp PPO, JEPA, Dreamer và các đối chứng tiếp tục theo [roadmap nghiên cứu](../../training-roadmap.md).
