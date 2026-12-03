import numpy as np

from god_model.core import TreeRules
from god_model.core.trees import Trees


def test_rich_qi_alone_cannot_produce_food_or_start_a_new_tree():
    qi = np.full((1, 2), 300, dtype=np.int64)
    terrain = np.zeros_like(qi)
    rules = TreeRules(((0, 0, 10),), 3, 20, lifespan=None, food_capacity=8,
                      soil_fertility=((0, 0),), birth_threshold=10, birth_energy=4,
                      qi_birth_per_million=1_000_000, qi_birth_dwell=1)
    trees = Trees(qi, terrain, rules, iter(range(1, 50)).__next__)
    trees.harvest((0, 0), 8)
    for _ in range(80):
        trees.tick(qi, terrain, np.random.default_rng(4))
    assert not trees.food.any()
    assert np.count_nonzero(trees.ids) == 1
    assert int(qi.sum() + trees.energy.sum()) == 600


def test_harvested_leaves_cost_actual_soil_nutrients():
    qi = np.array([[200]])
    rules = TreeRules(((0, 0, 8),), 2, 20, food_capacity=8, soil_fertility=((4,),))
    trees = Trees(qi, np.zeros_like(qi), rules, lambda: 1)
    trees.harvest((0, 0), 8)
    before = int(trees.soil.sum())
    trees.grow(qi)
    assert before - int(trees.soil.sum()) == trees.food.sum() > 0
