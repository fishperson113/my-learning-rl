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


def combat_pose(body, name, direction, frame, blade):
    """Shift the native attack silhouette around its soles; keep the original costume."""
    dx = int("east" in direction) - int("west" in direction)
    dy = int("south" in direction) - int("north" in direction)
    lean = (
        (0, -3, -6, 9, 8, 5, 2, 0)[frame]
        if blade
        else (0, -2, -4, 7, 5, 2, 1, 0)[frame]
    )
    sink = (0, 3, 6, 5, 3, 2, 1, 0)[frame] if blade else (0, 1, 3, 0, 0, 1, 0, 0)[frame]
    pose = Image.new("RGBA", body.size)
    # Inverse sampling fills every destination row, including stretched rows.
    for y in range(64):
        weight = max(0.0, min(1.0, (54 - y) / 30))
        sy = max(0, min(63, y - round((sink + dy * lean * 0.45) * weight)))
        pose.paste(body.crop((0, sy, 64, sy + 1)), (round(dx * lean * weight), y))
    if blade:
        coat, shade, trim, _, _ = PALETTES[name]
        ink = "#343038"
        draw = ImageDraw.Draw(pose)
        side = dx or 1
        spread = (0, 2, 4, 9, 8, 5, 2, 0)[frame]
        # Two distinct silhouettes: gather over the back heel, then unfold the front knee.
        if spread:
            rear = (32 - side * (5 + spread), 53)
            knee = (32 + side * (3 + spread), 45 + sink // 2)
            front = (knee[0] + side * 4, 53 + dy * 2)
            hip = (32 + dx * lean // 2, 43 + sink // 2)
            for points in ((hip, (32 - side * 5, 48), rear), (hip, knee, front)):
                draw.line(points, fill=ink, width=6)
                draw.line(points, fill=shade, width=4)
            draw.line((front, (front[0] + side * 3, front[1])), fill=ink, width=3)
            draw.polygon(
                [
                    hip,
                    (hip[0] - side * 8, hip[1] - 6),
                    (hip[0] - side * (9 + spread), hip[1] - spread // 2),
                    (hip[0] - side * 6, hip[1] + 2),
                ],
                fill=coat,
                outline=shade,
            )
        reach = (5, 0, -6, 10, 11, 6, 3, 5)[frame]
        lift = (0, -5, -10, -2, 4, 5, 2, 0)[frame]
        hx, hy = 32 + side * (reach + lean), 33 + lift + dy * abs(reach) * 0.56
        shoulder = (32 + dx * lean, 31 + sink // 2 + dy * 2)
        elbow = ((shoulder[0] + hx) / 2 - side * 2, (shoulder[1] + hy) / 2 + 3)
        draw.line((shoulder, elbow, (hx, hy)), fill=ink, width=7)
        draw.line((shoulder, elbow, (hx, hy)), fill=coat, width=5)
        angle = (-1.12, -1.83, -2.50, -0.58, 0.25, 0.72, -0.30, -1.12)[
            frame
        ] + dy * 0.80
        vx, vy = cos(angle) * side, sin(angle)

        def point(along, across):
            return round(hx + vx * along - vy * across), round(
                hy + vy * along + vx * across
            )

        length = min(
            24, (62 - hx) / vx if vx > 0.1 else (1 - hx) / vx if vx < -0.1 else 24
        )
        draw.polygon(
            [
                point(1, -2),
                point(length * 0.67, -2),
                point(length, 0),
                point(length * 0.70, 2),
                point(1, 2),
            ],
            fill="#aac3cd",
            outline=ink,
        )
        draw.line((point(2, -1), point(length - 1, 0)), fill="#fff4cc")
        draw.line((point(0, -3), point(0, 3)), fill=trim, width=2)
        draw.ellipse((hx - 2, hy - 2, hx + 1, hy + 1), fill="#e1b089")
    return pose
