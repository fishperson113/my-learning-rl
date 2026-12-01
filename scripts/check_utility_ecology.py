"""Compare CPU policies and matched predator releases on core 1.4.0."""

import argparse
from collections import Counter, deque
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
from time import perf_counter

import cloudpickle
import numpy as np

from god_model.env.scenario import build_world


ROOT = Path(__file__).resolve().parents[1]
POLICIES = ("idle", "create", "create_guide")
SPECIES = ("tree", "herbivore", "predator", "mortal", "cultivator")
HORIZONS = (10, 30, 50)
VARIANTS = {
    "standard": {},
    "reserve_12": {"birth_energy": 12},
    "mana_cost_1": {"mana_cost": 1},
    "moderate_stats": {"birth_energy": 6, "max_hp": 36, "attack": 8, "defense": 3},
}
RELEASE_SWEEP = {
    "standard": {},
    "reserve_8": {"birth_energy": 8},
    "reserve_12": {"birth_energy": 12},
    "absorption_75": {"absorption_percent": 75},
    "reserve_8_absorption_75": {"birth_energy": 8, "absorption_percent": 75},
    "reserve_12_absorption_75": {"birth_energy": 12, "absorption_percent": 75},
    "reserve_12_absorption_75_mana_1": {"birth_energy": 12, "absorption_percent": 75, "mana_cost": 1},
    "reserve_12_absorption_100": {"birth_energy": 12, "absorption_percent": 100},
}


def adjacent(position):
    y, x = position
    return ((y - 1, x), (y, x - 1), (y, x + 1), (y + 1, x))


def encounter_paths(core):
    """Distance and nearest attack cell for herbivore or mortal prey."""
    prey = {(animal.y, animal.x) for animal in core._herbivores.population.values()}
    prey.update((person.y, person.x) for person in core._cultivators.people.values() if person.realm is None)
    dry = {(int(y), int(x)) for y, x in np.argwhere(core.terrain != 1)}
    attack_cells = prey | {neighbor for pos in prey for neighbor in adjacent(pos)} if core.rules.melee_range else prey
    targets = sorted(attack_cells & dry)
    paths = {pos: (0, pos) for pos in targets}
    queue = deque(targets)
    while queue:
        pos = queue.popleft()
        distance, goal = paths[pos]
        for neighbor in adjacent(pos):
            if neighbor in dry and neighbor not in paths:
                paths[neighbor] = distance + 1, goal
                queue.append(neighbor)
    return paths


def release_sites(core, paths, reserve):
    """Apply the core's 3x3 region, affordability and row-order spawn rules."""
    height, width = core.terrain.shape
    count = core.rules.creation_count
    for y in range(0, height, 3):
        for x in range(0, width, 3):
            h, w = min(3, height - y), min(3, width - x)
            qi = int(core.qi[y:y+h, x:x+w].sum())
            if qi < count * reserve + core.rules.creation_fee:
                continue
            dry = [(y + int(r), x + int(c)) for r, c in np.argwhere(core.terrain[y:y+h, x:x+w] != 1)]
            if dry:
                distances = [paths.get(dry[i % len(dry)], (None, None))[0] for i in range(count)]
                yield {"region": [x, y, w, h], "distances": distances}


def nearest_site(sites):
    return min(sites, key=lambda site: sorted(1000 if d is None else d for d in site["distances"]), default=None)


def choose_intervention(core, policy):
    predators = core._predators.population
    if policy == "idle" or (predators and policy == "create"):
        return None, None
    paths = encounter_paths(core)
    if not predators:
        sites = list(release_sites(core, paths, core._predators.birth_energy))
        site = nearest_site(sites)
        if site is not None and any(d is not None and d <= 2 for d in site["distances"]):
            return {"type": "create_species", "kind": "predator", "region": site["region"]}, None
        if paths and sites and all(d is None for site in sites for d in site["distances"]):
            return None, "no_path_from_affordable_site"
        return None, "no_near_affordable_release" if paths else "no_prey"

    candidates = []
    upkeep = core._predators.rules.metabolism
    for key, animal in predators.items():
        distance, goal = paths.get((animal.y, animal.x), (None, None))
        if distance is not None and 2 <= distance <= 8 and animal.energy > upkeep * (distance + 1):
            candidates.append((distance, -animal.energy, key, goal))
    if candidates:
        _, _, key, (y, x) = max(candidates)
        return {"type": "guide_entity", "entity_id": key, "target": [x, y]}, None
    return None, "no_guidance_candidate"


def choice_signature(choice):
    return choice["action"], choice["step"], choice["target_id"]


def simulate(config, seed, policy, ticks):
    core = build_world(config, seed=seed)
    assert core.version == "1.4.0"
    energy = core.total_energy
    counts, presence, causes, skips = (Counter() for _ in range(4))
    predators_seen = set(core._predators.population)
    sample_ticks = {10, 30, 50, 100, 200, ticks}
    samples, actions = {}, []
    for tick in range(1, ticks + 1):
        action = None
        if (tick - 1) % core.rules.decision_interval == 0:
            core.trace_utility(None)
            action, skipped = choose_intervention(core, policy)
            if skipped is not None:
                skips[skipped] += 1
            if action is not None:
                actions.append({"tick": tick - 1, **action})
                if action["type"] == "guide_entity":
                    core.trace_utility(action["entity_id"])
                else:
                    counts["creation_qi"] += core.rules.creation_fee + core.rules.creation_count * core._predators.birth_energy
        record = core.step(action)
        assert record["total_energy"] == energy
        population = Counter(entity["kind"] for entity in record["entities"])
        for name in SPECIES:
            presence[name] += bool(population[name])
        presence["predator_with_herbivore"] += bool(population["predator"] and population["herbivore"])
        if tick in sample_ticks:
            samples[str(tick)] = {name: population[name] for name in SPECIES}
        for event in record["events"]:
            if event["type"] == "heaven_create":
                predators_seen.update(event["ids"])
                counts["predators_created"] += len(event["ids"])
            if event["type"] in ("birth", "qi_born") and event.get("kind") == "predator":
                predators_seen.add(event["id"])
                counts["predator_births"] += 1
            if event["type"] == "death" and event["id"] in predators_seen:
                causes[event["cause"]] += 1
            if event["type"] == "kill" and event["killer_id"] in predators_seen:
                counts["predator_kills"] += 1
        trace = record.get("utility_debug")
        if trace and trace["chosen"]:
            counts["guided_decisions"] += 1
            default = max((c for c in trace["candidates"] if c["action"] != "follow_guidance"),
                          key=lambda c: c["base"] + c["commitment_bonus"], default=None)
            if default and choice_signature(default) != choice_signature(trace["chosen"]):
                counts["guidance_changed_choice"] += 1
    return {"seed": seed, "policy": policy, "counts": dict(counts), "presence_ticks": dict(presence),
            "skipped_decisions": dict(skips), "predator_deaths": dict(causes), "samples": samples, "actions": actions}


def release_trial(snapshot, site, variant, changes):
    core = cloudpickle.loads(snapshot)
    core._predators.rules = replace(core._predators.rules, **changes)
    action = {"type": "create_species", "kind": "predator", "region": site["region"]}
    energy = core.total_energy
    founders, causes, survival = set(), Counter(), {}
    kills = 0
    for tick in range(1, max(HORIZONS) + 1):
        record = core.step(action if tick == 1 else None)
        assert record["total_energy"] == energy
        for event in record["events"]:
            if event["type"] == "heaven_create":
                founders.update(event["ids"])
            elif event["type"] == "death" and event["id"] in founders:
                causes[event["cause"]] += 1
            elif event["type"] == "kill" and event["killer_id"] in founders:
                kills += 1
        if tick in HORIZONS:
            survival[str(tick)] = sum(e["id"] in founders for e in record["entities"])
    assert len(founders) == core.rules.creation_count
    return {"variant": variant, "founder_survival": survival, "founder_deaths": dict(causes),
            "founder_kills": kills, "creation_qi": len(founders) * core._predators.birth_energy + core.rules.creation_fee}


def release_trials(config, seed, variants):
    config = deepcopy(config)
    config["predators"]["initial"] = []
    core = build_world(config, seed=seed)
    required_reserve = max(changes.get("birth_energy", core._predators.birth_energy) for changes in variants.values())
    # Use the first matched snapshot after two decision intervals, before variant rules apply.
    interval = core.rules.decision_interval
    for tick in range(6 * interval + 1):
        if tick >= 2 * interval and tick % interval == 0 and not core._predators.population:
            paths = encounter_paths(core)
            sites = [site for site in release_sites(core, paths, required_reserve) if None not in site["distances"]]
            near = nearest_site([site for site in sites if median(site["distances"]) <= 1])
            far = min((site for site in sites if min(site["distances"]) >= 4 and max(site["distances"]) <= 8),
                      key=lambda site: median(site["distances"]), default=None)
            if near is not None and far is not None:
                snapshot = cloudpickle.dumps(core)
                return [{"seed": seed, "snapshot_tick": tick, "habitat": habitat, **site,
                         **release_trial(snapshot, site, variant, changes)}
                        for habitat, site in (("near", near), ("far", far))
                        for variant, changes in variants.items()]
        core.step()
    return []


def run_seed(seed, config, ticks, policies, variants):
    episodes = [simulate(config, seed, policy, ticks) for policy in policies]
    releases = release_trials(config, seed, variants) if variants else []
    return seed, episodes, releases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", nargs="+", type=int, default=list(range(1400, 1412)))
    parser.add_argument("--ticks", type=int, default=400)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--scenario", type=Path, default=ROOT / "configs" / "blueprint-scenario.json")
    parser.add_argument("--mode", choices=("full", "policies", "releases", "sweep"), default="full",
                        help="Select long policy episodes, matched releases, or a sweep of release settings")
    parser.add_argument("--mana-costs", nargs="+", type=int,
                        help="Compare predator mana costs in releases mode, holding the other settings fixed")
    parser.add_argument("--output", type=Path, default=ROOT / "results" / "utility-ecology-local.json")
    args = parser.parse_args()
    if min(args.ticks, args.workers) < 1 or len(set(args.seeds)) != len(args.seeds):
        parser.error("Use positive ticks and worker counts and distinct seeds")
    config = json.loads(args.scenario.read_bytes())
    config["rules"]["utility_ai_enabled"] = True
    policies = POLICIES if args.mode in ("full", "policies") else ()
    variants = {"full": VARIANTS, "sweep": RELEASE_SWEEP, "releases": {"configured": {}}, "policies": {}}[args.mode]
    if args.mana_costs is not None:
        if args.mode != "releases" or min(args.mana_costs) < 1 or len(set(args.mana_costs)) != len(args.mana_costs):
            parser.error("Use distinct positive mana costs with --mode releases")
        variants = {f"mana_{cost}": {"mana_cost": cost} for cost in args.mana_costs}
    start = perf_counter()
    long_runs, releases = [], []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        jobs = [pool.submit(run_seed, seed, config, args.ticks, policies, variants) for seed in args.seeds]
        for job in jobs:
            seed, rows, trials = job.result()
            long_runs.extend(rows)
            releases.extend(trials)
            print(f"seed {seed}: {len(rows)} policy runs, {len(trials)} matched releases", flush=True)
    report = {"core_version": "1.4.0", "mode": args.mode, "scenario": config, "seeds": args.seeds,
              "ticks_per_episode": args.ticks, "policies": policies, "variants": variants,
              "release_distances": "Dry walking steps to a cell from which prey can be attacked",
              "release_horizons": HORIZONS, "workers": args.workers, "wall_seconds": perf_counter() - start,
              "source_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in sorted((ROOT / "god_model/core").glob("*.py"))},
              "policy_runs": long_runs, "release_trials": releases}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(args.output, flush=True)


if __name__ == "__main__":
    main()
