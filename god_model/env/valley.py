"""Seeded world layout shared by the Summer viewer and RL environment."""
import json
import math
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[2]
WIDTH, HEIGHT = 88, 52


def make_scenario(seed, *, ecology=True, civilization=True, goap=True, resource_budget=True, clustered=False, forest_wfc=False):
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
    # Separate layout draws keep placement repeatable without consuming action RNG.
    layout = random.Random(seed ^ 0x5CA77E2)
    if clustered:
        # Spurs around the main range, and a detached foothill across the valley.
        summits += [(a + layout.choice((-7, 6)), b + layout.randint(-3, 3))
                    for a, b in summits[:2]]
        thickets = [(a + dx, b + dy) for a,b in woods
                    for dx,dy in ((-5, -2), (2, 2), (6, -3))]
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
            tree_chance = .33 if forest < brink else .004
            if clustered and forest < brink:
                distance = min(((x-a)/3.7)**2 + ((y-b)/2.9)**2 for a,b in thickets)
                tree_chance = .055 + .78 * math.exp(-distance * .68)
            if tile == 0 and not clearing and rng.random() < tree_chance:
                trees.append([px,py,rng.randint(9,15)])
                if forest < brink:
                    forest_floor.append([px,py])
    for a,b in hamlets:
        homes = [(-2,0),(1,-2),(3,1)]
        if clustered:
            # Two nearby founding sites and an outlying farm, with room for each footprint.
            sign = layout.choice((-1, 1))
            homes = [(0,0), (sign*4,1), (-sign*layout.randint(5,7), layout.choice((-3,3)))]
        for dx,dy in homes:
            px,py = point(a+dx,b+dy)
            if terrain[py][px] == 0:
                people.extend([[px,py,31] for _ in range(3)])
        for dx,dy in [(-4,2),(2,4),(-3,-3)]:
            px,py = point(a+dx,b+dy)
            if terrain[py][px] == 0:
                trees.append([px,py,13])
    founders = rng.sample(forest_floor, 46)
    if clustered:
        # Each grove supplies a grazing group around a real food cell and two stragglers.
        groups = [[] for _ in woods]
        for x, y in forest_floor:
            nearest = min(range(len(woods)), key=lambda j:
                          (x-point(*woods[j])[0])**2 + (y-woods[j][1])**2)
            groups[nearest].append((x,y))
        founders = []
        for group, count in zip(groups, (16, 13, 9)):
            if not group:
                continue
            cx, cy = layout.choice(group)
            near = sorted(group, key=lambda xy: (xy[0]-cx)**2 + (xy[1]-cy)**2)
            n = min(len(near), count)
            core_size = max(0, n-2)
            founders.extend(near[:core_size])
            founders.extend(layout.sample(near[core_size:], n-core_size))
        spare = sorted(set(map(tuple, forest_floor)) - set(founders))
        founders.extend(layout.sample(spare, 46-len(founders)))
    for i,(x,y) in enumerate(founders):
        (grazers if i<38 else hunters).append([x,y,18 if i<38 else 25])
    config.update(terrain=terrain, qi=qi)
    config["rules"]["heaven_lockout_loss"] = True
    config["rules"]["relocation_enabled"] = True
    config["rules"]["vein_high"] = 735
    config["trees"]["initial"] = trees
    config["trees"]["lifespan"] = None
    config["rules"]["remains_enabled"] = True
    config["herbivores"]["initial"] = grazers
    config["predators"]["initial"] = hunters
    config["cultivators"]["initial_mortals"] = people
    if clustered:
        for habitat in (2, 0):
            sites = [(x,y) for y,row in enumerate(terrain) for x,tile in enumerate(row)
                     if tile == habitat and (habitat == 2 or soils[y*WIDTH+x] > 0)]
            if sites:
                x,y = layout.choice(sites)
                config["cultivators"].setdefault("initial_yao", []).append([x,y,28])
    config["cultivators"]["gather_range"] = 3
    config["cultivators"]["breakthrough_trials"] = True
    config["cultivators"]["stabilization_ticks"] = config["rules"]["decision_interval"]
    if forest_wfc:
        from .forest_floor import collapse_forest_floor
        soils = collapse_forest_floor(soils, WIDTH, seed)
    if resource_budget:
        # Two pairs settle in the best populated woods, with the third as a prey refuge.
        stands = {tuple(point(x, y)): [] for x, y in woods}
        for x, y, _ in grazers:
            stand = min(stands, key=lambda p: (p[0] - x)**2 + (p[1] - y)**2)
            stands[stand].append((x, y))
        hunters = []
        for herd in sorted(stands.values(), key=len, reverse=True)[:2]:
            if len(herd) < 2:
                continue
            cx = sum(x for x, _ in herd) / len(herd)
            cy = sum(y for _, y in herd) / len(herd)
            closest = sorted(herd, key=lambda p: (p[0] - cx)**2 + (p[1] - cy)**2)
            hunters.extend([x, y, 25] for x, y in closest[:2])
        config["predators"]["initial"] = hunters
        fertility = [[(4 + abs(soils[y*WIDTH+x]) // 8 if tile == 0 else int(tile in (2, 3)))
                      for x, tile in enumerate(row)] for y, row in enumerate(terrain)]
        config["trees"].update(soil_fertility=fertility, cooldown=55, qi_birth_per_million=0)
        config["herbivores"].update(food_limited=True, qi_birth_per_million=0, bite=4,
                                    birth_threshold=10, cooldown=48, adulthood=18, birth_energy=4)
        config["predators"].update(food_limited=True, qi_birth_per_million=0, bite=6,
                                   birth_threshold=8, cooldown=55, adulthood=16, birth_energy=4,
                                   absorption_percent=50, defense=4, attack=8, max_hp=22)
    if ecology:
        config["predators"]["contact_strike"] = True
        if goap:
            config["predators"]["goap_enabled"] = True
            config["herbivores"]["goap_enabled"] = True
        config["herbivores"]["herding"] = True
        if clustered:
            config["herbivores"]["explore_when_alone"] = True
    if civilization:
        config["cultivators"]["civilization_enabled"] = True
        if goap:
            config["cultivators"]["goap_enabled"] = True
    if clustered:
        # Flat-topped shelves on dry ground, each with a broad, one-level approach.
        levels = [[0] * WIDTH for _ in range(HEIGHT)]
        for i, (cx, cy) in enumerate([*summits[:3], (woods[0][0]+5, woods[0][1]+3), (hamlets[1][0]-6, hamlets[1][1]+3)]):
            rx, ry = (7, 4) if i < 3 else (4, 3)
            for y in range(max(0,cy-ry), min(HEIGHT,cy+ry+1)):
                for x in range(max(0,cx-rx), min(WIDTH,cx+rx+1)):
                    px, _ = point(x,y)
                    distance = ((x-cx)/rx)**2 + ((y-cy)/ry)**2
                    if distance <= 1 and terrain[y][px] != 1:
                        ramp = (x-cx)*(-1 if i%2 else 1) >= rx-2
                        levels[y][px] = max(levels[y][px], 1 if ramp else 2)
        config["elevation"] = levels
    return config, soils


def make_stewardship_scenario(seed, challenge=None):
    """Keep normal ecology in the viewer; include recoverable failures in the RL preset."""
    config, _ = make_scenario(seed)
    if challenge is None:
        challenge = ("normal", "normal", "normal", "missing_pack", "lost_herd")[seed % 5]
    if challenge != "normal":
        group, field = {"missing_pack": ("predators", "initial"), "lost_herd": ("herbivores", "initial"),
                        "village_survivors": ("cultivators", "initial_mortals")}[challenge]
        config[group][field] = config[group][field][:2] if challenge == "village_survivors" else []
    return config
