import numpy as np

from god_model.env.heaven import HeavenEnv


def test_seeded_valley_inputs_and_mask_match_actual_simulation():
    env = HeavenEnv({"generator": "idle-valley-v1"}, max_steps=2)
    try:
        first, info = env.reset(seed=9023)
        assert env.core_version == "2.4.0" and env.env_version == "2.5.0"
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
def test_preventive_steward_redistributes_qi_to_a_finite_deficient_stand():
    from god_model.env.steward import Steward

    env = HeavenEnv({"generator": "idle-valley-v1"}, max_steps=2)
    try:
        env.reset(seed=355291)
        trees = env.core._trees
        y, x = next((y,x) for x,y,w,h in env.regions
                    if np.count_nonzero(trees.ids[y:y+h, x:x+w]) >= 3 and w == h == 12)
        cells = np.s_[y:y+12, x:x+12]
        planted = trees.ids[cells] > 0
        trees.food[cells][planted] = 0
        trees.soil[cells][planted] = 3
        qi = env.core.qi[cells]
        bank = int(qi[planted].sum())
        qi[planted] = 0
        qi[tuple(np.argwhere(~planted)[0])] += bank
        info = env._info()
        smoothing = np.array([a["type"] in ("none", "smooth_qi") for a in env.actions])
        info["action_mask"] &= smoothing
        steward = Steward()
        action, reason = steward.decide(env, env._observation(), info)
        assert reason == "redistribute_qi_to_depleted_stand"
        _, _, _, _, after = env.step(action)
        assert after["intervention_effect"]["qi_gain_at_depleted_trees"] > 0
        assert after["total_energy"] == info["total_energy"]
        action, _ = steward.decide(env, env._observation(), info)
        assert action == 0
    finally:
        env.close()
