"""Train the chapter 05 spatial JEPA on verified transition episodes."""

import argparse
import json
from pathlib import Path

from god_model.env.heaven import HeavenEnv
from god_model.world_model import JEPASettings, fit_jepa


ROOT = Path(__file__).resolve().parents[1]


def main():
    defaults = JEPASettings()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True, help="Transition directory or its manifest.json")
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--metrics", type=Path, help="Validation report path, defaults to the checkpoint's .json")
    parser.add_argument("--scenario", type=Path, default=ROOT / "configs" / "utility-playtest-scenario.json",
                        help="Scenario whose full HeavenEnv spec must match the transition manifest")
    parser.add_argument("--device", default="auto", help="auto, cpu, cuda, or a CUDA device such as cuda:1")
    parser.add_argument("--epochs", type=int, default=defaults.epochs)
    parser.add_argument("--batch-size", type=int, default=defaults.batch_size)
    parser.add_argument("--train-horizon", type=int, default=defaults.train_horizon)
    parser.add_argument("--validation-horizons", type=int, nargs="+", default=defaults.validation_horizons)
    parser.add_argument("--width", type=int, default=defaults.width)
    parser.add_argument("--latent-channels", type=int, default=defaults.latent_channels)
    parser.add_argument("--learning-rate", type=float, default=defaults.learning_rate)
    parser.add_argument("--seed", type=int, default=defaults.seed)
    parser.add_argument("--cpu-threads", type=int, default=defaults.cpu_threads)
    args = parser.parse_args()
    settings = JEPASettings(epochs=args.epochs, batch_size=args.batch_size, train_horizon=args.train_horizon,
                            validation_horizons=tuple(args.validation_horizons), width=args.width,
                            latent_channels=args.latent_channels, learning_rate=args.learning_rate,
                            seed=args.seed, cpu_threads=args.cpu_threads)
    scenario = json.loads(args.scenario.read_bytes())
    spec = HeavenEnv(scenario).environment_spec()

    def progress(row):
        print(f"epoch {row['epoch']}/{settings.epochs} loss={row['loss']:.6f} "
              f"latent_mse={row['latent_mse']:.6f} scaled_reward_mse={row['scaled_reward_mse']:.6f} "
              f"seconds={row['seconds']:.2f} windows/s={row['windows_per_second']:.0f}",
              flush=True)

    metrics = fit_jepa(args.dataset, args.checkpoint, settings=settings, device=args.device,
                       metrics_path=args.metrics, expected_env_spec=spec, progress=progress)
    for horizon, row in metrics["rollout"].items():
        if row["samples"] == 0:
            print(f"horizon {horizon}: no eligible validation windows")
            continue
        skill = "undefined" if row["latent_skill"] is None else f"{row['latent_skill']:+.1%}"
        print(f"horizon {horizon}: windows={row['samples']} coverage={row['eligible_fraction']:.1%} "
              f"latent_mse={row['latent_mse']:.6f} persistence_mse={row['persistence_mse']:.6f} "
              f"latent_skill={skill} reward_mae={row['reward_mae']:.6f} "
              f"free_qi_mae={row['free_qi_mae']:.3f} free_qi_persistence_mae={row['free_qi_persistence_mae']:.3f}")
    print(f"held-out free Qi standard deviation={metrics['free_qi_probe']['validation_label_std']:.3f}")
    print(args.checkpoint)
    print(args.metrics or args.checkpoint.with_suffix(".json"))


if __name__ == "__main__":
    main()
