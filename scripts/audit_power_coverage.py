"""Exercise each exposed Heaven power variant on a legal valley snapshot."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

from god_model.env.heaven import HeavenEnv
from god_model.env.valley import make_stewardship_scenario


def label(action):
    return "/".join(action[key] for key in ("type", "kind", "target", "preset") if key in action)


def sweep(seed):
    rows = {}
    for sparse in (False, True):
        config = make_stewardship_scenario(seed, "normal")
        if sparse:
            for group, field in (("trees", "initial"), ("predators", "initial"), ("herbivores", "initial"),
                                 ("cultivators", "initial_mortals")):
                config[group][field] = config[group][field][:1]
        env = HeavenEnv(config, region_size=12)
        _, info = env.reset(seed=seed)
        wanted = {label(action) for action in env.actions}

        def exercise(branch, index, setup):
            tick = branch.core.tick
            energy = branch.core.total_energy
            _, _, done, truncated, result = branch.step(int(index))
            assert not result["invalid_action"] and result["total_energy"] == energy
            rows[label(env.actions[index])] = dict(tick=tick, setup=setup, sparse=sparse,
                action=result["applied_action"], effect=result["intervention_effect"], events=result["events"])
            return result, done or truncated

        try:
            for _ in range(31):
                for index in info["action_mask"].nonzero()[0]:
                    action = env.actions[index]
                    if label(action) in rows:
                        continue
                    branch = deepcopy(env)
                    try:
                        result, ended = exercise(branch, index, "idle")
                        if action.get("preset") == "resilient" and not ended:
                            for other in result["action_mask"].nonzero()[0]:
                                option = env.actions[other]
                                if option.get("kind") == action["kind"] and option.get("preset") == "standard":
                                    exercise(branch, other, "resilient")
                                    break
                    finally:
                        branch.close()
                if wanted == rows.keys() or (not sparse and all(key.startswith("create_species/")
                        for key in wanted - rows.keys())):
                    break
                _, _, done, truncated, info = env.step(0)
                if done or truncated:
                    break
        finally:
            env.close()
    assert wanted == rows.keys(), wanted - rows.keys()
    return dict(seed=seed, variants=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=811203)
    args = parser.parse_args()
    args.output.write_text(json.dumps(sweep(args.seed), indent=2), encoding="utf8")
