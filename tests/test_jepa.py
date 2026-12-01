import json
from statistics import pstdev

import pytest

torch = pytest.importorskip("torch")

from god_model.data.transitions import collect
from god_model.env.heaven import HeavenEnv
from god_model.world_model import JEPA, JEPASettings, fit_jepa, load_jepa
from god_model.world_model.dataset import load_transitions, TransitionWindows


SCENARIO = {
    "terrain": [[0, 1], [0, 0]],
    "qi": [[40, 30], [50, 80]],
    "rules": {"utility_ai_enabled": True},
}


@pytest.fixture(scope="module")
def transitions(tmp_path_factory):
    directory = tmp_path_factory.mktemp("jepa") / "transitions"
    collect(SCENARIO, directory, train_seeds=(2000,), validation_seeds=(3000,))
    return directory


def test_transition_windows_end_at_episode_boundary(transitions):
    _, episodes = load_transitions(transitions)
    windows = TransitionWindows(episodes["train"], 2)
    first = windows[0]
    boundary = windows[3]
    next_episode = windows[4]
    assert {episode.seed for episode in episodes["train"]} == {2000}
    assert {episode.seed for episode in episodes["validation"]} == {3000}
    assert first["observation"].shape[0] == 3
    assert len(windows) == 12
    assert first["action"].tolist() == [0, 0]
    assert boundary["action"].tolist() == [0, 0]
    assert boundary["total_energy"].tolist() == [200, 200, 200]
    assert next_episode["observation"].shape == first["observation"].shape


def test_dataset_rejects_a_different_environment(transitions):
    different = HeavenEnv({**SCENARIO, "rules": {"utility_ai_enabled": False}})
    with pytest.raises(ValueError, match="environment"):
        load_transitions(transitions, expected_env_spec=different.environment_spec())


def test_target_is_frozen_and_follows_online_encoder_with_ema():
    model = JEPA(HeavenEnv(SCENARIO).environment_spec(), width=8, latent_channels=4)
    online = next(model.encoder.parameters())
    target = next(model.target_encoder.parameters())
    original = target.detach().clone()
    with torch.no_grad():
        online.add_(2)
    model.update_target(0.75)
    torch.testing.assert_close(target, original + 0.5)
    assert not target.requires_grad


def test_prediction_and_reward_are_batched_and_action_conditioned():
    torch.manual_seed(7)
    env = HeavenEnv(SCENARIO)
    obs, _ = env.reset(seed=2)
    model = JEPA(env.environment_spec(), width=8, latent_channels=4)
    with torch.inference_mode():
        latent = model.encode(torch.tensor(obs).expand(2, -1, -1, -1))
        actions = torch.tensor([0, 2])
        after = model.predict(latent, actions)
        reward = model.reward(latent, actions, after)
    assert after.shape == latent.shape
    assert reward.shape == (2,)
    assert not torch.allclose(after[0], after[1])
    assert reward[0] != reward[1]


def test_small_training_smoke_reports_held_out_baselines_and_reloads(transitions, tmp_path):
    checkpoint = tmp_path / "jepa.pt"
    metrics_path = tmp_path / "metrics.json"
    settings = JEPASettings(epochs=1, train_horizon=2, validation_horizons=(1, 3, 20),
                            batch_size=4, width=8, latent_channels=4, cpu_threads=1)
    metrics = fit_jepa(transitions, checkpoint, settings=settings, device="cpu", metrics_path=metrics_path)
    assert json.loads(metrics_path.read_text(encoding="utf-8")) == metrics
    assert metrics["dataset"]["splits"] == {"train": [2000], "validation": [3000]}
    assert set(metrics["rollout"]) == {"1", "3", "20"}
    assert metrics["rollout"]["1"]["samples"] == 15
    assert metrics["rollout"]["3"]["samples"] == 9
    assert metrics["rollout"]["20"]["samples"] == 0
    assert metrics["rollout"]["20"]["latent_skill"] is None
    assert metrics["training"][0]["examples"] == 12
    assert metrics["training"][0]["windows_per_second"] > 0
    assert metrics["rollout"]["3"]["persistence_mse"] >= 0
    assert metrics["rollout"]["3"]["reward_mae"] >= 0
    assert metrics["energy_probe"]["train_label_std"] == 0
    assert metrics["energy_probe"]["informative_labels"] is False
    assert metrics["rollout"]["3"]["energy_mae"] == 0
    assert metrics["representation"]["mean_channel_std"] > 0

    env = HeavenEnv(SCENARIO)
    model = load_jepa(checkpoint, expected_env_spec=env.environment_spec())
    assert model.env_spec == env.environment_spec()
    assert not model.training
    obs, _ = env.reset(seed=77)
    with torch.inference_mode():
        latent = model.encode(torch.tensor(obs)[None])
        action = torch.tensor([0])
        predicted = model.predict(latent, action)
        assert torch.isfinite(model.reward(latent, action, predicted)).all()
        assert model.energy(predicted).item() == 200


def test_loader_rejects_modified_episode(transitions, tmp_path):
    import shutil

    copied = tmp_path / "transitions"
    shutil.copytree(transitions, copied)
    manifest = json.loads((copied / "manifest.json").read_text(encoding="utf-8"))
    (copied / manifest["episodes"][0]["file"]).write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="checksum"):
        load_transitions(copied)


def test_free_qi_probe_uses_grid_energy_and_window_persistence(tmp_path):
    scenario = {**SCENARIO, "trees": {"initial": [[0, 0, 3]], "uptake": 2, "capacity": 40, "lifespan": 30}}
    directory = tmp_path / "transitions"
    manifest = collect(scenario, directory, train_seeds=(2000,), validation_seeds=(3000,))
    manifest["episodes"] = [row for row in manifest["episodes"] if row["split"] == "train" or row["policy"] == "idle"]
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    settings = JEPASettings(epochs=1, train_horizon=1, validation_horizons=(1, 3),
                            batch_size=4, width=8, latent_channels=4, cpu_threads=1)
    metrics = fit_jepa(directory, tmp_path / "probe.pt", settings=settings, device="cpu")

    # The tree starts with three Qi, gains one per tick and returns its store at age 30.
    assert metrics["energy_probe"]["validation_label_std"] == 0
    assert metrics["free_qi_probe"]["validation_label_std"] == pytest.approx(
        pstdev([197, 187, 177, 200, 200, 200, 200, 200]))
    assert metrics["rollout"]["1"]["free_qi_persistence_mae"] == pytest.approx(43 / 7)
    assert metrics["rollout"]["3"]["free_qi_persistence_mae"] == pytest.approx(39 / 5)
    assert 0 <= metrics["rollout"]["3"]["free_qi_mae"] < 100
