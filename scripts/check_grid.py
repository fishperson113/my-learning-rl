"""Replay the chapter 00 reference episode and measure throughput."""

from hashlib import sha256
from time import perf_counter

import numpy as np

from god_model.core import GridCore


def run():
    terrain = np.zeros((32, 32), dtype=np.int64)
    terrain[12:20, 12:20] = 1
    terrain[:8, :8] = 2
    qi = np.indices(terrain.shape).sum(axis=0) * 11
    core = GridCore(terrain, qi, seed=42)
    digest = sha256(core.json_line(core.header()))
    start = perf_counter()
    for tick in range(10_000):
        action = None
        if tick == 0:
            action = {"type": "change_terrain", "region": [0, 24, 3, 3], "target": "mountain"}
        digest.update(core.json_line(core.step(action)))
    return core.total_energy, digest.hexdigest(), core.tick / (perf_counter() - start)


if __name__ == "__main__":
    first = run()
    second = run()
    if first[:2] != second[:2] or first[0] != 349_184:
        raise SystemExit("Reference replay failed")
    for energy, digest, rate in (first, second):
        print(f"energy={energy} sha256={digest} ticks/s={rate:.0f}")
