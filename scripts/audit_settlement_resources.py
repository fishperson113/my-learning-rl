"""Paired, idle, full-size valleys. Record founding times, working sites and ledgers."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from god_model.env.valley import make_scenario
from god_model.env.scenario import build_world


def run(job):
    seed, enabled, horizon = job
    cfg, _ = make_scenario(seed, clustered=True)
    cfg["cultivators"]["settlement_resources"] = enabled
    world = build_world(cfg, seed=seed)
    people = world._cultivators
    resources = people.resources
    total = world.total_energy
    events = Counter()
    deliveries = Counter()
    first = {}
    if people.villages:
        first["village"] = 0
    samples = []
    shortage = 0
    mortal_ids = set(people.people) - people.yao
    starved = 0
    for tick in range(1, horizon + 1):
        frame = world.step()
        assert frame["total_energy"] == total
        for e in frame["events"]:
            kind = e["type"]
            events[kind] += 1
            if kind == "birth" and e.get("kind") == "mortal":
                mortal_ids.add(e["id"])
                events["mortal_birth"] += 1
            if kind == "awaken":
                mortal_ids.discard(e["id"])
            if (
                kind == "death"
                and e.get("cause") == "starvation"
                and e["id"] in mortal_ids
            ):
                starved += 1
            if kind in ("village_found", "sect_found"):
                first.setdefault(kind.split("_")[0], tick)
            if kind == "resource_delivery":
                deliveries[e["worker"] + "_" + e["item"]] += e["amount"]
        shortage += sum(people.village_food.get(pos, 0) == 0 for pos in people.villages)
        if resources:
            assert not (resources.blocked & (world._trees.ids != 0)).any()
            for item in ("wood", "stone"):
                carried = sum(
                    n for name, n, _, _ in resources.cargo.values() if name == item
                )
                stored = sum(s.stock[item] for s in resources.sites.values())
                dropped = sum(p[item] for p in resources.piles.values())
                assert (
                    resources.extracted[item]
                    == carried + stored + dropped + resources.spent[item]
                )
            stored_food = sum(people.village_food.values()) + sum(
                p["food"] for p in resources.piles.values()
            )
            carried_food = sum(
                n for name, n, _, _ in resources.cargo.values() if name == "food"
            )
            assert resources.food_in == resources.food_out + stored_food + carried_food
            assert (
                resources.initial_stone
                == int(resources.stone.sum()) + resources.extracted["stone"]
            )
        if tick % 100 == 0 or world.terminal_reason:
            samples.append(
                dict(
                    tick=tick,
                    villages=len(people.villages),
                    sects=len(people.sects),
                    working_villages=sum(
                        i not in people.civ.repair_at for i in people.villages.values()
                    ),
                    working_sects=sum(
                        i not in people.civ.repair_at for i, _ in people.sects.values()
                    ),
                    trees=int((world._trees.ids != 0).sum()),
                    mortals=sum(p.realm is None for p in people.people.values()),
                )
            )
        if world.terminal_reason:
            break
    return dict(
        seed=seed,
        enabled=enabled,
        ticks=tick,
        first=first,
        events=dict(events),
        deliveries=dict(deliveries),
        village_ticks_without_food=shortage,
        mortal_starvation=starved,
        samples=samples,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--seeds", type=int, nargs="+", required=True)
    p.add_argument("--ticks", type=int, default=500)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--workers", type=int, default=6)
    a = p.parse_args()
    jobs = [(s, b, a.ticks) for s in a.seeds for b in (False, True)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        rows = []
        for row in pool.map(run, jobs):
            rows.append(row)
            print(
                row["seed"], row["enabled"], row["first"], row["deliveries"], flush=True
            )
            a.output.write_text(json.dumps(rows, indent=2) + "\n")
