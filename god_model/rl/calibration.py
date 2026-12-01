"""Choose PPO execution settings from short trials on the current host."""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from zipfile import ZipFile

import torch

from .ppo import PPOSettings, train


def worker_counts():
    limit = os.cpu_count() or 1
    if hasattr(os, "sched_getaffinity"):
        limit = min(limit, len(os.sched_getaffinity(0)))
    try:
        quota, period = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        if quota != "max":
            limit = min(limit, max(1, int(quota) // int(period)))
    except (OSError, ValueError, ZeroDivisionError):
        pass
    return tuple(count for count in (1, 2, 4) if count <= limit)


def checkpoint_runtime(path):
    with ZipFile(path) as archive:
        training_spec = json.loads(archive.read("data"))["training_spec"]
    return training_spec["device"], training_spec.get("n_envs", 1)


def calibrate(scenario, *, device="auto", workers=None, seed=42, settings=None, rollouts=1):
    """Compare throughput of identical PPO rollouts without reusing trial weights."""
    settings = settings or PPOSettings()
    workers = (tuple(count for count in worker_counts() if settings.rollout_steps % count == 0)
               if workers is None else tuple(workers))
    if not workers or any(type(count) is not int or count <= 0 or settings.rollout_steps % count
                          for count in workers):
        raise ValueError("Worker counts must divide the rollout size")
    if type(rollouts) is not int or rollouts <= 0:
        raise ValueError("Expected a positive calibration rollout count")
    if device not in ("auto", "cpu", "cuda"):
        raise ValueError("Expected auto, cpu, or cuda")
    devices = ("cpu", "cuda") if device == "auto" and torch.cuda.is_available() else (
        "cpu" if device == "auto" else device,
    )
    trials = []
    with TemporaryDirectory() as directory:
        for target in devices:
            for count in workers:
                print(f"[PPO calibration] device={target} n_envs={count}", flush=True)
                start = perf_counter()
                try:
                    model = train(
                        scenario, Path(directory) / f"{target}-{count}.zip",
                        steps=settings.rollout_steps * rollouts, seed=seed, settings=settings,
                        device=target, n_envs=count, profile_phases=True,
                    )
                except RuntimeError as error:
                    if device != "auto" or target != "cuda":
                        raise
                    print(f"[PPO calibration] CUDA trial failed: {error}", flush=True)
                    trials.append({"device": target, "n_envs": count, "error": str(error)})
                    continue
                try:
                    rollout = sum(sample[0] for sample in model.phase_samples)
                    update = sum(sample[1] for sample in model.phase_samples)
                    speed = settings.rollout_steps * rollouts / (rollout + update)
                    row = {"device": target, "n_envs": count, "decisions_per_second": speed,
                           "rollout_seconds": rollout, "update_seconds": update,
                           "wall_seconds": perf_counter() - start}
                    trials.append(row)
                    print(f"[PPO calibration] {speed:.1f} decisions/s", flush=True)
                finally:
                    model.get_env().close()
                del model
    selected = max((row for row in trials if "decisions_per_second" in row),
                   key=lambda row: row["decisions_per_second"])
    print(f"[PPO calibration] selected device={selected['device']} n_envs={selected['n_envs']}", flush=True)
    return {"rollout_total": settings.rollout_steps, "rollouts_per_trial": rollouts,
            "trials": trials, "selected": selected}
