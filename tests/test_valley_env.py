import numpy as np

from god_model.env.heaven import HeavenEnv


def test_seeded_valley_inputs_and_mask_match_actual_simulation():
    env = HeavenEnv({"generator": "idle-valley-v1"}, max_steps=2)
    try:
        first, info = env.reset(seed=9023)
        assert env.core_version == env.env_version == "2.4.0"
        assert {"carrion_food", "soil_humus"} <= set(env.layers)
        assert env.core._trees.rules.lifespan is None
        assert env.observation_space.contains(first)
        assert {"righteous", "demonic", "damaged_site", "food_in_transit"} <= set(env.layers)
        assert info["action_mask"].shape == (env.action_space.n,)
        assert info["action_mask"][0]
        same, repeated = env.reset(seed=9023)
        np.testing.assert_array_equal(first, same)
        np.testing.assert_array_equal(info["action_mask"], repeated["action_mask"])
        other, start = env.reset(seed=9024)
        assert not np.array_equal(first, other)
        for _ in range(2):
            obs, reward, _, truncated, info = env.step(0)
            assert env.observation_space.contains(obs)
            assert np.isfinite(reward)
            assert info["total_energy"] == start["total_energy"]
        assert truncated
    finally:
        env.close()


def test_training_curriculum_and_reference_steward_use_public_inputs():
    from god_model.env.steward import Steward

    env = HeavenEnv({"generator": "stewardship-valley-v1"}, max_steps=2)
    try:
        obs, info = env.reset(seed=1004)
        assert info["population"].get("herbivore", 0) == 0
        action, reason = Steward().decide(env, obs, info)
        assert reason == "restore_grazers_in_shelter" and info["action_mask"][action]
        obs, reward, _, _, after = env.step(action)
        assert after["applied_action"]["kind"] == "herbivore"
        assert after["population"].get("herbivore", 0) > 0
        assert np.isfinite(reward) and env.observation_space.contains(obs)
        assert 0 <= after["reward_components"]["guild_viability"] <= 1
        assert after["total_energy"] == info["total_energy"]
        _, info = env.reset(seed=1003)
        assert info["population"].get("predator", 0) == 0
    finally:
        env.close()
