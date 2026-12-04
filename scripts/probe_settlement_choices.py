"""Count founding offers and the last action of starving mortals in the loaded core."""

import argparse
from collections import Counter
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import json
from god_model.core.cultivation import Realm
from god_model.env.scenario import build_world


def probe(seed):
    w = build_world({"generator": "resource-valley-v1"}, seed=seed)
    g = w._cultivators
    counts = Counter()
    last = {}
    starvation = Counter()
    choose = w.utility.choose

    def observe(key, terrain, pos, choices):
        choice = choose(key, terrain, pos, choices)
        if key in g.people:
            p = g.people[key]
            if key not in g.yao and p.realm is not None and p.realm >= Realm.FOUNDATION:
                counts["qualified_decisions"] += 1
                offered = any(c.action == "found_sect" for c in choices)
                counts["offered"] += offered
                if offered:
                    counts["chose_" + choice.action] += 1
            if p.realm is None:
                last[key] = choice.action
        return choice

    w.utility.choose = observe
    for _ in range(500):
        frame = w.step()
        for e in frame["events"]:
            k = e.get("id")
            if e["type"] == "awaken":
                last.pop(k, None)
            if e["type"] == "death" and k in last:
                if e["cause"] == "starvation":
                    starvation[last[k]] += 1
                del last[k]
    return dict(seed=seed, founder=counts, last_choice_before_starvation=starvation)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(probe, range(3401, 3409)))
    args.output.write_text(json.dumps(rows, indent=2) + "\n")
