"""Run matched grazed and protected woodland plots separated by a water channel."""

from pathlib import Path
import json
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from god_model.core import GridCore, HerbivoreRules, TerrainRules, TreeRules


def observe():
    terrain = np.zeros((3, 7), dtype=int)
    terrain[:, 3] = 1
    qi = np.full_like(terrain, 200)
    planted = tuple((offset + x, y, 12) for offset in (0, 4)
                    for x, y in ((0, 0), (2, 0), (0, 2), (1, 1)))
    herd = tuple((2 - i % 2, 2, 4) for i in range(24))
    world = GridCore(
        terrain, qi, seed=27,
        rules=TerrainRules(dwell=2000, utility_ai_enabled=True, remains_enabled=True),
        trees=TreeRules(planted, uptake=3, capacity=20, lifespan=None, food_capacity=12,
                        soil_fertility=np.full_like(terrain, 20), birth_threshold=14,
                        birth_energy=4, cooldown=48, qi_birth_threshold=0),
        herbivores=HerbivoreRules(herd, food_limited=True, bite=4, birth_threshold=10,
                                  cooldown=48, adulthood=18, birth_energy=4, lifespan=180),
    )
    trees = world._trees
    trees.age[trees.ids != 0] = 16  # Both planted stands have the same establishment history.
    initial_qi = world.total_energy
    births = [0, 0]
    starvation = 0
    rows = []
    for tick in range(101):
        if tick:
            frame = world.step()
            assert frame["total_energy"] == initial_qi
            for event in frame["events"]:
                if event["type"] == "birth" and event["kind"] == "tree":
                    _, column = np.argwhere(trees.ids == event["id"])[0]
                    births[int(column > 3)] += 1
                if event["type"] == "death" and event["cause"] == "starvation":
                    starvation += 1
        if tick in (0, 4, 12, 20, 24, 32, 48, 64, 80, 100):
            row = {"tick": tick, "deer": len(world._herbivores.population),
                   "deer_starved": starvation}
            for index, (label, columns) in enumerate((("grazed", slice(0, 3)),
                                                      ("protected", slice(4, 7)))):
                food = trees.food[:, columns]
                row[label] = {"forage": int(food.sum()),
                              "edible_cover_cells": int(np.count_nonzero(food >= 3)),
                              "living_plants": int(np.count_nonzero(trees.ids[:, columns])),
                              "new_seedlings": births[index],
                              "browsed": int(np.count_nonzero(trees.rest_until[:, columns] > trees.soil_turn))}
            rows.append(row)
    return rows


if __name__ == "__main__":
    print(json.dumps(observe(), indent=2))
