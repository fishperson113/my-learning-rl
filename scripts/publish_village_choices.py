"""Publish matched simulations and score a one-decision stewardship rule."""

import json
from pathlib import Path
from statistics import median, quantiles

DOCS = Path(__file__).resolve().parents[1] / "docs"
CHOICES = {
    "idle": "Chờ",
    "supply": "Tiếp tế",
    "move": "Dời người",
    "adaptive": "Theo dấu ruộng và hàng",
}


def choose(start):
    """Preserve the most vulnerable resident with at most one legal intervention."""
    local = start["origin"]
    if not local["harvest"] and start["shelter"]["harvest"]:
        return "move"
    if local["incoming"]:
        return "idle"
    return "supply"


def interval(values):
    if not values:
        return "—"
    quartiles = (
        quantiles(values, n=4, method="inclusive") if len(values) > 1 else values * 3
    )
    return f"{median(values):g} [{quartiles[0]:g}–{quartiles[2]:g}]"


def main():
    report = [
        "# Làng thiếu lương · đối chứng từ cùng một thế giới",
        "",
        "Mục tiêu chính là giữ người phàm có độ no thấp nhất trong phạm vi ba ô lúc bắt đầu. Theo dõi cùng ID kể cả sau khi thức tỉnh. Mục tiêu thứ hai là giữ công trình làng gốc hoạt động. Tồn kho và số người sống quanh làng là hai số đo riêng.",
        "",
        "Chỉ chọn làng có kho ≤4, có hàng đang về và có ruộng thu được ≥6. Từ cùng một trạng thái, giữ nguyên ruộng hoặc rút dưỡng chất cả tầng mặt và tầng dưới trong vùng 9×9 quanh ruộng. Mỗi nhánh nhận cùng trạng thái bộ sinh số ngẫu nhiên. Tiếp tế lấy thực phẩm thật của vùng nguồn. Dời người chọn một điểm định cư khác cách trên mười ô. Dùng quyền một lần rồi rút tay. Tổng linh khí được kiểm tra sau từng lượt. Đây là cú sốc đất có kiểm soát, chưa mô phỏng một con đường bị chặn.",
        "",
        "Quy tắc theo hoàn cảnh chọn dời người khi ruộng cạn và vùng đến còn đất thu được. Khi ruộng còn thu được và lương đang trên đường, chọn chờ. Kết quả quy tắc lấy từ nhánh tương ứng vì sau quyết định đầu tiên mọi nhánh đều rút tay. Nhánh tiếp tế của quy tắc khi thiếu chuyến hàng chưa được kiểm tra bằng nhóm seed này.",
    ]
    dataset = []
    for file, group in [
        ("village-choice-pairs.json", "Nhóm xây quy tắc"),
        ("village-choice-holdout.json", "Nhóm kiểm tra độc lập"),
    ]:
        rows = json.loads((DOCS / file).read_text(encoding="utf-8"))
        matched = [r for r in rows if "cases" in r]
        dataset.extend(matched)
        report.extend(
            [
                "",
                f"## {group}",
                "",
                f"Đủ điều kiện {len(matched)}/{len(rows)} seed. "
                + ", ".join(str(r["seed"]) for r in matched)
                + ".",
                "",
                "| Đất | Cách xử lý | Người mục tiêu sống | Làng gốc hoạt động | Tổng người nhóm đầu còn sống | Tổng phí khí | Lượt tới bữa ghi nhận, trung vị [Q1–Q3] |",
                "|---|---|---:|---:|---:|---:|---|",
            ]
        )
        for case, label in [("delivery_delay", "Còn màu"), ("depleted_soil", "Cạn")]:
            for strategy, name in CHOICES.items():
                branches = []
                for r in matched:
                    options = r["cases"][case]
                    key = (
                        choose(options["idle"]["observations"][0])
                        if strategy == "adaptive"
                        else strategy
                    )
                    branches.append(options[key])
                ends = [b["observations"][-1] for b in branches]
                report.append(
                    f"| {label} | {name} | {sum(e['tracked_alive'] for e in ends)}/{len(ends)} | {sum(e['origin']['functioning'] for e in ends)}/{len(ends)} | {sum(e['alive'] for e in ends)} | {sum((b['action'] or {}).get('fee', 0) for b in branches)} | {interval([b['first_meal'] for b in branches if b['first_meal'] is not None])} |"
                )
        report.append(
            f"\nTheo dõi tối đa {max(b['observations'][-1]['dt'] for r in matched for b in r['cases']['delivery_delay'].values())} lượt sau quyết định."
            if matched
            else ""
        )
        if group.startswith("Nhóm kiểm tra") and matched:
            from collections import Counter

            report.extend(
                ["", "### Cùng mốc 100 lượt và nguyên nhân mất người đến lượt 220", ""]
            )
            for case, label in [
                ("delivery_delay", "Còn màu"),
                ("depleted_soil", "Cạn"),
            ]:
                for key, name in list(CHOICES.items())[:3]:
                    branches = [r["cases"][case][key] for r in matched]
                    mids = [
                        o for b in branches for o in b["observations"] if o["dt"] == 100
                    ]
                    if not mids:
                        continue
                    causes = Counter(
                        b["tracked_death"]["cause"]
                        for b in branches
                        if b.get("tracked_death")
                    )
                    report.append(
                        f"- {label}, {name.lower()}. Ở lượt 100 người mục tiêu còn sống {sum(o['tracked_alive'] for o in mids)}/{len(mids)}. Đến cuối kỳ, nguyên nhân chết của người này theo sự kiện core: {dict(causes)}."
                    )
            report.extend(
                [
                    "",
                    "Với mục tiêu dài hạn, đọc thêm số dân đang sống quanh cả hai điểm trong bảng theo thời gian. Một người có tuổi thọ hữu hạn. Mục tiêu giữ nguyên cá nhân tới cuối kỳ và mục tiêu giữ cộng đồng dẫn tới hai cách đánh giá khác nhau.",
                ]
            )
    report.extend(
        [
            "",
            "## Đọc kết quả trong replay",
            "",
            "Seed 3703 trên đất cạn cho thấy đánh đổi rõ. Tiếp tế cho nhóm ăn ở lượt 2, đến lượt 100 làng ngừng hoạt động và mất cả ba người. Dời người cho bữa đầu ở lượt 1 và cả ba còn sống. Chờ cho bữa đầu ghi nhận ở lượt 31 nhưng cũng giữ được cả ba. Đây là kết quả của từng nhánh, chưa xác định được một bữa ăn gây ra kết cục dài hạn.",
            "",
            "Mở [Làng thiếu lương](village-choice-lab.html), chọn mục tiêu giữ làng hoặc giữ người, chọn quyền năng và dự đoán. Xem lại cùng seed ở hai chế độ dấu hiệu. Khi thử với người mới, đổi thứ tự hai chế độ giữa người tham gia, dùng seed riêng cho mỗi lượt và đo độ chính xác cùng thời gian phản hồi. Dữ liệu trong bảng là mô phỏng. Chưa đo khả năng đọc nguyên nhân trên người chơi thật.",
        ]
    )
    monitor_rows = json.loads(
        (DOCS / "village-choice-monitor.json").read_text(encoding="utf-8")
    )
    by_seed = {r["seed"]: r for r in dataset}
    report.extend(
        [
            "",
            "## Thử điều phối nhiều lần",
            "",
            "Ở bốn seed kiểm tra, cứ mười lượt trong 41 lượt đầu, Thiên Đạo kiểm tra lại hai địa điểm. Chỉ dời thêm người thuộc nhóm ban đầu nếu kho ≤4, ruộng gốc chưa thu được, vùng đến còn thu được ≥6 và người đó vẫn ở gần làng. Tối đa ba lần thành công. Sau đó rút tay đến lượt 220.",
            "",
            "| Đất | Seed | Số lần dời | Phí khí | Nhóm sống lượt 100, dời một / theo dõi | Dân ở vùng đến lượt 220, dời một / theo dõi |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for r in monitor_rows:
        if "cases" not in r:
            continue
        reference = by_seed[r["seed"]]
        assert (r["tick"], r["cohort"], r["origin"], r["shelter"]) == (
            reference["tick"],
            reference["cohort"],
            reference["origin"],
            reference["shelter"],
        )
        for case, values in r["cases"].items():
            branch = values["monitor"]
            single = reference["cases"][case]["move"]
            assert branch["observations"][0] == single["observations"][0]
            reference["cases"][case]["monitor"] = branch
            mid = [
                next(o["alive"] for o in b["observations"] if o["dt"] == 100)
                for b in (single, branch)
            ]
            dest = [
                b["observations"][-1]["shelter"]["residents"] for b in (single, branch)
            ]
            soil = "Cạn" if case == "depleted_soil" else "Còn màu"
            report.append(
                f"| {soil} | {r['seed']} | {len(branch['uses'])} | {sum(u['fee'] for u in branch['uses'])} | {mid[0]} / {mid[1]} | {dest[0]} / {dest[1]} |"
            )
    report.extend(
        [
            "",
            "## Tái lập",
            "",
            "Từ thư mục dự án, chạy lần lượt trong môi trường Python của simulation.",
            "",
            "```sh",
            "python -m scripts.audit_village_choices --seeds 3701 3702 3703 3704 3711 3712 3713 3714 --output docs/village-choice-pairs.json",
            "python -m scripts.audit_village_choices --seeds 3721 3722 3723 3724 --horizon 220 --output docs/village-choice-holdout.json",
            "python -m scripts.audit_village_choices --seeds 3721 3722 3723 3724 --horizon 220 --choices monitor --output docs/village-choice-monitor.json",
            "python -m scripts.publish_village_choices",
            "```",
            "",
            "Kết quả chỉ áp dụng cho làng đáp ứng điều kiện chọn mẫu và có vùng đến khả dụng. Bữa ăn được tính từ các sự kiện kho, hái, ăn tại ruộng hoặc ăn hàng đang chở. Lần tự lấy lương gồm cả thu lương cho làng và ăn ở ruộng gần làng. Kho bằng 0 vẫn có thể có người đã ăn. Một chuyến hàng mới rời nguồn cũng có thể chưa giao được.",
        ]
    )
    (DOCS / "village-choice-trials.md").write_text(
        "\n".join(report) + "\n", encoding="utf-8"
    )
    (DOCS / "village-choice-data.js").write_text(
        "const villageTrials=" + json.dumps(dataset, separators=(",", ":")) + ";\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
