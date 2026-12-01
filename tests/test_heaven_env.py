from gymnasium.utils.env_checker import check_env
import numpy as np

from god_model.env.heaven import HeavenEnv


def test_gym_environment_and_mask():
    env = HeavenEnv({"terrain": [[1, 0]], "qi": [[100, 100]]}, max_steps=1)
    check_env(HeavenEnv(env.scenario), skip_render_check=True)
    obs, info = env.reset(seed=42)
    assert env.observation_space.contains(obs)
    mask = info["action_mask"]
    assert mask.dtype == np.bool_
    assert mask.tolist() == [True, False, True, False, False, False, False, True, True]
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
