"""Pixel animation for the seven Heaven interventions shown by the film camera."""
import math
from pathlib import Path

from PIL import Image, ImageDraw


def generate(output, colors):
    atlas = Image.new("RGBA", (8 * 64, len(colors) * 64))
    rows = {}
    for row, (power, tint) in enumerate(colors.items()):
        rows[power] = row
        for frame in range(8):
            sprite = Image.new("RGBA", (64, 64))
            pen = ImageDraw.Draw(sprite)
            phase = math.tau * frame / 8
            lift = round(2 * math.sin(phase))
            dark = "#374742"
            light = "#fff4c9"

            def shape(points, color=tint):
                pen.polygon([(x, y + lift) for x, y in points], fill=color, outline=dark)

            if power == "support_village":
                # Bowed heads of rice with alternating, overlapping grains.
                for base, height in [(24, 22), (32, 15), (39, 21)]:
                    bend = round(2 * math.sin(phase + base))
                    pen.line([(30, 49), (base, 31), (base + bend, height)], fill="#927540", width=2)
                    for j in range(4):
                        x, y = base + bend, height + j * 3
                        side = 1 if j % 2 else -1
                        shape([(x,y),(x+side*5,y-4),(x+side*6,y),(x+side*2,y+3)], "#fbd77a")
                shape([(24,39),(35,37),(37,40),(26,43)], "#d9944f")
            elif power == "smooth_qi":
                for k in range(3):
                    path = []
                    for n in range(26):
                        u = n / 25
                        angle = phase + k * math.tau/3 + 2.8*u
                        path.append((32 + math.cos(angle)*(5+19*u), 32 + math.sin(angle)*(4+13*u)-8*u))
                    pen.line(path, fill="#25675f", width=5)
                    pen.line(path, fill=tint, width=3)
                    pen.line(path[-9:], fill="#cef9dc", width=2)
            elif power == "tribulation":
                shape([(12,21),(17,15),(23,16),(29,11),(38,13),(42,17),(49,17),(53,23),(47,26),(16,26)], "#796f99")
                bend = (0,1,2,0,-2,-1,0,1)[frame]
                shape([(34,21),(23+bend,35),(31,34),(25,51),(44-bend,29),(35,30),(41,21)], "#e4d1ff")
                pen.line([(26,34+lift),(33,31+lift),(29,41+lift)], fill=light)
            elif power == "create_species":
                for side in (-1,1):
                    tip = 22 + lift
                    shape([(32,44),(32+side*5,29),(32+side*18,tip),(32+side*15,34),(32+side*7,40)], "#9dd18a")
                shape([(30,45),(26,32),(32,19),(38,31),(34,45)], "#d4e6a2")
                pen.line((32,43+lift,32,29+lift),fill="#618957",width=2)
            elif power == "change_terrain":
                for x,y,h in [(17,41,12),(42,40,17),(29,45,25)]:
                    shape([(x-8,y),(x-2,y-h),(x+4,y-h-3),(x+10,y-3),(x+6,y+1)])
                    shape([(x-2,y-h),(x+4,y-h-3),(x+10,y-3),(x+3,y-6)], "#987962")
            elif power == "modify_blueprint":
                shape([(17,19),(42,17),(46,23),(43,40),(19,43),(17,40)], "#d9c2ba")
                for x,y in [(18,20),(43,39)]:
                    shape([(x-3,y-3),(x+2,y-4),(x+4,y+2),(x-1,y+4)], "#a995bb")
                pen.line([(23,34+lift),(28,28+lift),(32,32+lift),(37,24+lift)],fill="#806587",width=2)
            else:  # Paper crane for the guidance destination.
                wing = round(6 * math.cos(phase))
                shape([(16,39),(27,32),(23,16+wing),(35,28),(46,19),(43,28),(52,25),(40,36),(31,40)], "#d3e4e3")
                shape([(19,40),(30,32),(35,29),(32,37)], "#86abba")
            for k in range(4):
                x = 10 + (k*13 + row*5) % 45
                y = 48 - (frame*2+k*9) % 35
                pen.point((x,y), fill=light)
                if (frame+k)%4 == 0:
                    pen.line((x-1,y,x+1,y),fill=light)
                    pen.line((x,y-1,x,y+1),fill=light)
            atlas.alpha_composite(sprite, (frame*64, row*64))
    atlas.save(Path(output) / "heaven_casts.png")
    generate_hand(output)
    generate_pinch_hand(output)
    return {"pinchFile":"heaven_pinch.png", "handFile":"heaven_hand.png", "file":"heaven_casts.png", "columns":8, "frameSize":64, "fps":8, "rows":rows}
def generate_hand(output):
    """A jade-cuffed pointing hand. The index fingertip is the cast anchor."""
    atlas = Image.new("RGBA", (64 * 8, 64))
    for frame, curl in enumerate([4, 3, 2, 1, 0, 0, 1, 2]):
        image = Image.new("RGBA", (64, 64))
        d = ImageDraw.Draw(image)
        # Dorsal view, index extended, other three fingers folded inward.
        line = "#433e41"
        d.polygon([(32,17),(41,13),(51,21),(48,31),(39,40),(34,42),
                   (30,41),(27,38),(24,38),(22,35),(25,30),
                   (13+curl,44-curl),(9+curl,46-curl),(6+curl,45-curl),
                   (7+curl,41-curl),(24,20),(27,17)],
                  fill="#dfa77c", outline=line, width=2)
        d.polygon([(12+curl,40-curl),(25,22),(30,20),(28,25),(16+curl,39-curl),(10+curl,44-curl)],fill="#ffe3ad")
        d.polygon([(29,20),(38,17),(44,21),(40,25),(34,24)],fill="#f7d4a3")
        for x,y in [(24,33),(29,36),(34,37)]:
            d.line([(x,y),(x+4,y-5),(x+7,y-5)],fill="#966f62",width=2)
            d.line([(x+2,y),(x+5,y-3)],fill="#f1c398")
        d.polygon([(38,13),(44,6),(58,17),(51,26)],fill="#5d9485",outline=line,width=2)
        d.line([(39,14),(50,23),(52,21)],fill="#ebc87c",width=2)
        d.polygon([(43,8),(50,1),(63,4),(63,16),(57,20)],fill="#415c60",outline=line,width=2)
        d.line([(47,7),(56,14),(61,11)],fill="#91ad95",width=2)
        d.polygon([(44,13),(47,10),(51,13),(48,17)],fill="#b3e6c7",outline="#365953")
        atlas.alpha_composite(image,(frame*64,0))
    atlas.save(Path(output) / "heaven_hand.png")
def generate_pinch_hand(output):
    """Two fingers descend from a jade cuff, closing around the centre of a cell."""
    atlas = Image.new("RGBA", (8*64, 64))
    for frame, gap in enumerate((13, 12, 10, 8, 6, 4, 3, 2)):
        image = Image.new("RGBA", (64, 64))
        d = ImageDraw.Draw(image)
        edge, shade, skin, light = "#473e41", "#bb876b", "#e0ae86", "#ffe1ad"
        # Folded fingers behind the thumb and index.
        d.polygon([(24,19),(35,11),(48,17),(45,31),(39,38),(34,35),(33,30),
                   (29,35),(23,31)], fill=shade, outline=edge,width=2)
        for x,y in [(28,27),(34,29),(38,25)]:
            d.line([(x,y),(x+3,y+3),(x+5,y)],fill="#986d5d",width=2)
        left,right=31-gap,32+gap
        d.polygon([(25,19),(32,20),(30,27),(left-2,36),(left,43),(left+2,46),
                   (left,48),(left-4,46),(left-8,37),(left-7,32)],fill=skin,outline=edge,width=2)
        d.line([(26,22),(left-4,35),(left-2,41)],fill=light,width=2)
        d.polygon([(37,17),(44,17),(47,24),(right+6,33),(right+4,42),(right+1,47),
                   (right-2,47),(right-3,44),(right,38),(right,32),(35,26)],fill=skin,outline=edge,width=2)
        d.line([(42,23),(right+3,33),(right,42)],fill=light,width=2)
        d.polygon([(32,15),(39,5),(55,13),(48,24)],fill="#649b8b",outline=edge,width=2)
        d.line([(34,15),(47,22)],fill="#eaca83",width=2)
        d.polygon([(38,7),(45,0),(58,1),(63,8),(55,15)],fill="#435e61",outline=edge,width=2)
        d.polygon([(39,13),(43,10),(47,13),(43,17)],fill="#bce6c8",outline="#416458")
        atlas.alpha_composite(image,(frame*64,0))
    atlas.save(Path(output)/"heaven_pinch.png")
