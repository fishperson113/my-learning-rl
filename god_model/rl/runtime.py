"""Runtime setup for PPO notebook sessions."""

from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
import sys
from tempfile import mkdtemp


def new_run_directory(output_root):
    parent = Path(output_root) / "ppo-runs"
    parent.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return Path(mkdtemp(prefix=f"{timestamp}-", dir=parent))


@contextmanager
def gymnasium_only_imports():
    """Skip unused SB3 compatibility imports during initial PPO import."""
    names = ("gym", "torch.utils.tensorboard")
    hidden = [name for name in names if name not in sys.modules]
    try:
        for name in hidden:
            sys.modules[name] = None
        yield
    finally:
        for name in hidden:
            if sys.modules.get(name) is None:
                sys.modules.pop(name, None)


def gymnasium_worker(remote, parent_remote, factory):
    """Import the SB3 worker inside the project's Gymnasium-only scope."""
    import cloudpickle

    with gymnasium_only_imports():
        from stable_baselines3.common.vec_env.base_vec_env import CloudpickleWrapper
        from stable_baselines3.common.vec_env.subproc_vec_env import _worker

    _worker(remote, parent_remote, CloudpickleWrapper(cloudpickle.loads(factory)))
