import numpy as np

from god_model.core import GridCore, HerbivoreRules, TerrainRules, TreeRules
from god_model.core.relief import Relief
from god_model.core.utility import nearby_paths


def test_cliff_routes_a_grazer_through_the_ramp_to_food():
    heights = np.zeros((7, 9), dtype=int)
    heights[1:5, 4:8] = 2
    heights[4, 5] = 1
    world = GridCore(np.zeros_like(heights), np.full_like(heights, 80), seed=3401,
                     elevation=heights, rules=TerrainRules(dwell=100),
                     trees=TreeRules(((6, 2, 18),), 1, 40),
                     herbivores=HerbivoreRules(((2, 2, 35),)))
    trail = [(2, 2)]
    for _ in range(15):
        world.step()
        grazer = next(world._herbivores.population.values())
        trail.append((grazer.y, grazer.x))
    assert (4, 5) in trail and trail[-1] == (2, 6)
    assert all(world.relief.raycast(a, b) is None for a, b in zip(trail, trail[1:]))


def test_ray_hits_trunk_from_either_side_and_corner_until_tree_is_removed():
    terrain = np.zeros((3, 5), dtype=int)
    relief = Relief(terrain)
    ids = terrain.copy()
    ids[1, 2] = 3
    relief.refresh_trunks(ids)
    assert relief.raycast((1, 0), (1, 4)) == (1, 3)
    assert relief.raycast((1, 4), (1, 0)) == (1, 2)
    assert relief.raycast((0, 2), (1, 3)) == (1, 3)
    assert nearby_paths(terrain, (1, 3), relief=relief)[(1, 2)][0] == 3
    relief.refresh_trunks(terrain)
    assert relief.raycast((1, 0), (1, 4)) is None
