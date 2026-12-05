"""Hash replay state on the same four valley cases before and after a combat change.

Use the same copy of this script with PYTHONPATH pointing to each revision.
Only contact coordinates and damage fields are omitted from the comparison hash.
"""
import argparse
import hashlib
import json
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from god_model.env.scenario import build_world

CONTACT_FIELDS = {"damage", "counter_damage", "attacker_x", "attacker_y", "target_x", "target_y"}


def measure(case):
    seed, ticks, powers = case
    world = build_world({"generator": "resource-valley-v1"}, seed=seed)
    energy = world.total_energy
    digest = hashlib.sha256()
    counts = Counter()
    losses = Counter()
    for tick in range(ticks):
        action = None
        if powers and tick in (30, 90, 150):
            action = {"type": "smooth_qi", "region": [11, 21, 8, 6]}
        frame = world.step(action)
        assert world.total_energy == energy
        events = []
        for event in frame["events"]:
            kind = event["type"]
            counts[kind] += 1
            if kind == "attack":
                for field in ("damage", "counter_damage"):
                    if field in event:
                        losses[field] += event[field]
                event = {k: v for k, v in event.items() if k not in CONTACT_FIELDS}
            events.append(event)
        comparable = dict(frame, events=events)
        digest.update(json.dumps(comparable, sort_keys=True, separators=(",", ":")).encode())
        if world.terminal_reason:
            break
    return dict(seed=seed, ticks=tick + 1, san_qi=powers, hash=digest.hexdigest(),
                attacks=counts["attack"], kills=counts["kill"], san_qi_casts=counts["smooth_qi"],
                kinds=dict(Counter(actor["kind"] for actor in frame["entities"])), losses=dict(losses))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    cases = [(3401, 600, False), (3403, 1000, False), (3412, 600, False), (3411, 600, True)]
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(measure, cases))
    args.output.write_text(json.dumps(rows, indent=2) + "\n")
