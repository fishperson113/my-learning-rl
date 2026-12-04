"""Eight-frame side poses for villagers, drawn from their own clothes and carried goods."""

from pathlib import Path
from math import cos, radians, sin
from PIL import Image, ImageDraw

# Key poses hold the backswing, snap into contact, then ease back to standing.
SWING = (-46, -82, -102, -85, -12, 42, 34, -28)
BEND = (0, 0, -1, -1, 3, 9, 7, 2)
SCOOP = (0, 3, 8, 13, 13, 8, 4, 0)
ITEMS = ("wood", "stone", "food")


def strip(body, action, goods):
    result = Image.new("RGBA", (512, 64))
    tool = action in ("chop", "mine", "hammer")
    carrying = action.startswith("carry_")
    unloading = action.startswith("unload_")
    lifting = action.startswith("lift_")
    for f in range(8):
        cel = Image.new("RGBA", (64, 64))
        if tool:
            bend = BEND[f]
        elif action == "meal":
            bend = (1, 2, 3, 2, 1, 0, 1, 1)[f]
        elif carrying:
            bend = (2, 1, 1, 2, 3, 2, 1, 2)[f]
        else:
            bend = SCOOP[f]
        # Bend above the knee; both boots keep their original ground contact.
        source = body[f % len(body)]
        for y in range(64):
            weight = min(1, max(0, (51 - y) / 30))
            x = round(weight * bend * 0.78)
            dy = round(weight * bend)
            cel.alpha_composite(source.crop((0, y, 64, y + 1)), (x, y + dy))
        d = ImageDraw.Draw(cel)
        shoulder = (33 + round(0.49 * bend), 33 + round(0.58 * bend))
        if tool:
            angle = radians(SWING[f] + (-12 if action == "mine" else 0))
            grip = (36 + round(0.49 * bend), 32 + round(0.55 * bend))
            dx, dy = cos(angle), sin(angle)

            def along(length, width=0):
                return (
                    round(grip[0] + length * dx - width * dy),
                    round(grip[1] + length * dy + width * dx),
                )

            d.line((along(-5), along(19)), fill="#493c33", width=4)
            d.line((along(-4), along(18)), fill="#bc8954", width=2)
            shape = {
                "chop": [(15, -3), (20, -4), (23, 4), (20, 8), (14, 6)],
                "mine": [(16, -7), (20, -11), (19, -3), (21, 4), (19, 10), (16, 4)],
                "hammer": [(15, -5), (22, -5), (22, 5), (15, 5)],
            }[action]
            d.polygon(
                [along(a, b) for a, b in shape], fill="#839893", outline="#394c4a"
            )
            d.line([along(*p) for p in shape[1:4]], fill="#e0debb", width=2)
            hand = grip
        elif carrying or unloading or lifting:
            item = action.split("_")[1]
            lower = (0, 0, 2, 5, 9, 13, 15, 15)[f] if unloading else 0
            if lifting:
                lower = (15, 15, 14, 10, 6, 3, 0, 0)[f]
            hand = (40 + lower // 3, 34 + lower + (f % 4 == 0))
            icon = goods[ITEMS.index(item)]
            if not unloading or f < 7:
                cel.alpha_composite(icon, (hand[0] - 9, hand[1] - 13))
        elif action == "meal":
            hand = [
                (40, 39),
                (41, 37),
                (42, 34),
                (40, 30),
                (38, 27),
                (38, 27),
                (39, 31),
                (40, 36),
            ][f]
            d.ellipse(
                (hand[0] - 2, hand[1] - 4, hand[0] + 3, hand[1]),
                fill="#e3c58d",
                outline="#856843",
            )
        else:
            hand = (39 + round(bend * 0.65), 32 + round(bend * 1.27))
            if action == "field_meal" and f >= 5:
                hand = ((44, 45), (41, 37), (38, 29))[f - 5]
            if action == "field_meal" and f in (4, 5, 6):
                d.polygon(
                    [
                        (hand[0] - 1, hand[1]),
                        (hand[0] + 3, hand[1] - 7),
                        (hand[0] + 5, hand[1] - 5),
                        (hand[0] + 2, hand[1]),
                    ],
                    fill="#98ad64",
                )
        elbow = ((shoulder[0] + hand[0]) // 2 - 2, max(shoulder[1], hand[1]) + 1)
        d.line([shoulder, elbow, hand], fill="#514539", width=5)
        d.line([shoulder, elbow], fill="#a78e68", width=3)
        d.rectangle(
            (hand[0] - 1, hand[1] - 1, hand[0] + 1, hand[1] + 1), fill="#e4b488"
        )
        result.paste(cel, (64 * f, 0))
    return result


def pack_villagers(output, art, pack):
    goods_path = output / "settlement_goods.png"
    if not goods_path.exists():
        goods_path = (
            Path(__file__).resolve().parents[1]
            / "summer-scene/assets/art/settlement_goods.png"
        )
    goods_sheet = Image.open(goods_path).convert("RGBA")
    goods = [
        goods_sheet.crop((16 * i, 0, 16 * i + 16, 16)).resize(
            (19, 19), Image.Resampling.NEAREST
        )
        for i in range(3)
    ]
    for name in art["actorVariants"]["mortal"]:
        spec = art["characters"][name]
        sheet = Image.open(output / spec["file"]).convert("RGBA")

        def poses(clip):
            frames = spec["clips"][clip]["directions"]["east"]
            return [
                sheet.crop(
                    (
                        i % spec["columns"] * 64,
                        i // spec["columns"] * 64,
                        i % spec["columns"] * 64 + 64,
                        i // spec["columns"] * 64 + 64,
                    )
                )
                for i in frames
            ]

        for job in (
            "chop",
            "mine",
            "hammer",
            "gather",
            "field_meal",
            "meal",
            *("carry_" + i for i in ITEMS),
            *("unload_" + i for i in ITEMS),
            *("lift_" + i for i in ITEMS),
        ):
            cel = strip(
                poses("walk" if job.startswith("carry_") else "idle"), job, goods
            )
            pack(name + "_" + job + "_east", cel, 8, range(8), 12)
            west = Image.new("RGBA", cel.size)
            for i in range(8):
                west.paste(
                    cel.crop((i * 64, 0, i * 64 + 64, 64)).transpose(
                        Image.Transpose.FLIP_LEFT_RIGHT
                    ),
                    (i * 64, 0),
                )
            pack(name + "_" + job + "_west", west, 8, range(8), 12)
            if job.startswith("carry_"):
                hold = job.replace("carry_", "hold_")
                pack(f"{name}_{hold}_east", cel, 8, [0], 0)
                pack(f"{name}_{hold}_west", west, 8, [0], 0)
