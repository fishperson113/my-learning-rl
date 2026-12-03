"""Collect episode-aligned grid transitions for action-conditioned prediction."""

from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from hashlib import file_digest
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from god_model.env.baselines import EVAL_SEEDS, episode_heuristic, idle_policy
from god_model.env.heaven import HeavenEnv


SCHEMA_VERSION = "1.0"
TRAIN_SEEDS = tuple(range(2000, 2012))
VALIDATION_SEEDS = tuple(range(3000, 3004))


def _sha256(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def _random_action(env, info, rng):
    choices = {}
    for index in np.flatnonzero(info["action_mask"]):
        key = env.actions[index]["type"]
        choices.setdefault(key, []).append(int(index))
    # Sample the action family first so many smoothing regions do not drown
    # out rare legal options such as tribulation.
    family = tuple(choices)[rng.integers(len(choices))]
    return int(rng.choice(choices[family]))


def _episode(env, policy, seed, ppo, reward_keys):
    obs, info = env.reset(seed=seed)
    rng = np.random.default_rng(np.random.SeedSequence((seed, 202604)))
    arrays = {"observation": [obs], "action_mask": [info["action_mask"]],
              "total_energy": [info["total_energy"]], "action": [], "reward": [],
              "reward_components": [], "weighted_reward": [],
              "terminated": [], "truncated": [], "intervention_energy": []}
    select = episode_heuristic(env) if policy == "heuristic" else idle_policy
    counts, events = Counter(), Counter()
    while True:
        if policy == "ppo":
            action, _ = ppo.predict(obs, deterministic=True, action_masks=info["action_mask"])
            action = int(action.item())
        elif policy == "random_valid":
            action = _random_action(env, info, rng)
        else:
            action = select(env, obs, info)
        obs, reward, terminated, truncated, info = env.step(action)
        if info["invalid_action"]:
            raise RuntimeError(f"Masked action selected by {policy}")
        counts[info["applied_action"]["type"]] += 1
        events.update(info["events"])
        for name, value in (
            ("observation", obs), ("action_mask", info["action_mask"]), ("total_energy", info["total_energy"]),
            ("action", action), ("reward", reward), ("terminated", terminated), ("truncated", truncated),
            ("intervention_energy", info["intervention_energy"]),
            ("reward_components", [info["reward_components"][key] for key in reward_keys]),
            ("weighted_reward", [info["weighted_reward"][key] for key in reward_keys]),
        ):
            arrays[name].append(value)
        if terminated or truncated:
            break
    dtypes = {
        "observation": np.float32, "action_mask": np.bool_, "total_energy": np.int64,
        "action": np.int32, "reward": np.float32, "reward_components": np.float32,
        "weighted_reward": np.float32, "terminated": np.bool_, "truncated": np.bool_,
        "intervention_energy": np.int64,
    }
    return {key: np.asarray(values, dtype=dtypes[key]) for key, values in arrays.items()}, counts, events


def _load_policy(checkpoint, digest):
    import torch
    from god_model.rl.ppo import MaskablePPO

    torch.set_num_threads(1)
    model = MaskablePPO.load(checkpoint, device="cpu")
    if _sha256(checkpoint) != digest:
        raise ValueError("Checkpoint changed during collection setup")
    return model


def _write_seed(env, ppo, staged, split, seed, policies, reward_keys):
    entries, total_counts, total_events = [], Counter(), Counter()
    for policy in policies:
        relative = f"{split}/{seed}-{policy}.npz"
        path = staged / relative
        arrays, counts, events = _episode(env, policy, seed, ppo, reward_keys)
        np.savez_compressed(path, **arrays)
        total_counts.update(counts)
        total_events.update(events)
        entries.append({"file": relative, "split": split, "policy": policy,
                        "seed": seed, "steps": len(arrays["action"]),
                        "sha256": _sha256(path), "action_counts": dict(counts)})
    return entries, total_counts, total_events


def _collect_seed(scenario, checkpoint, digest, staged, split, seed, policies, reward_keys):
    env = HeavenEnv(scenario)
    try:
        ppo = _load_policy(checkpoint, digest) if checkpoint else None
        return _write_seed(env, ppo, staged, split, seed, policies, reward_keys)
    finally:
        env.close()


def collect(scenario, output, *, train_seeds=TRAIN_SEEDS, validation_seeds=VALIDATION_SEEDS,
            checkpoint=None, workers=1):
    """Write one numeric NPZ per episode plus a manifest, without replacing another dataset."""
    splits = {"train": tuple(train_seeds), "validation": tuple(validation_seeds)}
    seeds = (*splits["train"], *splits["validation"])
    if (not all(splits.values()) or any(type(seed) is not int or seed < 0 for seed in seeds)
            or len(set(seeds)) != len(seeds) or set(seeds) & set(EVAL_SEEDS)):
        raise ValueError("Use unique nonnegative seed splits, excluding the PPO evaluation seeds")
    if type(workers) is not int or workers < 1:
        raise ValueError("Expected a positive worker count")
    output = Path(output)
    if output.exists():
        raise FileExistsError(output)
    env = HeavenEnv(scenario)
    env_spec = json.loads(json.dumps(env.environment_spec()))
    policies = ["idle", "heuristic", "random_valid"]
    ppo = provenance = digest = None
    if checkpoint is not None:
        checkpoint = Path(checkpoint)
        digest = _sha256(checkpoint)
        ppo = _load_policy(checkpoint, digest)
        if ppo.training_spec["environment"] != env_spec:
            raise ValueError("PPO checkpoint environment differs from the transition dataset")
        if ppo.training_spec["seed"] in seeds:
            raise ValueError("Transition splits must exclude the PPO training seed")
        policies.append("ppo")
        provenance = {"file": checkpoint.name, "sha256": digest,
                      "training_steps": ppo.num_timesteps, "training_seed": ppo.training_spec["seed"],
                      "training_envs": ppo.training_spec.get("n_envs", 1)}
    reward_keys = tuple(env.weights)
    manifest = {"schema_version": SCHEMA_VERSION, "env_spec": env_spec,
                "splits": {split: list(values) for split, values in splits.items()},
                "policies": policies, "ppo_checkpoint": provenance, "reward_keys": list(reward_keys), "episodes": []}
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as temporary:
        staged = Path(temporary) / "dataset"
        staged.mkdir()
        for split in splits:
            (staged / split).mkdir()
        jobs = [(staged, split, seed, policies, reward_keys) for split, values in splits.items() for seed in values]
        if workers == 1:
            batches = [_write_seed(env, ppo, *job) for job in jobs]
        else:
            with ProcessPoolExecutor(max_workers=min(workers, len(jobs))) as pool:
                futures = [pool.submit(_collect_seed, scenario, checkpoint, digest, *job) for job in jobs]
                batches = [future.result() for future in futures]
        total_counts, total_events = Counter(), Counter()
        for entries, counts, events in batches:
            manifest["episodes"].extend(entries)
            total_counts.update(counts)
            total_events.update(events)
        manifest["action_counts"] = dict(total_counts)
        manifest["event_counts"] = dict(total_events)
        (staged / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        staged.rename(output)
    return manifest
