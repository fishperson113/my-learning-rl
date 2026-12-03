import numpy as np

from god_model.core.trees import Trees, TreeRules
from scripts.audit_browsing import observe


def test_concentrated_herd_loses_forage_then_thins_and_allows_recovery():
    samples = {row["tick"]: row for row in observe()}
    assert samples[0]["grazed"] == samples[0]["protected"]
    bare = samples[12]
    assert bare["deer"] == 24 and bare["grazed"]["edible_cover_cells"] == 0
    assert bare["grazed"]["living_plants"] == bare["protected"]["living_plants"] == 4
    assert bare["protected"]["forage"] == 48 and bare["grazed"]["browsed"] == 4
    thinned = samples[32]
    assert thinned["deer_starved"] >= 20
    assert thinned["grazed"]["new_seedlings"] < thinned["protected"]["new_seedlings"]
    restored = samples[64]
    assert restored["grazed"]["edible_cover_cells"] >= 6
    assert restored["grazed"]["forage"] >= 60


def test_repeated_close_browsing_delays_new_shoots_without_consuming_soil():
    land = np.zeros((1, 2), dtype=int)
    qi = np.full((1, 2), 100)
    trees = Trees(qi, land, TreeRules(((0, 0, 6), (1, 0, 6)), 2, 20, lifespan=None,
                                      food_capacity=6, soil_fertility=((24, 24),)),
                  iter(range(10, 30)).__next__)
    trees.browse((0, 0), 6)
    trees.harvest((0, 1), 6)
    trees.tick(qi, land, None)
    assert trees.food.tolist() == [[2, 2]]
    trees.browse((0, 0), 2)
    trees.harvest((0, 1), 2)
    trees.tick(qi, land, None)
    stressed, harvested = trees.entities()
    assert stressed["state"] == "browsed" and stressed["browse_recovery_ticks"] > 0
    assert harvested["state"] != "browsed"
    assert trees.food.tolist() == [[0, 2]]
    assert trees.soil[0, 0] > trees.soil[0, 1]
    for _ in range(stressed["browse_recovery_ticks"] + 6):
        trees.tick(qi, land, None)
    assert trees.food.tolist() == [[6, 6]]
    assert trees.entities()[0]["id"] == stressed["id"]
    assert int(qi.sum() + trees.energy.sum()) == 200
