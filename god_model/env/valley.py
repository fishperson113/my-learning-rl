"""Seeded world layout shared by the Summer viewer and RL environment."""
import json
import math
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[2]
WIDTH, HEIGHT = 88, 52


def make_scenario(seed, *, ecology=True, civilization=True, goap=True):
    rng = random.Random(seed)
    config = json.loads((ROOT / "configs/village-food-stress-pilot.json").read_text())
    phase = rng.uniform(0, math.tau)
    mirror = rng.choice([True, False])

    def point(x, y):
        return [WIDTH - 1 - x if mirror else x, y]

    def centers(anchors):
        return [(x + rng.randint(-3, 3), y + rng.randint(-2, 2)) for x, y in anchors]

    woods = centers([(18, 12), (61, 34), (15, 42)])
    hamlets = centers([(16, 28), (58, 18), (74, 45)])
    summits = centers([(61, 6), (74, 10), (82, 17), (4, 4)])
    terrain = [[0] * WIDTH for _ in range(HEIGHT)]
    qi = [[0] * WIDTH for _ in range(HEIGHT)]
    trees, grazers, hunters, people = [], [], [], []
    forest_floor = []
    soils = [0] * (WIDTH * HEIGHT)
    for y in range(HEIGHT):
        river = 40 + 4 * math.sin(y * .11 + phase) + 2 * math.sin(y * .22)
        for x in range(WIDTH):
            px, py = point(x, y)
            ridge = min(((x-a)/10)**2 + ((y-b)/6.8)**2 for a,b in summits)
            forest = min(((x-a)/12)**2 + ((y-b)/8)**2 for a,b in woods)
            brink = 1 + .18 * math.sin(x*.48 + y*.14 + phase)
            tile = 2 if ridge < brink else 0
            if abs(x-river) < 1.9 + .75*math.sin(.14*y)**2:
                tile = 1
            if ridge < .12 and rng.random() < .16:
                tile = 3
            terrain[py][px] = tile
            qi[py][px] = [165,350,525,820][tile] + rng.randint(-12,12)
            clearing = any((x-a)**2+(y-b)**2 < 43 for a,b in hamlets)
            village_distance = min(((x-a)/6.5)**2 + ((y-b)/4.5)**2 for a,b in hamlets)
            # Positive values mark the original forest soil, negative values the village commons.
            if tile == 0:
                soils[py * WIDTH + px] = round(100 * max(0, min(1, (brink+.15-forest)*2)))
                if village_distance < brink:
                    soils[py * WIDTH + px] = -round(100 * min(1,(brink-village_distance)*3))
            if tile == 0 and not clearing and rng.random() < (.33 if forest < brink else .004):
                trees.append([px,py,rng.randint(9,15)])
                if forest < brink:
                    forest_floor.append([px,py])
    for a,b in hamlets:
        for dx,dy in [(-2,0),(1,-2),(3,1)]:
            px,py = point(a+dx,b+dy)
            if terrain[py][px] == 0:
                people.extend([[px,py,31] for _ in range(3)])
        for dx,dy in [(-4,2),(2,4),(-3,-3)]:
            px,py = point(a+dx,b+dy)
            if terrain[py][px] == 0:
                trees.append([px,py,13])
    for i,(x,y) in enumerate(rng.sample(forest_floor, 46)):
        (grazers if i<38 else hunters).append([x,y,18 if i<38 else 25])
    config.update(terrain=terrain, qi=qi)
    config["rules"]["vein_high"] = 735
    config["trees"]["initial"] = trees
    config["herbivores"]["initial"] = grazers
    config["predators"]["initial"] = hunters
    config["cultivators"]["initial_mortals"] = people
    if ecology:
        config["predators"]["contact_strike"] = True
        if goap:
            config["predators"]["goap_enabled"] = True
            config["herbivores"]["goap_enabled"] = True
        config["herbivores"]["herding"] = True
    if civilization:
        config["cultivators"]["civilization_enabled"] = True
        if goap:
            config["cultivators"]["goap_enabled"] = True
    return config, soils
