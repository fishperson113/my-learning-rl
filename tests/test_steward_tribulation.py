from collections import Counter
from copy import deepcopy

from god_model.core.cultivation import Realm
from god_model.env.heaven import HeavenEnv
from god_model.env.steward import Steward
from god_model.env.valley import make_scenario
from scripts.audit_tribulation import compare_snapshot, measure


def exposed_village(seed):
    config, _ = make_scenario(seed)
    config["terrain"] = [[0]*4 for _ in range(4)]
    config["qi"] = [[200]*4 for _ in range(4)]
    config["trees"].update(initial=[[1, 2, 10], [2, 1, 10]], soil_fertility=[[16]*4 for _ in range(4)])
    config["predators"]["initial"] = []
    config["herbivores"]["initial"] = []
    config["cultivators"].update(initial_mortals=[[1, 1, 24]]*8, awaken_per_million=0)
    env = HeavenEnv(config, region_size=4, max_steps=30)
    env.reset(seed=seed)
    people = env.core._cultivators
    attacker = next(i for i in people.people if i % 2)
    people._promote(people.people[attacker], Realm.FOUNDATION)
    return env, attacker


def test_steward_strikes_a_repeat_offender_and_prevents_village_burn():
    env, attacker = exposed_village(31)
    policy = Steward()
    attacks = []
    for _ in range(2):
        obs, _, _, _, info = measure(env, 0, Counter(), attacks)
    assert info["weighted_reward"]["civilian_harm"] == -.35
    assert [e[:2] for e in attacks] == [(attacker, "demonic_drain")]*2
    action, _ = policy.decide(env, obs, info)
    assert env.actions[action]["type"] == "tribulation"
    withheld, struck = compare_snapshot(env, action, {e[2] for e in attacks})
    assert withheld["events"]["village_burn"] and withheld["events"]["lost_food"] > 0
    assert struck["events"].get("village_burn", 0) == 0
    assert struck["mortals"] > withheld["mortals"]
    _, _, _, _, after = measure(env, action, Counter(), [])
    assert after["intervention_effect"]["target_id"] == attacker
    assert attacker not in env.core._cultivators.people


def test_region_with_bystander_first_exposes_no_warrant_and_forgets_old_harm():
    env, first = exposed_village(32)
    world = env.core._cultivators
    other = next(i for i in world.people if i > first)
    world._promote(world.people[other], Realm.FOUNDATION)
    env.recent_harm.append(Counter({other: 2}))
    channel = env.layers.index("strike_target_harm")
    assert not env._observation()[channel].any()
    env.recent_harm.append(Counter({first: 2}))
    assert env._observation()[channel].max() > .6
    env.recent_harm.extend([Counter(), Counter(), Counter()])
    assert not env._observation()[channel].any()
def test_dropping_lightning_on_a_peaceful_target_carries_a_cost():
    env, target = exposed_village(31)
    env._mask_cache = None
    env.entities = env.core._cultivators.entities()
    strike = next(i for i, action in enumerate(env.actions) if action["type"] == "tribulation")
    _, _, _, _, info = measure(env, strike, Counter(), [])
    assert info["intervention_effect"]["target_id"] == target
    assert info["weighted_reward"]["unwitnessed_strike"] == -1.5


def test_steward_targets_the_active_drainer_only_when_the_region_would_hit_them():
    env, key = exposed_village(31)
    env.entities = env.core._cultivators.entities()
    env._mask_cache = None
    trees = env.core._trees
    cell = (2, 1)
    trees.drought[cell] = trees.WILT
    env.field_draws.extend([[(key, [(cell, 5, True)])] for _ in range(3)])
    obs, info = env._observation(), env._info()
    order, reason = Steward().decide(env, obs, info)
    assert reason == "stop_active_field_exhaustion"
    assert env.core._cultivators.tribulation_target(env.actions[order]["region"])[0] == key
    info["field_pressure"]["offenders"] = [key + 1000]
    other, _ = Steward().decide(env, obs, info)
    assert env.actions[other]["type"] != "tribulation"


import pytest


@pytest.mark.parametrize("width", [4, 9])
def test_steward_strengthens_only_when_the_current_can_reach_the_storm(width):
    config, _ = make_scenario(42)
    config["terrain"] = [[0] * width]
    config["qi"] = [[110,110,110,900] if width == 4 else [110,110,110,110,110,600,600,600,600]]
    config["trees"].update(initial=[], soil_fertility=[[8] * width])
    config["predators"]["initial"] = config["herbivores"]["initial"] = []
    config["cultivators"].update(initial_mortals=[[1, 0, 55]], gather_range=2,
                                 stabilization_ticks=1, awaken_per_million=0,
                                 trial_percent=100, demonic_trial_percent=100)
    env = HeavenEnv(config, region_size=width)
    env.reset(seed=42)
    people = env.core._cultivators
    key = next(iter(people.people))
    person = people.people[key]
    people._promote(person, Realm.QI_REFINING)
    people._attempt_breakthrough(key, person, Realm.FOUNDATION, env.core.event_rng)
    env.entities = people.entities()
    env.recent_harm.append(Counter({key: 1}))
    control = deepcopy(env)
    action, reason = Steward().decide(env, env._observation(), env._info())
    if width == 9:
        assert action == 0 and reason == "observe"
        return
    assert reason == "strengthen_breakthrough_trial" and env.actions[action]["type"] == "smooth_qi"
    results = []
    for branch, choice in ((control, 0), (env, action)):
        frames = []
        branch.step(choice, on_tick=frames.append)
        for _ in range(12):
            if any(e["type"] == "breakthrough_trial" for f in frames for e in f["events"]):
                break
            branch.step(0, on_tick=frames.append)
        results.append(next(e for f in frames for e in f["events"] if e["type"] == "breakthrough_trial"))
        assert branch.core.total_energy == env.energy_scale
    assert results[0]["survived"] and not results[1]["survived"]
    assert results[0]["strike"] < results[1]["strike"]
