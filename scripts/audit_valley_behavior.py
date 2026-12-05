"""Measure matched valley runs. Run on each revision with the same seeds and schedule."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
from time import perf_counter

from god_model.env.scenario import build_world


def measure(job):
    seed, powers = job
    world = build_world({"generator": "resource-valley-v1"}, seed=seed)
    energy = world.total_energy
    history = {}
    counts = Counter()
    shipments = Counter()
    directions = {}
    swaps = Counter()
    costs = []
    start = perf_counter()
    for tick in range(300):
        action = (
            {"type": "smooth_qi", "region": [11, 21, 8, 6]}
            if powers and tick in (30, 90, 150)
            else None
        )
        frame = world.step(action)
        assert world.total_energy == energy
        if action:
            costs.extend(
                (tick, e["fee"]) for e in frame["events"] if e["type"] == "smooth_qi"
            )
        cells = {}
        for actor in frame["entities"]:
            key, kind = actor["id"], actor["kind"]
            pos = actor["y"], actor["x"]
            old = history.get(key)
            if kind == "herbivore" and old and pos != old[0]:
                counts["grazer_steps"] += 1
                if actor["state"] == old[2] and pos == old[1]:
                    counts["grazer_reversals"] += 1
            if kind == "mortal" and old and old[3] and pos != old[0]:
                counts["loaded_steps"] += 1
            if (
                old
                and kind in ("mortal", "herbivore", "predator", "cultivator")
                and old[0] != pos
            ):
                assert world.relief.raycast(old[0], pos) is None, (tick, key, pos)
            cells[key] = (
                pos,
                old[0] if old else pos,
                actor["state"],
                actor.get("cargo", 0),
            )
        history = cells
        moves = {}
        for e in frame["events"]:
            if e["type"] == "resource_delivery":
                shipments[e["item"]] += e["amount"]
            if e["type"] in (
                "death",
                "kill",
                "investigate_sound",
                "formation_step",
                "village_found",
                "sect_found",
            ):
                counts[e.get("cause", e["type"])] += 1
            if e["type"] == "formation_step":
                edge = ((e["from_y"], e["from_x"]), (e["y"], e["x"]))
                if edge[::-1] in moves:
                    swaps["same_tick"] += 1
                if (
                    directions.get(e["id"]) == (tick - 1, edge[::-1])
                    and e["maneuver"] == "space"
                ):
                    swaps["return_space"] += 1
                moves[edge] = e["id"]
                directions[e["id"]] = tick, edge
        if world.terminal_reason:
            break
    return dict(
        seed=seed,
        ticks=tick + 1,
        terminal=world.terminal_reason,
        counts=dict(counts),
        delivery=dict(shipments),
        formation=dict(swaps),
        powers=costs,
        seconds=round(perf_counter() - start, 2),
        final=dict(Counter(a["kind"] for a in frame["entities"])),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("seeds", nargs="+", type=int)
    p.add_argument("--powers", action="store_true")
    args = p.parse_args()
    with ProcessPoolExecutor(max_workers=min(3, len(args.seeds))) as pool:
        results = list(pool.map(measure, ((s, args.powers) for s in args.seeds)))
    args.output.write_text(json.dumps(results, indent=2) + "\n")
