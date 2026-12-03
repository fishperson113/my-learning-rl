"""Build the Thiên Đạo UI chrome, icons and combat effect atlases."""

import json
import argparse
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "summer-scene" / "assets"
GOLD = "#e4bc78"
PAPER = "#f3e2bb"
TEAL = "#2dd4bf"
SKILLS = {
    "slash": ("Kiếm kích", "attack", GOLD, "target"),
    "heavy_slash": ("Trọng trảm", "attack", "#e19a68", "target"),
    "qi_bolt": ("Khí tiễn", "cultivate", TEAL, "projectile"),
    "qi_wave": ("Sóng linh khí", "cultivate", TEAL, "area"),
    "ward": ("Hộ thể", "cultivate", "#82aec2", "self"),
    "dash": ("Lướt bước", "flee", "#aaad94", "path"),
    "heal": ("Hồi khí", "cultivate", "#91b96b", "self"),
    "parry": ("Đỡ đòn", "attack", PAPER, "self"),
}
ACTOR_POSES = {
    "slash": [0, 1, 3, 4, 5, 5], "heavy_slash": [0, 1, 1, 3, 4, 5],
    "qi_bolt": [0, 1, 2, 3, 4, 5], "qi_wave": [0, 1, 2, 4, 4, 5],
    "ward": [0, 1, 3, 3, 4, 5], "dash": [0, 1, 2, 4, 5, 6],
    "heal": [0, 1, 2, 2, 3, 5], "parry": [0, 2, 2, 3, 4, 5],
}
GLYPHS = {
    "slash": ("sword", GOLD), "heavy_slash": ("axe", "#e19a68"),
    "qi_bolt": ("bolt", TEAL), "qi_wave": ("wave", TEAL),
    "ward": ("shield", "#82aec2"), "dash": ("arrows", "#ccd2ad"),
    "heal": ("cross", "#91b96b"), "parry": ("shield_cross", PAPER),
    "health": ("heart", "#e38d7f"), "mana": ("diamond", TEAL),
    "satiety": ("grain", GOLD), "population": ("people", PAPER),
    "overlay": ("grid", TEAL), "play": ("play", PAPER), "pause": ("pause", PAPER),
    "step": ("step", PAPER), "speed": ("arrows", PAPER), "pin": ("pin", GOLD),
    "close": ("close", PAPER), "settings": ("gear", PAPER),
    "tribulation": ("bolt", "#b38cff"), "create_species": ("people", "#91b96b"),
    "smooth_qi": ("wave", TEAL), "change_terrain": ("mountain", "#cf9a64"),
    "modify_blueprint": ("diamond", "#b0a0ca"), "support_village": ("grain", GOLD),
    "guide_entity": ("pin", "#91adc2"), "warning": ("warning", "#e38d7f"),
}
OVERLAYS = {
    "world": {"label": "Thế giới", "icon": "change_terrain", "key": "F1"},
    "qi": {"label": "Linh khí", "icon": "mana", "key": "F2", "unit": "khí",
           "thresholds": [150, 160, 172, 260], "colors": ["#34475a", "#386271", "#35877d", "#50ae93", "#9be1be"],
           "labels": ["Dưới 150", "150–159", "160–171", "172–259", "260 trở lên"]},
    "flow": {"label": "Dòng khí", "icon": "smooth_qi", "key": "F3", "unit": "khí thuần / tick",
             "thresholds": [-5, 0, 1, 6], "colors": ["#cf9462", "#977660", "#00000000", "#4e948e", "#96d1c1"],
             "labels": ["Mất từ 6", "Mất 1–5", "Không đổi", "Nhận 1–5", "Nhận từ 6"]},
    "ecology": {"label": "Sinh thái", "icon": "satiety", "key": "F4", "unit": "khí giữ trong sinh vật",
                "thresholds": [1, 16, 32, 64], "colors": ["#00000000", "#647345", "#849254", "#aeb365", "#d9d390"],
                "labels": ["Trống", "1–15", "16–31", "32–63", "64 trở lên"]},
    "cultivators": {"label": "Tu sĩ", "icon": "population", "key": "F5", "unit": "tu sĩ / ô",
                    "thresholds": [1, 2, 3], "colors": ["#00000000", "#6587ad", "#8ea6c8", "#b7c5df"],
                    "labels": ["Trống", "1 tu sĩ", "2 tu sĩ", "3 tu sĩ trở lên"]},
}
FORAGE_LAYER = {"label": "Lá ăn được", "unit": "đơn vị lá ăn được",
                "thresholds": [1, 5, 13], "colors": ["#00000000", "#ba8253", "#b8af58", "#48976a"],
                "labels": ["0 · Không có lá", "1–4 · Còn ít", "5–12 · Vừa", "Từ 13 · Dồi dào"]}


def symbol(draw, glyph, ink):
    if glyph == "sword":
        draw.polygon([(5, 11), (11, 3), (14, 2), (13, 6), (7, 12)], fill=ink)
        draw.line((4, 9, 8, 13), fill=ink, width=2)
        draw.line((6, 11, 3, 14), fill=ink, width=2)
    elif glyph == "axe":
        draw.line((4, 13, 12, 4), fill=ink, width=2)
        draw.polygon([(7, 3), (12, 2), (14, 5), (11, 8)], fill=ink)
    elif glyph == "bolt":
        draw.polygon([(9, 2), (4, 9), (8, 9), (6, 14), (13, 6), (9, 6)], fill=ink)
    elif glyph == "wave":
        for y in (5, 9, 13):
            draw.line([(2, y), (5, y-2), (10, y), (13, y-2)], fill=ink)
    elif glyph.startswith("shield"):
        draw.polygon([(3, 4), (8, 2), (13, 4), (12, 10), (8, 14), (4, 10)], outline=ink, width=2)
        if glyph == "shield_cross":
            draw.line((8, 5, 8, 10), fill=ink)
            draw.line((6, 7, 10, 7), fill=ink)
    elif glyph == "arrows":
        for x in (3, 8):
            draw.line([(x, 4), (x+4, 8), (x, 12)], fill=ink, width=2)
    elif glyph == "cross":
        draw.rectangle((6, 3, 9, 12), fill=ink)
        draw.rectangle((3, 6, 12, 9), fill=ink)
    elif glyph == "heart":
        draw.polygon([(2, 4), (6, 4), (8, 6), (10, 4), (13, 4), (14, 8), (8, 14), (2, 8)], fill=ink)
    elif glyph == "diamond":
        draw.polygon([(8, 2), (13, 8), (8, 14), (3, 8)], outline=ink, width=2)
    elif glyph == "grain":
        draw.line((4, 13, 11, 3), fill=ink, width=2)
        for x, y in ((6, 9), (8, 6), (10, 3)):
            draw.rectangle((x-2, y-2, x, y), fill=ink)
    elif glyph == "people":
        for x, y in ((4, 6), (10, 4)):
            draw.ellipse((x, y, x+3, y+3), fill=ink)
            draw.rectangle((x-1, y+5, x+4, y+7), fill=ink)
    elif glyph == "grid":
        for y in (3, 8):
            for x in (3, 8):
                draw.rectangle((x, y, x+3, y+3), outline=ink)
    elif glyph in ("play", "step"):
        draw.polygon([(4, 3), (4, 12), (11, 8)], fill=ink)
        if glyph == "step":
            draw.rectangle((12, 3, 13, 12), fill=ink)
    elif glyph == "pause":
        for x in (4, 9):
            draw.rectangle((x, 3, x+2, 12), fill=ink)
    elif glyph == "pin":
        draw.ellipse((4, 2, 11, 9), outline=ink, width=2)
        draw.line((8, 10, 8, 14), fill=ink, width=2)
    elif glyph == "close":
        draw.line((4, 4, 12, 12), fill=ink, width=2)
        draw.line((12, 4, 4, 12), fill=ink, width=2)
    elif glyph == "gear":
        draw.ellipse((3, 3, 12, 12), outline=ink, width=2)
        for x, y in ((7, 1), (7, 12), (1, 7), (12, 7)):
            draw.rectangle((x, y, x+2, y+2), fill=ink)
    elif glyph == "mountain":
        draw.line([(2, 12), (7, 3), (10, 8), (12, 5), (14, 12), (2, 12)], fill=ink, width=2)
    elif glyph == "warning":
        draw.polygon([(8, 2), (14, 13), (2, 13)], outline=ink)
        draw.line((8, 6, 8, 9), fill=ink)
        draw.point((8, 11), fill=ink)


def panel(path, fill, edge, highlight):
    image = Image.new("RGBA", (16, 16))
    draw = ImageDraw.Draw(image)
    draw.rectangle((1, 1, 14, 14), fill=fill, outline=edge)
    draw.line((3, 2, 12, 2), fill=highlight)
    draw.line((2, 3, 2, 12), fill=highlight)
    draw.point((13, 13), fill=highlight)
    image.save(path)


def build_ui():
    output = ROOT / "ui"
    output.mkdir(parents=True, exist_ok=True)
    styles = {
        "panel": ("#222d29", "#796347", "#ad8757"),
        "tooltip": ("#342c23", "#a47d4f", "#d1ac6c"),
        "normal": ("#35433a", "#776349", "#a08054"),
        "hover": ("#465448", "#bd9b64", GOLD),
        "pressed": ("#415a4b", "#a99968", "#c6bc83"),
        "focus": ("#415a4b", TEAL, "#a0ead4"),
        "disabled": ("#2f3732", "#625849", "#73684f"),
        "track": ("#18221f", "#76644a", "#9b815b"),
    }
    for key, colors in styles.items():
        panel(output / f"{key}.png", *colors)
    atlas = Image.new("RGBA", (8 * 16, ((len(GLYPHS) + 7) // 8) * 16))
    for index, (glyph, ink) in enumerate(GLYPHS.values()):
        icon = Image.new("RGBA", (16, 16))
        symbol(ImageDraw.Draw(icon), glyph, ink)
        atlas.alpha_composite(icon, (index % 8 * 16, index // 8 * 16))
    atlas.save(output / "icons.png")
    masks = {
        "mask_disc": ("ellipse", (1, 1, 14, 14)),
        "mask_inset": ("rectangle", (2, 2, 13, 13)),
    }
    for key, (shape, bounds) in masks.items():
        mask = Image.new("RGBA", (16, 16))
        getattr(ImageDraw.Draw(mask), shape)(bounds, fill="white")
        mask.save(output / f"{key}.png")
    return {
        "root": "ui", "iconAtlas": "icons.png", "iconSize": 16, "columns": 8,
        "icons": {key: i for i, key in enumerate(GLYPHS)},
        "fonts": {"regular": "fonts/BeVietnamPro-Regular.ttf", "semibold": "fonts/BeVietnamPro-SemiBold.ttf",
                  "license": "fonts/OFL.txt", "source": "https://github.com/google/fonts/tree/main/ofl/bevietnampro"},
        "slices": {name: {"file": f"{name}.png", "margin": 4} for name in styles},
        "masks": {name: {"file": f"{name}.png", "channel": "alpha", "size": 16} for name in masks},
        "colors": {"background": "#16201e", "text": PAPER, "muted": "#c0b69b",
                   "health": "#e38d7f", "mana": TEAL, "satiety": GOLD, "warning": "#e38d7f"},
    }


def combat_pose(key, frame, ink):
    image = Image.new("RGBA", (64, 64))
    draw = ImageDraw.Draw(image)
    if key in ("slash", "heavy_slash", "parry"):
        radius = 9 + frame * 2
        draw.arc((32-radius, 40-radius, 32+radius, 40+radius),
                 215 + frame * 14, 325 + frame * 12, fill=ink, width=3 if frame < 4 else 1)
        draw.line((28 + frame, 43, 36 + frame, 35), fill=PAPER)
    elif key == "qi_bolt":
        x = 32
        draw.polygon([(x-7, 41), (x, 37), (x+5, 41), (x, 45)], fill=ink)
        draw.line((x-3, 41, x+2, 41), fill=PAPER, width=2)
    elif key == "dash":
        for y in (36, 41, 47):
            x = 9 + frame * 5
            draw.line((x, y, x + 15 - frame, y), fill=ink, width=1 + (y == 41))
    else:
        radius = 8 + frame * 3
        if key == "ward":
            draw.arc((32-radius, 25-frame, 32+radius, 59), 190, 350, fill=ink, width=2)
        else:
            draw.ellipse((32-radius, 48-radius//2, 32+radius, 48+radius//2), outline=ink)
        for x in (25, 32, 39):
            y = 46 - frame * 4 + abs(32-x) // 2
            draw.rectangle((x, y, x+1, y+2), fill=ink)
    return image


def build_combat():
    columns = 6
    atlas = Image.new("RGBA", (columns * 64, len(SKILLS) * 64))
    skills = {}
    for row, (key, (label, clip, color, anchor)) in enumerate(SKILLS.items()):
        for frame in range(columns):
            atlas.alpha_composite(combat_pose(key, frame, color), (frame * 64, row * 64))
        skills[key] = {"label": label, "actorClip": clip, "fallbackClip": "idle",
                       "actorPoses": ACTOR_POSES[key],
                       "effectFrames": list(range(row * columns, (row + 1) * columns)),
                       "anchor": anchor, "fps": 10, "loop": False,
                       "contactFrame": 3 if key == "heavy_slash" else 2,
                       "icon": key, "color": color}
    atlas.save(ROOT / "art" / "combat_atlas.png")
    return {"file": "art/combat_atlas.png", "columns": columns, "frameSize": 64, "pivot": [32, 52],
            "directions": ["north", "east", "south", "west"],
            "skills": skills, "coreEvents": {"attack": "slash"},
            "playbackPriority": ["death", "hit", "attack", "cast", "move", "idle"]}


def build_overlay_sample(replay):
    frames = []
    terrain = []
    with replay.open(encoding="utf-8") as handle:
        for line in handle:
            record = json.loads(line)
            if record["type"] == "header":
                terrain = record["terrain"].copy()
                width = record["grid"]["w"]
                height = record["grid"]["h"]
                continue
            for change in record["terrain_changes"]:
                terrain[change["y"] * width + change["x"]] = change["to"]
            tick = record["t"]
            if 200 <= tick <= 300 and tick % 10 == 0 and record.get("layers"):
                layers = {name: record["layers"][name] for name in OVERLAYS if name != "world"
                          and name in record["layers"]}
                entities = [{k: entity[k] for k in ("id", "kind", "x", "y")}
                            for entity in record["entities"]]
                frames.append({"tick": tick, "terrain": terrain.copy(), "layers": layers, "entities": entities})
            if tick >= 300:
                break
    if not frames:
        raise ValueError("No overlay keyframes in replay")
    return {"source": replay.name, "grid": {"w": width, "h": height}, "frames": frames}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay", type=Path, help="Optional replay source for the overlay preview")
    args = parser.parse_args()
    manifest = {"version": 1, "ui": build_ui(), "combat": build_combat()}
    manifest["overlays"] = {"opacity": 0.56, "forage": FORAGE_LAYER, "modes": OVERLAYS,
                            "composition": ["terrain", "field", "entity", "selection", "hud"]}
    (ROOT / "frontend_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.replay:
        data = build_overlay_sample(args.replay)
        (ROOT / "art" / "overlay_sample.json").write_text(json.dumps(data, separators=(",", ":")) + "\n", encoding="utf-8")
