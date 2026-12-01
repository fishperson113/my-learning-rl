"""Verify sequential core configurations and report ecosystem health."""

import argparse
import json
from collections import Counter
from hashlib import sha256
from pathlib import Path
from time import perf_counter

from god_model.core import CORE_VERSION
from god_model.env.scenario import build_world


STAGES = ("qi", "tree", "herbivore", "predator", "mortal", "cultivator")


def replay(spec):
    core = build_world(spec["config"], seed=spec["seed"])
    initial = core.total_energy
    header = core.header()
    del header["lib_versions"]
    digest = sha256(core.json_line(header))
    actions = {item["tick"]: item["action"] for item in spec["actions"]}
    events = Counter()
    peaks = Counter()
    last_seen = {}
    start = perf_counter()
    for tick in range(spec["ticks"]):
        record = core.step(actions.get(tick))
        if core.total_energy != initial:
            raise AssertionError(f"Energy changed at tick {tick}")
        digest.update(core.json_line(record))
        events.update(event["type"] for event in record["events"])
        events.update(f"terrain:{change['cause']}" for change in record["terrain_changes"])
        population = Counter(entity["kind"] for entity in record["entities"])
        for kind, count in population.items():
            peaks[kind] = max(peaks[kind], count)
            last_seen[kind] = tick
    return {
        "energy": initial, "sha256": digest.hexdigest(), "events": dict(events),
        "peak_population": dict(peaks), "last_seen": last_seen,
    }, round(spec["ticks"] / (perf_counter() - start))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path, nargs="?",
                        default=Path(__file__).resolve().parents[1] / "configs" / "core-reference.json")
    parser.add_argument("--record", action="store_true", help="Replace reference results with verified replays")
    args = parser.parse_args()
    reference = json.loads(args.reference.read_text(encoding="utf-8"))
    if reference["core_version"] != CORE_VERSION:
        raise ValueError("Reference core version does not match the installed core")
    if tuple(case["stage"] for case in reference["cases"]) != STAGES:
        raise ValueError("Expected all six sequential stages")
    for case in [*reference["cases"], reference["health_case"]]:
        actual, first_rate = replay(case)
        repeated, second_rate = replay(case)
        if actual != repeated:
            raise AssertionError(f"{case['stage']} replay is nondeterministic")
        if case is reference["health_case"]:
            expected_kinds = {"tree", "herbivore", "predator", "mortal", "cultivator", "village", "sect"}
            if case["actions"] or not expected_kinds <= actual["peak_population"].keys():
                raise AssertionError("Passive reference must exercise every entity kind without intervention")
        if args.record:
            case["expected"] = actual
            case["recorded_ticks_per_second"] = [first_rate, second_rate]
        elif actual != case["expected"]:
            raise AssertionError(f"{case['stage']} replay differs from the reference")
        print(case["stage"], actual, f"ticks/s={first_rate},{second_rate}", flush=True)
    if args.record:
        args.reference.write_text(json.dumps(reference, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
