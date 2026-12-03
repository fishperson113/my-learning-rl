"""Compare unassisted wildlife on held-out valley seeds; write one result per run."""
import argparse
from collections import Counter
import json

from run_idle_world import ROOT, build_world, make_scenario


def run(seed, ticks, updated, goap=False):
    config, _ = make_scenario(seed, ecology=updated, civilization=False, goap=goap, resource_budget=False)
    config["rules"]["remains_enabled"] = False
    config["trees"]["lifespan"] = 140
    core = build_world(config, seed=seed)
    original = set(core._predators.population)
    kinds = {key: group.kind for group in core._animals for key in group.population}
    events, samples = Counter(), {}
    sum_energy = core.total_energy
    for i in range(ticks):
        frame = core.step()
        assert frame["action"]["type"] == "none" and frame["total_energy"] == sum_energy
        for e in frame["entities"]:
            kinds[e["id"]] = e["kind"]
        for e in frame["events"]:
            if e["type"] in ("birth", "qi_born"):
                kinds[e["id"]] = e["kind"]
            if e["type"] == "kill" and kinds.get(e["killer_id"]) == "predator" and kinds.get(e["target_id"]) == "herbivore":
                events["kills"] += 1
            if e["type"] == "death" and kinds.get(e["id"]) == "predator":
                events["wolf_death_" + e["cause"]] += 1
        if i in (0, 49, 99, 249, ticks-1):
            samples[i] = dict(Counter(e["kind"] for e in frame["entities"]))
            samples[i]["original_predators"] = len(original.intersection(core._predators.population))
            print(seed, updated, i, samples[i], flush=True)
    mode = "herd-contact-goap" if goap else "herd-contact" if updated else "control"
    path = ROOT / "results" / f"wildlife-{seed}-{mode}-{ticks}.json"
    path.write_text(json.dumps(dict(seed=seed, mode=mode, ticks=ticks, shape=[88,52], samples=samples,
                                    total_energy=sum_energy, events=events),indent=2)+"\n",encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--ticks", type=int, default=500)
    parser.add_argument("--updated", action="store_true")
    parser.add_argument("--goap", action="store_true", help="Include local tactical planning.")
    args = parser.parse_args()
    run(args.seed, args.ticks, args.updated or args.goap, args.goap)
