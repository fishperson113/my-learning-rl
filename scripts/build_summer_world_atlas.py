"""Pack replay entity clips into contiguous 64 px runs for one instanced draw."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 64
COLUMNS = 32


def browsed_tree(name, original, dormant):
    """Rebuild the exposed crown at the original tree's size and foot pivot."""
    pose = Image.new("RGBA", (SIZE, SIZE))
    draw = ImageDraw.Draw(pose)
    left, top, right, bottom = original.getbbox()
    width, height = right-left, bottom-top
    dark, light = "#594b38", "#9a815b"
    def point(x, y):
        return left + round(x * (width-1)), top + round(y * (height-1))

    tips = []
    if name == "tree_bamboo":
        for root, tip, h in ((.34,.15,.26), (.44,.40,.10), (.55,.58,.04), (.63,.85,.22)):
            draw.line([point(root, 1), point(tip, h)], fill=dark, width=2)
            for i in (1, 2, 3):
                x, y = root + (tip-root)*i/4, 1-(1-h)*i/4
                draw.line([point(x,y), point(x+.035,y)],fill=light)
            tips.append((tip,h))
    else:
        trunk = [point(.49,.97), point(.52,.65), point(.47,.44), point(.53,.18)]
        draw.line(trunk, fill=dark, width=3)
        draw.line([point(.51,.94),point(.55,.64),point(.50,.44)], fill=light)
        branches = [((.51,.66),(.32,.47),(.10,.37),(.04,.25)),
                    ((.48,.51),(.37,.29),(.24,.22),(.20,.13)),
                    ((.50,.34),(.50,.19),(.59,.12),(.60,.03)),
                    ((.50,.54),(.64,.36),(.79,.29),(.86,.17)),
                    ((.51,.66),(.71,.49),(.87,.47),(.96,.36))]
        for start, elbow, fork, tip in branches:
            draw.line([point(*start),point(*elbow),point(*fork)], fill=dark, width=2)
            draw.line([point(*fork),point(*tip)], fill=light)
            draw.line([point(*fork),point(fork[0]-.04,fork[1]-.10)], fill=dark)
            tips.append(tip)
        draw.line([point(.38,.99),point(.50,.93),point(.60,.99)],fill=dark,width=2)
    if not dormant:
        # Sample the approved tree's own leaves, including pink blossom and bamboo.
        leaves = Image.new("L", (SIZE, SIZE))
        clusters = ImageDraw.Draw(leaves)
        for x, y in tips:
            cx, cy = point(x, y+.07)
            rx, ry = max(3, round(width*.16)), max(3, round(height*.14))
            clusters.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=255)
        pose.paste(original,(0,0),Image.composite(original.getchannel("A"), Image.new("L",pose.size),leaves))
    return pose


def remains_pose(source, decaying, output, art):
    """Draw grounded silhouettes around the same foot pivot as living sprites."""
    pose = Image.new("RGBA", (SIZE, SIZE))
    draw = ImageDraw.Draw(pose)
    if source == "tree":
        bark, light, ring = ("#55533b", "#777149", "#a89568") if decaying else (
            "#594332", "#876646", "#cba571")
        draw.line([(34, 45), (38, 37), (43, 35)], fill=bark, width=3)
        draw.polygon([(12, 46), (42, 39), (50, 40), (51, 48), (21, 55), (13, 53)], fill=bark)
        draw.polygon([(13, 46), (43, 39), (49, 40), (19, 49)], fill=light)
        draw.line([(22, 51), (37, 47), (45, 46)], fill=light)
        draw.ellipse((12, 45, 21, 54), fill=ring, outline=bark)
        draw.arc((15, 47, 19, 52), 70, 325, fill=light)
        if decaying:
            for x, y in [(24, 45), (30, 44), (39, 42)]:
                draw.ellipse((x, y, x+7, y+3), fill="#78804a")
            for x, y in [(28, 44), (32, 41)]:
                draw.line((x, y, x, y+3), fill="#c8b699")
                draw.ellipse((x-3, y-2, x+3, y+1), fill="#a88764")
    elif source in ("herbivore", "predator"):
        deer = source == "herbivore"
        dark, coat, light = ("#594536", "#aa774d", "#d1af81") if deer else (
            "#41433f", "#7d776c", "#ada697")
        if decaying:
            coat, light = "#786d57", "#bcb298"
        draw.line([(26, 49), (23, 53), (15, 52)], fill=dark, width=2)
        draw.line([(33, 49), (36, 53), (42, 53)], fill=dark, width=2)
        draw.ellipse((16, 41, 39, 51), fill=coat, outline=dark)
        draw.arc((18, 42, 37, 49), 170, 290, fill=light)
        draw.polygon([(35, 44), (42, 43), (45, 47), (51, 49), (50, 51),
                      (40, 51), (33, 48)], fill=coat, outline=dark)
        draw.polygon([(39, 44), (39, 39), (43, 44)], fill=dark)
        if deer:
            draw.line([(44, 46), (49, 40), (53, 39)], fill=light, width=2)
            draw.line([(48, 42), (47, 37)], fill=light)
        else:
            draw.polygon([(18, 44), (14, 48), (7, 47), (11, 51), (17, 51), (23, 48)], fill=coat, outline=dark)
        if decaying:
            for x in (24, 28, 32):
                draw.line([(x, 43), (x+1, 45), (x, 48)], fill="#d5c8a5", width=2)
    else:
        name = "mortal_farmer_01" if source == "mortal" else "cultivator_robe_01"
        actor = art["characters"][name]
        index = actor["clips"]["death"]["directions"]["east"][-1]
        x, y = index % actor["columns"] * SIZE, index // actor["columns"] * SIZE
        with Image.open(output / actor["file"]) as sheet:
            body = sheet.crop((x, y, x+SIZE, y+SIZE)).convert("RGBA")
        body = body.crop(body.getbbox()).resize((35, 17), Image.Resampling.NEAREST)
        if decaying:
            faded = Image.blend(body.convert("RGB"), Image.new("RGB", body.size, "#898168"), .58)
            faded.putalpha(body.getchannel("A"))
            body = faded
        pose.alpha_composite(body, (15, 36))
    return pose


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
    for source in ("tree", "herbivore", "predator", "mortal", "cultivator"):
        for stage in ("fresh", "decaying"):
            # Compatibility renderers use half floats for instance data. Above
            # tile 2048, adjacent odd tile addresses can round to the same pose.
            if len(tiles) >= 2048 and len(tiles) % 2:
                tiles.append(None)
            pose = remains_pose(source, stage == "decaying", output, art)
            pack(f"remains_{source}_{stage}", pose, 1, [0], 0)
    for name in art["propVariants"]["tree"]:
        with Image.open(output / (name+".png")) as tree:
            for state in ("browsed", "dormant"):
                if len(tiles) % 2:
                    tiles.append(None)
                pack(f"{name}_{state}", browsed_tree(name, tree.convert("RGBA"), state == "dormant"), 1, [0], 0)
    atlas = Image.new("RGBA", (COLUMNS * SIZE, ((len(tiles) + COLUMNS - 1) // COLUMNS) * SIZE))
    for index, tile in enumerate(tiles):
        if tile:
            atlas.paste(tile, (SIZE * (index % COLUMNS), SIZE * (index // COLUMNS)))
    # Summer watches this directory. Finish encoding before publishing the PNG.
    temporary_atlas = output / ".world_entity_atlas.tmp"
    atlas.save(temporary_atlas, format="PNG")
    temporary_atlas.replace(output / "world_entity_atlas.png")
    (output / "world_entity_atlas.json").write_text(json.dumps(clips,indent=2)+"\n")


if __name__ == "__main__":
    target = Path(__file__).resolve().parents[1] / "summer-scene/assets/art"
    build(target, json.loads((target / "manifest.json").read_text()))
