"""Measure the unassisted valley before comparing entity behaviour changes."""
import argparse
from collections import Counter
from pathlib import Path
from statistics import median, quantiles
from time import perf_counter
import json

from run_idle_world import ROOT, build_world, make_scenario


def observe(seed, capture=None, half_prey_spawn=False):
    config, _ = make_scenario(seed, ecology=False, civilization=False, resource_budget=False)
    config["rules"]["remains_enabled"] = False
    config["trees"]["lifespan"] = 140
    if half_prey_spawn:
        config["herbivores"]["qi_birth_per_million"] //= 2
    core = build_world(config, seed=seed)
    species, states, events, hunt = {}, {}, Counter(), Counter()
    samples, times = {}, []
    initial_energy = core.total_energy
    for index in range(100):
        start = perf_counter()
        tick = core.step()
        times.append((perf_counter() - start) * 1000)
        assert tick["action"]["type"] == "none" and tick["total_energy"] == initial_energy
        counts = Counter()
        for creature in tick["entities"]:
            kind = creature["kind"]
            species[creature["id"]] = kind
            counts[kind] += 1
            if kind in ("mortal", "cultivator", "predator", "herbivore"):
                states.setdefault(kind, Counter())[creature["state"]] += 1
        for event in tick["events"]:
            if "kind" in event and "id" in event:
                species[event["id"]] = event["kind"]
            events[event["type"]] += 1
            if event["type"] in ("attack","kill"):
                actor = species.get(event.get("killer_id", event.get("attacker_id")))
                if actor == "predator" and species.get(event["target_id"]) == "herbivore":
                    hunt[event["type"]] += 1
        if index in (0,24,49,99):
            samples[index] = dict(counts)
        if capture and index in (0,99):
            # One stationary frame for isolating renderer cost from simulation cost.
            header = core.header()
            header["terrain"] = core.terrain.ravel().tolist()
            frame = dict(tick,t=0,terrain_changes=[],events=[])
            (capture / f"td-audit-{index}.jsonl").write_bytes(core.json_line(header)+core.json_line(frame))
    return dict(seed=seed,population=samples,animal_hunt=dict(hunt),states=states,events=events,
                core_ms_median=round(median(times),1),core_ms_p95=round(quantiles(times,n=20)[18],1),
                total_energy=initial_energy)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds",nargs="+",type=int,default=[842106,67539,190064,753128])
    parser.add_argument("--capture",type=Path)
    parser.add_argument("--half-prey-spawn",action="store_true")
    parser.add_argument("--output",type=Path,default=ROOT/"results/idle-valley-baseline.json")
    args = parser.parse_args()
    runs=[]
    for seed in args.seeds:
        result=observe(seed, args.capture if not runs else None, args.half_prey_spawn)
        runs.append(result)
        print(seed,result["animal_hunt"],result["population"][99],flush=True)
    args.output.write_text(json.dumps({"scenario":"run_idle_world.make_scenario","policy":"idle",
        "half_prey_spawn":args.half_prey_spawn,"ticks":100,"size":[88,52],"runs":runs},indent=2)+"\n",encoding="utf8")
