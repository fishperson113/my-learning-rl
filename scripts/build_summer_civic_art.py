"""Paint the valley's faction heraldry and event-driven conflict effects."""
from pathlib import Path
import math

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1] / "summer-scene/assets/art"
FRAMES = 8


def generate(output):
    banner = Image.new("RGBA", (32, 16))
    pen = ImageDraw.Draw(banner)
    pen.polygon([(7,0),(14,6),(12,11),(7,15),(2,11),(0,6)],fill="#273d38")
    pen.polygon([(7,2),(12,6),(7,13),(2,6)],fill="#69ae9a")
    pen.line([(4,7),(6,9),(10,5)],fill="#fff0c9",width=2)
    pen.polygon([(17,1),(30,1),(30,14),(25,11),(22,15),(21,11),(17,13)],fill="#482e32")
    pen.polygon([(19,3),(28,3),(28,10),(25,8),(22,12),(21,8),(19,9)],fill="#be6656")
    pen.line([(21,5),(24,7),(27,4)],fill="#f4ba7a")
    banner.save(output / "faction_marks.png")

    keys = ("village_burn","sect_raid","demonic_drain","village_defend","village_rebuild")
    atlas = Image.new("RGBA",(FRAMES*64,len(keys)*64))
    for row,event in enumerate(keys):
        for i in range(FRAMES):
            cell = Image.new("RGBA",(64,64))
            d = ImageDraw.Draw(cell)
            t = i/(FRAMES-1)
            envelope = math.sin(math.pi*(i+1)/(FRAMES+1))
            if event == "village_burn":
                for k,(x,h) in enumerate([(18,15),(26,24),(35,18),(45,13)]):
                    lean = round(math.sin(i*.9+k)*3)
                    y = 49-k%2*4
                    tip = y-round(h*envelope)
                    d.polygon([(x-6,y),(x-5,tip+6),(x-1,tip+10),(x+lean,tip),
                               (x+5,tip+6),(x+6,y-2),(x+3,y+2)],fill="#ab4b36")
                    d.polygon([(x-3,y),(x-1,y-5),(x+lean,y-round(h*envelope*.62)),
                               (x+3,y-3),(x+2,y)],fill="#e29a47")
                    if 1 < i < 6:
                        d.line((x,y-1,x+1,y-4),fill="#ffe199",width=2)
                    d.rectangle((x+lean,tip-4,x+lean+1,tip-3),fill="#bf976b")
            elif event == "sect_raid":
                spread = round(3+13*envelope)
                for side in (-1,1):
                    d.line([(32+side*spread,26),(32,43),(32-side*4,48)],
                           fill="#613f42",width=4)
                    d.line([(32+side*spread,25),(32,42)],fill="#e9c9a0",width=2)
                    d.line([(32+side*2,45),(32-side*6,39)],fill="#c78156",width=2)
            elif event == "demonic_drain":
                for k in range(3):
                    points = []
                    for j in range(7):
                        y = 47-j*3
                        x = round(32+math.sin(j*.6+k*2+i*.8)*(8-j*.6)*envelope)
                        points.append((x,y))
                    d.line(points,fill=("#9e5254","#d57d64","#efb684")[k],width=2)
            elif event == "village_defend":
                radius = round(5+11*envelope)
                d.line([(32-radius,32),(32,28),(32+radius,32),(32+radius-2,42),
                        (32,51),(34-radius,42),(32-radius,32)],fill="#9fd1ab",width=2)
                d.line([(26,39),(31,44),(39,35)],fill="#ffedb9",width=2)
            else:
                y = 49-round(11*t)
                d.line([(19,y),(32,y-9),(45,y)],fill="#ecd9a0",width=3)
                d.line([(23,y),(23,y+7),(41,y+7),(41,y)],fill="#8cb294",width=2)
            atlas.paste(cell,(i*64,row*64))

    effects = {key:dict(frames=list(range(row*FRAMES,(row+1)*FRAMES)),fps=10,loop=False)
               for row,key in enumerate(keys)}
    effects["sect_rebuild"] = effects["village_rebuild"]
    if __package__:
        from .paint_settlement_vfx import paint_work
    else:
        from paint_settlement_vfx import paint_work
    paint_work(atlas, effects).save(output / "civic_vfx.png")
    return dict(file="civic_vfx.png",frameSize=[64,64],pivot=[32,52],columns=FRAMES,
                factionMarks="faction_marks.png",effects=effects)


if __name__ == "__main__":
    generate(ROOT)
