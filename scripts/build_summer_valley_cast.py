"""Build alternate valley casts, seated meditation poses and concept-derived cliff faces."""
from copy import deepcopy
from pathlib import Path
import json
import math

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
CAST = {
    "mortal": ["mortal_farmer_01", "mortal_straw_hat", "mortal_indigo_kerchief"],
    "cultivator": ["cultivator_robe_01", "cultivator_sage", "cultivator_plum"],
    "herbivore": ["herbivore_deer_01", "herbivore_dapple", "herbivore_russet"],
    "predator": ["predator_wolf_01", "predator_silver", "predator_umber"],
}
# Four original actor sheets contain the pinned LPC male/female bodies and the painted animals.
BASES = [v[0] for v in CAST.values()]
LOOKS = {
    "mortal_straw_hat": BASES[0], "mortal_indigo_kerchief": BASES[1],
    "cultivator_sage": BASES[0], "cultivator_plum": BASES[1],
    "herbivore_dapple": BASES[2], "herbivore_russet": BASES[2],
    "predator_silver": BASES[3], "predator_umber": BASES[3],
}
TONES = {
    "mortal_straw_hat": ("#4a4230","#887f49","#c1aa69"),
    "mortal_indigo_kerchief": ("#283d46","#50697a","#9fa8a2"),
    "cultivator_sage": ("#37434a","#627382","#b7c4ba"),
    "cultivator_plum": ("#493c4a","#825d73","#bf9296"),
    "herbivore_dapple": ("#614532","#9c6844","#d5b786"),
    "herbivore_russet": ("#634133","#b56c45","#daa16e"),
    "predator_silver": ("#475158","#838c86","#c7c6b4"),
    "predator_umber": ("#412f31","#79584a","#a98968"),
}


def tile(sheet, n, columns=8):
    x, y = n % columns * 64, n // columns * 64
    return sheet.crop((x,y,x+64,y+64))


def paint_pose(pic, key, direction, clip):
    bounds = pic.getbbox()
    if not bounds:
        return pic
    left, top, right, bottom = bounds
    mid = (left + right) // 2
    human = key.startswith(("mortal","cultivator"))
    pens = [tuple(bytes.fromhex(color[1:])) for color in TONES[key]]
    px = pic.load()
    for y in range(top, bottom):
        for x in range(left, right):
            r,g,b,a = px[x,y]
            if not a:
                continue
            if human and (y < top+19 or (r > 1.24*g and r-b > 38 and r > 140)):
                continue
            value = .30*r+.53*g+.17*b
            ink = pens[0 if value<86 else 1 if value<164 else 2]
            px[x,y] = (*ink,a)
    d = ImageDraw.Draw(pic)
    if clip == "death":
        return pic
    if key=="mortal_straw_hat":
        d.polygon([(mid-13,top+7),(mid-4,top+1),(mid,top-2),(mid+5,top+1),(mid+13,top+7),(mid+11,top+10),(mid-10,top+10)],fill="#6f5231")
        d.polygon([(mid-11,top+6),(mid,top-1),(mid+10,top+6)],fill="#c8ac6d")
        d.line((mid-11,top+7,mid+12,top+7),fill="#e1c589")
    elif key=="mortal_indigo_kerchief":
        d.polygon([(mid-7,top+4),(mid-4,top),(mid+4,top),(mid+8,top+5),(mid+7,top+8),(mid+1,top+5),(mid-7,top+7)],fill="#506875")
        d.line((mid-5,top+4,mid+4,top+2),fill="#a2b6ae")
        d.polygon([(mid+6,top+5),(mid+12,top+12),(mid+7,top+11)],fill="#384856")
    elif key=="cultivator_sage":
        d.ellipse((mid-5,top-4,mid+3,top+2),fill="#c2b8a6")
        d.line((mid-7,top+1,mid+6,top-2),fill="#ad885b",width=2)
        if direction!="north":
            d.polygon([(mid-3,top+15),(mid+4,top+15),(mid+1,top+24),(mid-2,top+22)],fill="#c7c6b9")
        waist=bottom-14
        d.polygon([(mid-7,waist),(mid+6,waist),(mid+10,bottom-3),(mid+2,bottom-5),(mid-1,waist+3),(mid-3,bottom-4),(mid-10,bottom-4)],fill="#647883")
        d.line((mid-7,waist,mid+6,waist+1),fill="#c3b282",width=2)
    elif key=="cultivator_plum":
        d.line((mid-10,top+5,mid+6,top),fill="#d2ba88",width=2)
        d.ellipse((mid-10,top+2,mid-6,top+6),fill="#c17f82")
    else:
        # Mark fur strictly inside the silhouette; side markings move with the body.
        y=top + (bottom-top)*2//3
        for dx,dy in [(-3,-2),(1,-1),(-1,2),(4,0)]:
            x=mid+dx
            if px[x,y+dy][3]:
                d.line((x,y+dy,min(x+1,right-1),y+dy),fill=TONES[key][2])
        if key=="predator_silver" and direction in ("north","south"):
            d.polygon([(mid-6,y-1),(mid+6,y-1),(mid+4,y+2),(mid+1,y+5),(mid-2,y+2)],fill="#b6bcab")
    return pic


def meditation(output, art):
    keys = {}
    rows = []
    for key in CAST["cultivator"]:
        actor = art["characters"][key]
        source = Image.open(output/actor["file"]).convert("RGBA")
        for direction, indices in actor["clips"]["idle"]["directions"].items():
            standing = tile(source, indices[0], actor["columns"])
            seated = Image.new("RGBA",(64,64))
            # Fold the legs beneath the robe. Hands meet in the lap, and the shoulders rest.
            seated.alpha_composite(standing.crop((0,0,64,39)),(0,9))
            d = ImageDraw.Draw(seated)
            dark, body, light = TONES.get(key,("#35494a","#637e76","#a1b3a0"))
            d.polygon([(25,40),(39,40),(46,47),(46,50),(40,53),(23,53),(17,50),(18,46)],fill=dark)
            d.polygon([(23,44),(31,47),(40,43),(44,48),(38,50),(32,49),(25,51),(20,49)],fill=body)
            d.line([(21,49),(30,47),(38,50)],fill=light)
            if direction!="north":
                d.line([(25,41),(29,45),(35,45),(39,41)],fill=body,width=3)
                d.rectangle((29,43,34,45),fill="#d0a781")
            settle=[standing]
            for h in (43,38):
                folded=Image.new("RGBA",(64,64))
                folded.alpha_composite(standing.crop((0,5,64,57)).resize((64,h),Image.Resampling.NEAREST),(0,53-h))
                settle.append(folded)
            settle.append(seated)
            loop=[]
            for i in range(8):
                buf=Image.new("RGBA",(64,64))
                foreground=Image.new("RGBA",(64,64))
                for lane in range(3):
                    progress=((i+lane*3)%8)/8
                    points=[]
                    for trail in (.16,.08,0):
                        f=max(0,progress-trail)
                        theta=(lane/3 + .46*f)*math.tau
                        radius=27*(1-f)+1
                        points.append((round(32+radius*math.cos(theta)),
                                       round(44+radius*.48*math.sin(theta)-6*(1-f))))
                    # The front of each spiral remains visible across the folded robe.
                    brush=ImageDraw.Draw(foreground if math.sin(theta)>=0 or progress>=.72 else buf)
                    brush.line(points,fill="#65ac9c",width=1)
                    brush.point(points[-1],fill="#c8efcc")
                buf.alpha_composite(seated)
                buf.alpha_composite(foreground)
                if i in (4,5):
                    ImageDraw.Draw(buf).line((30,44,33,44),fill="#a9e3c8")
                loop.append(buf)
            for name,poses,fps in (("settle",settle,8),("cultivate",loop,8)):
                keys[f"{key}_{name}_{direction}"]=[len(rows)*8,len(poses),fps]
                rows.append(poses)
    sheet=Image.new("RGBA",(512,64*len(rows)))
    for r,poses in enumerate(rows):
        for c,pic in enumerate(poses):
            sheet.paste(pic,(64*c,64*r))
    sheet.save(output/"meditation_seated.png")
    return dict(file="meditation_seated.png",columns=8,clips=keys)


def build(output,art):
    for key,base in LOOKS.items():
        actor=deepcopy(art["characters"][base])
        source=Image.open(output/actor["file"]).convert("RGBA")
        sheet=source.copy()
        painted=set()
        for clip,info in actor["clips"].items():
            for direction,indices in info["directions"].items():
                for n in indices:
                    if n in painted: continue
                    pose=paint_pose(tile(source,n,actor["columns"]),key,direction,clip)
                    sheet.paste(pose,(n%actor["columns"]*64,n//actor["columns"]*64))
                    painted.add(n)
        if key == "mortal_indigo_kerchief" and "work" not in actor["clips"]:
            from build_summer_asset_pack import add_farm_poses
            columns = actor["columns"]
            packed = [tile(sheet, n, columns) for n in range(columns * (sheet.height // 64))]
            add_farm_poses(actor["clips"], packed)
            sheet = Image.new("RGBA", (columns * 64, math.ceil(len(packed) / columns) * 64))
            for n, pose in enumerate(packed):
                sheet.paste(pose, (n % columns * 64, n // columns * 64))
        filename=key+".png"
        sheet.save(output/filename)
        kind=next(k for k,names in CAST.items() if key in names)
        actor.update(file=filename,kind=kind,variant=key,source=base+"; authored palette, costume or coat")
        if kind in ("mortal","cultivator"):
            actor["body"]= "female" if base==BASES[1] else "male"
        art["characters"][key]=actor
    art["actorVariants"]=CAST
    art["meditation"]=meditation(output,art)
    concept=Image.open(ROOT/"docs/art/thien-dao-concept-v1.png").convert("RGBA").resize((1125,750),Image.Resampling.NEAREST)
    # Silhouette masks preserve the actual rock strata, moss ledges and sun direction.
    cliffs=[
        ("ridge_terraces",[(240,192),(247,166),(262,157),(269,135),(288,130),(292,113),(314,103),(337,101),(346,108),(348,126),(363,132),(367,146),(379,149),(381,168),(390,178),(384,195),(359,205),(316,200),(278,206)]),
        ("ridge_crags",[(299,144),(309,113),(329,101),(338,77),(358,73),(367,47),(388,38),(411,39),(419,53),(418,73),(428,81),(427,102),(419,116),(400,129),(393,150),(354,154),(326,152)]),
        ("ridge_veined",[(409,162),(414,140),(431,133),(437,116),(452,110),(463,101),(469,82),(484,82),(498,65),(513,49),(526,52),(521,75),(512,91),(500,109),(496,133),(477,147),(455,161),(435,171)]),
        ("ridge_low",[(313,202),(321,184),(339,178),(347,160),(371,157),(384,148),(405,149),(413,155),(412,167),(424,174),(439,176),(446,190),(439,203),(416,211),(381,211),(346,209)]),
        ("ridge_karst",[(181,102),(190,80),(196,62),(206,48),(211,31),(229,27),(243,33),(247,51),(254,61),(251,76),(260,84),(260,99),(252,114),(223,118),(199,114)])]
    for name,points in cliffs:
        mask=Image.new("L",concept.size)
        ImageDraw.Draw(mask).polygon(points,fill=255)
        pic=concept.copy();pic.putalpha(mask);pic=pic.crop(mask.getbbox())
        pic.thumbnail((60,51),Image.Resampling.NEAREST)
        alpha=pic.getchannel("A")
        pic=pic.convert("RGB").quantize(colors=32).convert("RGBA");pic.putalpha(alpha)
        dest=Image.new("RGBA",(64,64))
        dest.alpha_composite(pic,((64-pic.width)//2,53-pic.height))
        dest.save(output/(name+".png"))
    art["ridgeVariants"]=[name+".png" for name,_ in cliffs]


if __name__=="__main__":
    from build_summer_ambient_motion import build as ambient
    from build_summer_world_atlas import build as world
    output=ROOT/"summer-scene/assets/art"
    manifest=output/"manifest.json"
    art=json.loads(manifest.read_text())
    build(output,art)
    art["ambientMotion"]=ambient(output,art)
    world(output,art)
    manifest.write_text(json.dumps(art,indent=2)+"\n")
