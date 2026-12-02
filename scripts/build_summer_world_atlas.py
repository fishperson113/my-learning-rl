"""Pack replay entity clips into contiguous 64 px runs for one instanced draw."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 64
COLUMNS = 32


def build(output, art):
    clips = {}
    tiles = []
    shadow = Image.new("RGBA", (SIZE, SIZE))
    ImageDraw.Draw(shadow).ellipse((24, 48, 40, 55), fill=(23, 39, 27, 85))

    def pack(name, atlas, columns, frames, fps):
        if len(tiles) % COLUMNS + len(frames) > COLUMNS:
            tiles.extend([None] * (COLUMNS - len(tiles) % COLUMNS))
        clips[name] = [len(tiles), len(frames), fps]
        for index in frames:
            x = index % columns * SIZE
            y = index // columns * SIZE
            pose = atlas.crop((x, y, x + SIZE, y + SIZE)).convert("RGBA")
            tiles.append(Image.alpha_composite(shadow, pose))

    motion = art["ambientMotion"]
    ambient = Image.open(output / motion["file"])
    for key, row in motion["rows"].items():
        frames = range(row * 8, row * 8 + 8)
        pack(key, ambient, 8, frames, motion["fleeFps"] if "_flee_" in key else motion["fps"])
    for variants in art["propVariants"].values():
        for name in variants:
            if name not in clips:
                pack(name, Image.open(output / (name + ".png")), 1, [0], 0)
    for name, actor in art["characters"].items():
        atlas = Image.open(output / actor["file"])
        for clip, spec in actor["clips"].items():
            for direction, frames in spec["directions"].items():
                key = f"{name}_{clip}_{direction}"
                if key not in clips:
                    pack(key, atlas, actor["columns"], frames, spec["fps"])
    if "meditation" in art:
        med = art["meditation"]
        with Image.open(output / med["file"]) as sheet:
            for name,(start,count,fps) in med["clips"].items():
                pack(name,sheet,med["columns"],range(start,start+count),fps)
    atlas = Image.new("RGBA", (COLUMNS * SIZE, ((len(tiles) + COLUMNS - 1) // COLUMNS) * SIZE))
    for index, tile in enumerate(tiles):
        if tile:
            atlas.paste(tile, (SIZE * (index % COLUMNS), SIZE * (index // COLUMNS)))
    atlas.save(output / "world_entity_atlas.png")
    (output / "world_entity_atlas.json").write_text(json.dumps(clips,indent=2)+"\n")


if __name__ == "__main__":
    target = Path(__file__).resolve().parents[1] / "summer-scene/assets/art"
    build(target, json.loads((target / "manifest.json").read_text()))
