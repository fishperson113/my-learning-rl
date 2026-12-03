"""Trace prey chases and optionally test one contact strike in an isolated run."""
from collections import Counter
import argparse
import json

from audit_idle_valley import ROOT, build_world, make_scenario


def probe(seed, contact):
    config, _ = make_scenario(seed, ecology=False, civilization=False, goap=False, resource_budget=False)
    config["rules"]["remains_enabled"] = False
    config["trees"]["lifespan"] = 140
    core = build_world(config, seed=seed)
    wolves, deer = core._predators, core._herbivores
    choose, turns = core.utility.choose, wolves._utility_turns
    reached, counts = [], Counter()

    def choose_and_record(key, terrain, pos, choices):
        decision = choose(key, terrain, pos, choices)
        if key in wolves.population and decision.action == "hunt" and decision.target_id in deer.population:
            prey = deer.population[decision.target_id]
            distance = abs(pos[0]-prey.y) + abs(pos[1]-prey.x)
            if decision.step is not None:
                reached.append((key, decision, distance))
                counts["chase_steps"] += 1
            else:
                counts["strikes_selected"] += 1
        return decision

    def turns_and_contact(qi, terrain, food, threats, existing, birth_energy, utility):
        events = turns(qi,terrain,food,threats,existing,birth_energy,utility)
        for key, decision, distance in reached:
            if key not in wolves.population or decision.target_id not in deer.population:
                continue
            wolf, prey = wolves.population[key], deer.population[decision.target_id]
            if abs(wolf.y-prey.y) + abs(wolf.x-prey.x) <= 1:
                counts["entered_reach"] += 1
                if contact:
                    events.extend(wolves._fight_herbivore(qi,key,wolf,deer,decision.target_id,prey,
                                                         boost=decision.use_mana))
        return events

    core.utility.choose = choose_and_record
    wolves._utility_turns = turns_and_contact
    for index in range(100):
        reached.clear()
        tick = core.step()
        for key, decision, distance in reached:
            if key in wolves.population and decision.target_id in deer.population:
                wolf, prey = wolves.population[key], deer.population[decision.target_id]
                after = abs(wolf.y-prey.y) + abs(wolf.x-prey.x)
                counts["surviving_pairs"] += 1
                counts["gap_not_reduced"] += after >= distance
                counts["out_of_reach"] += after > 1
        for event in tick["events"]:
            if event["type"] == "kill" and event["killer_id"] in wolves.population and any(
                    e["type"]=="death" and e["id"]==event["target_id"] and e["cause"]=="hunted" for e in tick["events"]):
                counts["prey_kills"] += 1
    return dict(seed=seed,contact=contact,counts=counts,final=Counter(e["kind"] for e in tick["entities"]))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",type=int,default=842106)
    parser.add_argument("--contact",action="store_true")
    args=parser.parse_args()
    result=probe(args.seed,args.contact)
    filename=f"idle-chase-{args.seed}-{'contact' if args.contact else 'baseline'}.json"
    (ROOT/"results"/filename).write_text(json.dumps(result,indent=2)+"\n",encoding="utf8")
    print(result)
