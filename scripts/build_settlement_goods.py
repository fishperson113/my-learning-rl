from pathlib import Path
from PIL import Image, ImageDraw

atlas = Image.new("RGBA", (144, 16))
for i in range(9):
    img = Image.new("RGBA", (16, 16))
    d = ImageDraw.Draw(img)
    if i == 0:
        for x, y in [(2, 8), (5, 10), (4, 6)]:
            d.polygon(
                [(x, y), (x + 6, y - 3), (x + 9, y - 1), (x + 3, y + 3)],
                fill="#805738",
                outline="#4e4533",
            )
            d.ellipse((x, y, x + 3, y + 3), fill="#d29d63")
    elif i == 1:
        for x, y in [(1, 7), (7, 9), (5, 5)]:
            d.polygon(
                [
                    (x, y + 3),
                    (x + 1, y),
                    (x + 5, y - 1),
                    (x + 7, y + 2),
                    (x + 5, y + 4),
                ],
                fill="#808d85",
                outline="#485954",
            )
            d.line((x + 2, y, x + 5, y - 1), fill="#bec0a7")
    elif i == 2:
        d.ellipse((3, 5, 13, 14), fill="#b99053", outline="#674f3d")
        d.line((5, 5, 11, 5), fill="#ead393", width=2)
    elif i == 3:
        d.polygon([(0, 12), (8, 8), (15, 11), (7, 15)], fill="#897458")
        for x, y in [(2, 11), (7, 13), (13, 10)]:
            d.line((x, y, x, y - 8), fill="#815738", width=2)
        d.line((2, 4, 7, 6, 13, 3), fill="#d6ac71", width=2)
        d.line((3, 10, 12, 5), fill="#b58858")
    elif i == 4:
        d.ellipse((1, 5, 14, 13), fill="#879184", outline="#4e5a51")
        d.ellipse((3, 5, 12, 9), fill="#354942")
        d.line((3, 8, 3, 2, 12, 2, 12, 9), fill="#946e49", width=2)
    elif i == 5:
        d.line((1, 8, 14, 5), fill="#a98354", width=2)
        for x in (2, 8, 13):
            d.line((x, 5, x, 12 - x // 4), fill="#776348", width=2)
    elif i == 6:
        d.rectangle((6, 6, 10, 13), fill="#848c7f")
        d.rectangle((5, 4, 11, 7), fill="#e1b86f")
        d.polygon([(3, 4), (8, 0), (13, 4)], fill="#5d665c")
        d.line((4, 13, 12, 13), fill="#525f58", width=2)
    elif i == 7:
        for y in (6, 9, 12):
            d.line((1, y, 13, y - 3), fill="#8a6b46")
            d.line((3, y - 1, 9, y - 3), fill="#92a45c")
    else:
        d.polygon(
            [(2, 12), (4, 5), (10, 3), (14, 8), (12, 12)],
            fill="#6e7774",
            outline="#48514d",
        )
        d.line((4, 6, 10, 4), fill="#b8b1a0")
    atlas.paste(img, (16 * i, 0))
atlas.save(
    Path(__file__).resolve().parents[1] / "summer-scene/assets/art/settlement_goods.png"
)
