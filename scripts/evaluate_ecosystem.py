"""Evaluate paired Thiên Đạo policies, with tick-level ecology and optional JSONL replays."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import cache, partial
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean

from god_model.env.baselines import EVAL_SEEDS, episode_heuristic, heuristic_policy, idle_policy
from god_model.env.heaven import HeavenEnv
from god_model.env.steward import Steward
from god_model.eval.ecosystem import placement_policy, ppo_policy, replay_episode


ROOT = Path(__file__).resolve().parents[1]
BASELINES = {"idle": idle_policy, "heuristic": heuristic_policy, "placement": placement_policy}


def _checkpoint_entry(value):
    label, separator, filename = value.partition("=")
    if not separator or not re.fullmatch(r"[a-zA-Z0-9_-]+", label) or not filename:
        raise argparse.ArgumentTypeError("Use LABEL=PATH, with letters, digits, underscores or hyphens in LABEL")
    path = Path(filename).resolve()
    if not path.is_file():
        raise argparse.ArgumentTypeError(f"Checkpoint not found: {path}")
    return label, path


@cache
def _load_checkpoints(entries):
    if not entries:
        return {}
    import torch
    from god_model.rl.ppo import MaskablePPO

    torch.set_num_threads(1)
    loaded = {}
    for label, path in entries:
        digest = sha256(path.read_bytes()).hexdigest()
        model = MaskablePPO.load(path, device="cpu")
        if sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Checkpoint changed during evaluation setup: {path}")
        training_spec = getattr(model, "training_spec", {})
        if "environment" not in training_spec:
            raise ValueError(f"Checkpoint has no training environment specification: {path}")
        loaded[label] = model, {"file": str(path), "sha256": digest, "training_steps": model.num_timesteps,
                                "training_spec": training_spec}
    return loaded


def _validate_checkpoint(env, model, label):
    expected = model.training_spec["environment"].copy()
    actual = json.loads(json.dumps(env.environment_spec()))
    # A longer or shorter evaluation horizon uses the same policy interface.
    expected.pop("max_steps")
    actual.pop("max_steps")
    if expected != actual:
        raise ValueError(f"Evaluation environment differs from checkpoint specification for {label}")


def _evaluate_seed(seed, *, scenario, max_steps, baselines, checkpoint_entries, replay_dir):
    env = HeavenEnv(scenario, max_steps=max_steps)
    policies = {}
    for label in baselines:
        if label in ("population", "resources", "reserve_pack"):
            if not isinstance(episode_heuristic(env), Steward):
                raise ValueError(f"{label} stewardship requires a finite-soil valley with villages and blueprints")
            policies[label] = Steward(label)
        else:
            policies[label] = BASELINES[label]
    if "heuristic" in policies:
        policies["heuristic"] = episode_heuristic(env)
    provenance = {}
    for label, (model, metadata) in _load_checkpoints(checkpoint_entries).items():
        _validate_checkpoint(env, model, label)
        policies[label] = ppo_policy(model)
        provenance[label] = metadata
    episodes = []
    try:
        for label, policy in policies.items():
            path = replay_dir / f"{seed}-{label}.jsonl" if replay_dir is not None else None
            episode = replay_episode(env, policy, seed, replay_path=path)
            if episode["invalid_actions"]:
                raise ValueError(f"Policy {label} made an invalid decision on seed {seed}")
            episodes.append({"policy": label, **episode})
    finally:
        env.close()
    return episodes, provenance


def _summarize(episodes, labels):
    summary = {}
    for label in labels:
        runs = [row for row in episodes if row["policy"] == label]
        summary[label] = {
            "episodes": len(runs), "mean_return": mean(row["return"] for row in runs),
            "mean_intervention_energy": mean(row["intervention_energy"] for row in runs),
            "mean_predator_present_ticks": mean(row["ecology"]["presence"]["predator"]["present_ticks"] for row in runs),
            "predator_present_at_end_episodes": sum(row["final_population"]["predator"] > 0 for row in runs),
        }
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", type=Path, default=ROOT / "configs/utility-playtest-scenario.json")
    parser.add_argument("--seeds", nargs="+", type=int, default=EVAL_SEEDS)
    parser.add_argument("--steps", "--max-steps", type=int, default=100, help="Maximum Gymnasium decisions per episode")
    parser.add_argument("--workers", type=int, default=1, help="Parallel seed evaluations")
    parser.add_argument("--policies", nargs="*", choices=(*BASELINES, "population", "resources", "reserve_pack"), default=tuple(BASELINES))
    parser.add_argument("--ppo", type=_checkpoint_entry, action="append", default=[], metavar="LABEL=CHECKPOINT")
    parser.add_argument("--output", type=Path, default=ROOT / "results/ecosystem-eval.json")
    parser.add_argument("--replays", type=Path, metavar="DIRECTORY", help="Write one renderer-compatible JSONL per episode")
    args = parser.parse_args()
    labels = [*args.policies, *(label for label, _ in args.ppo)]
    if not labels or len(set(labels)) != len(labels):
        parser.error("Select at least one policy and use unique policy labels")
    if min(args.steps, args.workers) < 1 or min(args.seeds) < 0 or len(set(args.seeds)) != len(args.seeds):
        parser.error("Use positive step and worker counts and unique nonnegative seeds")

    data = args.scenario.read_bytes()
    scenario = json.loads(data)
    env = HeavenEnv(scenario, max_steps=args.steps)
    spec = env.environment_spec()
    env.close()
    evaluate_seed = partial(_evaluate_seed, scenario=scenario, max_steps=args.steps, baselines=args.policies,
                            checkpoint_entries=tuple(args.ppo), replay_dir=args.replays)

    episodes, provenance = [], None
    if args.workers == 1:
        results = map(evaluate_seed, args.seeds)
    else:
        pool = ProcessPoolExecutor(max_workers=min(args.workers, len(args.seeds)))
        results = pool.map(evaluate_seed, args.seeds)
    try:
        for rows, checkpoints in results:
            if provenance is not None and provenance != checkpoints:
                raise ValueError("Checkpoint provenance changed between seeds")
            provenance = checkpoints
            episodes.extend(rows)
            for row in rows:
                ticks = row["ecology"]["presence"]["predator"]["present_ticks"]
                print(f"{row['seed']} {row['policy']}: return={row['return']:.3f}, "
                      f"predator present {ticks}/{row['ticks']} ticks", flush=True)
    finally:
        if args.workers > 1:
            pool.shutdown(cancel_futures=True)

    report = {"schema_version": 1, "env_spec": spec, "scenario_path": str(args.scenario),
              "scenario_sha256": sha256(data).hexdigest(), "seeds": args.seeds, "policies": labels,
              "checkpoints": provenance, "summary": _summarize(episodes, labels), "episodes": episodes}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
