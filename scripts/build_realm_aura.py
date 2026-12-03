"""Generate the transparent pixel atlas. Rows 0-2 idle, 3-5 paid strikes, 6 unranked."""
from math import cos, sin, pi
from pathlib import Path
from PIL import Image, ImageDraw

atlas = Image.new("RGBA", (384,336))
colors = [(122,209,227), (102,222,168), (255,200,96), (200,206,232)]
for row in range(7):
    rank = row % 3 if row < 6 else 3
    for frame in range(8):
        tile = Image.new("RGBA",(48,48))
        draw = ImageDraw.Draw(tile)
        theta = frame*pi/4
        strike = row >= 3
        r = 11+9*(1-(1-frame/7)**2) if strike else 15+sin(theta)
        opacity = int(240*(1-(frame/8)**2)) if strike else 154
        color = (*colors[rank], opacity)
        for n in range(2 + rank % 3):
            angle = theta*.5*(2 if not strike else 1)+n*2*pi/(2+rank%3)
            points = [(round(24+r*cos(angle+t*.07)),round(25+r*(.64 if rank==1 else .82)*sin(angle+t*.07))) for t in range(16)]
            draw.line(points,fill=color,width=2 if strike else 1)
            x,y = points[-1]
            draw.point((x,y),fill=(255,248,212,opacity))
            if strike or rank == 2:
                draw.line((x,y,x+round(3*cos(angle+1)),y+round(3*sin(angle+1))),fill=color)
        if rank == 2:
            draw.ellipse((22,8,26,12),outline=color)
        atlas.paste(tile,(frame*48,row*48))
atlas.save(Path(__file__).resolve().parents[1]/"summer-scene/assets/art/realm_aura.png")
