import numpy as np

from god_model.core.remains import Remains
from god_model.core import GridCore, TerrainRules, TreeRules


def test_shared_carcass_has_finite_food_and_energy():
    pool = Remains((1, 1))
    pool.deposit("herbivore", 0, 0, 8, 4)
    assert pool.take("meat", 0, 0, 3) == (3, 6)
    assert pool.take("meat", 0, 0, 3) == (1, 2)
    assert pool.take("meat", 0, 0, 3) == (0, 0)
    assert pool.total_energy == 0
    assert pool.records()[0]["stage"] == "decaying"


def test_wood_composts_locally_and_releases_reserved_qi_over_time():
    pool = Remains((1, 2))
    field = np.zeros((1, 2), dtype=np.int64)
    pool.deposit("tree", 0, 1, 10, 7)
    assert pool.available("meat", 0, 1) == 0
    for _ in range(10):
        pool.advance(field)
        assert pool.total_energy + field.sum() == 10
    assert 0 < field[0, 1] < 10
    for _ in range(60):
        pool.advance(field)
    assert not pool.records()
    assert pool.humus[0, 1] > 0 and pool.humus[0, 0] == 0


def test_dead_tree_leaves_replayable_wood_then_feeds_a_new_tree():
    core = GridCore([[0]], [[50]], seed=11, rules=TerrainRules(remains_enabled=True),
                    trees=TreeRules(initial=((0, 0, 8),), capacity=20, uptake=2,
                                    lifespan=None, food_capacity=12, birth_energy=4))
    trees = core._trees
    trees.age[0, 0] = 48
    eaten, event = trees.eat((0, 0), 8)
    core.qi[0, 0] += eaten  # Return the test consumer's share to the field.
    assert event["cause"] == "eaten"
    for _ in range(9):
        frame = core.step()
        assert not frame["entities"]
        assert frame["remains"][0]["source"] == "tree"
        assert frame["total_energy"] == 50
    assert core.remains.humus[0, 0] > 0
    core.qi[0, 0] -= trees.birth_energy
    trees._spawn(0, 0)
    core.step()
    assert trees.food[0, 0] == 3  # Two ordinary units plus one from compost.
    assert core.total_energy == 50
