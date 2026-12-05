"""Trace predator choices and ecology on matched valley worlds without changing decisions."""

import argparse
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from god_model.core.utility import nearby_paths
from god_model.env.scenario import build_world


def run(job):
    seed, limit, habitat, smooth_qi = job
    world = build_world({"generator": "resource-valley-v1"}, seed=seed)
    predators = world._predators.population
    prey = world._herbivores.population
    choose = world.utility.choose
    energy = world.total_energy
    decisions, deaths, activity = Counter(), Counter(), Counter()
    previous = {}
    checkpoints = []
    examples = []
    habitat_at_death = []
    fees = []

    def observe(key, terrain, pos, choices):
        choice = choose(key, terrain, pos, choices)
        if key in predators:
            animal = predators[key]
            decisions[choice.action] += 1
            previous[key] = (choice.action, animal.satiety, animal.combat.hp)
            if animal.satiety == 0:
                activity["empty_stomach_turns"] += 1
                if choice.action not in ("hunt", "scavenge"):
                    activity["empty_" + choice.action] += 1
            hunt = any(c.action == "hunt" for c in choices)
            if hunt and choice.action == "investigate_sound":
                activity["sound_over_available_hunt"] += 1
        return choice

    world.utility.choose = observe
    for tick in range(1, limit + 1):
        hunters = set(predators)
        if habitat:
            positions = {key: (wolf.y, wolf.x) for key, wolf in predators.items()}
        action = None
        if smooth_qi and tick in (31, 91, 151):
            action = {"type": "smooth_qi", "region": [11, 21, 8, 6]}
        frame = world.step(action)
        assert world.total_energy == energy
        for event in frame["events"]:
            kind = event["type"]
            if kind == "smooth_qi":
                fees.append([tick, event["fee"]])
            if kind == "death" and event["id"] in hunters:
                deaths[event["cause"]] += 1
                if habitat and event["cause"] == "starvation":
                    pos = positions[event["id"]]
                    paths = nearby_paths(world.terrain, pos, None, world.relief)
                    distances = [
                        paths[g.y, g.x][0] for g in prey.values() if (g.y, g.x) in paths
                    ]
                    habitat_at_death.append(
                        dict(
                            tick=tick,
                            id=event["id"],
                            start_yx=pos,
                            accessible_cells=len(paths),
                            world_grazers=len(prey),
                            connected_grazers=len(distances),
                            nearest_steps=min(distances, default=None),
                        )
                    )
                if event["cause"] != "old_age" and len(examples) < 8:
                    examples.append(
                        [tick, event["id"], event["cause"], previous.get(event["id"])]
                    )
                previous.pop(event["id"], None)
            elif kind == "attack" and event.get("attacker_id") in hunters:
                activity["attacks"] += 1
            elif kind == "kill" and event.get("killer_id") in hunters:
                activity["kills"] += 1
            elif kind == "birth" and event.get("kind") == "predator":
                activity["births"] += 1
        if tick % 100 == 0 or tick == limit or world.terminal_reason:
            checkpoints.append(
                dict(
                    tick=tick,
                    predators=len(predators),
                    grazers=len(prey),
                    deaths=dict(deaths),
                    actions=dict(decisions),
                    activity=dict(activity),
                )
            )
        if world.terminal_reason:
            break
    return dict(
        seed=seed,
        terminal=world.terminal_reason,
        checkpoints=checkpoints,
        death_examples=examples,
        habitat_at_death=habitat_at_death,
        fees=fees,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("seeds", nargs="+", type=int)
    parser.add_argument("--ticks", type=int, default=600)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument(
        "--habitat",
        action="store_true",
        help="Measure reachable grazers after each predator starvation.",
    )
    parser.add_argument(
        "--smooth-qi",
        action="store_true",
        help="Use the previous valley audit's three casts (steps 31, 91, 151).",
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for result in pool.map(
            run, [(s, args.ticks, args.habitat, args.smooth_qi) for s in args.seeds]
        ):
            (args.output / f"{result['seed']}.json").write_text(
                json.dumps(result, indent=2) + "\n"
            )
