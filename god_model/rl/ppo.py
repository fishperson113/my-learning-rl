"""Maskable PPO training, checkpoint continuation, and paired evaluation."""

from collections import Counter
from contextlib import suppress
from dataclasses import asdict, dataclass
from functools import partial
import json
from math import isfinite
import multiprocessing
from pathlib import Path
import random
from tempfile import TemporaryDirectory
from time import perf_counter, sleep

import cloudpickle
import numpy as np
import torch
from torch import nn

from god_model.env.baselines import evaluate as evaluate_baselines
from god_model.env.heaven import HeavenEnv
from .runtime import gymnasium_only_imports, gymnasium_worker

with gymnasium_only_imports():
    from sb3_contrib import MaskablePPO
    from stable_baselines3.common.monitor import Monitor
    from stable_baselines3.common.torch_layers import BaseFeaturesExtractor
    from stable_baselines3.common.vec_env import SubprocVecEnv, VecEnv


class GridEncoder(BaseFeaturesExtractor):
    """One spatial convolution per observation channel, then mix and pool."""

    def __init__(self, observation_space):
        channels = observation_space.shape[0]
        super().__init__(observation_space, features_dim=256)
        self.encoder = nn.Sequential(
            nn.Conv2d(channels, channels * 2, kernel_size=3, padding=1, groups=channels),
            nn.SiLU(),
            nn.Conv2d(channels * 2, 16, kernel_size=3, padding=1),
            nn.SiLU(),
            nn.AdaptiveAvgPool2d((4, 4)),
            nn.Flatten(),
        )

    def forward(self, observations):
        return self.encoder(observations)


class ProfiledPPO(MaskablePPO):
    """Measure rollout collection and optimization separately."""

    profile_phases = False

    def _synchronize(self):
        if self.device.type == "cuda":
            torch.cuda.synchronize(self.device)

    def collect_rollouts(self, *args, **kwargs):
        if not self.profile_phases:
            return super().collect_rollouts(*args, **kwargs)
        self._synchronize()
        start = perf_counter()
        result = super().collect_rollouts(*args, **kwargs)
        self._synchronize()
        self.rollout_seconds = perf_counter() - start
        return result

    def train(self):
        if not self.profile_phases:
            return super().train()
        self._synchronize()
        start = perf_counter()
        super().train()
        self._synchronize()
        self.update_seconds = perf_counter() - start
        self.phase_samples.append((self.rollout_seconds, self.update_seconds))
        total = self.rollout_seconds + self.update_seconds
        print(f"[PPO timing] steps={self.num_timesteps} rollout={self.rollout_seconds:.3f}s "
              f"update={self.update_seconds:.3f}s rollout_share={self.rollout_seconds / total:.1%}",
              flush=True)


@dataclass(frozen=True)
class PPOSettings:
    rollout_steps: int = 512
    batch_size: int = 128
    epochs: int = 4
    learning_rate: float = 3e-4
    gamma: float = 0.99
    ent_coef: float = 0.0

    def __post_init__(self):
        if (self.rollout_steps < 2 or self.batch_size < 2 or self.epochs < 1
                or self.rollout_steps % self.batch_size):
            raise ValueError("Batch size must divide the rollout and epochs must be positive")
        if not (0 < self.learning_rate and 0 < self.gamma <= 1):
            raise ValueError("Invalid learning rate or discount")
        if not isfinite(self.ent_coef) or self.ent_coef < 0:
            raise ValueError("Entropy coefficient must be finite and nonnegative")


def _normalized(spec):
    return json.loads(json.dumps(spec))


class SnapshotMonitor(Monitor):
    def snapshot(self):
        return cloudpickle.dumps(self)


class MaskCachedSubprocVecEnv(SubprocVecEnv):
    """Reuse masks already delivered with step and reset replies."""

    _action_masks = None

    def __init__(self, factories):
        self.waiting = self.closed = False
        self.processes = []
        context = multiprocessing.get_context("spawn")
        self.remotes, self.work_remotes = zip(*(context.Pipe() for _ in factories), strict=True)
        try:
            for remote, peer, factory in zip(self.remotes, self.work_remotes, factories, strict=True):
                worker = context.Process(target=gymnasium_worker, args=(peer, remote, cloudpickle.dumps(factory)),
                                         daemon=True)
                worker.start()
                self.processes.append(worker)
                peer.close()
            self.remotes[0].send(("get_spaces", None))
            observation_space, action_space = self.remotes[0].recv()
            VecEnv.__init__(self, len(factories), observation_space, action_space)
        except BaseException:
            for peer in self.work_remotes:
                peer.close()
            _close_failed_environment(self)
            raise

    def reset(self):
        obs = super().reset()
        self._action_masks = [info["action_mask"] for info in self.reset_infos]
        return obs

    def step_wait(self):
        obs, rewards, dones, infos = super().step_wait()
        self._action_masks = [
            (reset if done else info)["action_mask"]
            for done, info, reset in zip(dones, infos, self.reset_infos, strict=True)
        ]
        return obs, rewards, dones, infos

    def env_method(self, method_name, *method_args, indices=None, **method_kwargs):
        if (method_name == "action_masks" and self._action_masks is not None and indices is None
                and not method_args and not method_kwargs):
            return [mask.copy() for mask in self._action_masks]
        return super().env_method(method_name, *method_args, indices=indices, **method_kwargs)


def _new_worker(scenario):
    return SnapshotMonitor(HeavenEnv(scenario))


def _close_failed_environment(env):
    if not isinstance(env, SubprocVecEnv):
        with suppress(OSError):
            env.close()
        return
    # A failed step may already have consumed some replies. Graceful close()
    # would try to read those replies again and can block on an empty pipe.
    for process in env.processes:
        with suppress(OSError):
            if process.is_alive():
                process.terminate()
    for process in env.processes:
        with suppress(OSError):
            process.join(timeout=1)
            if process.is_alive():
                process.kill()
                process.join(timeout=1)
    for remote in env.remotes:
        with suppress(OSError):
            remote.close()
    env.closed = True


def _save(model, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    env = model.get_env()
    state = {
        "python": random.getstate(),
        "numpy": np.random.get_state(),
        "torch": torch.get_rng_state(),
        "cuda": torch.cuda.get_rng_state_all() if model.device.type == "cuda" else None,
    }
    if isinstance(env, SubprocVecEnv):
        state["workers"] = env.env_method("snapshot")
    else:
        state["environment"] = env
    model.continuation_state = cloudpickle.dumps(state)
    try:
        with TemporaryDirectory(dir=path.parent) as directory:
            staged = Path(directory) / path.name
            with gymnasium_only_imports():
                model.save(staged)
            # Windows file scanners may briefly hold the old checkpoint open.
            for delay in (0.05, 0.15, 0.45):
                try:
                    staged.replace(path)
                    return
                except PermissionError as error:
                    if getattr(error, "winerror", None) not in (5, 32, 33):
                        raise
                    sleep(delay)
            staged.replace(path)
    finally:
        del model.continuation_state


def _load(path, spec, seed, settings, device, n_envs):
    model = ProfiledPPO.load(path, device=device, force_reset=False)
    if model.training_spec["environment"] != spec:
        raise ValueError("Checkpoint environment specification differs")
    saved_settings = {"ent_coef": 0.0, **model.training_spec["settings"]}
    if model.training_spec["seed"] != seed or saved_settings != asdict(settings):
        raise ValueError("Checkpoint training seed or configuration differs")
    model.training_spec["settings"] = saved_settings
    if model.training_spec.get("n_envs", 1) != n_envs:
        raise ValueError("Checkpoint environment count differs. Match N_ENVS to resume.")
    if model.training_spec["device"] != model.device.type:
        raise ValueError("Resume requires the same device type as the checkpoint")
    state = cloudpickle.loads(model.continuation_state)
    del model.continuation_state
    if n_envs == 1:
        env = state["environment"]
    else:
        env = MaskCachedSubprocVecEnv([partial(cloudpickle.loads, data) for data in state["workers"]])
    try:
        model.set_env(env, force_reset=False)
        random.setstate(state["python"])
        np.random.set_state(state["numpy"])
        torch.set_rng_state(state["torch"])
        if state["cuda"] is not None:
            torch.cuda.set_rng_state_all(state["cuda"])
    except BaseException:
        _close_failed_environment(env)
        raise
    return model


def train(scenario, checkpoint, *, steps, seed, settings=None, device="cpu",
          resume=False, resume_from=None, checkpoint_every=None, verbose=0,
          profile_phases=False, n_envs=1):
    """Train in full rollouts and save policy, optimizer, environment, and RNG state."""
    settings = settings or PPOSettings()
    if type(n_envs) is not int or n_envs <= 0 or settings.rollout_steps % n_envs:
        raise ValueError("Environment count must divide the total rollout size")
    if type(seed) is not int or not 0 <= seed < 2**32:
        raise ValueError("Training seed must fit uint32")
    requested = torch.device(device)
    if requested.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("CUDA is unavailable. Enable the GPU accelerator in Kaggle.")
    interval = steps if checkpoint_every is None else checkpoint_every
    if (type(steps) is not int or type(interval) is not int or min(steps, interval) <= 0
            or steps % settings.rollout_steps or interval % settings.rollout_steps):
        raise ValueError("Steps and checkpoint interval must be positive multiples of the rollout length")
    checkpoint = Path(checkpoint)
    if checkpoint.suffix != ".zip":
        raise ValueError("Expected an SB3 checkpoint path ending in .zip")
    if resume_from is not None and not resume:
        raise ValueError("resume_from requires resume=True")
    source = Path(resume_from) if resume_from is not None else checkpoint
    if checkpoint.exists() and (not resume or source.resolve() != checkpoint.resolve()):
        raise FileExistsError(f"Checkpoint already exists: {checkpoint}")
    world = HeavenEnv(scenario)
    spec = _normalized(world.environment_spec())
    if resume:
        model = _load(source, spec, seed, settings, device, n_envs)
    else:
        env = world if n_envs == 1 else MaskCachedSubprocVecEnv(
            [partial(_new_worker, scenario) for _ in range(n_envs)])
        try:
            model = ProfiledPPO(
                "MlpPolicy", env, policy_kwargs={"features_extractor_class": GridEncoder,
                                                  "normalize_images": False},
                n_steps=settings.rollout_steps // n_envs, batch_size=settings.batch_size,
                n_epochs=settings.epochs, learning_rate=settings.learning_rate,
                gamma=settings.gamma, ent_coef=settings.ent_coef, seed=seed, device=device, verbose=verbose,
            )
        except BaseException:
            _close_failed_environment(env)
            raise
        model.training_spec = {"environment": spec, "seed": seed, "settings": asdict(settings),
                               "device": model.device.type, "n_envs": n_envs}
    actual = next(model.policy.parameters()).device
    if actual.type != requested.type or (requested.index is not None and actual.index != requested.index):
        _close_failed_environment(model.get_env())
        raise RuntimeError(f"Requested {requested}, but the PPO parameters are on {actual}")
    model.profile_phases = profile_phases
    model.phase_samples = []
    if verbose or profile_phases:
        print(f"[PPO device] requested={requested} parameters={actual} "
              f"vec_env={type(model.get_env()).__name__} n_envs={model.n_envs} "
              f"rollout_per_env={model.n_steps} rollout_total={model.n_steps * model.n_envs} "
              f"torch={torch.__version__} cuda_build={torch.version.cuda}", flush=True)
        if actual.type == "cuda":
            print(f"[PPO CUDA] gpu={torch.cuda.get_device_name(actual)} "
                  f"allocated_mib={torch.cuda.memory_allocated(actual) / 2**20:.2f}", flush=True)
    try:
        for start in range(0, steps, interval):
            model.learn(total_timesteps=min(interval, steps - start), reset_num_timesteps=False)
            _save(model, checkpoint)
    except BaseException:
        _close_failed_environment(model.get_env())
        raise
    return model


def evaluate_policy(model, scenario, seeds):
    env = HeavenEnv(scenario)
    if _normalized(env.environment_spec()) != model.training_spec["environment"]:
        raise ValueError("Evaluation environment differs from checkpoint specification")
    episodes = []
    for seed in seeds:
        obs, info = env.reset(seed=seed)
        score, interventions, cost = 0.0, 0, 0
        components = Counter()
        while True:
            action, _ = model.predict(obs, action_masks=info["action_mask"], deterministic=True)
            action = int(action.item())
            obs, reward, terminated, truncated, info = env.step(action)
            if info["invalid_action"]:
                raise AssertionError("Masked PPO selected an invalid action")
            score += reward
            interventions += int(action != 0)
            cost += info["intervention_energy"]
            components.update(info["weighted_reward"])
            if terminated or truncated:
                break
        episodes.append({"policy": "ppo", "seed": seed, "return": score, "steps": env.decisions,
                         "interventions": interventions, "intervention_energy": cost,
                         "collapsed": terminated, "final_population": info["population"],
                         "weighted_reward": dict(components)})
    return {"env_spec": env.environment_spec(), "training_steps": model.num_timesteps,
            "training_spec": model.training_spec, "episodes": episodes}


def compare_policy(model, scenario, seeds, *, baselines=None):
    seeds = tuple(seeds)
    ppo = evaluate_policy(model, scenario, seeds)
    if baselines is None:
        baselines = evaluate_baselines(scenario, seeds)
    expected = Counter((name, seed) for name in ("idle", "heuristic") for seed in seeds)
    received = Counter((row["policy"], row["seed"]) for row in baselines["episodes"])
    if _normalized(baselines["env_spec"]) != _normalized(ppo["env_spec"]) or received != expected:
        raise ValueError("Baseline report must match the PPO environment and evaluation seeds")
    return {"ppo": ppo, "baselines": baselines}
