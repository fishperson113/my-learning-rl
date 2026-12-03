"""Bake three rank crests, three ascent auras and a gathering storm into a pixel atlas."""
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw


def build():
    atlas = Image.new("RGBA", (8*64, 7*64))
    palettes = [("#354e48", "#86d4bd"), ("#383658", "#c1aff1"), ("#604625", "#f4ce77")]
    for frame in range(8):
        u = frame / 7
        for rank, (edge, light) in enumerate(palettes):
            crest = Image.new("RGBA", (64, 64))
            d = ImageDraw.Draw(crest)
            if rank == 0:
                d.polygon([(32,7),(45,30),(32,55),(19,30)], fill=edge)
                d.polygon([(32,14),(39,30),(32,45),(25,30)], fill=light)
            elif rank == 1:
                for shift in (0,18):
                    d.polygon([(8,23+shift),(32,6+shift),(56,23+shift),(52,32+shift),
                               (32,19+shift),(12,32+shift)],fill=edge)
                    d.line([(12,24+shift),(32,11+shift),(52,24+shift)],fill=light,width=5)
            else:
                d.ellipse((9,9,55,55),fill=edge)
                d.ellipse((15,15,49,49),outline=light,width=5)
                d.ellipse((25,25,39,39),fill="#fff1b5")
            atlas.paste(crest,(frame*64,rank*64))
            aura = Image.new("RGBA",(64,64))
            d = ImageDraw.Draw(aura)
            radius = 4 + round(26*(1-(1-u)**2))
            opacity = round(240*(1-u))
            tint = tuple(bytes.fromhex(light[1:])) + (opacity,)
            d.ellipse((32-radius,39-radius//3,32+radius,39+radius//3),outline=tint,width=2)
            for ray in range(8):
                angle = 2*pi*ray/8
                x,y = round(32+radius*cos(angle)),round(35+radius*.76*sin(angle)-7*u)
                d.line((x,y,x+round(3*cos(angle)),y+round(4*sin(angle))),fill=tint,width=2)
            atlas.paste(aura,(frame*64,(rank+4)*64))
        cloud = Image.new("RGBA",(64,64))
        d = ImageDraw.Draw(cloud)
        for x,y,r in [(13,35,9),(23,29,12),(36,24,13),(47,30,11),(53,35,8)]:
            r=round(r*(.55+.45*u))
            d.ellipse((x-r,y-r,x+r,y+r), fill="#353448",outline="#5d596e",width=2)
        d.ellipse((9,29,56,40),fill="#3e3d51")
        if frame in (5,7):
            d.line([(39,29),(33,34),(37,34),(32,40)],fill="#d0c6e6",width=2)
        atlas.paste(cloud,(frame*64,3*64))
    directory=Path(__file__).resolve().parents[1]/"summer-scene/assets/art"
    atlas.save(directory/"realm_signs.png")


if __name__ == "__main__":
    build()
