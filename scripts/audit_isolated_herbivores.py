"""Compare isolated local exploration against resting, with matched terrain and seeds."""
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path

from god_model.core import GridCore, HerbivoreRules, TerrainRules, TreeRules
from god_model.env.scenario import build_world
from god_model.env.valley import make_scenario


def run(job):
    seed, scene, explore = job
    if scene == "valley":
        config, _ = make_scenario(seed, clustered=True)
        config["herbivores"]["explore_when_alone"] = explore
        world = build_world(config, seed=seed)
        horizon = 120
    else:
        size = 17
        dx, dy = [(1, 0), (0, 1), (-1, 0), (0, -1)][seed % 4]
        distance = 7 if scene == "distant" else 6 if scene == "edge" else 2
        trees = () if scene == "empty" else ((8+dx*distance, 8+dy*distance, 40),)
        world = GridCore([[0]*size for _ in range(size)], [[80]*size for _ in range(size)],
                         seed=seed, rules=TerrainRules(utility_ai_enabled=True),
                         trees=TreeRules(trees, 1, 40, cooldown=200, food_capacity=24),
                         herbivores=HerbivoreRules(((8,8,30),), food_limited=True,
                                                  explore_when_alone=explore))
        horizon = 40
    qi = world.total_energy
    explorers = 0
    first_meal = None
    for tick in range(1, horizon+1):
        frame = world.step()
        assert frame["total_energy"] == qi
        deer = [e for e in frame["entities"] if e["kind"] == "herbivore"]
        explorers += sum(e.get("state") == "explore" for e in deer)
        if first_meal is None and any(e.get("state") == "eat" for e in deer):
            first_meal = tick
        if world.terminal_reason:
            break
    counts = Counter(e["kind"] for e in frame["entities"])
    return dict(seed=seed, scene=scene, explore=explore, ticks=tick, first_meal=first_meal,
                exploring_turns=explorers, survivors=len(deer), wolves=counts["predator"])


if __name__ == "__main__":
    jobs = [(s, scene, b) for scene in ("valley","distant","edge","near","empty")
            for s in range(2410, 2410+(3 if scene == "valley" else 48)) for b in (False,True)]
    with ProcessPoolExecutor(max_workers=6) as pool:
        rows = list(pool.map(run, jobs))
    Path("docs/isolated-herbivore-pairs.json").write_text(json.dumps(rows, indent=2)+"\n")
