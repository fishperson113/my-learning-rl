import numpy as np

from god_model.env.heaven import HeavenEnv


def test_seeded_valley_inputs_and_mask_match_actual_simulation():
    env = HeavenEnv({"generator": "idle-valley-v1"}, max_steps=2)
    try:
        first, info = env.reset(seed=9023)
        assert env.core_version == env.env_version == "2.0.0"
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
