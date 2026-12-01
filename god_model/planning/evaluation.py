"""Paired evaluation of shooting and the PPO checkpoint that proposes its actions."""

from dataclasses import asdict, replace
from functools import partial
import json
from statistics import mean

from god_model.env.heaven import HeavenEnv

from .shooting import MaskablePPOPrior, PlanningSettings, ShootPlanner


def matching_environment(ppo, jepa):
    """Rebuild the original environment and check action IDs and weights."""
    spec = ppo.training_spec["environment"]
    if jepa.env_spec != spec:
        raise ValueError("PPO and JEPA environment specifications differ")
    region_size = max(size for action in spec["actions"][1:] for size in action["region"][2:])
    env = HeavenEnv(spec["scenario"], region_size=region_size, max_steps=spec["max_steps"],
                    collapse_steps=spec["collapse_steps"], weights=spec["weights"])
    if json.loads(json.dumps(env.environment_spec())) != spec:
        env.close()
        raise ValueError("Current environment differs from the checkpoint specification")
    return env


def _planned_action(planner, env, observation, info):
    return planner(observation, info["action_mask"],
                   remaining_decisions=env.max_steps - env.decisions)


class PlanningEvaluation:
    """Load no checkpoints here so each worker can reuse its own two models."""

    def __init__(self, ppo, jepa, seeds, *, settings=PlanningSettings(), horizons=None, device="cpu"):
        from god_model.eval.ecosystem import ppo_policy

        seeds = tuple(seeds)
        if not seeds or len(set(seeds)) != len(seeds):
            raise ValueError("Pass a nonempty list of distinct evaluation seeds")
        if ppo.training_spec.get("seed") in seeds:
            raise ValueError("Evaluation seeds overlap the PPO training seed")
        model_seeds = {seed for split in jepa.data_seeds.values() for seed in split}
        if model_seeds.intersection(seeds):
            raise ValueError("Evaluation seeds overlap JEPA training or validation")
        horizons = (settings.horizon,) if horizons is None else tuple(horizons)
        if not horizons or len(set(horizons)) != len(horizons):
            raise ValueError("Pass a nonempty list of distinct horizons")

        self.seeds = seeds
        self.settings = {
            ("planning" if len(horizons) == 1 else f"planning_h{horizon}"): replace(settings, horizon=horizon)
            for horizon in horizons
        }
        prior = MaskablePPOPrior(ppo)
        self.policies = {"ppo": ppo_policy(ppo)}
        for name, config in self.settings.items():
            self.policies[name] = partial(_planned_action, ShootPlanner(jepa, prior, config, device=device))
        self.env = matching_environment(ppo, jepa)
        self.metadata = {
            "environment": self.env.environment_spec(),
            "ppo_training_steps": ppo.num_timesteps,
            "seeds": list(seeds),
            "settings": {name: asdict(config) for name, config in self.settings.items()},
        }

    def episode(self, seed, replay_directory=None):
        from god_model.eval.ecosystem import replay_episode

        pair = {"seed": seed}
        for name, policy in self.policies.items():
            replay_path = replay_directory / f"{seed}-{name}.jsonl" if replay_directory is not None else None
            pair[name] = replay_episode(self.env, policy, seed, replay_path=replay_path)
        baseline = _metrics(pair["ppo"])
        for name in self.settings:
            planned = _metrics(pair[name])
            pair[f"{name}_minus_ppo"] = {key: planned[key] - value for key, value in baseline.items()}
        return pair

    def close(self):
        self.env.close()


def evaluate_planning(ppo, jepa, seeds, *, settings=PlanningSettings(), horizons=None,
                      device="cpu", replay_directory=None):
    """Use the same deterministic environment setup for each seed and policy."""
    evaluation = PlanningEvaluation(ppo, jepa, seeds, settings=settings, horizons=horizons, device=device)
    try:
        episodes = [evaluation.episode(seed, replay_directory) for seed in evaluation.seeds]
        return planning_report(evaluation.metadata, episodes)
    finally:
        evaluation.close()


def planning_report(metadata, episodes):
    settings = metadata["settings"]
    summary = {}
    for name in settings:
        differences = [pair[f"{name}_minus_ppo"] for pair in episodes]
        returns = [row["return"] for row in differences]
        summary[name] = {
            "mean_planning_minus_ppo": {key: mean(row[key] for row in differences) for key in differences[0]},
            "planning_reward_wins": sum(score > 0.0 for score in returns),
            "ppo_reward_wins": sum(score < 0.0 for score in returns),
            "reward_ties": sum(score == 0.0 for score in returns),
        }
    return metadata | {
        "settings": settings.get("planning", settings),
        "search": {
            "first_actions": "Highest-probability PPO actions allowed by the real mask, plus Idle.",
            "blueprint_regions": "A global species/preset edit keeps its highest-prior legal region ID. "
                                 "Other actions retain their region distinctions.",
            "continuation": "Every imagined branch proposes Idle after the first decision.",
            "score": "Discounted sum of predicted immediate weighted rewards.",
            "execution": "Execute only the first action, then replan from the real environment.",
            "termination": "Clip lookahead at the episode limit. Imagined collapse is not predicted.",
        },
        "summary": summary.get("planning", summary),
        "episodes": episodes,
    }


def _metrics(episode):
    ecology = episode["ecology"]
    budget = episode["budget"]
    releases = budget["predator_releases_by_placement"]
    return {
        "return": episode["return"],
        "intervention_energy": episode["intervention_energy"],
        "predator_ticks": ecology["presence"]["predator"]["present_ticks"],
        "herbivore_ticks": ecology["presence"]["herbivore"]["present_ticks"],
        "predator_with_herbivore_ticks": ecology["predator_with_herbivore_ticks"],
        "predator_releases_near_prey": releases.get("near", 0),
        "predator_releases_far_from_prey": releases.get("far", 0),
        "blueprint_reversals": sum(budget["blueprint_reversals_by_kind"].values()),
    }
