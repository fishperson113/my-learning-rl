"""Paired idle valleys. Only the historical qi-for-missing-food fallback varies."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from types import MethodType

from god_model.env.scenario import build_world
from god_model.env.valley import make_stewardship_scenario


def fallback_upkeep(self, qi):
    # Historical food-limited upkeep, with all other rules kept at their current values.
    events = []
    for key, animal in list(self.population.items()):
        animal.age += 1
        animal.wait = max(0, animal.wait - 1)
        animal.state = "idle"
        ration = 0 if animal.age % self.digestion_interval else self.rules.metabolism
        meal = min(animal.satiety, ration)
        animal.satiety -= meal
        spent = min(animal.energy, ration - meal)
        animal.energy -= spent
        qi[animal.y, animal.x] += spent
        if meal + spent < ration:
            animal.combat.hp = max(0, animal.combat.hp - 1)
        if not animal.combat.alive or animal.age >= self.rules.lifespan:
            events.append(self._death(key, qi, "starvation" if not animal.combat.alive else "old_age"))
    return events


def run(job):
    seed, branch, horizon = job
    scenario = "missing_pack" if branch == "no_initial_pack" else "normal"
    world = build_world(make_stewardship_scenario(seed, scenario), seed=seed)
    initial_qi = world.total_energy
    deer = world._herbivores
    if branch == "fallback":
        for group in world._animals:
            assert group.rules.food_limited
            group.upkeep = MethodType(fallback_upkeep, group)
    births = 0
    causes = Counter()
    samples = {}
    # Follow the same pasture for ten ticks, including when the newborn moves or dies.
    due = defaultdict(list)
    counts = Counter()
    for tick in range(1, horizon + 1):
        old_ids = set(deer.population)
        frame = world.step()
        assert frame["total_energy"] == initial_qi
        sites = []
        for e in frame["events"]:
            if e["type"] == "birth" and e["kind"] == "herbivore":
                births += 1
                old_ids.add(e["id"])
                if e["id"] in deer.population:
                    calf = deer.population[e["id"]]
                    sites.append((calf.y, calf.x))
            elif e["type"] == "death" and e["id"] in old_ids:
                causes[e["cause"]] += 1
        if sites or tick in due:
            food = world._trees.food
            density = Counter((d.y, d.x) for d in deer.population.values())

            def scarce(y, x):
                cells = [(r,c) for r in range(max(0,y-2), min(food.shape[0],y+3))
                         for c in range(max(0,x-2), min(food.shape[1],x+3)) if abs(r-y)+abs(c-x)<=2]
                return sum(int(food[p]) for p in cells) < 3 * deer.rules.metabolism * sum(density[p] for p in cells)

            for site in sites:
                counts["observed"] += 1
                counts["scarce_at_birth"] += int(scarce(*site))
                due[tick+10].append(site)
            for site in due.pop(tick, []):
                counts["followed"] += 1
                counts["scarce_after_10"] += int(scarce(*site))
        if tick % 50 == 0 or world.terminal_reason:
            assert len(deer.population) == len(deer.rules.initial) + births - sum(causes.values())
            samples[tick] = dict(deer=len(deer.population), wolves=len(world._predators.population),
                                 births=births, deaths=dict(causes), leaves=int(world._trees.food.sum()))
        if world.terminal_reason:
            break
    return dict(seed=seed, branch=branch, ticks=tick, samples=samples, pasture=dict(counts), qi=initial_qi)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--first", type=int, default=829100)
    p.add_argument("--seeds", type=int, default=8)
    p.add_argument("--ticks", type=int, default=500)
    p.add_argument("--workers", type=int, default=6)
    p.add_argument("--without-pack", action="store_true",
                   help="Run the independent no-founder-wolves control instead of the feeding-rule pair.")
    p.add_argument("--output", type=Path)
    a = p.parse_args()
    branches = ("no_initial_pack",) if a.without_pack else ("fallback", "separate")
    jobs = [(s,b,a.ticks) for s in range(a.first,a.first+a.seeds) for b in branches]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        rows = []
        for row in pool.map(run, jobs):
            rows.append(row)
            print(row["seed"],row["branch"],row["ticks"],flush=True)
    output = a.output or Path("docs/herd-no-pack-control.json" if a.without_pack else "docs/herd-survival-pairs.json")
    output.write_text(json.dumps(rows,indent=2)+"\n",encoding="utf8")
