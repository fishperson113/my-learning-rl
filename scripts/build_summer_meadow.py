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


if __name__ == "__main__":
    meadow(Path(__file__).resolve().parents[1] / "summer-scene/assets/art")
