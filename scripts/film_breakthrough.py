"""Record three simultaneous ascents with the default faction odds (seed 7)."""
import argparse
from pathlib import Path

from god_model.core import CultivatorConfig, GridCore, TerrainRules, TreeRules


def record(path):
    width, height = 18, 10
    terrain = [[0] * width for _ in range(height)]
    terrain[1][11:17] = [2] * 6
    people = ((4, 5, 8), (9, 5, 8), (14, 5, 8))
    trees = ((2, 2, 12), (3, 7, 12), (7, 8, 12), (11, 2, 12), (16, 7, 12))
    qi = [[110 if x < 12 else 355 for x in range(width)] for _ in range(height)]
    for x, y, reserve in people + trees:
        qi[y][x] += reserve
    world = GridCore(terrain, qi, seed=7,
                     rules=TerrainRules(keyframe_interval=1, dwell=100, remains_enabled=True),
                     trees=TreeRules(initial=trees, uptake=1, capacity=14),
                     cultivators=CultivatorConfig(initial_mortals=people, awaken_per_million=1_000_000,
                                                  gather_range=3, breakthrough_trials=True,
                                                  civilization_enabled=True, stabilization_ticks=5))
    world._cultivators.trace_gathering = True
    with path.open("wb") as stream:
        stream.write(world.json_line(world.header()))
        for _ in range(29):
            stream.write(world.json_line(world.step()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("replay", type=Path)
    record(parser.parse_args().replay)
