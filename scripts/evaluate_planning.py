"""Compare JEPA shooting with its frozen PPO prior on paired held-out episodes."""

import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import multiprocessing
from pathlib import Path

from god_model.env.baselines import EVAL_SEEDS


ROOT = Path(__file__).resolve().parents[1]
_worker_evaluation = None


def open_evaluation(ppo_checkpoint, jepa_checkpoint, seeds, settings, horizons, device):
    import torch

    from god_model.planning.evaluation import PlanningEvaluation
    from god_model.rl.ppo import ProfiledPPO
    from god_model.world_model import load_jepa

    if torch.device(device).type == "cpu":
        torch.set_num_threads(1)
    ppo = ProfiledPPO.load(ppo_checkpoint, device=device)
    jepa = load_jepa(jepa_checkpoint, device=device)
    return PlanningEvaluation(ppo, jepa, seeds, settings=settings, horizons=horizons, device=device)


def initialize_worker(*evaluation_args):
    global _worker_evaluation
    _worker_evaluation = open_evaluation(*evaluation_args)


def evaluate_worker(task):
    seed, replay_directory = task
    return _worker_evaluation.metadata, _worker_evaluation.episode(seed, replay_directory)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ppo", type=Path, required=True, help="Frozen MaskablePPO checkpoint")
    parser.add_argument("--jepa", type=Path, required=True, help="JEPA checkpoint with a reward head")
    parser.add_argument("--seeds", type=int, nargs="+", default=EVAL_SEEDS)
    parser.add_argument("--horizon", type=int, nargs="+", default=[3],
                        help="One or more lookahead horizons sharing one PPO replay per seed")
    parser.add_argument("--candidates", type=int, default=8,
                        help="PPO-ranked first actions after grouping blueprint regions, plus Idle")
    parser.add_argument("--gamma", type=float, default=0.99, help="Discount for predicted immediate rewards")
    parser.add_argument("--device", default="cpu")
    parser.add_argument("--workers", type=int, default=1, help="CPU workers evaluating different seeds")
    parser.add_argument("--replay-dir", type=Path, help="Optional directory for per-tick JSONL replays")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "chapter-06-planning.json")
    args = parser.parse_args()

    from god_model.planning import PlanningSettings
    from god_model.planning.evaluation import planning_report

    if args.workers < 1:
        parser.error("--workers must be positive")
    if args.workers > 1 and args.device.split(":", 1)[0] != "cpu":
        parser.error("Parallel evaluation requires CPU; set --device cpu")
    if len(set(args.seeds)) != len(args.seeds):
        parser.error("Evaluation seeds must be distinct")
    if min(args.horizon) < 1 or len(set(args.horizon)) != len(args.horizon):
        parser.error("Lookahead horizons must be distinct positive integers")
    settings = PlanningSettings(args.horizon[0], args.candidates, args.gamma)
    checkpoints = {
        name: {"file": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        for name, path in (("ppo", args.ppo), ("jepa", args.jepa))
    }
    if args.replay_dir is not None:
        args.replay_dir.mkdir(parents=True, exist_ok=True)
    evaluation_args = (args.ppo, args.jepa, args.seeds, settings, args.horizon, args.device)
    workers = min(args.workers, len(args.seeds))
    if workers == 1:
        evaluation = open_evaluation(*evaluation_args)
        try:
            metadata = evaluation.metadata
            episodes = [evaluation.episode(seed, args.replay_dir) for seed in args.seeds]
        finally:
            evaluation.close()
    else:
        tasks = ((seed, args.replay_dir) for seed in args.seeds)
        with ProcessPoolExecutor(max_workers=workers, mp_context=multiprocessing.get_context("spawn"),
                                 initializer=initialize_worker, initargs=evaluation_args) as pool:
            metadata_by_seed, episodes = zip(*pool.map(evaluate_worker, tasks), strict=True)
        metadata = metadata_by_seed[0]
    result = planning_report(metadata, episodes)
    result["workers"] = workers
    result["checkpoints"] = checkpoints
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Evaluated {len(result['episodes'])} paired episodes")
    print(args.output)


if __name__ == "__main__":
    main()
