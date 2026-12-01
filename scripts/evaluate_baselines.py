"""Run the two chapter 02 baselines on identical evaluation seeds."""

import argparse
import json
from pathlib import Path
from statistics import mean

from god_model.env.baselines import EVAL_SEEDS, evaluate


ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=EVAL_SEEDS)
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "chapter-02-baselines.json")
    parser.add_argument("--max-steps", type=int, default=100)
    parser.add_argument("--scenario", type=Path, help="World configuration JSON")
    args = parser.parse_args()
    reference = json.loads((ROOT / "configs/core-reference.json").read_bytes())
    scenario = json.loads(args.scenario.read_bytes()) if args.scenario else reference["health_case"]["config"]
    result = evaluate(scenario, args.seeds, max_steps=args.max_steps)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    for name in ("idle", "heuristic"):
        episodes = [item for item in result["episodes"] if item["policy"] == name]
        print(f"{name}: mean return={mean(item['return'] for item in episodes):.4f}, "
              f"mean interventions={mean(item['interventions'] for item in episodes):.1f}")
    print(args.output)


if __name__ == "__main__":
    main()
