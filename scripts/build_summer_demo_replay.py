"""Record the larger Summer demo using the existing simulation core."""

from collections import Counter
from copy import deepcopy
import json
import math
from pathlib import Path
from random import Random

from god_model.env.scenario import build_world

ROOT = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT, SEED, TICKS = 32, 20, 1504, 121


def make_scenario():
    source = json.loads((ROOT / "configs/village-food-stress-pilot.json").read_text())
    world = deepcopy(source)
    world["rules"]["vein_high"] = 735
    rng = Random(SEED)
    terrain = []
    qi = []
    for y in range(HEIGHT):
        river = 15 + round(2.7 * math.sin(y * 0.28))
        row, energy = [], []
        for x in range(WIDTH):
            ridge = ((x - 24) / 7) ** 2 + ((y - 3) / 4.5) ** 2
            tile = 1 if abs(x - river) <= 1 and y not in (7, 14) else 2 if ridge < 1 else 0
            row.append(tile)
            energy.append((380 if tile == 1 else 570 if tile == 2 else 176) + rng.randrange(-15, 16))
        terrain.append(row)
        qi.append(energy)
    for x, y in ((23, 2), (25, 3), (28, 2)):
        terrain[y][x], qi[y][x] = 3, 850
    for group, key in (("trees", "initial"), ("herbivores", "initial"),
                       ("predators", "initial"), ("cultivators", "initial_mortals")):
        initial = []
        for dx, dy in ((0, 1), (18, 6)):
            for x, y, energy in source[group][key]:
                x, y = x + dx, y + dy
                if terrain[y][x] != 1:
                    initial.append([x, y, energy])
        world[group][key] = initial
    world["cultivators"]["initial_mortals"].extend([[23, 5, 36], [24, 5, 36], [25, 5, 36]])
    world["trees"]["cooldown"] = 17
    world["terrain"] = terrain
    world["qi"] = qi
    return world


def main():
    core = build_world(make_scenario(), seed=SEED)
    output = ROOT / "summer-scene/replays/wide-demo.jsonl"
    actions = {
        20: {"type": "smooth_qi", "region": [21, 1, 7, 5]},
        60: {"type": "smooth_qi", "region": [13, 8, 7, 4]},
        90: {"type": "smooth_qi", "region": [21, 1, 7, 5]},
    }
    counts = Counter()
    with output.open("wb") as target:
        target.write(core.json_line(core.header()))
        for index in range(TICKS):
            frame = core.step(actions.get(index))
            target.write(core.json_line(frame))
            counts.update(event["type"] for event in frame["events"])
    print(f"{WIDTH}x{HEIGHT}, {TICKS} ticks, {output.stat().st_size:,} bytes, {dict(counts)}")


if __name__ == "__main__":
    main()
