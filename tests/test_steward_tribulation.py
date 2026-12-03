from collections import Counter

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
