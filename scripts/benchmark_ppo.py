"""Compare PPO rollout and optimizer throughput on the current host."""

import argparse
from importlib.metadata import version
import json
import os
import platform
from pathlib import Path

import torch

from god_model.rl.calibration import calibrate
from god_model.rl.ppo import PPOSettings


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--counts", type=int, nargs="+", help="Defaults to counts supported by the host")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--rollouts", type=int, default=1)
    parser.add_argument("--rollout-steps", type=int, default=512)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--scenario", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    torch.set_num_threads(1)
    root = Path(__file__).resolve().parents[1]
    if args.scenario:
        scenario = json.loads(args.scenario.read_bytes())
    else:
        scenario = json.loads((root / "configs/core-reference.json").read_bytes())["health_case"]["config"]
    settings = PPOSettings(rollout_steps=args.rollout_steps, batch_size=args.batch_size)
    report = calibrate(scenario, device=args.device, workers=args.counts, settings=settings, rollouts=args.rollouts)
    report["scenario"] = scenario
    report["host"] = {
        "platform": platform.system(),
        "python": platform.python_version(),
        "logical_cpus": os.cpu_count(),
        "torch": torch.__version__,
        "sb3_contrib": version("sb3-contrib"),
        "torch_threads": torch.get_num_threads(),
        "cuda": torch.version.cuda,
        "gpu": torch.cuda.get_device_name() if torch.cuda.is_available() else None,
    }
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(args.output)


if __name__ == "__main__":
    main()
