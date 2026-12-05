"""Record a staged six-cultivator encounter. All turns after setup use the live simulation."""

import argparse
from pathlib import Path

from god_model.core.cultivation import Realm
from god_model.core.settlement_life import faction
from god_model.env.scenario import build_world
from god_model.env.valley import make_scenario


def record(path, seed=3417, *, convoy=False, strike_at=20, fog_at=None):
    config, landscape = make_scenario(seed, clustered=True)
    if fog_at is not None:
        config["rules"].update(weather_enabled=True, decision_interval=1)
    cx, cy = 36, 24
    for y in range(cy - 7, cy + 8):
        for x in range(cx - 9, cx + 10):
            config["terrain"][y][x] = 0
            config["qi"][y][x] = 160

    def outside(item):
        x, y, _ = item
        return abs(x - cx) > 8 or abs(y - cy) > 6

    config["trees"]["initial"] = [v for v in config["trees"]["initial"] if outside(v)]
    if convoy:
        config["cultivators"]["settlement_resources"] = True
        config["trees"]["initial"].append((cx - 7, cy + 3, 12))
    config["cultivators"].update(initial_yao=[], awaken_per_million=0)
    positions = [
        (-2, -1),
        (2, 0),
        (-2, 0),
        (2, 1),
        (-2, 1),
        (2, -1),
        (0, 2),
        (1, -2),
        (-1, 3),
    ]
    config["cultivators"]["initial_mortals"] = [
        (cx + x, cy + y, 58 if i < 6 else 4) for i, (x, y) in enumerate(positions)
    ]
    config["herbivores"]["initial"] = [(cx + 1, cy + 2, 20), (cx + 2, cy + 3, 20)]
    config["predators"]["initial"] = []
    config["rules"]["keyframe_interval"] = 1
    w = build_world(config, seed=seed)
    g = w._cultivators
    # Assign the two sides to their openings using the world's actual allegiances.
    groups = {"righteous": [], "demonic": []}
    for key, person in list(g.people.items())[:6]:
        groups[faction(key)].append(key)
        g._promote(person, Realm.FOUNDATION)
    for side, ids in groups.items():
        for row, key in enumerate(ids):
            actor = g.people[key]
            actor.x = cx + (-4 if side == "righteous" else 4)
            actor.y = cy + (row - 1) * 3
    budget = w.total_energy
    if convoy:
        source = cy + 3, cx - 7
        home = cy + 4, cx - 2
        g.resources.claim(home, "village", w.terrain, "commoner", [])
        assert home in g.resources.sites
        for key in list(g.people)[6:]:
            amount = min(int(w._trees.wood[source]), 3)
            if amount:
                w._trees.wood[source] -= amount
                g.resources.extracted["wood"] += amount
                g.resources.cargo[key] = "wood", amount, 0, home
    with path.open("wb") as stream:
        stream.write(w.json_line(dict(w.header(), landscape=landscape)))
        for t in range(65 if convoy else 33):
            action = None
            if t == fog_at:
                action = dict(type="change_weather", target="fog")
            if t == strike_at:
                for key in groups["demonic"]:
                    actor = g.people[key] if key in g.people else None
                    if actor and w.qi[actor.y, actor.x] >= g.config.strike:
                        action = dict(
                            type="tribulation", region=[actor.x, actor.y, 1, 1]
                        )
                        break
                assert action
            f = w.step(action)
            assert w.total_energy == budget
            stream.write(w.json_line(f))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--convoy", action="store_true")
    parser.add_argument("--strike-at", type=int, default=20)
    parser.add_argument("--fog-at", type=int, help="Call fog at this tick during the encounter")
    parser.add_argument("--seed", type=int, default=3417)
    args = parser.parse_args()
    record(args.output, args.seed, convoy=args.convoy, strike_at=args.strike_at if args.fog_at is None else None, fog_at=args.fog_at)
