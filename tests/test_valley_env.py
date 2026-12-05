import numpy as np
import pytest

from god_model.env.heaven import HeavenEnv


def test_two_regional_jobs_share_a_tick_and_pay_both_fees():
    from god_model.env.steward import Steward
    from god_model.env.valley import make_scenario

    scenario, _ = make_scenario(829103)
    env = HeavenEnv(scenario, region_size=12, max_steps=2)
    try:
        obs, initial = env.reset(seed=829103)
        first, second = Steward().regional_pair(env, obs, initial)
        assert second is not None
        with pytest.raises(ValueError, match="separate regions"):
            env.step(first, companion=first)
        assert env.core.tick == 0
        frames = []
        _, _, _, _, after = env.step(first, companion=second, on_tick=frames.append)
        casts = frames[0]["casts"]
        assert [c["events"][0]["type"] for c in casts] == ["village_support", "entity_moved"]
        assert casts[0]["action"]["region"] != casts[1]["action"]["region"]
        assert after["intervention_energy"] == sum(c["events"][0]["fee"] for c in casts)
        assert after["reward_components"]["intervention_frequency"] == 2
        assert len(frames) == env.interval and all("casts" not in f for f in frames[1:])
        assert all(f["total_energy"] == initial["total_energy"] for f in frames)
    finally:
        env.close()


def test_seeded_valley_inputs_and_mask_match_actual_simulation():
    env = HeavenEnv({"generator": "idle-valley-v1"}, max_steps=2)
    try:
        first, info = env.reset(seed=9023)
        assert env.core_version == "2.7.0" and env.env_version == "2.5.0"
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
def test_steward_restores_a_drained_stand_only_after_extraction_stops():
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
        assert steward.decide(env, env._observation(), info)[0] == 0
        donors = [(int(y+r), int(x+c)) for r,c in np.argwhere(planted)]
        env.field_draws.append([(99, [(cell, 2, True) for cell in donors])])
        info["field_pressure"] = env._field_pressure()
        assert steward.decide(env, env._observation(), info)[0] == 0
        env.field_draws.extend([] for _ in range(env.interval))
        info["field_pressure"] = env._field_pressure()
        action, reason = steward.decide(env, env._observation(), info)
        assert reason == "redistribute_qi_to_depleted_stand"
        _, _, _, _, after = env.step(action)
        assert after["intervention_effect"]["qi_gain_at_depleted_trees"] > 0
        assert after["total_energy"] == info["total_energy"]
        action, _ = steward.decide(env, env._observation(), info)
        assert action == 0
    finally:
        env.close()

def test_specialist_stewards_respect_their_powers_and_preserve_the_public_mask():
    from god_model.env.steward import Steward

    env = HeavenEnv({"generator": "stewardship-valley-v1"}, max_steps=1)
    try:
        obs, info = env.reset(seed=1004)
        original = info["action_mask"].copy()
        herd_order, reason = Steward("population").decide(env, obs, info)
        assert reason == "restore_grazers_in_shelter"
        assert env.actions[herd_order]["kind"] == "herbivore"
        resource_order, _ = Steward("resources").decide(env, obs, info)
        assert env.actions[resource_order]["type"] in {"move_entity", "support_village", "smooth_qi", "none"}
        np.testing.assert_array_equal(original, info["action_mask"])
    finally:
        env.close()

def test_reserved_third_pack_waits_for_recovery_but_first_pack_is_available():
    from god_model.env.steward import Steward

    env = HeavenEnv({"generator": "stewardship-valley-v1"})
    try:
        obs, info = env.reset(seed=1003)
        info["action_mask"] &= np.array([a["type"] == "none" or a.get("kind") == "predator"
                                         for a in env.actions])
        info["population"]["herbivore"] = 50
        policy = Steward("reserve_pack")
        first, _ = policy.decide(env, obs, info)
        assert env.actions[first]["type"] == "create_species"
        env.decisions += 9
        policy.uses["predator"] = 2
        assert policy.decide(env, obs, info)[0] == 0
        info["population"]["herbivore"] = 65
        last, _ = policy.decide(env, obs, info)
        assert env.actions[last]["type"] == "create_species"
        assert policy.uses["predator"] == 3
    finally:
        env.close()


def test_heaven_loses_on_exact_tick_even_with_free_blueprints():
    import gymnasium as gym
    import pytest

    for seed in (8, 42, 117):
        rng = np.random.default_rng(seed)
        shape = (4, 6)
        config = {
            "terrain": np.zeros(shape, dtype=int).tolist(),
            "qi": rng.integers(4, 13, size=shape).tolist(),
            "rules": {"heaven_lockout_loss": True, "blueprints_enabled": True,
                      "utility_ai_enabled": True, "decision_interval": 5},
            "cultivators": {"initial_mortals": [[x, y, 3] for y, x in np.ndindex(shape)],
                            "gather_range": 3, "cultivator_mana_only": True,
                            "mortal_ecology": True, "mortal_food_only": True,
                            "sects_enabled": False, "awaken_per_million": 1_000_000},
        }
        env = HeavenEnv(config)
        _, start = env.reset(seed=seed)
        trace = []
        for _ in range(20):
            _, _, ended, truncated, info = env.step(0, on_tick=trace.append)
            if ended or truncated:
                break
        assert ended and not truncated
        assert info["terminal_reason"] == trace[-1]["terminal_reason"] == "qi_locked_in_cultivators"
        assert info["action_mask"].nonzero()[0].tolist() == [0]
        assert trace[-1]["events"][-1]["cultivator_qi"] == start["total_energy"]
        assert trace[-1]["layers"]["qi"] == [0] * 24
        assert not any("terminal_reason" in record for record in trace[:-1])
        frozen = env.core.tick
        with pytest.raises(gym.error.ResetNeeded):
            env.step(0)
        with pytest.raises(RuntimeError, match="Simulation ended"):
            env.core.step()
        assert env.core.tick == frozen == len(trace)
        env.close()


def test_empty_ambient_qi_held_by_mortals_does_not_end_episode():
    config = {"terrain": [[0]], "qi": [[5]], "rules": {"heaven_lockout_loss": True, "utility_ai_enabled": True, "decision_interval": 1},
              "cultivators": {"initial_mortals": [[0,0,5]], "mortal_ecology": True,
                              "mortal_food_only": True, "cultivator_mana_only": True}}
    env = HeavenEnv(config, max_steps=1)
    env.reset(seed=42)
    _, _, terminated, truncated, info = env.step(0)
    assert not terminated and truncated and "terminal_reason" not in info
    assert env.core.qi.sum() == 0
    env.close()


def test_relocate_mobile_actor_preserves_identity_and_rejects_water_before_charging():
    import pytest

    env = HeavenEnv({"generator": "idle-valley-v1"}, max_steps=2)
    _, initial = env.reset(seed=42)
    assert any(a["type"] == "support_village" for a in env.actions)
    legal = [i for i in np.flatnonzero(initial["action_mask"]) if env.actions[i]["type"] == "move_entity"]
    assert {env.actions[i]["kind"] for i in legal} >= {"mortal", "herbivore", "predator"}
    i = next(i for i in legal if env.actions[i]["kind"] == "herbivore")
    actor, target = env._moves[("herbivore",tuple(env.actions[i]["region"]))]
    y,x = np.argwhere(env.core.terrain == 1)[0].tolist()
    before = env.core.qi.copy()
    with pytest.raises(ValueError,match="dry"):
        env.core.step(dict(type="move_entity",entity_id=actor,target=[x,y],region=[x,y,1,1]))
    np.testing.assert_array_equal(before,env.core.qi)
    _, _, _, _, info = env.step(i)
    assert info["events"]["entity_moved"] == 1 and info["intervention_energy"] == 16
    assert info["intervention_effect"]["entity_id"] == actor
    assert info["intervention_effect"]["target"] == target
    assert info["intervention_effect"]["origin"] != target
    assert info["total_energy"] == initial["total_energy"]
    env.close()
