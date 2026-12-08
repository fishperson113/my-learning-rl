"""Simple tiled WFC for the transition from open ground to forest litter."""
from heapq import heappop, heappush
import random


def collapse_forest_floor(soils, width, seed):
    # States are open, fringe, understory and deep litter. Cardinal neighbours
    # may differ by one state. With ordered states, every domain is an interval.
    rng = random.Random(seed ^ 0x574643)
    low = [0] * len(soils)
    high = [3 if soil > 0 else 0 for soil in soils]
    tie = [rng.random() for _ in soils]
    cells = []

    def propagate(pending):
        while pending:
            i = pending.pop()
            for j in (i - width, i + width, i - 1 if i % width else -1,
                      i + 1 if i % width < width - 1 else -1):
                if not 0 <= j < len(soils):
                    continue
                lo = max(low[j], low[i] - 1)
                hi = min(high[j], high[i] + 1)
                if (lo, hi) != (low[j], high[j]):
                    low[j], high[j] = lo, hi
                    pending.append(j)
                    if lo < hi:
                        heappush(cells, (hi - lo, tie[j], j))

    # Pin the established meadow, water, rock and village boundaries before
    # seeding mature forest. Only pin a core where deep litter is still legal.
    propagate([i for i, hi in enumerate(high) if hi == 0])
    cores = [i for i, soil in enumerate(soils) if soil >= 90 and high[i] == 3 and rng.random() < .12]
    for i in cores:
        low[i] = 3
    propagate(cores)
    for i in range(len(soils)):
        if low[i] < high[i]:
            heappush(cells, (high[i] - low[i], tie[i], i))
    while cells:
        span, _, i = heappop(cells)
        if high[i] - low[i] != span:
            continue
        # Equal weights make fewest remaining states equivalent to least entropy.
        low[i] = high[i] = rng.randint(low[i], high[i])
        propagate([i])
    return [soil if soil <= 0 else (0, 33, 67, 100)[low[i]] for i, soil in enumerate(soils)]
