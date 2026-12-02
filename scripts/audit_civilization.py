"""Measure civilization features without divine interventions on fresh 88x52 valleys."""
import argparse
from collections import Counter
import json
from pathlib import Path

from run_idle_world import ROOT, build_world, make_scenario


def run(seed, ticks, enabled, goap, full_ecosystem=False, checkpoint=None):
    scenario, _ = make_scenario(seed)
    scenario["cultivators"]["civilization_enabled"] = enabled
    scenario["cultivators"]["goap_enabled"] = enabled and goap
    # Matched civilization pairs keep animal rules fixed. A full run exercises every feature.
    for kind in ("herbivores", "predators"):
        if full_ecosystem:
            scenario[kind]["goap_enabled"] = goap
        else:
            for flag in ("herding", "contact_strike", "goap_enabled"):
                scenario[kind].pop(flag, None)
    core = build_world(scenario, seed=seed)
    events, death_causes, factions, plan_stages = Counter(), Counter(), Counter(), Counter()
    samples = {}
    kinds = {key: "mortal" for key in core._cultivators.people}
    for group in core._animals:
        kinds.update(dict.fromkeys(group.population, group.kind))
    initial_energy = core.total_energy
    for i in range(ticks):
        frame = core.step()
        assert frame["action"]["type"] == "none" and frame["total_energy"] == initial_energy
        for entity in frame["entities"]:
            if entity.get("plan_step"):
                plan_stages[entity["plan_step"]] += 1
            kinds[entity["id"]] = entity["kind"]
        for event in frame["events"]:
            events[event["type"]] += 1
            if event["type"] in ("birth", "qi_born"):
                kinds[event["id"]] = event["kind"]
                events[event["kind"] + "_" + event["type"]] += 1
            elif event["type"] == "awaken":
                kinds[event["id"]] = "cultivator"
            elif event["type"] == "death":
                death_causes[kinds.get(event["id"], "unknown") + "_" + event["cause"]] += 1
        if i in (0,24,49) or (i+1) % 100 == 0 or i+1 == ticks:
            counts = Counter(entity["kind"] for entity in frame["entities"])
            samples[i] = dict(population=counts, events=dict(events), deaths=dict(death_causes))
            if full_ecosystem:
                print(f"seed {seed}, turn {i}, {dict(counts)}", flush=True)
            if checkpoint:
                checkpoint(dict(seed=seed, ticks_completed=i+1, samples=samples,
                                total_energy=initial_energy, plan_stages=plan_stages))
    population = Counter(item["kind"] for item in frame["entities"])
    for entity in frame["entities"]:
        if entity["kind"] == "cultivator" and enabled:
            factions[entity["faction"]] += 1
    return dict(seed=seed, enabled=enabled, goap=enabled and goap, full_ecosystem=full_ecosystem, samples=samples,
                plan_stages=plan_stages, ticks=ticks, total_energy=core.total_energy,
                events=events, deaths=death_causes, final=population, factions=factions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seeds", type=int, nargs="+", default=[67539,842106])
    parser.add_argument("--ticks", type=int, default=100)
    parser.add_argument("--goap", action="store_true")
    parser.add_argument("--full-ecosystem", action="store_true", help="Run the combined live configuration")
    parser.add_argument("--output", type=Path, default=ROOT/"results/civilization-idle.json")
    args = parser.parse_args()
    runs = []
    def checkpoint(progress):
        args.output.write_text(json.dumps([*runs, progress], indent=2)+"\n", encoding="utf8")
    for seed in args.seeds:
        for enabled in ((True,) if args.full_ecosystem else (True, False)):
            result = run(seed, args.ticks, enabled, args.goap, args.full_ecosystem, checkpoint)
            runs.append(result)
            args.output.write_text(json.dumps(runs, indent=2)+"\n", encoding="utf8")
            print(seed, enabled, result["final"], {k:result["events"][k] for k in
                ("demonic_drain","village_burn","village_defend","sect_raid","deposit_food")}, flush=True)
