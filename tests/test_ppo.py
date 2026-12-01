from pathlib import Path
from zipfile import ZipFile
import json

import pytest

pytest.importorskip("sb3_contrib")

import torch
import numpy as np
from stable_baselines3.common.vec_env import SubprocVecEnv

from god_model.rl.ppo import PPOSettings, ProfiledPPO, compare_policy, train


def test_exploration_setting_preserved_across_resume(tmp_path):
    torch.set_num_threads(1)
    scenario = {"terrain": [[0]], "qi": [[50]]}
    settings = PPOSettings(rollout_steps=4, batch_size=4, epochs=1, ent_coef=0.01)
    path = tmp_path / "explore.zip"
    for resume in (False, True):
        model = train(scenario, path, steps=4, seed=123, settings=settings, resume=resume)
        assert model.ent_coef == 0.01
        model.get_env().close()
    assert model.num_timesteps == 8


def test_old_default_entropy_checkpoint_can_resume(tmp_path):
    torch.set_num_threads(1)
    scenario = {"terrain": [[0]], "qi": [[50]]}
    settings = PPOSettings(rollout_steps=4, batch_size=4, epochs=1)
    path, legacy = tmp_path / "checkpoint.zip", tmp_path / "legacy.zip"
    model = train(scenario, path, steps=4, seed=123, settings=settings)
    model.get_env().close()
    with ZipFile(path) as source, ZipFile(legacy, "w") as target:
        for item in source.infolist():
            payload = source.read(item)
            if item.filename == "data":
                data = json.loads(payload)
                del data["training_spec"]["settings"]["ent_coef"]
                payload = json.dumps(data).encode()
            target.writestr(item, payload)
    resumed = train(scenario, legacy, steps=4, seed=123, settings=settings, resume=True)
    assert resumed.ent_coef == 0 and resumed.num_timesteps == 8
    resumed.get_env().close()


def test_cpu_resume_matches_uninterrupted_training(tmp_path):
    torch.set_num_threads(1)
    scenario = {"terrain": [[0, 1], [0, 0]], "qi": [[40, 30], [50, 80]]}
    settings = PPOSettings(rollout_steps=8, batch_size=4, epochs=1)
    whole = train(scenario, tmp_path / "whole.zip", steps=16, seed=123, settings=settings)
    partial = tmp_path / "resume.zip"
    train(scenario, partial, steps=8, seed=123, settings=settings)
    resumed = train(scenario, partial, steps=8, seed=123, settings=settings, resume=True)
    assert resumed.num_timesteps == 16
    for key, expected in whole.policy.state_dict().items():
        torch.testing.assert_close(resumed.policy.state_dict()[key], expected, rtol=0, atol=0)
    report = compare_policy(resumed, scenario, (1000,))
    assert report["ppo"]["episodes"][0]["steps"] == 5
    assert {row["policy"] for row in report["baselines"]["episodes"]} == {"idle", "heuristic"}


def test_resume_checks_environment_version_and_configuration(tmp_path):
    torch.set_num_threads(1)
    scenario = {"terrain": [[0]], "qi": [[50]]}
    settings = PPOSettings(rollout_steps=4, batch_size=4, epochs=1)
    path = tmp_path / "checkpoint.zip"
    train(scenario, path, steps=4, seed=0, settings=settings)
    with pytest.raises(ValueError, match="environment"):
        train({"terrain": [[0]], "qi": [[60]]}, path, steps=4, seed=0, settings=settings, resume=True)
    output = tmp_path / "working.zip"
    original = path.read_bytes()
    with pytest.raises(ValueError, match="environment"):
        train({"terrain": [[0]], "qi": [[60]]}, output, steps=4, seed=0, settings=settings,
              resume=True, resume_from=path)
    assert not output.exists()
    model = train(scenario, output, steps=4, seed=0, settings=settings, resume=True, resume_from=path)
    assert path.read_bytes() == original and output.is_file() and model.num_timesteps == 8


def test_checkpoint_replace_retries_after_windows_lock(tmp_path, monkeypatch):
    torch.set_num_threads(1)
    replace = Path.replace
    attempts = 0

    def briefly_locked(source, target):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            error = PermissionError("checkpoint locked")
            error.winerror = 5
            raise error
        return replace(source, target)

    monkeypatch.setattr(Path, "replace", briefly_locked)
    path = tmp_path / "checkpoint.zip"
    train({"terrain": [[0]], "qi": [[50]]}, path, steps=4, seed=0,
          settings=PPOSettings(rollout_steps=4, batch_size=4, epochs=1))
    assert path.is_file() and attempts == 2


def test_explicit_cuda_device_does_not_fall_back(tmp_path, monkeypatch):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: False)
    with pytest.raises(RuntimeError, match="CUDA is unavailable"):
        train({"terrain": [[0]], "qi": [[50]]}, tmp_path / "no-cuda.zip", steps=4,
              seed=0, device="cuda:0", settings=PPOSettings(4, 4, 1))


def test_phase_logging_reports_device_and_both_timings(tmp_path, capsys):
    torch.set_num_threads(1)
    train({"terrain": [[0]], "qi": [[50]]}, tmp_path / "profile.zip", steps=4,
          seed=0, settings=PPOSettings(4, 4, 1), profile_phases=True)
    output = capsys.readouterr().out
    assert "parameters=cpu" in output and "n_envs=1" in output
    assert "[PPO timing] steps=4 rollout=" in output and "update=" in output


def test_parallel_rollout_and_checkpoint_resume(tmp_path):
    torch.set_num_threads(1)
    scenario = {"terrain": [[0, 1], [0, 0]], "qi": [[40, 30], [50, 80]]}
    settings = PPOSettings(rollout_steps=8, batch_size=4, epochs=1)
    full = train(scenario, tmp_path / "parallel-full.zip", steps=16, seed=123, settings=settings, n_envs=2)
    try:
        env = full.get_env()
        assert isinstance(env, SubprocVecEnv)
        assert full.n_steps == 4 and full.n_steps * full.n_envs == 8
        assert len(set(env.get_attr("episode_seed"))) == 2
        np.testing.assert_array_equal(env.env_method("action_masks"),
                                      env.env_method("action_masks", indices=[0, 1]))
        expected = {key: tensor.detach().clone() for key, tensor in full.policy.state_dict().items()}
    finally:
        full.get_env().close()
    checkpoint = tmp_path / "parallel-resume.zip"
    partial = train(scenario, checkpoint, steps=8, seed=123, settings=settings, n_envs=2)
    assert partial.get_env().get_attr("episode_seed") == [123, 124]
    partial.get_env().close()
    with pytest.raises(ValueError, match="environment count"):
        train(scenario, checkpoint, steps=8, seed=123, settings=settings, resume=True)
    resumed = train(scenario, checkpoint, steps=8, seed=123, settings=settings, n_envs=2, resume=True)
    try:
        assert resumed.num_timesteps == 16
        for key, tensor in expected.items():
            torch.testing.assert_close(resumed.policy.state_dict()[key], tensor, rtol=0, atol=0)
    finally:
        resumed.get_env().close()


def test_parallel_failure_stops_workers_without_draining_pipes(tmp_path, monkeypatch):
    scenario = {"terrain": [[0]], "qi": [[50]]}
    workers = []

    def interrupt(self, *args, **kwargs):
        env = self.get_env()
        workers.extend(env.processes)
        env.waiting = True
        raise KeyboardInterrupt

    def forbid_graceful_close(self):
        pytest.fail("Attempted to drain a partially received rollout")

    monkeypatch.setattr(ProfiledPPO, "learn", interrupt)
    monkeypatch.setattr(SubprocVecEnv, "close", forbid_graceful_close)
    with pytest.raises(KeyboardInterrupt):
        train(scenario, tmp_path / "interrupt.zip", steps=4, seed=0,
              settings=PPOSettings(4, 4, 1), n_envs=2)
    assert len(workers) == 2 and not any(worker.is_alive() for worker in workers)
