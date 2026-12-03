"""Paint a repeating olive meadow in the palette of the village concept."""
import random
from pathlib import Path

from PIL import Image, ImageDraw


def meadow(output):
    rng = random.Random(704)
    size = 256
    palette = ["#71864c", "#7d9050", "#899951", "#949f57", "#a0a65e"]

    def field(count):
        seed = Image.new("L", (count, count))
        seed.putdata([rng.randrange(256) for _ in range(count * count)])
        tiled = Image.new("L", (count * 3, count * 3))
        for i in range(3):
            for j in range(3):
                tiled.paste(seed, (count * i, count * j))
        return tiled.resize((size * 3, size * 3), Image.Resampling.BICUBIC).crop(
            (size, size, size * 2, size * 2))

    broad, fine = field(6), field(27)
    patch = Image.blend(broad, fine, 0.28)
    canvas = Image.new("RGB", (size, size))
    brush = ImageDraw.Draw(canvas)
    for y in range(size):
        for x in range(size):
            tone = patch.getpixel((x, y))
            brush.point((x, y), palette[sum(tone > cut for cut in (72, 110, 149, 185))])

    for _ in range(340):
        cx, cy = rng.randrange(size), rng.randrange(size)
        for _ in range(rng.randint(2, 8)):
            x, y = (cx + rng.randrange(-7, 8)) % size, (cy + rng.randrange(-4, 5)) % size
            h = rng.choice((2, 3, 3, 4))
            dark, light = ("#687c44", "#a6ae60") if patch.getpixel((x, y)) < 140 else ("#819046", "#bac072")
            # Repeat only along crossed edges so blades wrap seamlessly.
            for dx in ([0, size] if x < 3 else [0, -size] if x >= size-3 else [0]):
                for dy in ([0, size] if y < h else [0]):
                    px, py = x + dx, y + dy
                    brush.line((px-2, py-1, px, py), dark)
                    brush.line((px, py, px+1, py-h+1), dark)
                    brush.line((px-1, py-1, px-2, py-h), light)
    canvas.save(output / "meadow_ground.png")


def ground_flora(output):
    """Three habitat families, each with four pixel silhouettes in a 16px atlas."""
    atlas = Image.new("RGBA", (64, 48))
    for family in range(3):
        for variant in range(4):
            rng = random.Random(51 + family * 12 + variant)
            tile = Image.new("RGBA", (16, 16))
            d = ImageDraw.Draw(tile)
            d.ellipse((2, 10, 14, 13), fill=(59, 70, 45, 85))
            if family == 0:  # Meadow tussocks and small seed heads.
                for x in range(3, 14, 2):
                    y = rng.randrange(4, 10)
                    tip = x + rng.choice((-2, 1, 2))
                    d.line((8, 12, tip, y), fill="#677943", width=2)
                    d.line((7, 11, tip, y), fill="#a5af63")
                    if variant % 2 and x % 4 == 3:
                        d.point((tip, y-1), fill="#d1c587")
            elif family == 1:  # Fern fronds, shaded against the forest floor.
                for x, y in [(1, 7), (4, 5), (8, 2), (12, 5), (14, 8)]:
                    y += rng.randrange(-1, 2)
                    d.line((8, 12, x, y), fill="#546d47")
                    for n in (1, 2, 3):
                        fx, fy = round(8+(x-8)*n/4), round(12+(y-12)*n/4)
                        d.line((fx-2,fy-2,fx,fy,fx+2,fy-1), fill="#819852")
            else:  # Low rounded shrubs with broken, sunlit crowns.
                for x in (4, 10, 7):
                    y = rng.randrange(4, 8)
                    d.ellipse((x-3,y-2,x+3,y+4), fill="#596f41")
                    d.ellipse((x-3,y-2,x+2,y+1), fill="#879949")
                    d.line((x-2,y-2,x,y-2), fill="#abb166")
            atlas.paste(tile, (variant*16, family*16))
    atlas.save(output / "ground_flora.png")


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[1] / "summer-scene/assets/art"
    meadow(output)
    ground_flora(output)
