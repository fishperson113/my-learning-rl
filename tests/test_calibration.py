from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile
import json
import pytest

pytest.importorskip("sb3_contrib")

from god_model.rl import calibration
from god_model.rl.ppo import PPOSettings


def test_calibration_can_select_cpu_on_a_cuda_host(tmp_path, monkeypatch):
    times = {("cpu", 1): 2, ("cpu", 2): 1, ("cuda", 1): 4, ("cuda", 2): 3}
    closed = []

    def fake_train(scenario, checkpoint, *, device, n_envs, **kwargs):
        return SimpleNamespace(phase_samples=[(times[device, n_envs], 0.1)],
                               get_env=lambda: SimpleNamespace(close=lambda: closed.append((device, n_envs))))

    monkeypatch.setattr(calibration, "train", fake_train)
    monkeypatch.setattr(calibration.torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(calibration, "worker_counts", lambda: (1, 2, 4))
    report = calibration.calibrate({}, settings=PPOSettings(6, 2, 1))
    assert (report["selected"]["device"], report["selected"]["n_envs"]) == ("cpu", 2)
    assert len(closed) == len(report["trials"]) == 4


def test_checkpoint_runtime_reads_parameters_without_deserializing_model(tmp_path):
    path = Path(tmp_path) / "previous.zip"
    with ZipFile(path, "w") as archive:
        archive.writestr("data", json.dumps({"training_spec": {"device": "cuda"}}))
    assert calibration.checkpoint_runtime(path) == ("cuda", 1)
