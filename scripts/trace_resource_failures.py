"""Trace the same eight resource-enabled idle valleys before and after a core change."""

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from god_model.env.scenario import build_world
from god_model.core.cultivation import Realm
from god_model.core.utility import nearby_paths
from god_model.core.settlement_life import faction


def trace(seed):
    w = build_world({"generator": "resource-valley-v1"}, seed=seed)
    g = w._cultivators
    r = g.resources
    initial = w.total_energy
    births = awakened = 0
    causes = Counter()
    mortal_ids = {k for k, p in g.people.items() if p.realm is None}
    founders = len(mortal_ids)
    outcomes = []
    sites = {}
    first = {}
    qualified_ticks = 0
    observations = []
    for t in range(1, 501):
        before = {
            k: (p.y, p.x, p.satiety, p.age)
            for k, p in g.people.items()
            if p.realm is None
        }
        frame = w.step()
        assert (
            frame["total_energy"] == initial
            and not (r.blocked & (w._trees.ids != 0)).any()
        )
        qualified_ticks += any(
            k not in g.yao and p.realm is not None and p.realm >= Realm.FOUNDATION
            for k, p in g.people.items()
        )
        for e in frame["events"]:
            k = e.get("id")
            if e["type"] == "birth" and e.get("kind") == "mortal":
                births += 1
                mortal_ids.add(k)
            if k in mortal_ids and e["type"] in ("awaken", "death"):
                mortal_ids.remove(k)
                if e["type"] == "awaken":
                    awakened += 1
                else:
                    cause = e["cause"]
                    causes[cause] += 1
                    if k in before:
                        y, x, sat, age = before[k]
                        paths = nearby_paths(w.terrain, (y, x), 5)
                        food = sum(g.village_food.get(q, 0) for q in paths)
                        leaves = sum(int(w._trees.food[q]) for q in paths)
                        outcomes.append([t, k, cause, age, sat, food, leaves])
            if e["type"] in ("village_found", "sect_found"):
                first.setdefault(e["type"], t)
            if e["type"] == "construction_claim" and e["kind"] == "sect":
                sites[k] = dict(
                    start=t,
                    xy=[e["x"], e["y"]],
                    gathered=Counter(),
                    delivered=Counter(),
                    samples=[],
                )
            if e.get("site_id") in sites and e["type"] in (
                "resource_harvest",
                "warehouse_transfer",
                "resource_delivery",
            ):
                metric = "delivered" if e["type"] == "resource_delivery" else "gathered"
                sites[e["site_id"]][metric][e["item"]] += e["amount"]
            if e["type"] == "sect_abandon" and k in sites:
                sites[k]["abandon"] = t
        for q, s in r.sites.items():
            if s.kind != "sect" or s.built or (t % 10 and sites[s.id]["start"] != t):
                continue
            paths = nearby_paths(w.terrain, q, 16)
            available = {}
            for item in ("wood", "stone"):
                dist = [
                    d
                    for cell, (d, _) in paths.items()
                    if r.piles.get(cell, {}).get(item, 0)
                    or (
                        int(r.stone[cell])
                        if item == "stone"
                        else w._trees.ids[cell]
                        and w._trees.wood[cell]
                        and w._trees.age[cell] >= 3
                    )
                    or (
                        cell != q
                        and cell in r.sites
                        and r.spare(r.sites[cell], s, item)
                    )
                ]
                available[item] = min(dist, default=None)
            crew = sum(
                k not in g.yao
                and (p.realm is None or faction(k) == s.owner)
                and (p.y, p.x) in paths
                and paths[p.y, p.x][0] <= 5
                for k, p in g.people.items()
            )
            sites[s.id]["samples"].append(
                [
                    t,
                    s.stock["wood"],
                    s.stock["stone"],
                    available["wood"],
                    available["stone"],
                    crew,
                ]
            )
        if t % 50 == 0:
            observations.append([t, len(mortal_ids), len(g.villages), len(g.sects)])
        assert len(mortal_ids) == sum(p.realm is None for p in g.people.values())
    return dict(
        seed=seed,
        founders=founders,
        births=births,
        awakened=awakened,
        deaths=causes,
        final_mortals=len(mortal_ids),
        first=first,
        qualified_ticks=qualified_ticks,
        sites=sites,
        outcomes=outcomes,
        samples=observations,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("output", type=Path)
    p.add_argument("--seeds", nargs="+", type=int, default=list(range(3401, 3409)))
    args = p.parse_args()
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(trace, args.seeds))
    args.output.write_text(
        json.dumps(rows, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
