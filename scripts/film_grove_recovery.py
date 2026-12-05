"""Record the matched grove seen in the world film, including the untreated branch."""

import argparse
import copy
import json
from pathlib import Path

import numpy as np

from god_model.core import CultivatorConfig, GridCore, TerrainRules, TreeRules


def record(folder: Path, seed: int):
    terrain = np.zeros((13, 23), dtype=int)
    terrain[1:3, 17:20] = 2
    terrain[10:, :3] = 1
    qi = np.full_like(terrain, 3)
    qi[:, 15:] = 320
    trees = [
        (x, y, 12)
        for x, y in (
            (6, 5),
            (7, 6),
            (9, 5),
            (8, 7),
            (8, 4),
            (10, 7),
            (7, 8),
            (5, 7),
            (4, 4),
            (3, 3),
            (16, 4),
            (17, 7),
        )
    ]
    people = [(x, y, 8) for x, y in ((6, 6), (8, 6), (7, 7), (9, 7), (6, 8), (8, 5))]
    for x, y, reserve in trees + people:
        qi[y, x] += reserve
    world = GridCore(
        terrain.tolist(),
        qi.tolist(),
        seed=seed,
        rules=TerrainRules(
            decision_interval=5, keyframe_interval=1, remains_enabled=True, dwell=250
        ),
        trees=TreeRules(
            initial=trees,
            uptake=3,
            capacity=20,
            lifespan=None,
            food_capacity=12,
            soil_fertility=np.full_like(terrain, 10).tolist(),
        ),
        cultivators=CultivatorConfig(
            initial_mortals=people,
            awaken_per_million=1_000_000,
            gather_range=3,
            cultivator_mana_only=True,
        ),
    )
    world._cultivators.trace_gathering = True
    initial_energy = world.total_energy
    patch = np.s_[4:9, 5:11]

    def measure(branch):
        living = branch._trees.ids[patch] != 0
        return dict(
            local_qi=int(branch.qi[patch].sum()),
            tiles_with_qi=int(np.count_nonzero(branch.qi[patch])),
            living=int(living.sum()),
            wilting=int(
                np.count_nonzero(
                    living & (branch._trees.drought[patch] >= branch._trees.WILT)
                )
            ),
        )

    prefix = [world.json_line(world.header())]
    history = []
    for _ in range(20):
        frame = world.step()
        assert world.total_energy == initial_energy
        prefix.append(world.json_line(frame))
        history.append(measure(world))
    folder.mkdir(parents=True, exist_ok=True)
    for policy in ("wait", "smooth", "strike"):
        branch = copy.deepcopy(world)
        metrics = history.copy()
        with (folder / f"{policy}.jsonl").open("wb") as stream:
            stream.writelines(prefix)
            for tick in range(20, 81):
                power = None
                if policy == "smooth" and tick in (20, 45):
                    power = {"type": "smooth_qi", "region": [4, 3, 17, 7]}
                if policy == "strike" and tick == 20:
                    power = {"type": "tribulation", "region": [4, 3, 17, 7]}
                frame = branch.step(power)
                assert branch.total_energy == initial_energy
                stream.write(branch.json_line(frame))
                metrics.append(measure(branch))
        (folder / f"{policy}-metrics.json").write_text(
            json.dumps(metrics), encoding="utf-8"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=16)
    args = parser.parse_args()
    record(args.output, args.seed)
