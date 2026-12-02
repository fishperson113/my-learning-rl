"""Tree energy storage and transfer on the simulation grid."""

from dataclasses import dataclass

import numpy as np

from .blueprints import MAX_INT64


@dataclass(frozen=True)
class TreeRules:
    initial: tuple[tuple[int, int, int], ...]
    uptake: int
    capacity: int
    metabolism: int = 1
    lifespan: int = 100
    birth_threshold: int | None = None
    birth_energy: int = 1
    cooldown: int = 10
    qi_birth_threshold: int = 100
    qi_birth_dwell: int = 10
    qi_birth_per_million: int = 0
    food_capacity: int = 0

    def __post_init__(self):
        if any(type(value) is not int or not 0 < value < 2**63
               for value in (self.uptake, self.capacity)):
            raise ValueError("Tree uptake and capacity must be positive int64 values")
        placements = tuple(tuple(entry) for entry in self.initial)
        for entry in placements:
            if len(entry) != 3 or any(type(value) is not int for value in entry):
                raise ValueError("Tree placement must be (x, y, energy)")
        object.__setattr__(self, "initial", placements)
        for name in ("metabolism", "lifespan", "birth_energy", "cooldown",
                     "qi_birth_threshold", "qi_birth_dwell", "qi_birth_per_million", "food_capacity"):
            value = getattr(self, name)
            if type(value) is not int or not 0 <= value < 2**63:
                raise ValueError(f"Invalid tree rule: {name}")
        if min(self.metabolism, self.lifespan, self.birth_energy, self.qi_birth_dwell) == 0:
            raise ValueError("Metabolism, lifespan, birth energy and dwell must be positive")
        if self.birth_energy > self.capacity or self.qi_birth_per_million > 1_000_000:
            raise ValueError("Invalid birth energy or probability")
        if self.birth_threshold is not None and (
            type(self.birth_threshold) is not int
            or not self.birth_energy < self.birth_threshold <= self.capacity
        ):
            raise ValueError("Birth threshold must exceed birth energy and fit capacity")


class Trees:
    blueprints = None
    capacities = None

    def __init__(self, qi, terrain, rules, allocate_id):
        self.rules = rules
        self.ids = np.zeros_like(qi)
        self.energy = np.zeros_like(qi)
        self.age = np.zeros_like(qi)
        self.wait = np.zeros_like(qi)
        self.rich_ticks = np.zeros_like(qi)
        self.food = np.zeros_like(qi) if rules.food_capacity else None
        height, width = qi.shape
        self.allocate_id = allocate_id
        for x, y, amount in sorted(rules.initial, key=lambda p: (p[1], p[0])):
            if not (0 <= x < width and 0 <= y < height and 0 < amount <= rules.capacity):
                raise ValueError("Invalid initial tree position or energy")
            if terrain[y, x] == 1 or self.ids[y, x] or qi[y, x] < amount:
                raise ValueError("Initial tree requires vacant dry terrain and sufficient qi")
            self.ids[y, x] = allocate_id()
            self.energy[y, x] = amount
            if self.food is not None:
                self.food[y, x] = min(amount, rules.food_capacity)
            qi[y, x] -= amount

    def _remove(self, qi, mask):
        qi[mask] += self.energy[mask]
        self.ids[mask] = 0
        self.energy[mask] = 0
        self.age[mask] = 0
        self.wait[mask] = 0
        if self.food is not None:
            self.food[mask] = 0

    def flood(self, qi, terrain):
        flooded = (terrain == 1) & (self.ids != 0)
        events = [
            {"type": "tree_fall", "id": int(tree_id), "kind": "tree", "cause": "flood"}
            for tree_id in sorted(self.ids[flooded])
        ]
        self._remove(qi, flooded)
        return events

    def grow(self, qi):
        capacity = self.rules.capacity if self.capacities is None else self.capacities
        demand = np.minimum(self.rules.uptake, capacity - self.energy)
        uptake = np.where(self.ids != 0, np.minimum(qi, demand), 0)
        qi -= uptake
        self.energy += uptake
        if self.food is not None:
            self.food += np.minimum(uptake, self.rules.food_capacity - self.food)

    def harvest(self, position, bite):
        amount = min(int(self.food[position]), bite)
        self.food[position] -= amount
        return amount

    @property
    def birth_energy(self):
        if self.blueprints is None:
            return self.rules.birth_energy
        return self.blueprints.birth_energy("tree", self.rules.birth_energy)

    def _spawn(self, y, x):
        tree_id = self.allocate_id()
        self.ids[y, x] = tree_id
        self.energy[y, x] = self.birth_energy
        if self.food is not None:
            self.food[y, x] = 0
        if self.capacities is not None:
            self.capacities[y, x] = min(MAX_INT64, self.rules.capacity + 4 * self.blueprints.resilient("tree"))
        self.wait[y, x] = self.rules.cooldown
        self.rich_ticks[y, x] = 0
        return tree_id

    def eat(self, position, bite):
        amount = min(int(self.energy[position]), bite)
        self.energy[position] -= amount
        if self.energy[position] or not self.ids[position]:
            return amount, None
        tree_id = int(self.ids[position])
        self.ids[position] = self.age[position] = self.wait[position] = 0
        if self.food is not None:
            self.food[position] = 0
        return amount, {"type": "tree_fall", "id": tree_id, "kind": "tree", "cause": "eaten"}

    def tick(self, qi, terrain, rng):
        rules = self.rules
        birth_energy = self.birth_energy
        live = self.ids != 0
        self.age[live] += 1
        self.wait[self.wait > 0] -= 1
        metabolism = np.minimum(self.energy, rules.metabolism)
        self.energy -= metabolism
        qi += metabolism
        starved = live & (self.energy == 0)
        old = live & (self.age >= rules.lifespan)
        events = [
            {"type": "death", "id": int(self.ids[y, x]),
             "cause": "starvation" if starved[y, x] else "old_age"}
            for y, x in self._ordered_cells(starved | old)
        ]
        self._remove(qi, starved | old)
        self.grow(qi)
        if rules.birth_threshold is not None:
            ready = (self.ids != 0) & (self.wait == 0) & (self.energy >= rules.birth_threshold)
            if self.blueprints is not None:
                ready &= self.energy > birth_energy
            height, width = qi.shape
            for y, x in self._ordered_cells(ready):
                for row, col in ((y - 1, x), (y, x - 1), (y, x + 1), (y + 1, x)):
                    if 0 <= row < height and 0 <= col < width and terrain[row, col] != 1 and not self.ids[row, col]:
                        self.energy[y, x] -= birth_energy
                        self.wait[y, x] = rules.cooldown
                        tree_id = self._spawn(row, col)
                        events.append({"type": "birth", "id": tree_id, "kind": "tree",
                                       "parent_id": int(self.ids[y, x])})
                        break
        if rules.qi_birth_per_million:
            rich = (terrain != 1) & (self.ids == 0) & (qi > rules.qi_birth_threshold)
            self.rich_ticks[~rich] = 0
            self.rich_ticks[rich & (self.rich_ticks < rules.qi_birth_dwell)] += 1
            eligible = (self.rich_ticks >= rules.qi_birth_dwell) & (qi >= birth_energy)
            for y, x in np.argwhere(eligible):
                if rng.integers(1_000_000) < rules.qi_birth_per_million:
                    qi[y, x] -= birth_energy
                    tree_id = self._spawn(y, x)
                    events.append({"type": "qi_born", "id": tree_id, "kind": "tree",
                                   "x": int(x), "y": int(y)})
        return events

    def _ordered_cells(self, mask):
        return sorted(np.argwhere(mask), key=lambda cell: self.ids[tuple(cell)])

    def entities(self):
        records = []
        for y, x in self._ordered_cells(self.ids != 0):
            energy = int(self.energy[y, x])
            capacity = self.rules.capacity if self.capacities is None else int(self.capacities[y, x])
            records.append({
                "id": int(self.ids[y, x]), "kind": "tree", "x": int(x), "y": int(y),
                "energy": energy, "state": "mature" if energy == capacity else "grow",
            })
            if self.food is not None:
                records[-1]["food"] = int(self.food[y, x])
        return records
