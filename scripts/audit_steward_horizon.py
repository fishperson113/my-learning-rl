"""Play the valley with a fixed stewardship window and report its aftermath."""
import argparse
from collections import Counter
import json
from pathlib import Path

from god_model.env.heaven import HeavenEnv
from god_model.env.steward import POLICIES, Steward
from god_model.env.valley import make_stewardship_scenario


def play(seed, challenge, horizon, stop, last_pack_floor=None, policy="full", trace=False):
    scenario = make_stewardship_scenario(seed, challenge)
    interval = scenario["rules"]["decision_interval"]
    if horizon <= 0 or not 0 <= stop <= horizon or horizon % interval or stop % interval:
        raise ValueError("Use whole decision intervals with stop between zero and the horizon")
    env = HeavenEnv(scenario, region_size=12, max_steps=horizon // interval)
    obs, info = env.reset(seed=seed)
    energy = info["total_energy"]
    steward = Steward(policy, last_pack_floor=last_pack_floor)
    powers, deaths = Counter(), Counter()
    choices, samples, decisions = [], [], []
    absent = Counter()
    events = Counter()
    total_reward = 0.0
    cost = 0
    terminal_reason = None

    def collect(frame):
        assert frame["total_energy"] == energy
        for event in frame["events"]:
            events[event["type"]] += 1
            if event["type"] == "death":
                deaths[(event.get("kind", "unknown"), event["cause"])] += 1

    try:
        while True:
            tick = env.core.tick
            if tick in (0, 50, 100, 200, 250, 500, 750, 1000, 1250, 1500, 1750, 2000, stop, horizon):
                trees = env.core._trees
                samples.append(dict(tick=tick, population=info["population"], powers=dict(powers),
                                    leaves=int(trees.food.sum()), soil=int(trees.soil.sum()),
                                    subsoil=int(trees.subsoil.sum()), absent_decisions=dict(absent)))
            if tick == horizon:
                break
            action, reason = steward.decide(env, obs, info) if tick < stop else (0, "observe")
            before = info["population"]
            obs, reward, terminated, _, info = env.step(action, on_tick=collect)
            assert not info["invalid_action"] and info["total_energy"] == energy
            total_reward += reward
            cost += info["intervention_energy"]
            terminal_reason = info.get("terminal_reason")
            flow = info["intervention_effect"]
            if "qi_sent" in flow:
                assert flow["qi_sent"] == flow["qi_landed"] + (flow["qi_to_body"] + flow["qi_to_storm"]
                                            + flow["qi_dispersed"] + flow["qi_in_transit"])
            if trace:
                decisions.append(dict(tick=tick, before=before, action=info["applied_action"],
                                      reason=reason, after=info["population"], cost=info["intervention_energy"],
                                      effect=info["intervention_effect"], transport=info.get("qi_transport", {}), events=info["events"],
                                      reward=reward, components=info["weighted_reward"]))
            if action:
                applied = info["applied_action"]
                powers[applied["type"]] += 1
                choices.append(dict(tick=tick, reason=reason, action=applied, before=before,
                                    effect=info["intervention_effect"], cost=info["intervention_energy"]))
            for k in ("mortal", "herbivore", "predator"):
                absent[k] += info["population"].get(k, 0) == 0
            if terminated and env.core.tick < horizon:
                samples.append(dict(tick=env.core.tick, population=info["population"], collapsed=True))
                break
    finally:
        env.close()
    return dict(seed=seed, challenge=challenge, horizon=horizon, stop=stop, energy=energy,
                core_version=env.core_version, env_version=info["env_version"],
                events=dict(events), total_reward=total_reward, total_cost=cost, terminal_reason=terminal_reason,
                policy=policy, last_pack_floor=steward.last_pack_floor, samples=samples,
                choices=choices, decisions=decisions,
                deaths={f"{kind}/{cause}": n for (kind, cause), n in deaths.items()})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("seed", type=int)
    p.add_argument("challenge", choices=["normal", "missing_pack", "lost_herd", "village_survivors"])
    p.add_argument("horizon", type=int)
    p.add_argument("stop", type=int)
    p.add_argument("output", type=Path)
    p.add_argument("--last-pack-floor", type=int, help="Reserve the third pack release for a larger prey herd")
    p.add_argument("--policy", choices=POLICIES, default="full")
    p.add_argument("--trace", action="store_true", help="Record every decision including abstentions")
    a = p.parse_args()
    result = play(a.seed, a.challenge, a.horizon, a.stop, a.last_pack_floor, a.policy, a.trace)
    a.output.parent.mkdir(exist_ok=True, parents=True)
    a.output.write_text(json.dumps(result), encoding="utf8")
    print(result["samples"][-1], flush=True)
