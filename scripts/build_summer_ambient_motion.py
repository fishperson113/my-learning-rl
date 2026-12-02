"""Bake wind and breathing accents into pixel poses while holding the foot pivot."""
import json
from pathlib import Path

from PIL import Image

SIZE = 64
FACINGS = ("south", "west", "east", "north")


def bend(image, lean, rise):
    # Remap rows around the planted base. This preserves hard edges and holds the feet.
    result = Image.new("RGBA", image.size)
    top = image.getbbox()[1]
    height = max(1, 49 - top)
    for y in range(SIZE):
        weight = min(1., max(0., (49-y)/height))
        source_y = max(0, min(63, y + round(rise*weight)))
        strip = image.crop((0, source_y, SIZE, source_y+1))
        result.paste(strip, (round(lean*weight**1.5), y))
    return result


def build(output, manifest):
    rows = {}
    strips = []

    def add(key, poses):
        rows[key] = len(strips)
        strips.append(poses)

    for key in manifest["propVariants"]["tree"]:
        tree = Image.open(output / f"{key}.png").convert("RGBA")
        amplitude = 1.5 if "bamboo" in key else 1.
        add(key, [bend(tree, x*amplitude, y) for x,y in
                  [(0,0),(1,0),(3,1),(3,1),(2,0),(-1,0),(0,0),(0,0)]])
    for key, actor in manifest["characters"].items():
        atlas = Image.open(output / actor["file"]).convert("RGBA")
        for facing in FACINGS:
            frames = actor["clips"]["idle"]["directions"][facing]
            poses = []
            for index, lift in [(0,0),(0,0),(1,1),(1,1),(1,2),(1,1),(0,0),(0,0)]:
                frame = frames[index % len(frames)]
                x, y = frame % actor["columns"] * SIZE, frame // actor["columns"] * SIZE
                pose = atlas.crop((x,y,x+SIZE,y+SIZE))
                poses.append(bend(pose, -1 if lift == 2 else 0, lift))
            add(key + "_" + facing, poses)
            stride = actor["clips"]["flee"]["directions"][facing]
            poses = []
            for count, height in enumerate((62,62,65,67,64,62,65,64)):
                frame = stride[count * len(stride) // 8]
                x, y = frame % actor["columns"] * SIZE, frame // actor["columns"] * SIZE
                pose = atlas.crop((x,y,x+SIZE,y+SIZE)).resize((64,height), Image.Resampling.NEAREST)
                planted = Image.new("RGBA",(64,64))
                planted.paste(pose,(0,52-round(52*height/64)))
                poses.append(planted)
            add(key + "_flee_" + facing, poses)
    sheet = Image.new("RGBA", (8*SIZE,len(strips)*SIZE))
    for row, poses in enumerate(strips):
        for col, pose in enumerate(poses):
            sheet.paste(pose,(col*SIZE,row*SIZE))
    sheet.save(output / "ambient_motion.png")
    return dict(file="ambient_motion.png", columns=8, fps=8, fleeFps=12, rows=rows,
                frameSize=[SIZE,SIZE], pivot=[32,52], loop=True)


if __name__ == "__main__":
    output = Path(__file__).resolve().parents[1] / "summer-scene/assets/art"
    path = output / "manifest.json"
    manifest = json.loads(path.read_text())
    manifest["ambientMotion"] = build(output, manifest)
    path.write_text(json.dumps(manifest,indent=2)+"\n")
