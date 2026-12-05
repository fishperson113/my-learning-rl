"""Dead biomass occupies a cell, outside the living population and its qi ledger."""
from collections import defaultdict
from dataclasses import dataclass

import numpy as np


KINDS = {"tree": "wood", "herbivore": "meat", "predator": "meat",
         "mortal": "body", "cultivator": "body"}


@dataclass(slots=True)
class Remnant:
    id: int
    source: str
    kind: str
    y: int
    x: int
    energy: int
    food: int
    forage: int = 0
    age: int = 0
    decay_age: int = 0


class Remains:
    def __init__(self, shape):
        self.piles = {}
        self.at = defaultdict(list)
        self.meat = np.zeros(shape, dtype=np.int64)
        self.forage = np.zeros(shape, dtype=np.int64)
        self.humus = np.zeros(shape, dtype=np.int64)
        self.next_id = 1

    @property
    def total_energy(self):
        return sum(p.energy for p in self.piles.values())

    def deposit(self, source, y, x, energy, food, *, forage=0):
        kind = KINDS[source]
        p = Remnant(self.next_id, source, kind, int(y), int(x), int(energy),
                    int(food + forage), int(forage))
        self.next_id += 1
        self.piles[p.id] = p
        self.at[kind, y, x].append(p)
        if kind == "meat":
            self.meat[y, x] += p.food
        self.forage[y, x] += p.forage

    def available(self, kind, y, x):
        if kind == "meat":
            return int(self.meat[y, x])
        if kind == "forage":
            return int(self.forage[y, x])
        return sum(p.food for p in self.at.get((kind, y, x), ()))

    def take(self, kind, y, x, limit):
        food = energy = 0
        resource = "wood" if kind == "forage" else kind
        for p in self.at.get((resource, y, x), ()):
            bite = min(p.forage if kind == "forage" else p.food, limit - food)
            if bite > 0:
                share = p.energy * bite // p.food
                greens = min(bite, p.forage)
                self.forage[y, x] -= greens
                p.forage -= greens
                p.food -= bite
                p.energy -= share
                food += bite
                energy += share
            if food >= limit:
                break
        if kind == "meat":
            self.meat[y, x] -= food
        return food, energy

    def advance(self, qi, weather=None):
        for key, p in list(self.piles.items()):
            p.age += 1
            if weather and weather.soil_temperature < 2 and p.age % 3:
                continue
            p.decay_age += 1
            lifetime = 32 if p.kind == "wood" else 20
            if p.decay_age < 6 or (p.decay_age % 2 and p.decay_age < lifetime):
                continue
            # Split the remaining material over the remaining decomposition steps.
            steps = 1 + (lifetime - p.decay_age) // 2
            released = (p.energy + steps - 1) // steps
            compost = (p.food + steps - 1) // steps
            greens = min(p.forage, compost)
            self.forage[p.y, p.x] -= greens
            p.forage -= greens
            qi[p.y, p.x] += released
            p.energy -= released
            p.food -= compost
            if p.kind == "meat":
                self.meat[p.y, p.x] -= compost
            self.humus[p.y, p.x] = self.humus[p.y, p.x] + compost
            if p.decay_age == lifetime:
                cell = p.kind, p.y, p.x
                self.at[cell].remove(p)
                if not self.at[cell]:
                    del self.at[cell]
                del self.piles[key]

    def records(self):
        return [dict(id=p.id, source=p.source, kind=p.kind, x=p.x, y=p.y,
                     age=p.age, energy=p.energy, food=p.food, forage=p.forage,
                     stage="fresh" if p.decay_age < 6 and p.food else "decaying")
                for p in self.piles.values()]
