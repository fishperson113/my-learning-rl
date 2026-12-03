"""Two seamless 96 px pixel-art ground swatches for the valley's depleted qi."""
import math
import random
from PIL import Image, ImageDraw


def paint_depleted_ground(output):
    side = 96
    atlas = Image.new("RGB", (side * 2, side))
    for stage, palette in enumerate([
        ["#615e50", "#75715b", "#847d64", "#92886c", "#a49a78"],
        ["#383840", "#4b4850", "#59545a", "#696066", "#776e70"],
    ]):
        rng = random.Random(713 + stage)
        swatch = Image.new("RGB", (side, side))
        brush = ImageDraw.Draw(swatch)
        sites = [(x+rng.randrange(3,16), y+rng.randrange(3,16))
                 for y in range(0,side,24) for x in range(0,side,24)]
        for y in range(side):
            for x in range(side):
                a, b = x*math.tau/side, y*math.tau/side
                tone = math.sin(3*a+b)+.65*math.cos(2*b-a)+.4*math.sin(7*a-5*b)+rng.uniform(-.3,.3)
                color = palette[sum(tone > v for v in (-1.3,-.4,.5,1.5))]
                if stage:
                    # Periodic Voronoi edges break into hairline fissures and chalky lips.
                    wx, wy = x+1.5*math.sin(3*b+a), y+1.4*math.cos(4*a-b)
                    distances = sorted(math.hypot((wx-u+48)%96-48,(wy-v+48)%96-48) for u,v in sites)
                    crack = distances[1]-distances[0]
                    if crack < .85 and tone < 1.4:
                        color = "#35313a"
                    elif crack < 1.9 and tone < .5:
                        color = "#82777a"
                brush.point((x,y), fill=color)
        for _ in range(17 if stage else 50):
            x, y = rng.randrange(side), rng.randrange(side)
            h = rng.randrange(3,8)
            for dx in (-side,0,side):
                for dy in (-side,0,side):
                    px, py = x+dx, y+dy
                    if stage:
                        brush.line([(px-3,py),(px,py-2),(px+3,py-1)],fill="#413c42")
                        brush.line((px,py-2,px+2,py-2),fill="#a1938c")
                    else:
                        brush.line([(px-3,py-h+2),(px,py),(px+1,py-h)],fill="#5b5849")
                        brush.line((px+1,py-1,px+3,py-h+2),fill="#b4a886")
        atlas.paste(swatch, (stage*side,0))
    atlas.save(output / "depleted_ground.png")
    paint_dual_edges(output)


def paint_dual_edges(output):
    """16 corner cases, TL/TR/BL/BR bits 1/2/4/8. Corners are ground-cell centres."""
    tile = 24
    atlas = Image.new("L", (4 * tile, 4 * tile))
    for case in range(16):
        corners = [float(bool(case & bit)) for bit in (1, 2, 4, 8)]
        for y in range(tile):
            for x in range(tile):
                u, v = (x + .5) / tile, (y + .5) / tile
                # Ease across cell centres to round the corners of small patches.
                u, v = u*u*(3-2*u), v*v*(3-2*v)
                top = corners[0]*(1-u) + corners[1]*u
                bottom = corners[2]*(1-u) + corners[3]*u
                weight = top*(1-v) + bottom*v
                # Keep diagonally touching islands separate through the saddle.
                if case in (6, 9):
                    weight -= .12 * (4*u*(1-u)) * (4*v*(1-v))
                coverage = max(0., min(1., (weight-.37)/.26))
                atlas.putpixel((case%4*tile+x, case//4*tile+y), round(coverage*255))
    atlas.save(output / "ground_dual_edges.png")
