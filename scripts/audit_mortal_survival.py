"""Record one paired-seed idle survival trial using the currently checked-out rules."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from god_model.env.scenario import build_world
from god_model.env.valley import make_stewardship_scenario


def run(seed, ticks):
    scenario = make_stewardship_scenario(seed, "normal")
    world = build_world(scenario, seed=seed)
    ids = {e["id"]: e["kind"] for g in [*world._animals, world._cultivators] for e in g.entities()}
    initial = sorted(ids.items())
    births, deaths = Counter(), Counter()
    samples = {}
    for tick in range(1, ticks + 1):
        frame = world.step()
        for event in frame["events"]:
            if event["type"] in ("birth", "qi_born"):
                ids[event["id"]] = event["kind"]
                births[event["kind"]] += 1
            if event["type"] == "death" and event["id"] in ids:
                deaths[f'{ids[event["id"]]}/{event["cause"]}'] += 1
        ids = {e["id"]: e["kind"] for e in frame["entities"] if e["kind"] != "tree"}
        if tick in (50, 100, 150, 250, ticks) or world.terminal_reason:
            samples[tick] = dict(population=dict(Counter(ids.values())), leaves=int(world._trees.food.sum()),
                                 births=dict(births), deaths=dict(deaths), qi=frame["total_energy"])
        if world.terminal_reason:
            break
    return dict(seed=seed, ticks=ticks, initial_population=dict(Counter(k for _, k in initial)),
                scenario_sha256=hashlib.sha256(json.dumps(scenario, sort_keys=True).encode()).hexdigest(),
                samples=samples)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("seed", type=int)
    p.add_argument("ticks", type=int)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    args.output.write_text(json.dumps(run(args.seed, args.ticks), indent=2), encoding="utf8")
