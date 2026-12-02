"""Render a recorded core JSONL replay to MP4 using Pillow and FFmpeg."""

import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont


SIZE = (1280, 720)
TERRAIN = ("#294638", "#234963", "#55565d", "#67486e")
POWER_LABELS = {
    "none": "Khong can thiep",
    "change_terrain": "Doi dia hinh",
    "smooth_qi": "Can bang linh khi",
    "create_species": "Kien tao",
    "modify_blueprint": "Doi ban the",
    "guide_entity": "Dan duong",
    "tribulation": "Thien kiep",
}
POWER_COLORS = {"create_species": "#8ff8b1", "modify_blueprint": "#dfaeff",
                "change_terrain": "#7de3ff"}
SPECIES = {
    "tree": ("Cay", "#8fca73"),
    "herbivore": ("Thu an co", "#ffce76"),
    "predator": ("Thu san moi", "#ff827a"),
    "mortal": ("Nguoi pham", "#dce4ec"),
    "cultivator": ("Tu si", "#7de3ff"),
    "village": ("Lang", "#d7a0ff"),
    "sect": ("Tong mon", "#e8bbff"),
}


def make_icons(size):
    """Draw compact silhouettes with transparent backgrounds."""
    icons = {}
    for kind, (_, color) in SPECIES.items():
        icon = Image.new("RGBA", (24, 24))
        draw = ImageDraw.Draw(icon)
        if kind == "tree":
            draw.rectangle((10, 14, 13, 22), fill="#b68b5c")
            draw.polygon([(1, 17), (7, 10), (5, 10), (12, 1), (19, 10),
                          (17, 10), (23, 17)], fill=color)
        elif kind == "herbivore":
            draw.ellipse((2, 9, 16, 17), fill=color)
            draw.polygon([(12, 13), (15, 5), (20, 5), (23, 10), (17, 12)], fill=color)
            draw.line([(16, 6), (15, 2)], fill=color, width=2)
            draw.line([(19, 6), (21, 2)], fill=color, width=2)
            draw.line([(5, 15), (4, 22)], fill=color, width=3)
            draw.line([(13, 15), (14, 22)], fill=color, width=3)
        elif kind == "predator":
            draw.polygon([(1, 6), (7, 11), (15, 9), (16, 4), (19, 7), (22, 5),
                          (22, 11), (24, 13), (18, 15), (17, 21), (14, 21),
                          (13, 16), (9, 16), (7, 21), (4, 21), (6, 14)], fill=color)
            draw.point((20, 10), fill="#432323")
        elif kind in ("mortal", "cultivator"):
            draw.ellipse((8, 1, 15, 8), fill=color)
            draw.polygon([(7, 10), (16, 10), (20, 16), (16, 17), (15, 14),
                          (18, 22), (5, 22), (8, 14), (7, 17), (3, 16)], fill=color)
            if kind == "cultivator":
                draw.arc((1, 0, 22, 22), 200, 340, fill=color, width=2)
        else:
            if kind == "village":
                draw.polygon([(1, 11), (11, 2), (22, 11)], fill=color)
                draw.rectangle((4, 11, 19, 22), fill=color)
                draw.rectangle((10, 16, 14, 22), fill="#644a72")
            else:
                draw.rectangle((5, 8, 18, 22), fill=color)
                for y, inset in ((2, 5), (8, 3), (14, 1)):
                    draw.polygon([(inset, y + 5), (12, y), (23 - inset, y + 5)],
                                 fill=color, outline="#644a72")
        icons[kind] = icon.resize((size, size), Image.Resampling.LANCZOS)
    return icons


def render(source: Path, output: Path, fps: int) -> int:
    font = ImageFont.load_default(size=19)
    heading = ImageFont.load_default(size=28)
    with source.open(encoding="utf-8-sig") as replay, TemporaryDirectory(dir=output.parent) as temp:
        header = json.loads(next(replay))
        if header.get("type") != "header":
            raise ValueError("Expected a core replay header")
        width, height = header["grid"]["w"], header["grid"]["h"]
        terrain = header["terrain"].copy()
        cell = min(576 // width, 576 // height)
        if cell < 2 or len(terrain) != width * height:
            raise ValueError("Invalid replay grid")
        icon_size = max(1, cell // 3)
        icons = make_icons(icon_size)
        legend_icons = make_icons(22)
        slots = {kind: index for index, kind in enumerate(SPECIES)}
        encoded = Path(temp) / "replay.mp4"
        command = [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "rawvideo",
            "-pixel_format", "rgb24", "-video_size", f"{SIZE[0]}x{SIZE[1]}",
            "-framerate", str(fps), "-i", "-", "-an", "-c:v", "libx264",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(encoded),
        ]
        last_action = {"type": "none"}
        action_tick = None
        created_ids = set()
        changed_cells = []
        decisions = Counter()
        decision_interval = header.get("decision_interval", 1)
        frames = 0
        with subprocess.Popen(command, stdin=subprocess.PIPE) as ffmpeg:
            try:
                for line in replay:
                    if not line.strip():
                        continue
                    record = json.loads(line)
                    if record.get("type") != "tick":
                        continue
                    tick = record["t"]
                    for change in record["terrain_changes"]:
                        terrain[change["y"] * width + change["x"]] = change["to"]
                    action_type = record["action"]["type"]
                    if tick % decision_interval == 0:
                        last_action, action_tick = record["action"], tick
                        decisions[action_type] += 1
                        created_ids = {entity_id for event in record["events"]
                                       if event["type"] == "heaven_create" for entity_id in event["ids"]}
                        changed_cells = [(change["x"], change["y"]) for change in record["terrain_changes"]
                                         if change["cause"] == "heaven"]
                    frame = Image.new("RGB", SIZE, "#141b24")
                    draw = ImageDraw.Draw(frame)
                    draw.text((24, 19), f"Thien Dao | Seed {header['seed']} | Tick {tick}", font=heading)
                    draw.text((24, 659), "Dia hinh", font=font)
                    for index, (label, color) in enumerate(zip(("Dat", "Nuoc", "Nui", "Linh mach"), TERRAIN)):
                        x = 115 + index * 119
                        draw.rectangle((x, 663, x + 13, 676), fill=color, outline="#87929e")
                        draw.text((x + 19, 659), label, font=font)
                    for index, ground in enumerate(terrain):
                        x, y = 24 + index % width * cell, 65 + index // width * cell
                        draw.rectangle((x, y, x + cell - 2, y + cell - 2), fill=TERRAIN[ground])
                    draw.text((630, 65), "Quan the", font=heading)
                    positions = Counter((e["x"], e["y"], e["kind"]) for e in record["entities"])
                    totals = Counter(e["kind"] for e in record["entities"])
                    for index, (kind, (label, _)) in enumerate(SPECIES.items()):
                        y = 111 + 30 * index
                        icon = legend_icons[kind]
                        frame.paste(icon, (629, y - 1), icon)
                        draw.text((661, y), label, font=font)
                        draw.text((930, y), str(totals[kind]), font=font, anchor="ra")
                    for (x, y, kind), count in positions.items():
                        if kind not in SPECIES:
                            continue
                        index = slots[kind]
                        px = 24 + x * cell + index % 3 * icon_size
                        py = 65 + y * cell + index // 3 * icon_size
                        icon = icons[kind]
                        frame.paste(icon, (px, py), icon)
                        if count > 1 and cell >= 36:
                            draw.point((px + icon_size - 2, py + 1), fill="white")
                    region = last_action.get("region")
                    action = last_action["type"]
                    effect_color = POWER_COLORS.get(action, "#ffef97")
                    if region and action != "none":
                        x, y, w, h = region
                        box = (24 + x * cell, 65 + y * cell, 23 + (x + w) * cell, 64 + (y + h) * cell)
                        draw.rectangle(box, outline=effect_color, width=5 if tick - action_tick < 3 else 2)
                        for cx, cy in changed_cells:
                            left, top = 24 + cx * cell, 65 + cy * cell
                            draw.rectangle((left + 5, top + 5, left + cell - 6, top + cell - 6),
                                           outline=effect_color, width=2)
                    for entity in record["entities"]:
                        if entity["id"] in created_ids:
                            index = slots[entity["kind"]]
                            px = 24 + entity["x"] * cell + index % 3 * icon_size
                            py = 65 + entity["y"] * cell + index // 3 * icon_size
                            draw.ellipse((px - 2, py - 2, px + icon_size + 2, py + icon_size + 2),
                                         outline=effect_color, width=2)
                    draw.text((630, 350), "Quyet dinh gan nhat", font=heading)
                    draw.rounded_rectangle((624, 390, 932, 514), radius=8, outline=effect_color, width=2)
                    draw.text((636, 401), POWER_LABELS.get(action, action), font=heading, fill=effect_color)
                    kind = last_action.get("kind")
                    detail = SPECIES.get(kind, (kind or "",))[0]
                    target = last_action.get("preset") or last_action.get("target")
                    if isinstance(target, str):
                        detail = " / ".join(filter(None, (detail, target)))
                    if action == "create_species":
                        detail = f"{detail} | Tao {len(created_ids)} ca the"
                    elif action == "change_terrain":
                        detail = f"{detail} | Doi {len(changed_cells)} o"
                    draw.text((636, 441), detail, font=font)
                    draw.text((636, 478), f"Tick {action_tick if action_tick is not None else '-'}", font=font)
                    draw.text((630, 539), f"Tong linh khi  {record['total_energy']:,}", font=font)
                    draw.text((630, 572), f"Su kien tick nay  {len(record['events'])}", font=font)
                    draw.line((947, 65, 947, 641), fill="#3b4855")
                    draw.text((965, 65), "Quyen nang da dung", font=heading)
                    decision_count = sum(decisions.values())
                    interventions = decision_count - decisions["none"]
                    draw.text((965, 104), f"Can thiep  {interventions}/{decision_count} quyet dinh", font=font)
                    power_types = dict.fromkeys((*POWER_LABELS, *decisions))
                    for index, power in enumerate(power_types):
                        y = 152 + index * 55
                        count = decisions[power]
                        share = count / decision_count
                        draw.text((965, y), POWER_LABELS.get(power, power), font=font)
                        draw.text((1254, y), f"{count}  ·  {share:.0%}", font=font, anchor="ra")
                        draw.rectangle((965, y + 29, 1254, y + 33), fill="#35414e")
                        if count:
                            draw.rectangle((965, y + 29, 965 + round(289 * share), y + 33), fill="#ffce76")
                    ffmpeg.stdin.write(frame.tobytes())
                    frames += 1
            finally:
                ffmpeg.stdin.close()
        if ffmpeg.returncode or not frames:
            raise RuntimeError(f"Video encoding failed (FFmpeg {ffmpeg.returncode}, {frames} frames)")
        encoded.replace(output)
    return frames


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--fps", type=int, default=20, help="Simulation ticks shown per second")
    args = parser.parse_args()
    if args.fps < 1 or args.output.suffix.lower() != ".mp4":
        parser.error("Use a positive FPS and an .mp4 output path")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    count = render(args.replay, args.output, args.fps)
    print(f"{args.output}: {count} frames at {args.fps} fps")


if __name__ == "__main__":
    main()
