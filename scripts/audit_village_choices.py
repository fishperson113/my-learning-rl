"""Fork an actual supply interruption into idle, one shipment and one relocation."""

import argparse
import copy
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from god_model.env.scenario import build_world


def around(w, pos):
    y, x = pos
    height, width = w.qi.shape
    left, top = max(0, x - 5), max(0, y - 5)
    return [left, top, min(width, x + 6) - left, min(height, y + 6) - top]


def select(w, frame):
    g = w._cultivators
    villages = [
        v
        for v in frame["entities"]
        if v["kind"] == "village" and v["state"] not in ("construction", "damaged")
    ]
    for v in villages:
        p = v["y"], v["x"]
        region = around(w, p)
        if (
            v["food"] > 4
            or not v["incoming"].get("food")
            or v["harvest_available"] < 6
            or g.village_food_target(region) != p
            or not w._village_support_load(region, p)[0]
        ):
            continue
        people = sorted(
            (a.satiety, k)
            for k, a in g.people.items()
            if a.realm is None and abs(a.y - p[0]) + abs(a.x - p[1]) <= 3
        )
        if not people:
            continue
        shelters = [
            e
            for e in frame["entities"]
            if e["kind"] == "village"
            and e["id"] != v["id"]
            and e["harvest_available"] >= 6
            and e["state"] != "damaged"
            and abs(e["x"] - p[1]) + abs(e["y"] - p[0]) > 10
        ]
        if shelters:
            dest = max(
                shelters, key=lambda e: (e["food"], e["harvest_available"], -e["id"])
            )
            y, x = dest["y"], dest["x"]
            if min(w.qi[p[0], p[1]], w.qi[y, x]) < w.rules.intervention_fee and (
                w.qi[max(0, y - 5) : y + 6, max(0, x - 5) : x + 6].sum()
                < w.rules.intervention_fee
                or w.qi[max(0, p[0] - 5) : p[0] + 6, max(0, p[1] - 5) : p[1] + 6].sum()
                < w.rules.intervention_fee
            ):
                continue
            return v, dest, [k for _, k in people]


def measure(w, village):
    p = village["y"], village["x"]
    g = w._cultivators
    site = g.resources.sites.get(p)
    same = site is not None and site.id == village["id"]
    return dict(
        food=int(g.village_food.get(p, 0)) if same else 0,
        harvest=g.resources.available_harvest(site) if same else 0,
        incoming=sum(
            n
            for item, n, _, home in g.resources.cargo.values()
            if same and item == "food" and home == p
        ),
        residents=sum(
            a.realm is None and abs(a.y - p[0]) + abs(a.x - p[1]) <= 3
            for a in g.people.values()
        ),
        functioning=bool(same and site.built and site.id not in g.civ.repair_at),
    )


def run_branch(snapshot, origin, shelter, cohort, choice, horizon):
    w = copy.deepcopy(snapshot)
    energy = w.total_energy
    actor = cohort[0]
    actions = {
        "idle": None,
        "supply": {
            "type": "support_village",
            "region": around(w, (origin["y"], origin["x"])),
        },
        "move": {
            "type": "move_entity",
            "entity_id": actor,
            "region": around(w, (shelter["y"], shelter["x"])),
            "target": [shelter["x"], shelter["y"]],
        },
    }
    observations = []
    first_meal = first_harvest = None
    action_event = None
    tracked_death = None
    uses = []
    moved = set()
    for dt in range(horizon + 1):
        if dt:
            if choice == "monitor":
                action = None
                if dt <= 41 and (dt - 1) % 10 == 0 and len(uses) < 3:
                    local = measure(w, origin)
                    dest = measure(w, shelter)
                    if (
                        local["food"] <= 4
                        and local["harvest"] == 0
                        and dest["harvest"] >= 6
                    ):
                        candidates = sorted(
                            (p.satiety, k)
                            for k, p in w._cultivators.people.items()
                            if k in cohort
                            and k not in moved
                            and p.realm is None
                            and abs(p.x - origin["x"]) + abs(p.y - origin["y"]) <= 3
                        )
                        if candidates:
                            action = dict(actions["move"], entity_id=candidates[0][1])
            else:
                action = actions[choice] if dt == 1 else None
            frame = w.step(action)
            assert w.total_energy == energy
            for e in frame["events"]:
                if e["type"] == "death" and e.get("id") == actor:
                    tracked_death = {"dt": dt, "cause": e.get("cause")}
                if e["type"] in ("village_support", "entity_moved"):
                    uses.append(dict(dt=dt, **e))
                    if e["type"] == "entity_moved":
                        moved.add(e["entity_id"])
                    if dt == 1:
                        action_event = e
                if (
                    first_meal is None
                    and e.get("id") in cohort
                    and e["type"]
                    in ("granary_meal", "forage_meal", "eat_field", "eat_cargo")
                ):
                    first_meal = dt
                if first_harvest is None and (
                    (
                        e["type"] == "resource_harvest"
                        and e.get("item") == "food"
                        and e.get("site_id") == origin["id"]
                    )
                    or (
                        e["type"] == "eat_field"
                        and abs(e["x"] - origin["x"]) + abs(e["y"] - origin["y"]) <= 3
                    )
                ):
                    first_harvest = dt
        if dt in (0, 1, 5, 10, 20, 40, 100, horizon) or w.terminal_reason:
            alive = [
                w._cultivators.people[k] for k in cohort if k in w._cultivators.people
            ]
            observations.append(
                dict(
                    dt=dt,
                    origin=measure(w, origin),
                    shelter=measure(w, shelter),
                    alive=len(alive),
                    mortals=sum(a.realm is None for a in alive),
                    tracked_alive=actor in w._cultivators.people,
                )
            )
        if w.terminal_reason:
            break
    assert choice in ("idle", "monitor") or action_event is not None
    return dict(
        action=action_event,
        tracked_death=tracked_death,
        uses=uses,
        first_meal=first_meal,
        first_harvest=first_harvest,
        observations=observations,
        terminal=w.terminal_reason,
    )


def trial(job):
    seed, horizon, choices = job
    w = build_world({"generator": "resource-valley-v1"}, seed=seed)
    for _ in range(350):
        f = w.step()
        if not w.tick % w.rules.decision_interval and (sites := select(w, f)):
            break
        if w.terminal_reason:
            return dict(seed=seed, skipped="terminal_before_match")
    else:
        return dict(seed=seed, skipped="no_eligible_snapshot_by_350")
    v, d, ids = sites
    result = dict(
        seed=seed,
        tick=w.tick,
        origin=v["id"],
        shelter=d["id"],
        actor=ids[0],
        cohort=ids,
        cases={},
    )
    for case in ("delivery_delay", "depleted_soil"):
        if case == "depleted_soil":
            y, x = w._cultivators.resources.sites[v["y"], v["x"]].field
            patch = (slice(max(0, y - 4), y + 5), slice(max(0, x - 4), x + 5))
            result["removed_soil"] = int(w._trees.soil[patch].sum())
            result["removed_subsoil"] = int(w._trees.subsoil[patch].sum())
            w._trees.soil[patch] = 0
            w._trees.subsoil[patch] = 0
        result["cases"][case] = {
            c: run_branch(w, v, d, ids, c, horizon) for c in choices
        }
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds", nargs="+", type=int, required=True)
    p.add_argument("--horizon", type=int, default=100)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument(
        "--choices",
        nargs="+",
        choices=("idle", "supply", "move", "monitor"),
        default=("idle", "supply", "move"),
    )
    a = p.parse_args()
    if a.horizon < 1:
        p.error("horizon must be positive")
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(trial, [(s, a.horizon, a.choices) for s in a.seeds]))
    a.output.write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
