"""Record the same hillside twice, with and without one Heaven intervention."""
import argparse
from pathlib import Path

from god_model.core import CultivatorConfig, GridCore, HerbivoreRules, TerrainRules, TreeRules


def hillside():
    width, height = 24, 14
    terrain = [[0] * width for _ in range(height)]
    for y, row in enumerate(terrain):
        river = 1 + int(y in range(4, 10))
        row[river - 1:river + 1] = [1, 1]
        for x in range(width):
            if x > 8 and y <= (x % 7) // 3:
                row[x] = 2
    people = [(7, 7, 5), (15, 6, 5), (17, 7, 5), (15, 8, 5)]
    forest = [(3, 3), (5, 2), (6, 4), (4, 10), (5, 11), (7, 12),
              (9, 8), (11, 4), (13, 3), (16, 7), (18, 9), (20, 10),
              (21, 6), (22, 8), (19, 12), (10, 12), (12, 11)]
    trees = [(x, y, 15) for x, y in forest]
    deer = [(16, 7, 12)]
    qi = [[(38 if x >= 19 else 8) for x in range(width)] for _ in range(height)]
    for x, y, cost in people + trees + deer:
        qi[y][x] += cost
    world = GridCore(terrain, qi, seed=42,
                     rules=TerrainRules(decision_interval=1, keyframe_interval=1,
                                        remains_enabled=True, dwell=100),
                     cultivators=CultivatorConfig(initial_mortals=tuple(people), gather_range=3,
                                                  awaken_per_million=1000000, thresholds=(500, 1000)),
                     trees=TreeRules(initial=tuple(trees), uptake=2, capacity=24, lifespan=None,
                                     food_capacity=18, soil_fertility=[[8] * width for _ in range(height)]),
                     herbivores=HerbivoreRules(initial=tuple(deer), food_limited=True, bite=2))
    world._cultivators.trace_gathering = True
    world._herbivores.trace_browsing = True
    return world


def record(directory, intervene):
    world = hillside()
    path = directory / ("san-khi.jsonl" if intervene else "tu-van-hanh.jsonl")
    with path.open("wb") as stream:
        stream.write(world.json_line(world.header()))
        for t in range(48):
            action = {"type": "smooth_qi", "region": [12, 4, 12, 7]} if intervene and t == 28 else None
            stream.write(world.json_line(world.step(action)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    directory = parser.parse_args().directory
    directory.mkdir(parents=True, exist_ok=True)
    for intervene in (False, True):
        record(directory, intervene)
