"""Trace cohorts and local breeding opportunities on identical idle valley worlds."""
import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from god_model.env.scenario import build_world


def trace(job):
    seed, directory = job
    world = build_world({"generator": "resource-valley-v1"}, seed=seed)
    pack = world._predators
    wolves = pack.population
    energy = world.total_energy
    choose = world.utility.choose
    opportunities = Counter()
    births = {}
    mature = set()
    parents = set()
    deaths = []
    checkpoints = []
    first_empty = None
    howls_followed = []

    def observe(key, terrain, pos, choices):
        if key in wolves and pack._ready(wolves[key]):
            actions = {c.action for c in choices}
            if "breed" in actions:
                opportunities["adjacent_ready"] += 1
            elif "seek_mate" in actions:
                opportunities["distant_ready"] += 1
            else:
                opportunities["no_local_ready_mate"] += 1
        choice = choose(key, terrain, pos, choices)
        if key in wolves and choice.action == "follow_howl":
            howls_followed.append([tick, key])
        return choice

    breed = pack._breed

    def record_pair(first, second, cost):
        event = breed(first, second, cost)
        parents.update((first, second))
        births[event["id"]] = tick
        return event

    world.utility.choose = observe
    pack._breed = record_pair
    for tick in range(1, 1001):
        before = {k: w.age for k, w in wolves.items()}
        frame = world.step()
        assert world.total_energy == energy
        if any(event["type"] == "follow_howl" for event in frame["events"]):
            decisions = {key for step, key in reversed(howls_followed) if step == tick}
            assert decisions == {event["id"] for event in frame["events"] if event["type"] == "follow_howl"}
        for event in frame["events"]:
            key = event.get("id")
            if event["type"] == "death" and key in before:
                deaths.append([tick, key, before[key], event["cause"]])
        mature.update(k for k, w in wolves.items() if k in births and w.age >= pack.rules.adulthood)
        if not wolves and first_empty is None:
            first_empty = tick
        if tick % 100 == 0:
            checkpoints.append(dict(tick=tick, wolves=len(wolves), deer=len(world._herbivores.population),
                                    births=len(births), mature_pups=len(mature),
                                    breeding_offspring=len(parents.intersection(births)),
                                    ready_turns=dict(opportunities)))
        assert not world.terminal_reason, (seed, tick, world.terminal_reason)
    result = dict(seed=seed, last_birth=max(births.values(), default=None), extinction=first_empty,
                  deaths=deaths, checkpoints=checkpoints, howls_followed=howls_followed)
    (directory / f"{seed}.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("seeds", nargs="+", type=int)
    parser.add_argument("--workers", default=3, type=int)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(args.workers) as pool:
        list(pool.map(trace, [(seed, args.output) for seed in args.seeds]))
