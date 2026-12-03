"""Paired idle and hand-authored Heaven runs using only the public environment."""
import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np

from god_model.env.heaven import HeavenEnv
from god_model.env.steward import Steward
from god_model.env.valley import make_stewardship_scenario


def run(seed, guided, decisions, challenge="normal"):
    scenario = {"generator": "idle-valley-v1"}
    if challenge != "normal":
        scenario = make_stewardship_scenario(seed, challenge)
    env = HeavenEnv(scenario, region_size=12, max_steps=decisions)
    obs, info = env.reset(seed=seed)
    energy = info["total_energy"]
    steward = Steward()
    counts, log, events = Counter(), [], Counter()
    wolf_critical = human_critical = hungry_decisions = 0
    try:
        for decision in range(decisions):
            pop = info["population"]
            hungry_layer = obs[env.layers.index("mortal_hungry")]
            hungry = int(np.rint((hungry_layer / np.maximum(1-hungry_layer, 1e-6)).sum()))
            hungry_decisions += hungry >= max(2, .25 * pop.get("mortal", 0))
            wolf_critical += pop.get("predator", 0) <= 2
            human_critical += pop.get("mortal", 0) <= 2
            action, reason = steward.decide(env, obs, info) if guided else (0, "observe")
            obs, _, done, truncated, info = env.step(action)
            assert not info["invalid_action"] and info["total_energy"] == energy
            applied = info["applied_action"]
            key = applied.get("kind", applied["type"]) if applied["type"] == "create_species" else applied["type"]
            if applied["type"] == "modify_blueprint":
                key = "herd_profile"
            counts[key] += 1
            log.append(dict(decision=decision, before=pop, hungry=hungry, reason=reason, action=applied,
                            after=info["population"], effect=info["intervention_effect"], cost=info["intervention_energy"],
                            score=info["reward_components"], reward=float(sum(info["weighted_reward"].values()))))
            events.update(info["events"])
            if done or truncated:
                break
    finally:
        env.close()
    return dict(seed=seed, guided=guided, challenge=challenge, energy=energy, core_version=env.core_version, counts=counts,
                wolf_critical=wolf_critical, human_critical=human_critical, hungry_decisions=hungry_decisions,
                final=info["population"], events=events, log=log)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", required=True, type=int)
    parser.add_argument("--decisions", type=int, default=100)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--challenge", choices=("normal", "missing_pack", "lost_herd", "village_survivors"),
                        default="normal")
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    runs = []
    for guided in (False, True):
        runs.append(run(args.seed, guided, args.decisions, args.challenge))
        args.output.write_text(json.dumps(runs, indent=2), encoding="utf-8")
        row = runs[-1]
        print(row["guided"], row["counts"], row["final"], flush=True)
