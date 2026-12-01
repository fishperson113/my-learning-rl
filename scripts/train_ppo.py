"""Train MaskablePPO and evaluate it on the chapter 02 seed set."""

import argparse
import json
from pathlib import Path
from statistics import mean

import torch

from god_model.env.baselines import EVAL_SEEDS
from god_model.rl.ppo import PPOSettings, compare_policy, train


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--steps", type=int, default=51_200)
    parser.add_argument("--rollout-steps", type=int, default=512)
    parser.add_argument("--n-envs", type=int, default=1)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--checkpoint-every", type=int, default=8_192)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--device", choices=("cpu", "cuda"), default="cpu")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--checkpoint", type=Path, default=ROOT / "checkpoints" / "ppo-v1.zip")
    parser.add_argument("--report", type=Path, default=ROOT / "results" / "chapter-03-ppo.json")
    parser.add_argument("--scenario", type=Path, help="World configuration JSON")
    args = parser.parse_args()
    if args.seed in EVAL_SEEDS:
        parser.error("Training seed must be outside the evaluation set")
    torch.set_num_threads(1)
    scenario = (json.loads(args.scenario.read_bytes()) if args.scenario else
                json.loads((ROOT / "configs/core-reference.json").read_bytes())["health_case"]["config"])
    model = train(
        scenario, args.checkpoint, steps=args.steps, seed=args.seed, device=args.device, resume=args.resume,
        settings=PPOSettings(rollout_steps=args.rollout_steps, batch_size=args.batch_size),
        checkpoint_every=args.checkpoint_every, verbose=1, n_envs=args.n_envs,
    )
    model.get_env().close()
    baseline_path = ROOT / "results" / "chapter-02-baselines.json"
    baseline = json.loads(baseline_path.read_bytes()) if not args.scenario and baseline_path.is_file() else None
    report = compare_policy(model, scenario, EVAL_SEEDS, baselines=baseline)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for policy in ("idle", "heuristic", "ppo"):
        episodes = [row for section in report.values() for row in section["episodes"] if row["policy"] == policy]
        print(f"{policy}: mean return={mean(row['return'] for row in episodes):.4f}, "
              f"mean interventions={mean(row['interventions'] for row in episodes):.1f}")
    print(args.checkpoint)
    print(args.report)


if __name__ == "__main__":
    main()
