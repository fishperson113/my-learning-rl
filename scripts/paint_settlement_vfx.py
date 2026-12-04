"""Pixel cels for physical settlement work. Each row shares the ground pivot (32, 52)."""

import math
from PIL import Image, ImageDraw

ROWS = (
    "fell_timber",
    "quarry_stone",
    "eat_field",
    "deliver_wood",
    "deliver_stone",
    "deliver_food",
    "finish_foundation",
)


def paint_work(atlas, effects):
    start_row = atlas.height // 64
    sheet = Image.new("RGBA", (atlas.width, atlas.height + len(ROWS) * 64))
    sheet.paste(atlas)
    for row, key in enumerate(ROWS, start_row):
        for frame in range(8):
            cel = Image.new("RGBA", (64, 64))
            pen = ImageDraw.Draw(cel)
            t = frame / 7
            if key.startswith("deliver_"):
                # Luggage slips off the shoulder, compresses at contact, then settles.
                x = round(17 + 21 * (1 - (1 - min(t / 0.63, 1)) ** 2))
                y = round(
                    39
                    + 10 * min(t / 0.63, 1)
                    - 12 * math.sin(math.pi * min(t / 0.63, 1))
                )
                squash = 2 if frame == 5 else 0
                if key == "deliver_wood":
                    for dx, dy in ((-3, 0), (1, -3)):
                        pen.line(
                            (x - 5 + dx, y + dy, x + 4 + dx, y - 3 + dy),
                            fill="#543b33",
                            width=5,
                        )
                        pen.line(
                            (x - 4 + dx, y - 1 + dy, x + 4 + dx, y - 4 + dy),
                            fill="#bb8458",
                            width=2,
                        )
                        pen.rectangle(
                            (x + 3 + dx, y - 5 + dy, x + 5 + dx, y - 3 + dy),
                            fill="#edd098",
                        )
                elif key == "deliver_stone":
                    pen.polygon(
                        [
                            (x - 6, y),
                            (x - 4, y - 5 + squash),
                            (x + 1, y - 7 + squash),
                            (x + 6, y - 3),
                            (x + 4, y + 1),
                        ],
                        fill="#647574",
                        outline="#394c4a",
                    )
                    pen.line(
                        (x - 3, y - 4 + squash, x + 1, y - 6 + squash),
                        fill="#ced1b6",
                        width=2,
                    )
                else:
                    pen.ellipse(
                        (x - 5 - squash, y - 9 + squash, x + 5 + squash, y + 1),
                        fill="#b88a51",
                        outline="#624832",
                        width=2,
                    )
                    pen.line(
                        (x - 3, y - 7 + squash, x + 2, y - 8 + squash),
                        fill="#f3d18b",
                        width=2,
                    )
                if frame >= 5:
                    for side in (-1, 1):
                        px = x + side * (5 + 3 * (frame - 5))
                        pen.line((px, 50, px + side * 3, 49), fill="#d6b588", width=2)
            else:
                timber = key == "fell_timber"
                leaves = key == "eat_field"
                building = key == "finish_foundation"
                palette = (
                    ("#986640", "#f0bc78")
                    if timber
                    else ("#779447", "#cbd782")
                    if leaves
                    else ("#978471", "#e2cb9a")
                    if building
                    else ("#70837f", "#e1dfa9")
                )
                for i, (dx, dy) in enumerate(
                    ((-19, 16), (-12, 24), (-7, 12), (10, 21), (14, 14), (22, 10))
                ):
                    origin = 32 + (8 if dx > 0 else -8) if building else 32
                    x = round(
                        origin + dx * (1 - (1 - t) ** 2) * (0.60 if leaves else 1)
                    )
                    y = round(
                        (49 if building else 45) - dy * 3.4 * t * (1 - t) + 4 * t * t
                    )
                    if frame == 7 and i % 2 == 0:
                        continue
                    w = max(1, (5 if building else 4) - int(3 * t))
                    if timber or leaves:
                        pen.polygon(
                            [
                                (x - w, y + 1),
                                (x, y - 2),
                                (x + w, y - 2),
                                (x + 1, y + 1),
                            ],
                            fill=palette[0],
                        )
                        pen.line((x, y - 1, x + w, y - 2), fill=palette[1])
                    else:
                        pen.rectangle((x - w, y - 2, x + w, y + 1), fill=palette[0])
                        pen.line(
                            (x - w + 1, y - 2, x + 1, y - 3), fill=palette[1], width=2
                        )
                if key == "quarry_stone" and frame in (1, 2):
                    pen.line((27, 44, 36, 36), fill="#fff1b5", width=2)
                    pen.line((32, 36, 32, 44), fill="#fff1b5")
            if frame >= 6:
                cel.putalpha(cel.getchannel("A").point(lambda a: a * (8 - frame) // 3))
            sheet.paste(cel, (frame * 64, row * 64))
        effects[key] = dict(
            frames=list(range(row * 8, (row + 1) * 8)),
            fps=11 if key.startswith("deliver") or key == "finish_foundation" else 15,
            loop=False,
        )
    return sheet
