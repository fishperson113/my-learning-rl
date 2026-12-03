"""Seed-paired CPU evaluation of two deterministic Thiên Đạo policies."""

from collections import Counter

import numpy as np

from .heaven import HeavenEnv, LAYERS
from .steward import Steward

EVAL_SEEDS = (1000, 1001, 1002, 1003, 1004)


def idle_policy(env, obs, info):
    return 0


def heuristic_policy(env, obs, info):
    """Restore depleted species and smooth local concentration."""
    qi = obs[LAYERS.index("qi")]
    populations = info["population"]
    best_id, best_score = 0, 0.0
    for action_id in np.flatnonzero(info["action_mask"]):
        action = env.actions[action_id]
        if action["type"] not in ("create_species", "smooth_qi"):
            continue
        x, y, w, h = action["region"]
        local = qi[y:y+h, x:x+w]
        if action["type"] == "create_species":
            count = populations.get(action["kind"], 0)
            score = 2.0 + float(local.mean()) if count == 0 else 0.0
        else:
            spread = float(local.max() - local.min())
            score = spread if spread > 1.0 / qi.size else 0.0
        if score > best_score:
            best_id, best_score = int(action_id), score
    return best_id


def episode_heuristic(env):
    required = {"soil_nutrients", "fallen_forage", "village_food", "blueprint_herbivore"}
    if required.issubset(env.layers):
        return Steward()
    return heuristic_policy


def evaluate(scenario, seeds, **env_options):
    env = HeavenEnv(scenario, **env_options)
    rows = []
    for seed in seeds:
        for name, policy in (("idle", idle_policy), ("heuristic", heuristic_policy)):
            obs, info = env.reset(seed=seed)
            if name == "heuristic":
                policy = episode_heuristic(env)
            total_reward, actions, cost = 0.0, 0, 0
            components = Counter()
            while True:
                action = policy(env, obs, info)
                obs, reward, terminated, truncated, info = env.step(action)
                if info["invalid_action"]:
                    raise AssertionError(f"{name} selected a masked action")
                actions += int(action != 0)
                cost += info["intervention_energy"]
                total_reward += reward
                components.update(info["weighted_reward"])
                if terminated or truncated:
                    break
            rows.append({"policy": name, "seed": seed, "return": total_reward, "steps": env.decisions,
                         "interventions": actions, "intervention_energy": cost, "collapsed": terminated,
                         "final_population": info["population"], "weighted_reward": dict(components)})
    return {"env_spec": env.environment_spec(), "episodes": rows}
