"""Tune predator starting stats against matched nearby and distant prey scenarios."""

import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import mean

from check_predator_balance import ROOT, SEEDS, measure, prepare_case, summarize


CANDIDATES = (
    (4, 20, 1), (8, 32, 2), (8, 36, 3), (12, 36, 1), (12, 48, 1),
    (12, 32, 2), (12, 40, 2), (12, 32, 3), (16, 28, 2), (20, 40, 2),
    (20, 48, 2), (24, 40, 1),
)


def tune(config, seeds, candidates):
    cases = [(seed, prepare_case(config, seed)) for seed in seeds]
    cases = [(seed, snapshot, locations) for seed, case in cases if case is not None
             for snapshot, locations in (case,)]
    if not cases:
        raise ValueError("No seeds yielded matched habitat cases")
    results = []
    for energy, hp, defense, *extra in candidates:
        attack = extra[0] if extra else 6
        stats = {"birth_energy": energy, "max_hp": hp, "defense": defense, "attack": attack}
        rows = [
            {"seed": seed, "habitat": habitat,
             **measure(snapshot, location, energy, 1,
                       predator_stats={"max_hp": hp, "defense": defense, "attack": attack})}
            for seed, snapshot, locations in cases
            for habitat, location in zip(("near", "far"), locations, strict=True)
        ]
        summary = {}
        for habitat in ("near", "far"):
            local = [row for row in rows if row["habitat"] == habitat]
            deaths = Counter()
            for row in local:
                deaths.update(row["founder_deaths"])
            summary[habitat] = summarize(local) | {
                "founder_deaths": dict(deaths),
                "mean_final_herbivores": mean(row["final_herbivores"] for row in local),
                "mean_final_predators": mean(row["final_predators"] for row in local),
            }
        results.append({"stats": stats, "summary": summary, "trials": rows})
        near, far = summary["near"], summary["far"]
        print(f"{stats} near50={near['episodes_with_surviving_founder']['50']}/{len(cases)} "
              f"far50={far['episodes_with_surviving_founder']['50']}/{len(cases)} "
              f"herbivores50={near['mean_final_herbivores']:.1f}/{far['mean_final_herbivores']:.1f}",
              flush=True)
    return {"core_version": "1.1.0", "seeds_requested": list(seeds),
            "seeds_used": [seed for seed, _, _ in cases], "candidates": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=SEEDS)
    parser.add_argument("--candidate", type=int, nargs=4, action="append",
                        metavar=("BIRTH_ENERGY", "HP", "DEFENSE", "ATTACK"))
    parser.add_argument("--output", type=Path, default=ROOT / "results/predator-stat-tuning.json")
    args = parser.parse_args()
    legacy = json.loads((ROOT / "configs/core-reference.json").read_bytes())["health_case"]["config"]
    result = tune(legacy, args.seeds, args.candidate or CANDIDATES)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(args.output)


if __name__ == "__main__":
    main()
