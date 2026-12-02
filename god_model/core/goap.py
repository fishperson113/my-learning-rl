"""Small deterministic, cost-bounded-domain GOAP search for local entity tactics."""
from dataclasses import dataclass
from functools import lru_cache
from heapq import heappop, heappush
from itertools import count


@dataclass(frozen=True, slots=True)
class Action:
    name: str
    requires: frozenset[str]
    adds: frozenset[str]
    cost: int = 1
    removes: frozenset[str] = frozenset()

    def __post_init__(self):
        if self.cost <= 0:
            raise ValueError("Planning actions require a positive cost")


@lru_cache(maxsize=512)
def plan(initial: frozenset[str], goal: frozenset[str], actions: tuple[Action, ...],
         *, max_states: int = 48) -> tuple[str, ...] | None:
    """Return a least-cost sequence within the expansion budget, or None if unavailable.

    Search only symbolic local facts. Callers ground the first step in the current
    world; predicted effects do not modify resources, entities or their targets.
    """
    sequence = count()
    frontier = [(0, next(sequence), initial, ())]
    best = {initial: 0}
    expanded = 0
    while frontier:
        cost, _, facts, path = heappop(frontier)
        if cost != best[facts]:
            continue
        if goal <= facts:
            return path
        if expanded >= max_states:
            return None
        expanded += 1
        for action in actions:
            if not action.requires <= facts:
                continue
            result = (facts - action.removes) | action.adds
            price = cost + action.cost
            if result in best and best[result] <= price:
                continue
            best[result] = price
            heappush(frontier, (price, next(sequence), result, path + (action.name,)))
    return None
