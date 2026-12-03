import numpy as np
import pytest

from god_model.env.heaven import HeavenEnv


def relief_world(trees=(), *, field=True, relocation=False, width=6, region_size=3):
    tree_rules = dict(initial=trees, uptake=1, capacity=20, food_capacity=15)
    if field:
        tree_rules["soil_fertility"] = [[8] * width]
    env = HeavenEnv({
        "terrain": [[0] * width], "qi": [[100] * width],
        "rules": dict(decision_interval=1, remains_enabled=True, utility_ai_enabled=True, relocation_enabled=relocation),
        "trees": tree_rules,
        "cultivators": dict(initial_mortals=[[0,0,6]] * 3, mortal_ecology=True,
                            mortal_food_only=True, mortal_forage=3, village_food_growth=4),
    }, region_size=region_size)
    env.reset(seed=8)
    support = next(i for i, a in enumerate(env.actions) if a["type"] == "support_village")
    return env, support, env.actions[support]


def test_relief_requires_a_useful_ration_in_target_region_and_charges_nothing_on_rejection():
    env, index, action = relief_world(((1,0,1),(4,0,10)))
    core = env.core
    assert not env.action_masks()[index]
    before = core.qi.copy()
    with pytest.raises(ValueError):
        core.step(action)
    np.testing.assert_array_equal(before, core.qi)
    assert core._cultivators.village_food[(0,0)] == 0 and core._trees.food[0,4] == 10


def test_partial_relief_transfers_fallen_forage_and_fruit_and_conserves_qi():
    env, index, action = relief_world(((1,0,3),))
    core = env.core
    core.qi[0,2] -= 5
    core.remains.deposit("tree", 0, 2, 5, 2, forage=5)
    energy = core.total_energy
    assert env.action_masks()[index]
    event = core._support_village(action["region"])
    assert event["food_added"] == 8 and event["fee"] == core.rules.intervention_fee
    assert core._cultivators.village_food[(0,0)] == 8 and core._trees.food[0,1] == 0
    assert core.remains.available("forage", 0, 2) == 0 and core.remains.available("wood",0,2) == 2
    assert core.total_energy == energy


def test_relief_caps_the_load_and_only_debits_food_it_delivers():
    env, index, action = relief_world(((1,0,15),))
    assert env.action_masks()[index]
    _, _, _, _, info = env.step(index)
    assert info["intervention_energy"] == env.core.rules.intervention_fee
    assert info["events"]["village_support"] == 1
    assert info["intervention_effect"] == {"food_added": 12}
    other, _, order = relief_world(((1,0,15),))
    assert other.core._support_village(order["region"])["food_added"] == 12
    assert other.core._trees.food[0,1] == 3


def test_only_fallen_wood_or_outlying_fruit_cannot_supply_an_empty_village():
    env, index, action = relief_world(((7,0,15),), width=9, region_size=9)
    env.core.remains.deposit("tree", 0, 1, 0, 12)
    assert not env.action_masks()[index]
    with pytest.raises(ValueError):
        env.core.step(action)
    legacy, index, action = relief_world(field=False)
    assert legacy.action_masks()[index]
    assert legacy.core._support_village(action["region"])["food_added"] == 12

def test_food_and_mobile_actor_transport_in_same_episode():
    env, support, _ = relief_world(((1,0,15),), relocation=True)
    energy = env.core.total_energy
    _, _, _, _, delivery = env.step(support)
    assert delivery["events"]["village_support"] == 1
    assert delivery["intervention_effect"]["food_added"] == 12
    index = next(i for i in np.flatnonzero(delivery["action_mask"])
                 if env.actions[i]["type"] == "move_entity")
    _, _, _, _, lift = env.step(index)
    assert lift["events"]["entity_moved"] == 1
    assert delivery["intervention_energy"] == lift["intervention_energy"] == 16
    assert delivery["total_energy"] == lift["total_energy"] == energy
    env.close()
