"""Collect action-conditioned grid trajectories from the chapter 02 environment."""

import argparse
import json
from pathlib import Path
from shutil import make_archive

from god_model.data.transitions import TRAIN_SEEDS, VALIDATION_SEEDS, collect


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "data" / "transitions")
    parser.add_argument("--train-seeds", type=int, nargs="+", default=TRAIN_SEEDS)
    parser.add_argument("--validation-seeds", type=int, nargs="+", default=VALIDATION_SEEDS)
    parser.add_argument("--checkpoint", type=Path, help="Add deterministic PPO rollouts from this checkpoint")
    parser.add_argument("--workers", type=int, default=1, help="Collect distinct episode seeds in parallel")
    parser.add_argument("--zip", action="store_true", help="Also write a ZIP next to the dataset")
    parser.add_argument("--scenario", type=Path, help="World configuration JSON")
    args = parser.parse_args()
    if args.zip and args.output.with_name(args.output.name + ".zip").exists():
        parser.error("Dataset ZIP already exists")
    scenario = (json.loads(args.scenario.read_bytes()) if args.scenario else
                json.loads((ROOT / "configs/core-reference.json").read_bytes())["health_case"]["config"])
    manifest = collect(scenario, args.output, train_seeds=args.train_seeds,
                       validation_seeds=args.validation_seeds, checkpoint=args.checkpoint, workers=args.workers)
    print(f"{len(manifest['episodes'])} episodes, {sum(manifest['action_counts'].values())} decisions")
    print("Action coverage", manifest["action_counts"])
    print(args.output / "manifest.json")
    if args.zip:
        print(make_archive(str(args.output), "zip", root_dir=args.output))


if __name__ == "__main__":
    main()
