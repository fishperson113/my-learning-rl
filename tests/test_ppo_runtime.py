import importlib
import sys

import pytest

from god_model.rl.runtime import gymnasium_only_imports, new_run_directory


def test_runs_in_same_output_folder_preserve_existing_checkpoints(tmp_path):
    legacy = tmp_path / "ppo-v1.zip"
    legacy.write_bytes(b"legacy")
    first = new_run_directory(tmp_path)
    first_checkpoint = first / "ppo-v1.zip"
    first_checkpoint.write_bytes(b"first run")
    second = new_run_directory(tmp_path)
    assert first != second and first.parent == second.parent == tmp_path / "ppo-runs"
    assert second.is_dir() and not (second / "ppo-v1.zip").exists()
    assert legacy.read_bytes() == b"legacy" and first_checkpoint.read_bytes() == b"first run"


def test_unused_imports_are_blocked_only_in_scope(monkeypatch):
    names = ("gym", "torch.utils.tensorboard")
    for name in names:
        monkeypatch.delitem(sys.modules, name, raising=False)
    with gymnasium_only_imports():
        for name in names:
            with pytest.raises(ModuleNotFoundError):
                importlib.import_module(name)
    assert all(name not in sys.modules for name in names)
