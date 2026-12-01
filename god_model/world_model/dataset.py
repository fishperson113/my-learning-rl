"""Load and verify episode-aligned transition windows for JEPA."""

from bisect import bisect_right
from dataclasses import dataclass
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np

from god_model.data.transitions import SCHEMA_VERSION


@dataclass(frozen=True)
class Episode:
    seed: int
    observation: np.ndarray
    action: np.ndarray
    reward: np.ndarray
    total_energy: np.ndarray


def canonical_spec(spec):
    return json.loads(json.dumps(spec))


def load_transitions(directory, *, expected_env_spec=None):
    """Verify the manifest and return its complete, disjoint episode splits."""
    directory = Path(directory).resolve()
    if directory.is_file():
        manifest_path, directory = directory, directory.parent
    else:
        manifest_path = directory / "manifest.json"
    manifest = json.loads(manifest_path.read_bytes())
    spec = manifest["env_spec"]
    if manifest["schema_version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported transition manifest version")
    if expected_env_spec is not None and canonical_spec(expected_env_spec) != spec:
        raise ValueError("Transition environment does not match the requested environment")

    splits = manifest["splits"]
    if set(splits) != {"train", "validation"}:
        raise ValueError("Expected train and validation seed splits")
    seeds = splits["train"] + splits["validation"]
    if (not all(splits.values()) or any(type(seed) is not int or seed < 0 for seed in seeds)
            or len(set(seeds)) != len(seeds)):
        raise ValueError("Training and validation seeds must be unique and disjoint")

    episodes = {split: [] for split in splits}
    files = set()
    for entry in manifest["episodes"]:
        split, seed = entry["split"], entry["seed"]
        if split not in splits or seed not in splits[split]:
            raise ValueError("Episode seed is outside its declared split")
        path = (directory / entry["file"]).resolve()
        if not path.is_relative_to(directory) or path in files or path.suffix != ".npz":
            raise ValueError("Episode paths must be distinct NPZ files inside the dataset")
        files.add(path)
        with path.open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != entry["sha256"]:
                raise ValueError(f"Episode checksum mismatch: {entry['file']}")
        episodes[split].append(_load_episode(path, entry, spec, len(manifest["reward_keys"])))
    if any({episode.seed for episode in episodes[split]} != set(seeds) for split, seeds in splits.items()):
        raise ValueError("The manifest is missing episodes for declared seeds")
    return manifest, episodes


def _load_episode(path, entry, spec, reward_channels):
    with np.load(path, allow_pickle=False) as arrays:
        observations = arrays["observation"]
        actions = arrays["action"]
        rewards = arrays["reward"]
        weights = arrays["weighted_reward"]
        energy = arrays["total_energy"]
        mask = arrays["action_mask"]
        done = arrays["terminated"] | arrays["truncated"]
    steps = entry["steps"]
    action_count = len(spec["actions"])
    if (type(steps) is not int or steps < 1
            or observations.shape != (steps + 1, len(spec["layers"]), *spec["shape"])
            or actions.shape != (steps,) or rewards.shape != (steps,)
            or energy.shape != (steps + 1,) or mask.shape != (steps + 1, action_count)
            or weights.shape != (steps, reward_channels) or done.shape != (steps,)):
        raise ValueError(f"Invalid transition alignment: {path.name}")
    if (not np.issubdtype(actions.dtype, np.integer) or (actions < 0).any() or (actions >= action_count).any()
            or not mask[np.arange(steps), actions].all()):
        raise ValueError(f"Transition contains an invalid action: {path.name}")
    if (not np.isfinite(observations).all() or not np.isfinite(rewards).all()
            or not np.allclose(weights.sum(axis=1), rewards, atol=1e-6)
            or not np.issubdtype(energy.dtype, np.integer) or (energy < 0).any()
            or not done[-1] or done[:-1].any()):
        raise ValueError(f"Invalid rewards, states, or terminal flags: {path.name}")
    return Episode(entry["seed"], observations.astype(np.float32, copy=False),
                   actions.astype(np.int64, copy=False), rewards.astype(np.float32, copy=False), energy)


class TransitionWindows:
    """Index overlapping windows without copying episodes or crossing episode ends."""

    def __init__(self, episodes, horizon, *, include_partial=False):
        if type(horizon) is not int or horizon < 1:
            raise ValueError("The rollout horizon must be a positive integer")
        self.horizon = horizon
        self.include_partial = include_partial
        self.episodes = []
        self.offsets = [0]
        for episode in episodes:
            windows = len(episode.action) if include_partial else len(episode.action) - horizon + 1
            if windows > 0:
                self.episodes.append(episode)
                self.offsets.append(self.offsets[-1] + windows)

    def __len__(self):
        return self.offsets[-1]

    def __getitem__(self, index):
        if not 0 <= index < len(self):
            raise IndexError(index)
        episode_index = bisect_right(self.offsets, index) - 1
        episode = self.episodes[episode_index]
        start = index - self.offsets[episode_index]
        end = min(start + self.horizon, len(episode.action))
        data = {"observation": episode.observation[start:end + 1], "action": episode.action[start:end],
                "reward": episode.reward[start:end], "total_energy": episode.total_energy[start:end + 1]}
        if self.include_partial:
            data["valid_steps"] = end - start
            pad = self.horizon - data["valid_steps"]
            if pad:
                data["observation"] = np.pad(data["observation"], ((0, pad), (0, 0), (0, 0), (0, 0)), mode="edge")
                data["total_energy"] = np.pad(data["total_energy"], (0, pad), mode="edge")
                for key in ("action", "reward"):
                    data[key] = np.pad(data[key], (0, pad))
        return data
