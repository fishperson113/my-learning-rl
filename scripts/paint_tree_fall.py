"""Paint 16 one-shot fall poses for each existing tree silhouette and leaf state."""
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw


def ease(value):
    t = max(0.0, min(1.0, value))
    return t * t * (3 - 2 * t)


def fall_pose(sprite, frame, direction):
    if frame == 0:
        return sprite
    t = frame / 15
    drop = ease((t - .14) / .62)
    settle = math.sin(math.pi * ease((t - .76) / .24))
    lean = direction * (.48 * drop - .035 * math.sin(math.pi * min(1, t / .24)))
    height = 1 - .76 * drop + .035 * settle
    bounds = sprite.getbbox()
    foot = (bounds[3] - 1) if bounds else 52
    # Keep the root planted; the crown travels farther than the lower trunk.
    matrix = (1, lean / height, -lean * foot / height,
              0, 1 / height, foot * (1 - 1 / height))
    pose = sprite.transform(sprite.size, Image.Transform.AFFINE, matrix,
                            resample=Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(pose)
    if .23 < t < .95:
        for k in range(5):
            u = (t - .23 - k * .045) / .48
            if 0 < u < 1:
                x = round(30 + direction*(k*2 + 12*u) + 2*math.sin(u*6+k))
                y = round(foot - (1-u*u)*(12+k*2))
                draw.line((x,y,x+1,y),fill=(147+8*k,114+5*k,66,255))
    opacity = 1 - ease((t - .66) / .34)
    pose.putalpha(pose.getchannel("A").point(lambda a: round(a * opacity)))
    return pose


def main():
    folder = Path(__file__).resolve().parents[1] / "summer-scene/assets/art"
    trees = json.loads((folder/"manifest.json").read_text())["propVariants"]["tree"]
    clips = json.loads((folder/"world_entity_atlas.json").read_text())
    sheet = Image.new("RGBA",(16*64,4*len(trees)*64))
    with Image.open(folder/"world_entity_atlas.png") as atlas:
        columns = atlas.width // 64
        for variant, name in enumerate(trees):
            for stage,suffix in enumerate(("", "_browsed", "_wilting", "_dormant")):
                index = clips[name+suffix][0]
                x,y = index % columns * 64, index // columns * 64
                sprite = atlas.crop((x,y,x+64,y+64)).convert("RGBA")
                for frame in range(16):
                    pose = fall_pose(sprite,frame,1 if variant % 2 else -1)
                    sheet.paste(pose,(64*frame,64*(4*variant+stage)))
    sheet.save(folder/"tree_fall.png")


if __name__ == "__main__":
    main()
