"""Paint four three-quarter walking views from the valley character palettes."""

from math import cos, pi, sin

from PIL import Image, ImageDraw

# Coat, shadow, trim, hair and headwear for the six replay characters.
PALETTES = {
    "mortal_farmer_01": ("#ac8754", "#69523c", "#d1b07a", "#44382d", "bald"),
    "mortal_straw_hat": ("#ac9459", "#665636", "#c3ad70", "#46392b", "straw"),
    "mortal_indigo_kerchief": ("#455866", "#293944", "#8497a0", "#28353d", "wrap"),
    "cultivator_robe_01": ("#49606a", "#2c4047", "#a1c1ad", "#28343e", "knot"),
    "cultivator_sage": ("#89998e", "#50686c", "#d4c59b", "#a19a7a", "sage"),
    "cultivator_plum": ("#805966", "#4b394c", "#cea59a", "#2c3440", "pin"),
}


def quarter_pose(name, north, west, frame, count, action):
    coat, shade, trim, hair, headwear = PALETTES[name]
    priest = name.startswith("cultivator")
    ink, skin, blush = "#342e30", "#e8b795", "#bc866e"
    angle = frame * 2 * pi / count + (pi / 2 if west else 0)
    airborne = "glide" in action
    stride = 0 if airborne else round(3 * sin(angle))
    bob = round(abs(cos(angle)) * (2 if "flee" in action else 1))
    im = Image.new("RGBA", (64, 64))
    d = ImageDraw.Draw(im)

    def poly(points, color):
        d.polygon([(x, y + bob) for x, y in points], fill=color, outline=ink)

    def line(points, color, width=1):
        d.line([(x, y + bob) for x, y in points], fill=color, width=width)

    def foot(x, y, phase, color):
        dx, dy = phase, phase * (-1 if north else 1)
        poly(
            [
                (x - 2, 45),
                (x + 2, 45),
                (x + dx + 3, y + dy),
                (x + dx + 5, y + dy + 1),
                (x + dx + 4, y + dy + 3),
                (x + dx - 2, y + dy + 3),
            ],
            color,
        )

    foot(35, 49, -stride, shade)
    foot(29, 51, stride, coat if priest else skin)
    poly([(31, 28), (39, 30), (42, 33), (41, 39), (37, 40), (34, 35)], shade)
    hem = 48 if priest else 43
    poly(
        [
            (28, 27),
            (36, 26),
            (39, 31),
            (37, 37),
            (39, hem - 1),
            (34, hem + 1),
            (30, hem),
            (25, hem + 2),
            (24, hem - 2),
            (27, 35),
            (25, 31),
        ],
        coat,
    )
    if north:
        line([(25, 31), (30, 33), (34, 32)], trim)
        line([(27, 36), (35, 38), (38, 36)], shade, 2)
        line([(29, 37), (27, 42), (29, 44)], trim)
    else:
        line([(32, 27), (36, 31), (29, 37)], trim, 2)
        line([(27, 37), (33, 38), (37, 36)], shade, 2)
        if priest:
            line([(33, 38), (32, 44), (34, 47)], trim)
    if action != "combat":
        swing = -stride
        poly(
            [
                (26, 29),
                (30, 30),
                (31 + swing, 36),
                (29 + swing, 39),
                (24 + swing, 37),
                (24, 33),
            ],
            coat,
        )
        poly(
            [
                (25 + swing, 37),
                (29 + swing, 38),
                (29 + swing, 41),
                (26 + swing, 41),
                (24 + swing, 39),
            ],
            skin,
        )
    # Front view presents one eye, nose and crossed lapel. Rear view presents
    # the crown, ear and nape, with the far cheek hidden by the hairline.
    poly(
        [
            (25, 13),
            (32, 10),
            (38, 12),
            (41, 16),
            (40, 21),
            (42, 23),
            (39, 24),
            (38, 27),
            (33, 29),
            (27, 27),
            (23, 23),
            (22, 18),
        ],
        skin,
    )
    if north:
        poly(
            [
                (23, 16),
                (26, 12),
                (32, 11),
                (38, 13),
                (40, 17),
                (38, 22),
                (35, 25),
                (30, 27),
                (26, 25),
                (23, 23),
            ],
            hair,
        )
        line([(37, 21), (38, 20), (39, 21), (38, 24)], blush, 2)
        line([(27, 25), (31, 27), (34, 26)], shade)
    else:
        poly(
            [
                (22, 18),
                (24, 13),
                (30, 10),
                (36, 11),
                (39, 14),
                (37, 16),
                (32, 15),
                (29, 20),
                (26, 23),
                (23, 22),
            ],
            hair,
        )
        line([(35, 18), (38, 18)], ink)
        line([(37, 20), (37, 21)], "#263e4d", 2)
        line([(40, 21), (41, 22), (40, 23)], blush)
        line([(36, 25), (38, 25)], blush)
    if headwear in ("bald", "sage"):
        poly(
            [
                (24, 16),
                (26, 12),
                (32, 10),
                (37, 12),
                (39, 15),
                (36, 16),
                (30, 15),
                (27, 18),
            ],
            skin,
        )
    if headwear == "straw":
        poly(
            [
                (20, 16),
                (26, 12),
                (31, 8),
                (35, 9),
                (40, 14),
                (44, 16),
                (43, 18),
                (24, 19),
                (20, 18),
            ],
            "#b69a60",
        )
        line([(23, 17), (32, 16), (41, 16)], "#debf82")
    elif headwear in ("knot", "sage", "pin"):
        poly([(25, 13), (23, 10), (25, 7), (30, 7), (32, 10), (31, 13)], hair)
        line([(22, 12), (31, 11)], trim, 2)
        if headwear == "pin":
            line([(21, 14), (33, 8)], "#deb776")
    elif headwear == "wrap":
        line([(24, 14), (29, 12), (37, 13)], trim, 2)
        line([(25, 15), (22, 23), (24, 27)], shade, 2)
    # The sash and pouch sit on the wearer's right hip. The near view exposes
    # them, while the far view shows just the knot at the edge of the coat.
    if west == north:
        if priest:
            line([(28, 37), (26, 41), (27, 45)], trim, 2)
            line([(26, 41), (24, 43)], trim)
        else:
            poly([(26, 36), (30, 36), (31, 40), (27, 41), (25, 39)], shade)
            line([(26, 37), (29, 37)], trim)
    else:
        line([(37, 36), (38, 37)], trim)
    if "sword" in action:
        poly([(16, 54), (35, 52), (48, 49), (39, 54), (20, 56)], "#aecbd1")
        line([(19, 52), (20, 57)], "#b99560", 2)
    if "carry" in action:
        item = action.split("_")[-1]
        fill = {"food": "#ac7950", "wood": "#92704c", "stone": "#909894"}.get(
            item, shade
        )
        poly([(32, 32), (39, 30), (43, 33), (41, 39), (34, 40), (31, 37)], fill)
        line([(35, 32), (38, 39)], trim)
    if west:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return im

def combat_pose(name, direction, frame, blade):
    """A planted rear boot, leading knee and two independently posed sleeves."""
    west = "west" in direction
    north = "north" in direction
    coat, shade, trim, _, _ = PALETTES[name]
    body = quarter_pose(name, north, False, 0, 8, "combat")
    # Shift the head and shoulders over the planted foot, then brake the lunge.
    lean = (0, -2, -4, -4, -2, 4, 7, 3)[frame]
    sink = (0, 1, 3, 4, 3, 2, 1, 0)[frame]
    pose = Image.new("RGBA", (64, 64))
    for y in range(55):
        weight = max(0., min(1., (52-y)/27))
        pose.paste(body.crop((0,y,64,y+1)), (round(lean*weight),y+round(sink*weight)))
    d = ImageDraw.Draw(pose)
    ink, skin = "#332d36", "#edbd9b"
    side = 0.42 if direction in ("north","south") else 1.
    depth = -1 if north else 1 if "south" in direction else 0
    def sleeve(shoulder, elbow, hand, color):
        d.line((shoulder,elbow,hand),fill=ink,width=8)
        d.line((shoulder,elbow,hand),fill=color,width=6)
        x,y=hand
        d.rectangle((x-2,y-2,x+2,y+2),fill=skin,outline=trim)
    x,y=32+lean,31+sink
    reach = (-1,-4,-8,-9,-5,8,15,8)[frame]
    # Leading leg reaches forward on release; the rear leg carries the wind-up.
    toe=35+max(0,lean)
    d.line(((33,43),(toe-2,47),(toe+1,52)), fill=shade,width=5)
    d.line(((toe,52),(toe+5,52)), fill=ink,width=3)
    sleeve((x-4,y),(x-9,y+4),(x-5-reach//3,y+5),shade)
    if blade:
        reach = min(reach, 5)
    hand=(x+round(reach*side)+3,y-3+round(depth*abs(reach)*.48))
    elbow=(x+round(reach*side*.48)-2,y+4)
    sleeve((x+1,y),elbow,hand,coat)
    hx,hy=hand
    if blade:
        angle=(-.95,-1.6,-2.18,-2.32,-1.85,-.65,.05,.42)[frame]+depth*.48
        vx,vy=cos(angle),sin(angle)
        def point(along,across):
            return round(hx+vx*along-vy*across),round(hy+vy*along+vx*across)
        d.polygon([point(1,-2),point(13,-2),point(19,0),point(12,2),point(1,2)],fill="#9dbfc5",outline=ink)
        d.line((point(2,-1),point(16,0)),fill="#f4edc9")
        d.line((point(1,-3),point(1,3)),fill="#bb9266",width=2)
    else:
        # An ember stays in the palm through the casting gesture.
        radius=(0,1,2,3,4,4,3,1)[frame]
        if radius:
            hx+=2
            d.ellipse((hx-radius,hy-radius,hx+radius,hy+radius),fill=trim,outline="#f3f0bf")
            d.point((hx,hy),fill="white")
    return pose.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if west else pose
