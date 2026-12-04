"""Pack replay entity clips into contiguous 64 px runs for one instanced draw."""
import json
from math import pi, sin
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


def flight_pose(body, seated, direction, sword, stage, frame, trim):
    u = frame / 7
    ease = u*u*(3-2*u)
    lift = ease if stage == "rise" else 1-ease if stage.startswith("land") else 1.
    breeze = sin(2*pi*u)
    result = Image.new("RGBA", (SIZE,SIZE))
    draw = ImageDraw.Draw(result)
    dx,dy = {"east":(1,0),"west":(-1,0),"north":(0,-1),"south":(0,1)}[direction]
    radius = round(9-3*lift)
    draw.ellipse((32-radius,51,32+radius,55),fill=(25,41,33,round(92-46*lift)))
    feet = body.getbbox()[3]-round(14*lift + (breeze if stage=="glide" else 0))
    if lift > .05:
        # Foreshorten the blade for north/south travel; keep the hilt and tip distinct.
        vx,vy = (dx,-.14) if dx else (.42,dy*.69)
        sx,sy = 32,feet+1
        def blade(along, across=0):
            return round(sx+vx*along-vy*across),round(sy+vy*along+vx*across)
        if sword:
            draw.polygon([blade(-15,-2),blade(13,-3),blade(29),blade(15,3),blade(-15,2)],
                         fill="#507575",outline="#304346")
            draw.line([blade(-14,-1),blade(14,-2),blade(26)], fill="#e1eee0",width=2)
            draw.line([blade(-23),blade(-15)],fill=trim,width=3)
            draw.line([blade(-15,-5),blade(-15,5)],fill="#dfbb78",width=2)
        else:
            for i in range(2):
                # A curved slipstream under the heel reads differently from the blade's rigid edge.
                wake = [blade(-23-i*3,2+i*4+round(breeze)),blade(-16,4+i*3),
                        blade(-6,4+i*2),blade(2+i*2,1+i)]
                draw.line(wake,fill=(174,226,206,round((195-i*70)*lift)),width=2-i)
        for i in range(2):
            tail = -12-i*5
            draw.line([blade(tail,4+i),blade(tail-5,5+i),blade(tail-10,round(4+i+breeze))],
                      fill=(150,218,201,round((155-45*i)*lift)),width=2-i)
    box = body.getbbox()
    actor = body.crop(box)
    if stage == "land_seated" and u > .65 and seated is not None:
        index = min(len(seated)-1,round((u-.65)/.35*(len(seated)-1)))
        actor = seated[index]
        box = actor.getbbox()
        actor = actor.crop(box)
        feet = box[3]
    else:
        # Bring the knees up and let the hem trail, keeping head and hands recognizable.
        split = actor.height*2//3
        hem = actor.crop((0,split,actor.width,actor.height))
        hem = hem.resize((hem.width,max(1,hem.height-round(8*lift))), Image.Resampling.NEAREST)
        pose = Image.new("RGBA",(actor.width+6,split+hem.height))
        pose.paste(actor.crop((0,0,actor.width,split)),(3,0))
        for row in range(hem.height):
            drag = round(-dx*(2+.8*breeze)*lift*row/max(1,hem.height-1))
            pose.paste(hem.crop((0,row,hem.width,row+1)),(3+drag,split+row))
        actor = pose
        box = (box[0]-3,box[1],box[2],box[3])
    result.alpha_composite(actor,(box[0]+round(dx*lift),feet-actor.height))
    return result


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
            # Stretch side-on quadrupeds about their foot anchor; keep front views narrow.
            if name.startswith(("herbivore_", "predator_")) and name.endswith(("_east", "_west")):
                bounds = pose.getbbox()
                if bounds:
                    half_span = max(SIZE / 2 - bounds[0], bounds[2] - SIZE / 2)
                    factor = min(1.32, (SIZE / 2 - 1) / max(1, half_span))
                    pose = pose.transform(pose.size, Image.Transform.AFFINE,
                                          (1/factor, 0, SIZE/2*(1-1/factor), 0, 1, 0),
                                          resample=Image.Resampling.NEAREST)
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
    # Eight consecutive tiles per run; aligned addresses survive half-float instance data.
    tiles.extend([None] * (-len(tiles) % 8))
    for name in art["actorVariants"]["cultivator"]:
        trim = {"cultivator_plum":"#ab7087","cultivator_sage":"#79aa98"}.get(name,"#859cc0")
        for direction in ("south","west","east","north"):
            actor = art["characters"][name]
            index = actor["clips"]["idle"]["directions"][direction][0]
            x,y = index % actor["columns"] * SIZE,index // actor["columns"] * SIZE
            with Image.open(output/actor["file"]) as sheet:
                body = sheet.crop((x,y,x+SIZE,y+SIZE)).convert("RGBA")
            seated = None
            med = art.get("meditation", {})
            settle = med.get("clips", {}).get(f"{name}_settle_{direction}")
            if settle:
                seated = []
                with Image.open(output/med["file"]) as sheet:
                    for index in range(settle[0],settle[0]+settle[1]):
                        x,y = index % med["columns"]*SIZE,index // med["columns"]*SIZE
                        seated.append(sheet.crop((x,y,x+SIZE,y+SIZE)).convert("RGBA"))
            for mode in ("float","sword"):
                for stage in ("rise","glide","land","land_seated"):
                    clips[f"{name}_{mode}_{stage}_{direction}"] = [len(tiles),8,8]
                    tiles.extend(flight_pose(body,seated,direction,mode=="sword",stage,i,trim) for i in range(8))
    with Image.open(output / "food_meat.png") as meat:
        for source in ("herbivore", "predator"):
            for stage in ("fresh", "decaying"):
                tiles.extend([None] * (-len(tiles) % 4))
                pose = remains_pose(source, stage == "decaying", output, art)
                pose.alpha_composite(meat, (36, 45))
                pack(f"remains_{source}_{stage}_food", pose, 1, [0], 0)
    with Image.open(output / "yao-beasts.png") as beasts:
        for i,name in enumerate(("yao_stag","yao_stag_seated","yao_lynx","yao_lynx_seated")):
            tiles.extend([None] * (-len(tiles) % 4))
            pack(name, beasts, 4, [i], 0)
            tiles.extend([None] * (-len(tiles) % 4))
            pose = beasts.crop((i*SIZE, 0, (i+1)*SIZE, SIZE))
            pack(name+"_west", pose.transpose(Image.Transpose.FLIP_LEFT_RIGHT), 1, [0], 0)
    if __package__:
        from .paint_villager_work import pack_villagers
    else:
        from paint_villager_work import pack_villagers
    pack_villagers(output, art, pack)
    if __package__:
        from .paint_quarter_walk import PALETTES, combat_pose, quarter_pose
    else:
        from paint_quarter_walk import PALETTES, combat_pose, quarter_pose
    # People use painted three-quarter poses. Animals turn their side profiles into depth.
    for key, (first, count, fps) in list(clips.items()):
        yao = key in ("yao_stag", "yao_lynx")
        if not yao and not (key.endswith("_east") and any(
                tag in key for tag in ("_walk_", "_flee_", "_carry_", "_glide_"))):
            continue
        stem = key if yao else key[:-5]
        for dy, vertical in ((-1,"north"), (1,"south")):
            for dx, horizontal in ((-1,"west"), (1,"east")):
                side = key + ("_west" if dx < 0 else "") if yao else stem+"_"+horizontal
                front = stem+"_"+vertical
                human = key.startswith(("mortal_", "cultivator_")) and front in clips
                start, n, speed = clips[front if human else side]
                length = 4 if yao else n
                tiles.extend([None] * (-len(tiles) % 8))
                if len(tiles) % COLUMNS + length > COLUMNS:
                    tiles.extend([None] * (-len(tiles) % COLUMNS))
                clips[stem+"_"+vertical+horizontal] = [len(tiles), length, 6 if yao else speed]
                character = next((name for name in PALETTES if stem.startswith(name+"_")), None)
                for frame in range(length):
                    if character:
                        face = quarter_pose(character, dy < 0, dx < 0, frame, length, stem[len(character)+1:])
                        tiles.append(Image.alpha_composite(shadow, face))
                        continue
                    pose = tiles[start + frame % n]
                    sway = round(sin(2*pi*frame/length)*1.5)
                    tilt = dx*dy*.28
                    matrix = (1.20, 0, 32*(1-1.20), -tilt, 1, tilt*32 + (sway if yao else 0))
                    tiles.append(pose.transform(pose.size, Image.Transform.AFFINE, matrix,
                                                resample=Image.Resampling.NEAREST))
    for tree_name in art["propVariants"]["tree"]:
        original = Image.open(output / (tree_name + ".png")).convert("RGBA")
        wilt = browsed_tree(tree_name, original, False)
        # Only recolour leaf pixels retained from the crown; the bark keeps its identity.
        for row in range(SIZE):
            for column in range(SIZE):
                color = wilt.getpixel((column, row))
                if color[3] and color == original.getpixel((column, row)):
                    r, g, b, alpha = color
                    light = (r + 2*g + b) // 4
                    wilt.putpixel((column, row), (min(255, light+38), light, light//2, alpha))
        tiles.extend([None] * (-len(tiles) % 8))
        pack(tree_name+"_wilting", wilt, 1, [0], 0)
    for name in art["actorVariants"]["cultivator"]:
        for action in ("palm_cast", "sword_cut"):
            for direction in ("north","south","east","west","northeast","northwest","southeast","southwest"):
                tiles.extend([None] * (-len(tiles) % 8))
                clips[f"{name}_{action}_{direction}"] = [len(tiles),8,8]
                clips[f"{name}_{action}_ready_{direction}"] = [len(tiles),1,0]
                character = art["characters"][name]
                facing = direction if direction in ("north","south") else ("west" if "west" in direction else "east")
                source_frames = character["clips"]["attack"]["directions"][facing]
                with Image.open(output / character["file"]) as sheet:
                    for phase, index in enumerate((0, 1, 2, 4, 5, 3, 1, 0)):
                        cell = source_frames[min(index, len(source_frames)-1)]
                        x = cell % character["columns"] * SIZE
                        y = cell // character["columns"] * SIZE
                        body = sheet.crop((x,y,x+SIZE,y+SIZE)).convert("RGBA")
                        pose = combat_pose(body, name, direction, phase, action == "sword_cut")
                        tiles.append(Image.alpha_composite(shadow, pose))
    # A clip never crosses a logical 32-tile row. Pair rows to keep both texture
    # dimensions below the 8192 limit as the directional library grows.
    output_columns = 2 * COLUMNS
    atlas = Image.new("RGBA", (output_columns * SIZE, ((len(tiles) + output_columns - 1) // output_columns) * SIZE))
    for index, tile in enumerate(tiles):
        if tile:
            atlas.paste(tile, (SIZE * (index % output_columns), SIZE * (index // output_columns)))
    # Summer watches this directory. Finish encoding before publishing the PNG.
    temporary_atlas = output / ".world_entity_atlas.tmp"
    atlas.save(temporary_atlas, format="PNG")
    temporary_atlas.replace(output / "world_entity_atlas.png")
    (output / "world_entity_atlas.json").write_text(json.dumps(clips,indent=2)+"\n")


if __name__ == "__main__":
    target = Path(__file__).resolve().parents[1] / "summer-scene/assets/art"
    build(target, json.loads((target / "manifest.json").read_text()))
