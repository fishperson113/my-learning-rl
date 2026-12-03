"""Film a limited-qi valley after a mass awakening, with matched controls."""
import argparse
from collections import Counter
import json
from pathlib import Path
import random

from god_model.env.heaven import HeavenEnv
from god_model.env.steward import Steward
from god_model.env.valley import WIDTH, make_scenario


def scenario(seed, awaken):
    config, landscape = make_scenario(seed)
    width, height = 24, 16
    ox, oy = 27, 11
    def crop(grid):
        return [row[ox:ox+width] for row in grid[oy:oy+height]]
    terrain = crop(config["terrain"])
    config["terrain"] = terrain
    config["trees"]["soil_fertility"] = crop(config["trees"]["soil_fertility"])
    soil = [landscape[(oy+y)*WIDTH+ox+x] for y in range(height) for x in range(width)]
    rng = random.Random(seed)
    land = [(x,y) for y,row in enumerate(terrain) for x,tile in enumerate(row) if tile == 0]
    rng.shuffle(land)
    config["qi"] = [[rng.randint(6,10) for _ in row] for row in terrain]
    # Reserve starting energy for inhabitants at their cells before core initialization.
    for group, field, cells, energy in [
        ("trees","initial",land[:44],12), ("herbivores","initial",land[44:56],18),
        ("predators","initial",land[56:59],25), ("cultivators","initial_mortals",land[::3],3),
    ]:
        config[group][field] = [[x,y,energy] for x,y in cells]
        for x,y in cells:
            config["qi"][y][x] += energy
    config["cultivators"]["awaken_per_million"] = 1_000_000 if awaken else 0
    config["rules"]["keyframe_interval"] = 1
    return config, soil


def run(output, name, seed, ticks):
    config, soil = scenario(seed, name != "mortals")
    env = HeavenEnv(config, region_size=6, max_steps=ticks, collapse_steps=ticks)
    obs, info = env.reset(seed=seed)
    policy = Steward()
    core = env.core
    core._cultivators.trace_gathering = name == "steward"
    trace = []
    initial = int(core.qi.sum())
    budget = core.total_energy
    replay = (output/"steward.jsonl").open("wb") if name == "steward" else None
    if replay:
        replay.write(core.json_line(dict(core.header(), landscape=soil)))
    def record(frame):
        if replay:
            replay.write(core.json_line(frame))
        pop = Counter(e["kind"] for e in frame["entities"])
        trace.append(dict(t=frame["t"], qi=int(core.qi.sum()), zero=int((core.qi==0).sum()),
                          area=core.qi.size, trees=pop["tree"], cultivators=pop["cultivator"],
                          grazers=pop["herbivore"], predators=pop["predator"], mortals=pop["mortal"],
                          action=frame["action"]["type"], total=core.total_energy))
        assert core.total_energy == budget
    try:
        for _ in range(ticks//env.interval):
            action = policy(env,obs,info) if name == "steward" else 0
            obs, _, terminated, truncated, info = env.step(action,on_tick=record)
            if terminated or truncated:
                break
    finally:
        if replay:
            replay.close()
        env.close()
    (output/(name+".json")).write_text(json.dumps(dict(seed=seed,initial_qi=initial,terminal_reason=core.terminal_reason,trace=trace)))
    print(name, "initial",initial,"last",trace[-1],"peak_zero",max(r["zero"] for r in trace),flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--ticks",type=int,default=200)
    args = parser.parse_args()
    if args.ticks < 5 or args.ticks % 5:
        parser.error("ticks must be a positive multiple of five")
    args.output.mkdir(parents=True,exist_ok=True)
    for experiment in ("steward","idle","mortals"):
        run(args.output, experiment,args.seed,args.ticks)
