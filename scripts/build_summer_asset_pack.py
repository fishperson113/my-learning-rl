"""Build the Summer art pack from a concept contact sheet and pinned LPC frames."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
import random
from urllib.request import urlopen
from urllib.error import HTTPError

from PIL import Image, ImageDraw, ImageOps


PIN = "86a3719ee4a7e2e9fb27c7c152e29a741d3e930a"
BASE = f"https://raw.githubusercontent.com/LiberatedPixelCup/Universal-LPC-Spritesheet-Character-Generator/{PIN}/"
SIZE = 64
PIVOT = (32, 52)
DIRECTIONS = ("north", "west", "south", "east")
CONTACT = (
    ("village_house", 54), ("sect_gate", 54), ("tree_clump", 48),
    ("herbivore_deer", 32), ("predator_wolf", 37), ("qi_outcrop", 49),
)
ACTORS = {
    "mortal_farmer_01": (
        ("body/bodies/male", None),
        ("legs/pants/male", ("#323c35", "#57604a", "#899171")),
        ("torso/clothes/longsleeve/longsleeve/male", ("#543d32", "#a4774e", "#d5b080")),
        ("head/heads/human/male", None),
        ("hair/balding/adult", ("#292b28", "#423c32", "#615140")),
    ),
    "cultivator_robe_01": (
        ("hair/ponytail/adult/bg", ("#232b34", "#39434a", "#59646a")),
        ("body/bodies/female", None),
        ("dress/kimono/normal/universal/female", ("#33464b", "#688486", "#adc4b2")),
        ("head/heads/human/female", None),
        ("hair/ponytail/adult/fg", ("#232b34", "#39434a", "#59646a")),
    ),
}
CLIPS = {
    "idle": ("idle", 4, 10, True),
    "walk": ("walk", 8, 10, True),
    "flee": ("run", 8, 12, True),
    "attack": ("slash", 6, 10, False),
    "death": ("hurt", 6, 10, False),
    "work": ("watering", 6, 10, True),
    "cultivate": ("spellcast", 6, 10, True),
}


def get_file(cache, name):
    path = cache / name
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        with urlopen(BASE + name, timeout=45) as response:
            path.write_bytes(response.read())
    return path


def try_get_sprite(cache, name):
    try:
        get_file(cache, name)
    except HTTPError as error:
        if error.code != 404:
            raise
        print(f"Unavailable LPC source: {name}")


def recolor(image, palette):
    gray = ImageOps.grayscale(image)
    levels = gray.histogram(mask=image.getchannel("A"))
    occupied = [level for level, count in enumerate(levels) if count]
    if not occupied:
        return image
    low, high = occupied[0], occupied[-1]
    scaled = gray.point(lambda value: (0, 128, 255)[max(0, min(2, ((value - low) * 3) // max(1, high - low)))])
    result = ImageOps.colorize(scaled, palette[0], palette[2], mid=palette[1]).convert("RGBA")
    result.putalpha(image.getchannel("A"))
    return result


def actor_atlas(output, key, layers, cache, used):
    clips = {}
    packed = []
    for clip, (source_clip, count, fps, looping) in CLIPS.items():
        if not all((cache / "spritesheets" / f"{folder}/{source_clip}.png").is_file()
                   for folder, _ in layers):
            if clip != "idle":
                continue
            source_clip, count = "walk", 2
        sprite_layers = []
        for folder, palette in layers:
            name = f"{folder}/{source_clip}.png"
            sheet = Image.open(cache / "spritesheets" / name).convert("RGBA")
            sprite_layers.append(recolor(sheet, palette) if palette else sheet)
            used.add(name)
        size = next(layer.size for (folder, _), layer in zip(layers, sprite_layers) if folder.startswith("body/"))
        merged = Image.new("RGBA", size)
        for layer in sprite_layers:
            merged.alpha_composite(layer.crop((0, 0, merged.width, merged.height)))
        if merged.width % SIZE or merged.height % SIZE:
            raise ValueError(f"Unexpected LPC dimensions for {key}/{clip}: {merged.size}")
        rows = merged.height // SIZE
        directions = {}
        indexes = tuple(range(min(count, merged.width // SIZE)))
        if clip == "idle" and source_clip == "walk":
            indexes = (0, 0)
        elif clip in ("walk", "flee") and len(indexes) < merged.width // SIZE:
            indexes = tuple(range(1, len(indexes) + 1))
        for direction_index, direction in enumerate(DIRECTIONS):
            if rows == 1 and direction_index:
                directions[direction] = directions["north"]
                continue
            if rows < 4 and rows != 1:
                raise ValueError(f"Expected one or four directions for {key}/{clip}")
            frames = []
            for index in indexes:
                if rows == 1 and clip == "death":
                    y = 0
                else:
                    y = direction_index * SIZE
                x = index * SIZE
                frame = merged.crop((x, y, x + SIZE, y + SIZE))
                if frame.getbbox():
                    frames.append(len(packed))
                    normalized = Image.new("RGBA", (SIZE, SIZE))
                    idle_bob = -1 if clip == "idle" and source_clip == "walk" and frames[-1] % 2 else 0
                    normalized.alpha_composite(frame, (0, -5 + idle_bob))
                    packed.append(normalized)
            if not frames:
                raise ValueError(f"Empty clip for {key}/{clip}/{direction}")
            directions[direction] = frames
        clips[clip] = {"fps": fps, "loop": looping, "directions": directions}
        if source_clip == "walk" and clip == "idle":
            clips[clip]["fallback"] = "neutral walk pose with a one-pixel bob"
        if clip == "attack":
            clips[clip]["impactFrame"] = 3
    if key == "mortal_farmer_01" and "work" not in clips:
        add_farm_poses(clips, packed)
    if "flee" not in clips:
        clips["flee"] = {**clips["walk"], "fps": 12, "fallback": "faster walk"}
    atlas = Image.new("RGBA", (SIZE * 8, SIZE * ((len(packed) + 7) // 8)))
    for i, frame in enumerate(packed):
        atlas.alpha_composite(frame, ((i % 8) * SIZE, (i // 8) * SIZE))
    atlas.save(output / f"{key}.png")
    return {"file": f"{key}.png", "frameSize": [SIZE, SIZE], "pivot": PIVOT,
            "columns": 8, "clips": clips, "source": "LPC layered, recolored and repacked"}


def add_farm_poses(clips, packed):
    for action in ("work", "eat"):
        poses = {}
        for direction, frames in clips["idle"]["directions"].items():
            poses[direction] = []
            for index in range(4):
                pose = packed[frames[0]].copy()
                draw = ImageDraw.Draw(pose)
                side = -1 if direction == "west" else 1
                x = 32 + side * (8 if direction in ("east", "west") else 5)
                y = 41 - (0, 2, 3, 1)[index]
                if action == "work":
                    draw.line((x, y, x + side * 6, 50), fill="#ad8658", width=2)
                    draw.line((x + side * 4, 50, x + side * 9, 50), fill="#606b67", width=2)
                else:
                    draw.rectangle((x, y, x + 2, y + 2), fill="#b88652")
                    draw.point((x + 1, y - 1), fill="#899151")
                poses[direction].append(len(packed))
                packed.append(pose)
        clips[action] = {"fps": 10, "loop": True, "directions": poses,
                         "source": "LPC idle with authored tool or food pose"}


def props(output, source):
    image = Image.open(source).convert("RGBA")
    width, height = image.width // 3, image.height // 2
    assets = {}
    atlas = Image.new("RGBA", (SIZE * 3, SIZE * 2))
    for index, (key, limit) in enumerate(CONTACT):
        left, top = index % 3 * width, index // 3 * height
        frame = image.crop((left, top, left + width, top + height))
        frame.putalpha(frame.getchannel("A").point(lambda a: 255 if a >= 218 else 0))
        frame = frame.crop(frame.getbbox())
        frame.thumbnail((limit, limit), Image.Resampling.NEAREST)
        alpha = frame.getchannel("A")
        frame = frame.convert("RGB").quantize(colors=28).convert("RGBA")
        frame.putalpha(alpha)
        canvas = Image.new("RGBA", (SIZE, SIZE))
        canvas.alpha_composite(frame, (PIVOT[0] - frame.width // 2, PIVOT[1] + 1 - frame.height))
        canvas.save(output / f"{key}.png")
        atlas.alpha_composite(canvas, (index % 3 * SIZE, index // 3 * SIZE))
        assets[key] = {"file": f"{key}.png", "frameSize": [SIZE, SIZE], "pivot": PIVOT,
                       "atlasIndex": index, "source": "ImageGen concept, cut and palette-reduced"}
    atlas.save(output / "props_atlas.png")
    return assets


def terrain(output):
    from build_summer_meadow import meadow

    from build_depleted_ground import paint_depleted_ground

    meadow(output)
    paint_depleted_ground(output)
    tones = {
        "grass": ("#758753", "#86945b", "#66774a"),
        "path": ("#ad9268", "#bfa37a", "#947e58"),
        "water": ("#3c7970", "#51867c", "#376d66"),
        "mountain": ("#636f71", "#747d7d", "#526269"),
        "field": ("#776346", "#947a52", "#566f3d"),
    }
    rng = random.Random(42)
    atlas = Image.new("RGB", (SIZE * len(tones), SIZE))
    for index, (key, colors) in enumerate(tones.items()):
        tile = Image.new("RGB", (SIZE, SIZE), colors[0])
        draw = ImageDraw.Draw(tile)
        for _ in range(46):
            x, y = rng.randrange(2, 61), rng.randrange(2, 61)
            draw.line((x, y, x + rng.randrange(1, 3), y), colors[rng.randrange(1, 3)])
        if key == "field":
            for y in range(8, SIZE, 8):
                draw.line((3, y + 1, 60, y + 1), colors[1])
                for x in range(7, 60, 7):
                    draw.rectangle((x, y - 4, x + 3, y - 1), fill=colors[2])
        tile.save(output / f"tile_{key}.png")
        atlas.paste(tile, (index * SIZE, 0))
    atlas.save(output / "terrain_atlas.png")
    return {"meadow": "meadow_ground.png", "depleted": "depleted_ground.png", "dualEdges": "ground_dual_edges.png", "shader": "shaders/meadow_terrain.gdshader",
            "file": "terrain_atlas.png", "frameSize": [SIZE, SIZE], "columns": len(tones),
            "tiles": {name: i for i, name in enumerate(tones)}}


def animal_pose(profile, kind, direction, clip, frame):
    """Keep the concept profile's coat and draw articulated legs on the pixel grid."""
    sprite = Image.new("RGBA", (SIZE, SIZE))
    draw = ImageDraw.Draw(sprite)
    deer = kind == "herbivore"
    dark, coat, light = ("#654632", "#af7747", "#dbc093") if deer else (
        "#353b39", "#746c60", "#b1a295")
    stride = (0, 2, 0, -2)[frame % 4] if clip in ("walk", "flee") else 0
    drop = min(frame * 2, 8) if clip == "death" else 0
    if direction in ("east", "west"):
        head = profile.crop((0, 0, SIZE, 47))
        if clip == "death" and frame >= 3:
            head = head.transpose(Image.Transpose.ROTATE_90)
            bounds = head.getbbox()
            head = head.crop(bounds)
            sprite.alpha_composite(head, (32 - head.width // 2, 53 - head.height))
        else:
            lean = (2 if frame == 1 else -2 if frame == 2 else 0) if clip == "attack" else 0
            dip = (0, 2, 4, 2)[frame % 4] if clip == "eat" else 0
            for x, phase in ((25, 1), (28, -1), (36, -1), (39, 1)):
                foot = x + stride * phase
                draw.line((x, 44 + drop, foot, 51 - max(0, stride * phase)),
                          fill=dark if phase < 0 else coat, width=2)
                draw.point((foot, 52 - max(0, stride * phase)), fill=dark)
            bob = 1 if clip == "idle" and frame == 1 else 0
            sprite.alpha_composite(head, (lean, min(drop, 6) + bob))
            if dip:
                # Lower the front of the silhouette while the body stays planted.
                face = sprite.crop((34, 22, 62, 44))
                sprite.paste((0, 0, 0, 0), (34, 22, 62, 44))
                sprite.alpha_composite(face, (34, 22 + dip))
        return sprite if direction == "east" else sprite.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    rear = direction == "north"
    body_y = (37 if deer else 40) + min(drop, 6)
    head_y = body_y - (10 if deer else 5)
    if clip in ("idle", "walk", "flee"):
        head_y += frame % 2
    elif clip in ("eat", "attack"):
        head_y += (0, 2, 4, 2)[frame]
    if clip == "death" and frame >= 3:
        draw.ellipse((20, 43, 44, 52), fill=dark)
        draw.ellipse((23, 43, 42, 49), fill=coat)
        return sprite
    for x, shift in ((27, stride), (36, -stride)):
        draw.rectangle((x, min(body_y + 4, 49), x + 2, 51 - max(0, shift)), fill=dark)
    draw.ellipse((23, body_y - 4, 41, body_y + 9), fill=dark)
    draw.ellipse((24, body_y - 4, 39, body_y + 6), fill=coat)
    if rear:
        draw.ellipse((27, head_y, 37, head_y + 8), fill=coat)
        draw.line((32, body_y + 3, 31 + stride, body_y + 9), fill=light, width=2)
    else:
        draw.ellipse((26, head_y, 38, head_y + 10), fill=coat)
        draw.rectangle((29, head_y + 6, 35, head_y + 10), fill=light)
        draw.point((28, head_y + 5), fill=dark)
        draw.point((36, head_y + 5), fill=dark)
        draw.point((32, head_y + 9), fill=dark)
    for x, sign in ((26, -1), (38, 1)):
        draw.line((x, head_y + 3, x + 3 * sign, head_y - 3), fill=dark, width=2)
        if deer:
            draw.line((x, head_y, x + sign, head_y - 8), fill=light)
            draw.point((x + 3 * sign, head_y - 6), fill=light)
    return sprite


def animal_atlas(output, prop, kind):
    key = prop + "_01"
    profile = Image.open(output / f"{prop}.png").convert("RGBA")
    # The source art faces left. Mirror it once to establish the east-facing pose.
    if kind == "herbivore":
        profile = profile.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    specs = {"idle": (3, 8, True), "walk": (4, 10, True), "flee": (4, 12, True),
             "eat": (4, 8, True), "attack": (4, 10, False), "death": (5, 10, False)}
    count = 4 * sum(spec[0] for spec in specs.values())
    columns = 8
    atlas = Image.new("RGBA", (SIZE * columns, SIZE * ((count + columns - 1) // columns)))
    clips = {}
    index = 0
    for clip, (length, fps, loop) in specs.items():
        directions = {}
        for direction in ("north", "east", "south", "west"):
            directions[direction] = list(range(index, index + length))
            for frame in range(length):
                pose = animal_pose(profile, kind, direction, clip, frame)
                atlas.alpha_composite(pose, (index % columns * SIZE, index // columns * SIZE))
                index += 1
        clips[clip] = {"fps": fps, "loop": loop, "directions": directions}
    clips["attack"]["impactFrame"] = 2
    atlas.save(output / f"{key}.png")
    return key, {"file": f"{key}.png", "kind": kind, "variant": "01",
                 "frameSize": [SIZE, SIZE], "pivot": PIVOT, "columns": columns,
                 "clips": clips, "source": f"Concept prop {prop}.png with authored pixel poses"}


def ecology_effects(output):
    effects = {
        "attack": ("#fff6d5", "strike"), "birth": ("#91b96b", "rise"),
        "qi_born": ("#2dd4bf", "rise"), "death": ("#a39880", "dust"),
        "awaken": ("#6cc24a", "ring"), "breakthrough": ("#f2b705", "ring"),
        "energy_burst": ("#2dd4bf", "ring"), "village_found": ("#efc669", "rise"),
        "sect_found": ("#2dd4bf", "rise"), "village_abandon": ("#a39880", "dust"),
        "sect_abandon": ("#91adc2", "dust"), "tree_fall": ("#86945b", "dust"),
    }
    columns = 6
    atlas = Image.new("RGBA", (SIZE * columns, SIZE * len(effects)))
    entries = {}
    for row, (event, (color, motion)) in enumerate(effects.items()):
        for frame in range(columns):
            sprite = Image.new("RGBA", (SIZE, SIZE))
            draw = ImageDraw.Draw(sprite)
            radius = 4 + frame * 3
            if motion == "ring":
                draw.ellipse((32-radius, 51-radius//2, 32+radius, 51+radius//2), outline=color)
                draw.line((32, 49, 32, 42-frame*4), fill=color, width=2)
            elif motion == "strike" and frame < 4:
                draw.line((22-frame, 46-frame, 40+frame, 30-frame), fill=color, width=3-frame//2)
            for spark in range(5 - frame // 2):
                x = 32 + (spark - 2) * (radius // 3 + 1)
                y = 49 - frame * (4 if motion == "rise" else 1) - spark % 3 * 3
                draw.rectangle((x, y, x + 1, y + 1), fill=color)
            atlas.alpha_composite(sprite, (frame * SIZE, row * SIZE))
        entries[event] = {"frames": list(range(row * columns, (row + 1) * columns)),
                          "fps": 10, "loop": False, "impactFrame": 0, "color": color}
    atlas.save(output / "ecology_vfx_atlas.png")
    return {"file": "ecology_vfx_atlas.png", "columns": columns, "frameSize": [SIZE, SIZE],
            "pivot": PIVOT, "effects": entries}


def extract_event_samples(replay, output, effects):
    samples = {}
    positions = {}
    with replay.open(encoding="utf-8") as handle:
        for line in handle:
            tick = json.loads(line)
            if tick["type"] != "tick":
                continue
            positions.update((entity["id"], (entity["x"], entity["y"]))
                             for entity in tick["entities"])
            for event in tick["events"]:
                kind = event["type"]
                if kind not in effects or kind in samples:
                    continue
                position = (event["x"], event["y"]) if "x" in event and "y" in event else positions.get(
                    event.get("target_id", event.get("id")))
                if position is not None:
                    samples[kind] = {"tick": tick["t"], "cell": position, "event": event}
    data = {"source": replay.name, "samples": list(samples.values())}
    (output / "event_sample.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def powers(output):
    colors = {
        "tribulation": "#b38cff", "create_species": "#91b96b",
        "smooth_qi": "#2dd4bf", "change_terrain": "#cf9a64",
        "modify_blueprint": "#b0a0ca", "support_village": "#efc669",
        "guide_entity": "#91adc2",
    }
    from build_heaven_casts import generate as generate_casts
    atlas = Image.new("RGBA", (SIZE * 6, SIZE * len(colors)))
    effects = {}
    for row, (key, color) in enumerate(colors.items()):
        for frame in range(6):
            sprite = Image.new("RGBA", (SIZE, SIZE))
            draw = ImageDraw.Draw(sprite)
            center = (32, 50)
            radius = 5 + frame * 4
            if key == "tribulation":
                bolt = [(42, 0), (26, 16), (40, 14), (23, 33), (35, 30), center]
                if frame < 4:
                    draw.line(bolt, fill=color, width=6 - frame)
                    draw.line(bolt, fill="white", width=2 if frame < 2 else 1)
                draw.line((32 - radius, 50, 32 + radius, 50), fill=color, width=1)
            elif key in ("smooth_qi", "create_species", "modify_blueprint"):
                draw.ellipse((32 - radius, 50 - radius // 2, 32 + radius, 50 + radius // 2),
                             outline=color, width=2 if frame < 3 else 1)
                if key == "create_species":
                    draw.line((32, 48, 32, 27 - frame * 2), fill=color, width=2)
                    draw.rectangle((27 - frame, 35 - frame * 2, 30, 38 - frame * 2), fill=color)
                elif key == "modify_blueprint":
                    for y in (33, 38, 43):
                        draw.line((27 - frame, y, 37 + frame, y), fill=color)
            elif key == "support_village":
                for offset in (-5, 0, 5):
                    y = 48 - (frame * 4 + abs(offset))
                    draw.line((32 + offset, y, 32 + offset, y - 8), fill=color)
                    draw.rectangle((33 + offset, y - 6, 35 + offset, y - 4), fill=color)
            elif key == "guide_entity":
                y = 30 - frame * 2
                draw.line([(22, y + 8), (32, y), (42, y + 8)], fill=color, width=2)
            else:
                for offset in (-1, 1):
                    draw.line((32, 50, 32 + offset * radius, 51 - frame),
                              fill=color, width=1 if frame > 3 else 2)
            for spark in range(6):
                x = 32 + ((spark * 17 + row * 3) % 24 - 12) * max(1, radius) // 12
                y = 48 - (frame * 3 + spark * 5) % 20
                draw.point((x, y), fill=color)
            atlas.alpha_composite(sprite, (frame * SIZE, row * SIZE))
        effects[key] = {"frames": list(range(row * 6, row * 6 + 6)), "fps": 10, "loop": False,
                        "impactFrame": 0, "color": color}
    atlas.save(output / "powers_atlas.png")
    return {"file": "powers_atlas.png", "frameSize": [SIZE, SIZE], "pivot": PIVOT,
            "columns": 6, "effects": effects, "casts": generate_casts(output, colors)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path("docs/art/asset-sheet-source-v1.png"))
    parser.add_argument("--output", type=Path, default=Path("summer-scene/assets/art"))
    parser.add_argument("--cache", type=Path, default=Path("runs/training-pilot/lpc-source"))
    parser.add_argument("--replay", type=Path, help="Optional JSONL replay for gallery event examples")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    credit_path = get_file(args.cache, "CREDITS.csv")
    with credit_path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        credits = {row["filename"]: row for row in reader}
        fields = reader.fieldnames
    files = {f"spritesheets/{folder}/{source}.png"
             for layers in ACTORS.values() for folder, _ in layers
             for source, *_ in CLIPS.values() if f"{folder}/{source}.png" in credits}
    with ThreadPoolExecutor(max_workers=10) as pool:
        list(pool.map(lambda name: try_get_sprite(args.cache, name), sorted(files)))
    from build_summer_prop_variants import build as build_prop_variants

    used = set()
    manifest = {
        "frameSize": [SIZE, SIZE], "pivot": PIVOT, "textureFilter": "nearest",
        "terrain": terrain(args.output),
        "propVariants": build_prop_variants(Path("docs/art/thien-dao-concept-v1.png"), args.output),
        "props": props(args.output, args.source),
        "powers": powers(args.output),
        "characters": {key: actor_atlas(args.output, key, layers, args.cache, used)
                       for key, layers in ACTORS.items()},
        "lpcSource": BASE,
    }
    for prop, kind in (("herbivore_deer", "herbivore"), ("predator_wolf", "predator")):
        key, animal = animal_atlas(args.output, prop, kind)
        manifest["characters"][key] = animal
    for key, kind in (("mortal_farmer_01", "mortal"), ("cultivator_robe_01", "cultivator")):
        manifest["characters"][key].update(kind=kind, variant="01")
    from build_summer_civic_art import generate as civic_effects
    manifest["civicVfx"] = civic_effects(args.output)
    manifest["ecologyVfx"] = ecology_effects(args.output)
    shadow = Image.new("RGBA", (SIZE, SIZE))
    draw = ImageDraw.Draw(shadow)
    draw.ellipse((19, 48, 45, 54), fill=(24, 31, 25, 62))
    draw.ellipse((23, 49, 41, 53), fill=(24, 31, 25, 98))
    shadow.save(args.output / "ground_shadow.png")
    manifest["groundShadow"] = {"file": "ground_shadow.png", "frameSize": [SIZE, SIZE], "pivot": PIVOT}
    manifest["stateClips"] = {"move": "walk", "eat": "eat", "scavenge": "eat", "hunt": "idle", "fight": "idle",
                              "idle": "idle", "flee": "flee", "work": "work", "cultivate": "cultivate"}
    manifest["realmColors"] = {"qi_refining": "#6cc24a", "foundation": "#3b82f6",
                               "golden_core": "#f2b705"}
    if args.replay:
        extract_event_samples(args.replay, args.output, manifest["ecologyVfx"]["effects"])
    from build_summer_ambient_motion import build as build_ambient_motion

    from build_summer_valley_cast import build as build_cast
    build_cast(args.output, manifest)
    manifest["ambientMotion"] = build_ambient_motion(args.output, manifest)
    from build_summer_world_atlas import build as build_world_atlas
    build_world_atlas(args.output, manifest)
    with (args.output / "LPC_CREDITS.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows({key: value.strip() for key, value in credits[name].items()} for name in sorted(used))
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"{len(manifest['props'])} props, {len(manifest['characters'])} character atlases, {len(used)} LPC sources")


if __name__ == "__main__":
    main()
