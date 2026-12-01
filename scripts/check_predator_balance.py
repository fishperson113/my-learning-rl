"""Measure predator founding survival from matched frozen-core worlds."""

from collections import Counter
from dataclasses import replace
import argparse
import json
from pathlib import Path
from statistics import mean

import cloudpickle
import numpy as np

from god_model.core import MELEE_CORE_VERSION
from god_model.env.heaven import HeavenEnv


ROOT = Path(__file__).resolve().parents[1]
SEEDS = tuple(range(2000, 2012))
BIRTH_ENERGIES = (4, 8, 12, 16, 20, 24, 28, 32, 40, 48, 60)
HORIZONS = (10, 30, 50)


def candidate_regions(env):
    prey = [(e["y"], e["x"]) for e in env.entities if e["kind"] == "herbivore"]
    prey_or_mortal = prey + [(e["y"], e["x"]) for e in env.entities if e["kind"] == "mortal"]
    if not prey:
        return None
    core = env.core
    regions = []
    for action_id, action in enumerate(env.actions):
        if action.get("kind") != "predator" or not env.action_masks()[action_id]:
            continue
        x, y, w, h = action["region"]
        local_qi = int(core.qi[y:y+h, x:x+w].sum())
        if local_qi < core.rules.creation_count * max(BIRTH_ENERGIES) + core.rules.creation_fee:
            continue
        dry = np.argwhere(core.terrain[y:y+h, x:x+w] != 1)
        spawns = [(int(row) + y, int(column) + x)
                  for row, column in (dry[index % len(dry)] for index in range(core.rules.creation_count))]
        prey_distance = min(abs(r - pr) + abs(c - pc) for r, c in spawns for pr, pc in prey)
        any_prey_distance = min(abs(r - pr) + abs(c - pc) for r, c in spawns for pr, pc in prey_or_mortal)
        regions.append((action, prey_distance, any_prey_distance))
    near = min(regions, key=lambda item: item[1], default=None)
    far = max(regions, key=lambda item: item[2], default=None)
    if near is None or far is None or near[1] > 1 or far[2] < 4:
        return None
    return near, far


def prepare_case(config, seed):
    env = HeavenEnv(config)
    env.reset(seed=seed)
    while True:
        if not env.populations["predator"]:
            regions = candidate_regions(env)
            if regions is not None:
                return cloudpickle.dumps(env.core), regions
        _, _, terminated, truncated, _ = env.step(0)
        if terminated or truncated:
            return None


def measure(snapshot, location, energy, melee_range=0, *, predator_stats=None):
    core = cloudpickle.loads(snapshot)
    if melee_range:
        core.rules = replace(core.rules, melee_range=melee_range)
        core._predators.melee_range = melee_range
        if core._cultivators is not None:
            core._cultivators.melee_range = melee_range
    core._predators.rules = replace(core._predators.rules, birth_energy=energy, **(predator_stats or {}))
    action, prey_distance, any_prey_distance = location
    initial_energy = core.total_energy
    ids = set()
    deaths = Counter()
    attacks = 0
    kills = 0
    survival = {}
    for tick in range(1, max(HORIZONS) + 1):
        record = core.step(action if tick == 1 else None)
        if tick == 1:
            event = next(event for event in record["events"] if event["type"] == "heaven_create")
            ids = set(event["ids"])
        for event in record["events"]:
            if event["type"] == "death" and event["id"] in ids:
                deaths[event["cause"]] += 1
            if event["type"] == "attack" and event["attacker_id"] in ids:
                attacks += 1
            if event["type"] == "kill" and event["killer_id"] in ids:
                kills += 1
        if tick in HORIZONS:
            survival[str(tick)] = sum(entity["id"] in ids for entity in record["entities"])
        assert core.total_energy == initial_energy
    final_population = Counter(entity["kind"] for entity in record["entities"])
    return {"region": action["region"], "herbivore_distance_at_spawn": prey_distance,
            "any_prey_distance_at_spawn": any_prey_distance, "founders": len(ids),
            "surviving_founders": survival, "founder_attacks": attacks, "founder_kills": kills,
            "founder_deaths": dict(deaths), "final_herbivores": final_population["herbivore"],
            "final_predators": final_population["predator"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--melee", action="store_true")
    parser.add_argument("--seeds", nargs="+", type=int, default=SEEDS)
    parser.add_argument("--birth-energies", nargs="+", type=int, default=BIRTH_ENERGIES)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    reference = json.loads((ROOT / "configs/core-reference.json").read_bytes())
    config = reference["health_case"]["config"]
    rows = []
    for seed in args.seeds:
        case = prepare_case(config, seed)
        if case is None:
            continue
        snapshot, regions = case
        for energy in args.birth_energies:
            for habitat, location in zip(("near", "far"), regions, strict=True):
                rows.append({"seed": seed, "birth_energy": energy, "habitat": habitat,
                             **measure(snapshot, location, energy, int(args.melee))})
    if not rows:
        raise RuntimeError("The reference seeds yielded no matched habitat pairs")
    summary = {}
    for energy in args.birth_energies:
        summary[str(energy)] = {
            habitat: summarize([row for row in rows if row["birth_energy"] == energy and row["habitat"] == habitat])
            for habitat in ("near", "far")
        }
    report = {"core_version": MELEE_CORE_VERSION if args.melee else reference["core_version"],
              "melee_range": int(args.melee), "seeds_requested": list(args.seeds),
              "seeds_used": sorted({row["seed"] for row in rows}),
              "horizons_ticks": list(HORIZONS),
              "habitat_definition": {"near": "A herbivore is within one grid step of a spawn cell.",
                                     "far": "All herbivores and mortals are at least four grid steps from spawn cells."},
              "summary": summary, "trials": rows}
    output = args.output or ROOT / (
        "results/predator-balance-melee-sweep.json" if args.melee else "results/predator-balance-sweep.json")
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"paired_seeds": len(report["seeds_used"]), "summary": summary}, indent=2))
    print(output)


def summarize(rows):
    return {"episodes": len(rows),
            "episodes_with_surviving_founder": {
                str(horizon): sum(row["surviving_founders"][str(horizon)] > 0 for row in rows) for horizon in HORIZONS
            },
            "mean_founder_attacks": mean(row["founder_attacks"] for row in rows),
            "mean_founder_kills": mean(row["founder_kills"] for row in rows)}


if __name__ == "__main__":
    main()
