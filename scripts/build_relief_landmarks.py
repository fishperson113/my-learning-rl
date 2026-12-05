"""Paint the relief kit: two cliff faces, two slopes and two exposed root silhouettes."""
from pathlib import Path
import random
from PIL import Image, ImageDraw


def build():
    atlas = Image.new("RGBA", (192, 32))
    for variant in range(6):
        rng = random.Random(211 + variant)
        tile = Image.new("RGBA", (32, 32))
        d = ImageDraw.Draw(tile)
        if variant < 2:
            d.rectangle((0, 0, 31, 31), fill="#645746")
            for x in range(-5, 35, 7):
                shift = rng.randint(-2, 2)
                d.polygon([(x, 3), (x+7, 3), (x+5, 12), (x+shift+2, 17), (x-1, 14)], fill="#9d8966")
                d.polygon([(x+6, 5), (x+8, 5), (x+5, 18), (x+3, 22), (x+2, 16)], fill="#504b3e")
                d.polygon([(x-2, 21), (x+2, 17), (x+8, 18), (x+6, 22), (x+1, 25)], fill="#84745b")
            d.polygon([(0, 0), (31, 0), (31, 4), (24, 4), (22, 6), (12, 4), (7, 7), (0, 4)], fill="#b3ac74")
            d.line([(0, 1), (8, 2), (13, 1), (22, 3), (31, 1)], fill="#777e4c", width=2)
            for _ in range(18):
                x,y=rng.randrange(32),rng.randrange(25,32)
                d.line((x,y,x+2,y),fill="#a09473")
        elif variant < 4:
            # A pale worn surface and scattered grit, with its open axis pointing uphill.
            d.polygon([(5,0),(26,0),(29,10),(28,20),(31,31),(1,31),(5,18),(3,9)],fill=(171,151,103,140))
            for _ in range(18):
                x,y=rng.randrange(4,28),rng.randrange(32)
                d.line((x,y,x+rng.randrange(1,4),y),fill=rng.choice(["#bfa97c","#92825b","#cebd91"]))
            for x,y in ((4,6),(28,14),(2,26)):
                d.polygon([(x-1,y+1),(x,y-2),(x+3,y-1),(x+4,y+1)],fill="#737452")
        else:
            bamboo = variant == 5
            bark = "#67543c" if not bamboo else "#657047"
            d.ellipse((2,18,30,26),fill=(37,39,30,128))
            d.polygon([(11,4),(20,2),(20,14),(24,18),(31,21),(29,23),(21,21),(16,19),(12,23),(7,26),(7,22),(11,17),(6,20),(1,20),(5,17),(11,14)],fill="#494537")
            d.polygon([(13,3),(19,2),(17,15),(20,18),(26,20),(20,19),(15,17),(12,21),(9,22),(13,15)],fill=bark)
            d.line([(15,5),(14,14),(9,18),(5,19)],fill="#ae9065",width=2)
            d.line([(18,10),(18,15),(23,19),(28,20)],fill="#937d54")
            if bamboo:
                for y in (6,11): d.line((12,y,19,y-1),fill="#a5a369")
        atlas.paste(tile,(variant*32,0))
    atlas.save(Path(__file__).resolve().parents[1]/"summer-scene/assets/art/relief_landmarks.png")


if __name__ == "__main__":
    build()
