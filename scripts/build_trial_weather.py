"""Generate the looping pixel clouds and hand-shaped lightning paths used in trials."""
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw


# Each lobe describes the centre and two radii within a 96 x 64 frame.
CLOUDS = [
    [(26,32,24,8),(44,25,25,11),(61,23,19,15),(72,30,17,9),(47,36,28,9)],
    [(17,31,14,8),(32,23,16,13),(50,32,24,11),(65,27,16,11),(76,35,17,7)],
    [(27,24,23,8),(53,21,29,9),(67,29,24,8),(43,34,25,8),(47,40,14,7),(50,46,7,4)],
    [(15,32,13,8),(30,31,17,14),(37,24,14,13),(65,32,19,9),(73,26,15,12),(83,34,10,7)],
]
PALETTES = [
    ["#282a3c","#39394c","#47495a","#5d6070","#787d88","#9b9eaa"],
    ["#302c40","#413a50","#53495d","#685b70","#857485","#a1939d"],
    ["#272f3c","#354354","#455466","#596b79","#748790","#95a4a9"],
    ["#302e40","#423f53","#534f63","#686579","#838091","#a2a0ad"],
]
PATHS = [
    [(-12,4),(-3,18),(-11,28),(6,38),(0,57)],
    [(21,5),(9,19),(14,24),(-7,40),(0,57)],
    [(-24,4),(-18,16),(-22,23),(-3,33),(-8,42),(0,57)],
    [(3,4),(-10,19),(1,22),(-5,36),(4,41),(0,57)],
    [(25,4),(11,14),(14,23),(-3,32),(7,34),(0,57)],
    [(-5,4),(12,13),(7,24),(16,29),(-3,43),(0,57)],
]


def cloud(index, frame):
    phase = frame * pi / 4
    image = Image.new("RGBA", (96,64))
    pixels = image.load()
    palette = [tuple(bytes.fromhex(c[1:]))+(255,) for c in PALETTES[index]]
    for y in range(8,52):
        for x in range(96):
            ripple = sin(x*.39+y*.21+phase)*.07 + sin(x*.23-y*.33-phase)*.055
            density = max(1-((x-cx-1.4*sin(phase+j))/rx)**2
                          -((y-cy-cos(phase+j))/ry)**2
                          for j,(cx,cy,rx,ry) in enumerate(CLOUDS[index])) + ripple
            if density <= 0:
                continue
            rolls = sin(y*.44 + 1.75*sin(x*.12+sin(phase)*.25))
            light = .50 + (29-y)*.028 + rolls*.15 + density*.12 + ripple
            tone = max(0,min(5,int(light*5)))
            pixels[x,y] = palette[tone]
    return image


def bolt(index, frame):
    image = Image.new("RGBA",(96,64))
    draw = ImageDraw.Draw(image)
    path = [(48+x,y) for x,y in PATHS[index]]
    count = len(path) if frame >= 2 else 2+frame
    alpha = [130,200,255,215,250,150,85,30][frame]
    points = path[:count]
    for j,(x,y) in enumerate(points[1:-1],1):
        side = -1 if (index+j)%2 else 1
        tip = (x+side*(9+j%3*4),y+8+j%2*3)
        draw.line([(x,y),(x+side*7,y+2),tip],fill=(180,157,231,alpha),width=1+int(frame==2))
    draw.line(points,fill=(143,115,201,alpha//2),width=5 if frame in (2,4) else 3)
    draw.line(points,fill=(213,195,255,alpha),width=3 if frame in (2,4) else 1)
    if frame in (1,2,4):
        draw.line(points,fill=(255,251,220,alpha),width=1)
    return image


if __name__ == "__main__":
    atlas = Image.new("RGBA",(8*96,10*64))
    for frame in range(8):
        for row in range(10):
            tile = cloud(row,frame) if row < 4 else bolt(row-4,frame)
            atlas.paste(tile,(frame*96,row*64))
    atlas.save(Path(__file__).resolve().parents[1]/"summer-scene/assets/art/trial_weather.png")
