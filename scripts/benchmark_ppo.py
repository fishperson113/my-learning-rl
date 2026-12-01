"""Compare timed PPO rollouts with different local CPU worker counts."""

import argparse
import json
from pathlib import Path

import torch

from god_model.rl.calibration import calibrate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--counts", type=int, nargs="+", help="Defaults to counts supported by the host")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--rollouts", type=int, default=1)
    args = parser.parse_args()
    torch.set_num_threads(1)
    root = Path(__file__).resolve().parents[1]
    scenario = json.loads((root / "configs/core-reference.json").read_bytes())["health_case"]["config"]
    calibrate(scenario, device=args.device, workers=args.counts, rollouts=args.rollouts)


if __name__ == "__main__":
    main()
