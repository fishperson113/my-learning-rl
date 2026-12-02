"""Compare Idle with temporary food support in the same village scenario."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

from god_model.env.baselines import idle_policy
from god_model.env.heaven import HeavenEnv
from god_model.eval.ecosystem import replay_episode


class VillageEvaluation(HeavenEnv):
    def reset(self, **kwargs):
        result = super().reset(**kwargs)
        self.mortal_birth_ticks = []
        step = self.core.step

        def record(action=None):
            frame = step(action)
            self.mortal_birth_ticks.extend(
                frame["t"] for event in frame["events"]
                if event["type"] == "birth" and event["kind"] == "mortal"
            )
            return frame

        self.core.step = record
        return result


def food_support(env, info):
    hungry = [entity for entity in env.entities if entity["kind"] == "mortal"
              and entity["satiety"] <= 3 * env.core._cultivators.config.metabolism]
    choices = []
    for index in info["action_mask"].nonzero()[0]:
        action = env.actions[index]
        if action["type"] != "support_village":
            continue
        y, x = env.core._cultivators.village_food_target(action["region"])
        count = sum(entity["x"] == x and entity["y"] == y for entity in hungry)
        if count:
            choices.append((count, int(index)))
    return max(choices, default=(0, 0))[1]


def expected_return(env, action, horizon):
    trial = deepcopy(env)
    # The evaluation wrapper records births on the original world.
    trial.core.__dict__.pop("step", None)
    total = 0.0
    try:
        for index in range(horizon):
            _, reward, terminated, truncated, _ = trial.step(action if index == 0 else 0)
            total += reward
            if terminated or truncated:
                break
    finally:
        trial.close()
    return total


def evaluate(job):
    scenario, seed, label, steps, stop, lookahead = job
    env = VillageEvaluation(scenario, max_steps=steps)

    def policy(env, obs, info):
        if info["tick"] >= stop:
            return 0
        action = food_support(env, info)
        if action and lookahead:
            if expected_return(env, action, lookahead) <= expected_return(env, 0, lookahead) + 0.05:
                return 0
        return action

    try:
        result = replay_episode(env, policy if label == "food_support" else idle_policy, seed)
        result["births_after_support"] = sum(tick >= stop for tick in env.mortal_birth_ticks)
        result["environment"] = env.environment_spec()
    finally:
        env.close()
    if result["invalid_actions"] or not result["qi_conserved_every_tick"]:
        raise RuntimeError("Invalid village trial")
    if any(row["tick"] >= stop and row["applied_action"]["type"] != "none" for row in result["actions"]):
        raise RuntimeError("An intervention occurred after the support window")
    return {"policy": label, "growth": scenario["cultivators"]["village_food_growth"], **result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--seeds", type=int, nargs="+", required=True)
    parser.add_argument("--growth", type=int, nargs="+")
    parser.add_argument("--steps", type=int, default=100)
    parser.add_argument("--support-until", type=int, default=200)
    parser.add_argument("--lookahead", type=int, default=0)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if args.lookahead < 0:
        parser.error("--lookahead must be nonnegative")
    source = args.scenario.read_bytes()
    scenario = json.loads(source)
    growth_values = args.growth or [scenario["cultivators"]["village_food_growth"]]
    jobs = []
    for growth in growth_values:
        variant = scenario | {"cultivators": scenario["cultivators"] | {"village_food_growth": growth}}
        jobs.extend((variant, seed, label, args.steps, args.support_until, args.lookahead)
                    for seed in args.seeds for label in ("idle", "food_support"))
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(evaluate, jobs))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps({
        "source": str(args.scenario), "source_sha256": sha256(source).hexdigest(),
        "support_until_tick": args.support_until, "lookahead_decisions": args.lookahead, "episodes": rows,
    }) + "\n", encoding="utf-8")
    for row in rows:
        print(row["growth"], row["seed"], row["policy"], row["final_population"]["mortal"],
              row["births_after_support"], row["interventions"], f"{row['return']:.2f}")


if __name__ == "__main__":
    main()
