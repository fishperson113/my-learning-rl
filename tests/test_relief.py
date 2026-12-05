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

def test_predator_investigates_takeoff_cell_while_hidden_prey_moves():
    from god_model.core import HerbivoreRules, PredatorRules, TreeRules
    from god_model.core.utility import nearby_paths

    heights = np.zeros((7, 8), dtype=int)
    heights[2:5, 4:6] = 2
    heights[2,5] = 1
    w = GridCore(np.zeros_like(heights), np.full_like(heights, 80), seed=12,
                 elevation=heights, rules=TerrainRules(utility_ai_enabled=True, dwell=100),
                 trees=TreeRules((), 1, 20), herbivores=HerbivoreRules(((4, 3, 12),)),
                 predators=PredatorRules(((2, 3, 18),)))
    pack, herd = w._predators, w._herbivores
    key, hunter = next(iter(pack.population.items()))
    prey = next(herd.population.values())
    # Make the top reachable via a ramp around the other side. The direct ray
    # still hits the cliff in both hidden locations.
    paths = nearby_paths(w.terrain, (3, 2), 12, w.relief)
    assert (3,4) in paths and (3,5) in paths
    herd.footfalls = {(3, 3)}

    def choices():
        return list(pack._utility_food_choices(paths, hunter, pack._utility_food((herd, None)),
                                               1., w.utility.traits(key), key))

    first = choices()
    herd.footfalls.clear()
    prey.x = 5
    second = choices()
    assert first == second
    assert any(c.action == "investigate_sound" and c.step == (3, 3) and c.target_id is None for c in first)
    assert not any(c.action == "hunt" for c in first)
    hunter.age += 3
    assert not any(c.action == "investigate_sound" for c in choices())


def test_grazer_flees_a_visible_threat_but_not_one_around_a_cliff():
    terrain = np.zeros((4, 4), dtype=int)
    heights = terrain.copy()
    heights[1:3, 2] = 2
    heights[2, 1] = 1
    world = GridCore(terrain, np.full_like(terrain, 80), seed=2, elevation=heights,
                     trees=TreeRules((), 1, 20), herbivores=HerbivoreRules(((1, 1, 12),)))
    herd = world._herbivores
    paths = nearby_paths(terrain, (1, 1), 3, world.relief)
    assert paths[(2, 2)][0] == 2  # Reachable via the ramp, hidden around the corner.
    assert not list(herd._flee_choices(paths, {(2, 2)}, 0.5))
    assert list(herd._flee_choices(paths, {(2, 1)}, 0.5))
