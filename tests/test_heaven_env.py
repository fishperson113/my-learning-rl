import json
from pathlib import Path
import pickle

from gymnasium.utils.env_checker import check_env
import numpy as np

from god_model.env.heaven import HeavenEnv


def test_village_snapshot_preserves_shared_entity_ids():
    scenario = json.loads(Path("configs/village-food-stress-pilot.json").read_text(encoding="utf-8"))
    env = HeavenEnv(scenario)
    env.reset(seed=42)
    env.step(0)
    restored = pickle.loads(pickle.dumps(env))

    assert restored.core.step() == env.core.step()
    original_id = env.core._trees.allocate_id()
    assert restored.core._trees.allocate_id() == original_id
    assert restored.core._cultivators.allocate_id() == original_id + 1
    assert env.core._herbivores.allocate_id() == original_id + 1


def test_gym_environment_and_mask():
    env = HeavenEnv({"terrain": [[1, 0]], "qi": [[100, 100]]}, max_steps=1)
    check_env(HeavenEnv(env.scenario), skip_render_check=True)
    obs, info = env.reset(seed=42)
    assert env.observation_space.contains(obs)
    mask = info["action_mask"]
    assert mask.dtype == np.bool_
    assert mask.tolist() == [True, False, True, False, False, False, False, True, True, True, True]
    _, reward, terminated, truncated, info = env.step(1)
    assert reward == sum(info["weighted_reward"].values())
    assert not terminated and truncated
    assert info["invalid_action"] and info["total_energy"] == 200
    assert info["tick"] == 10


def test_early_collapse_and_seed_replay():
    env = HeavenEnv({"terrain": [[0]], "qi": [[100]]})

    def run():
        env.reset(seed=17)
        rewards = []
        for _ in range(5):
            obs, reward, terminated, truncated, info = env.step(0)
            rewards.append(reward)
        assert terminated and not truncated
        assert info["tick"] == 50
        return obs, rewards

    left, right = run(), run()
    np.testing.assert_array_equal(left[0], right[0])
    assert left[1] == right[1]


def test_action_mask_reuses_decision_state_and_protects_the_cache():
    env = HeavenEnv({"terrain": [[0]], "qi": [[100]]})
    _, info = env.reset(seed=17)
    cached = env._mask_cache
    info["action_mask"][:] = False
    assert env.action_masks()[0] and env._mask_cache is cached
    env.step(0)
    assert env._mask_cache is not cached
    env.reset(seed=17)
    assert env._mask_cache[0] == 0


def test_food_and_mana_observations_follow_the_core_at_reset_and_step():
    env = HeavenEnv({
        "terrain": [[0]], "qi": [[150]],
        "rules": {"decision_interval": 1, "utility_ai_enabled": True},
        "trees": {"initial": [[0, 0, 12]], "capacity": 12, "uptake": 1},
        "cultivators": {
            "initial_mortals": [[0, 0, 4]], "mortal_ecology": True,
            "mortal_food_only": True, "mortal_passive_mana": True,
        },
    })
    obs, _ = env.reset(seed=42)
    def layer(name):
        return obs[env.layers.index(name), 0, 0]
    np.testing.assert_allclose(
        [layer("plant_food"), layer("mortal_satiety"), layer("mortal_hungry"),
         layer("mortal_mana"), layer("cultivator_mana"), layer("mana_depletion")],
        [1, 4 / 25, 0, 4 / 150, 0, 0],
    )
    obs, *_ = env.step(0)
    np.testing.assert_allclose(
        [layer("plant_food"), layer("mortal_satiety"), layer("mortal_mana")],
        [10 / 12, 5 / 25, 4 / 150],
    )
    assert env.observation_space.contains(obs)


def test_village_support_is_local_observable_and_conserves_mana():
    env = HeavenEnv({
        "terrain": [[0, 0]], "qi": [[80, 70]],
        "rules": {"decision_interval": 1, "utility_ai_enabled": True},
        "cultivators": {
            "initial_mortals": [[0, 0, 4]] * 3, "mortal_ecology": True,
            "mortal_food_only": True, "village_food_growth": 4,
        },
    }, region_size=1)
    _, info = env.reset(seed=42)
    support = [index for index, action in enumerate(env.actions) if action["type"] == "support_village"]
    assert info["action_mask"][support].tolist() == [True, False]
    obs, reward, _, _, info = env.step(support[0])
    assert info["events"]["village_support"] == 1
    assert info["intervention_energy"] == env.core.rules.intervention_fee
    assert info["total_energy"] == 150
    assert not info["action_mask"][support[0]]
    np.testing.assert_array_equal(obs[env.layers.index("village_food"), 0] > 0, [True, False])
    assert info["reward_components"]["intervention_frequency"] == 1
    assert reward == sum(info["weighted_reward"].values())
