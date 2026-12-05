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
    lifespan: int | None = 100
    birth_threshold: int | None = None
    birth_energy: int = 1
    cooldown: int = 10
    qi_birth_threshold: int = 100
    qi_birth_dwell: int = 10
    qi_birth_per_million: int = 0
    food_capacity: int = 0
    soil_fertility: tuple[tuple[int, ...], ...] | None = None

    def __post_init__(self):
        if any(type(value) is not int or not 0 < value < 2**63
               for value in (self.uptake, self.capacity)):
            raise ValueError("Tree uptake and capacity must be positive int64 values")
        placements = tuple(tuple(entry) for entry in self.initial)
        for entry in placements:
            if len(entry) != 3 or any(type(value) is not int for value in entry):
                raise ValueError("Tree placement must be (x, y, energy)")
        object.__setattr__(self, "initial", placements)
        if self.lifespan is not None and (type(self.lifespan) is not int or not 0 < self.lifespan < 2**63):
            raise ValueError("Tree lifespan must be a positive integer or None")
        for name in ("metabolism", "birth_energy", "cooldown",
                     "qi_birth_threshold", "qi_birth_dwell", "qi_birth_per_million", "food_capacity"):
            value = getattr(self, name)
            if type(value) is not int or not 0 <= value < 2**63:
                raise ValueError(f"Invalid tree rule: {name}")
        if min(self.metabolism, self.birth_energy, self.qi_birth_dwell) == 0:
            raise ValueError("Metabolism, birth energy and dwell must be positive")
        if self.birth_energy > self.capacity or self.qi_birth_per_million > 1_000_000:
            raise ValueError("Invalid birth energy or probability")
        if self.birth_threshold is not None and (
            type(self.birth_threshold) is not int
            or not self.birth_energy < self.birth_threshold <= self.capacity
        ):
            raise ValueError("Birth threshold must exceed birth energy and fit capacity")


class Trees:
    WILT = 6
    WITHER = 14
    DROUGHT_DEATH = 24

    blueprints = None
    blocked = None
    capacities = None
    remains = None

    def __init__(self, qi, terrain, rules, allocate_id):
        self.rules = rules
        self.ids = np.zeros_like(qi)
        self.energy = np.zeros_like(qi)
        self.age = np.zeros_like(qi)
        self.wait = np.zeros_like(qi)
        self.rich_ticks = np.zeros_like(qi)
        self.buds = np.zeros_like(qi)
        self.bud_debt = np.zeros_like(qi)
        self.food = np.zeros_like(qi) if rules.food_capacity else None
        self.soil = None
        if rules.soil_fertility is not None:
            fertility = np.asarray(rules.soil_fertility)
            if (fertility.shape != qi.shape or not np.issubdtype(fertility.dtype, np.integer)
                    or np.any(fertility < 0) or np.any(fertility > 32)):
                raise ValueError("Soil fertility requires one integer between 0 and 32 per tile")
            self.soil_capacity = fertility.astype(np.int64)
            self.soil = self.soil_capacity.copy()
            self.subsoil = self.soil * 16
            self.wood = np.zeros_like(qi)
            self.missed_upkeep = np.zeros_like(qi)
            self.drought = np.zeros_like(qi)
            self.last_close_browse = np.full_like(qi, -9)
            self.rest_until = np.zeros_like(qi)
            self.soil_turn = 0
            y_grid, x_grid = np.indices(qi.shape)
            self.weather_phase = (y_grid + 3 * x_grid) % 4
        height, width = qi.shape
        self.allocate_id = allocate_id
        for x, y, amount in sorted(rules.initial, key=lambda p: (p[1], p[0])):
            if not (0 <= x < width and 0 <= y < height and 0 < amount <= rules.capacity):
                raise ValueError("Invalid initial tree position or energy")
            if terrain[y, x] == 1 or self.ids[y, x] or qi[y, x] < amount:
                raise ValueError("Initial tree requires vacant dry terrain and sufficient qi")
            self.ids[y, x] = allocate_id()
            self.energy[y, x] = amount
            if self.soil is not None:
                self.wood[y, x] = 4
            if self.food is not None:
                self.food[y, x] = min(amount, rules.food_capacity)
            qi[y, x] -= amount

    def _remove(self, qi, mask):
        if self.remains is None:
            qi[mask] += self.energy[mask]
        else:
            for y, x in np.argwhere(mask):
                self._leave_wood(y, x)
        self.buds[mask] = self.bud_debt[mask] = 0
        self.ids[mask] = 0
        self.energy[mask] = 0
        self.age[mask] = 0
        self.wait[mask] = 0
        if self.soil is not None:
            self.missed_upkeep[mask] = 0
            self.drought[mask] = 0
        if self.food is not None:
            self.food[mask] = 0

    def _leave_wood(self, y, x):
        # Even a completely grazed tree leaves roots and inedible wood.
        if self.soil is None:
            wood = 1 + min(12, int(self.age[y, x]) // 6)
        else:
            wood = int(self.wood[y, x])
            self.wood[y, x] = 0
        forage = 0 if self.food is None else int(self.food[y, x])
        self.remains.deposit("tree", y, x, self.energy[y, x], wood, forage=forage + int(self.buds[y, x]))

    def flood(self, qi, terrain):
        flooded = (terrain == 1) & (self.ids != 0)
        events = [
            {"type": "tree_fall", "id": int(tree_id), "kind": "tree", "cause": "flood"}
            for tree_id in sorted(self.ids[flooded])
        ]
        self._remove(qi, flooded)
        return events

    def winter_shelter(self, cell):
        tree = int(self.ids[cell])
        if not tree:
            return False
        if not getattr(self, "weather", None):
            return True
        if self.soil is not None and (self.drought[cell] >= self.WITHER or
                (hasattr(self, "scorch_until") and self.scorch_until[cell] > self.soil_turn)):
            return False
        return self.weather.leaf_fraction > .35 or tree % 5 == 3

    def grow(self, qi):
        capacity = self.rules.capacity if self.capacities is None else self.capacities
        demand = np.minimum(self.rules.uptake, capacity - self.energy)
        uptake = np.where(self.ids != 0, np.minimum(qi, demand), 0)
        qi -= uptake
        self.energy += uptake
        if self.soil is not None:
            if self.food is not None:
                leaves = np.minimum(self.soil, np.minimum(uptake, self.rules.food_capacity - self.food))
                if getattr(self, "weather", None):
                    limit = (self.weather.wet > 0).astype(int) + int(self.weather.daylight > .3)
                    if self.weather.temperature <= 0 or self.weather.temperature >= 38:
                        limit = 0
                    np.minimum(leaves, limit, out=leaves)
                    # Bamboo is the evergreen member of the five valley tree variants.
                    deciduous = (self.ids != 0) & (self.ids % 5 != 3)
                    cap = round(self.rules.food_capacity*self.weather.leaf_fraction)
                    if self.weather.season == "autumn":
                        stored = np.where(deciduous, np.minimum(self.food, 3 - self.buds), 0)
                        self.food -= stored
                        self.buds += stored
                    elif self.weather.season == "spring" and cap and self.weather.temperature > 0:
                        opened = np.minimum(self.buds, np.maximum(0, cap - self.food))
                        self.buds -= opened
                        self.food += opened
                        # Bitten shoots must regrow before new leaves can unfold.
                        waiting = self.bud_debt > 0
                        leaves[waiting] = 0
                        self.bud_debt[waiting] -= int(self.weather.daylight > .3)
                    fallen = np.where(deciduous, np.maximum(0,self.food-cap), 0)
                    self.food -= fallen
                    if self.remains is not None:
                        self.remains.humus += fallen
                    else:
                        self.subsoil += fallen
                    leaves[deciduous] = np.minimum(leaves[deciduous],np.maximum(0,cap-self.food[deciduous]))
                leaves[(self.rest_until > self.soil_turn) | (self.drought >= self.WILT)] = 0
                self.food += leaves
                self.soil -= leaves
            return
        leaf_cap = self.rules.food_capacity
        if self.food is not None:
            if getattr(self, "weather", None):
                leaf_cap = np.where(self.ids % 5 == 3, leaf_cap, round(leaf_cap * self.weather.leaf_fraction))
                fallen = np.maximum(0, self.food - leaf_cap)
                self.food -= fallen
                if self.remains is not None:
                    self.remains.humus += fallen
            if not getattr(self, "weather", None) or 0 < self.weather.temperature < 38:
                self.food += np.minimum(uptake, leaf_cap - self.food)
        if self.remains is not None:
            rooted = (self.ids != 0) & (self.remains.humus > 0)
            extra = rooted & (self.energy < capacity) & (qi > 0)
            qi[extra] -= 1
            self.energy[extra] += 1
            used = extra
            if self.food is not None:
                regrow = rooted & (self.food < leaf_cap)
                if getattr(self,"weather",None) and not 0 < self.weather.temperature < 38:
                    regrow.fill(False)
                self.food[regrow] += 1
                used = extra | regrow
            self.remains.humus[used] -= 1

    def _cycle_soil(self, terrain):
        dry = terrain != 1
        if self.remains is not None:
            # Decomposition moves one organic unit into accessible soil, once.
            rot = dry & (self.remains.humus > 0) & (self.soil < 32)
            if getattr(self, "weather", None) and self.weather.soil_temperature < 2:
                rot &= (self.soil_turn + self.weather_phase) % 4 == 0
            self.remains.humus[rot] -= 1
            self.soil[rot] += 1
        exposed = self.weather_phase == self.soil_turn % 4
        if getattr(self, "weather", None):
            exposed |= self.weather.rain
        weather = (dry & exposed
                   & (self.subsoil > 0) & (self.soil < self.soil_capacity))
        self.subsoil[weather] -= 1
        self.soil[weather] += 1
        self.soil_turn += 1

    def harvest(self, position, bite):
        amount = min(int(self.food[position]), bite)
        self.food[position] -= amount
        return amount

    def deer_forage(self):
        if getattr(self, "weather", None) and self.weather.season == "winter" and self.food is not None:
            return self.food + self.buds
        return self.food

    def browse_buds(self, pos, limit):
        if not getattr(self, "weather", None) or self.weather.season != "winter":
            return 0
        amount = min(limit, int(self.buds[pos]))
        self.buds[pos] -= amount
        self.bud_debt[pos] += 4 * amount
        return amount

    def browse(self, position, bite):
        amount = self.harvest(position, bite)
        if self.soil is not None and amount and self.food[position] <= 1:
            # Stripping fresh replacement shoots can set back the next leaf flush.
            if 0 < self.soil_turn - self.last_close_browse[position] <= 8:
                self.rest_until[position] = self.soil_turn + 12
            self.last_close_browse[position] = self.soil_turn
        return amount

    def scorch(self, x, y, strength):
        """A grounded bolt scorches edible foliage, leaving minerals at its roots."""
        if self.soil is None or self.food is None or strength <= 0:
            return []
        events = []
        for row, col in ((y, x), (y-1, x), (y+1, x), (y, x-1), (y, x+1)):
            if not (0 <= row < self.ids.shape[0] and 0 <= col < self.ids.shape[1]):
                continue
            cell = row, col
            if not self.ids[cell] or not self.food[cell]:
                continue
            loss = self.harvest(cell, max(1, strength // (2 if cell == (y, x) else 4)))
            ash = min(loss // 2, max(0, 32 - int(self.soil[cell])))
            self.soil[cell] += ash
            if not hasattr(self, "scorch_until"):
                self.scorch_until = np.zeros_like(self.ids)
            self.scorch_until[cell] = self.soil_turn + loss
            self.rest_until[cell] = max(self.rest_until[cell], self.soil_turn + loss)
            events.append(dict(type="canopy_scorched", x=col, y=row, id=int(self.ids[cell]),
                               lost_food=loss, ash=ash))
        return events

    @property
    def birth_energy(self):
        if self.blueprints is None:
            return self.rules.birth_energy
        return self.blueprints.birth_energy("tree", self.rules.birth_energy)

    def _spawn(self, y, x):
        tree_id = self.allocate_id()
        self.ids[y, x] = tree_id
        self.energy[y, x] = self.birth_energy
        if self.soil is not None:
            self.missed_upkeep[y, x] = 0
            self.drought[y, x] = 0
            self.last_close_browse[y, x] = -9
            self.rest_until[y, x] = 0
            if hasattr(self, "scorch_until"):
                self.scorch_until[y, x] = 0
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
        if self.remains is not None:
            self._leave_wood(*position)
        self.buds[position] = self.bud_debt[position] = 0
        self.ids[position] = self.age[position] = self.wait[position] = 0
        if self.food is not None:
            self.food[position] = 0
        return amount, {"type": "tree_fall", "id": tree_id, "kind": "tree", "cause": "eaten"}

    def tick(self, qi, terrain, rng):
        rules = self.rules
        birth_energy = self.birth_energy
        live = self.ids != 0
        if self.soil is not None:
            self._cycle_soil(terrain)
            # Sample before roots release their own metabolic qi back into the tile.
            dry = live & (qi == 0)
            self.drought[dry] += 1
            moist = live & ~dry
            self.drought[moist] = np.maximum(0, self.drought[moist] - 2)
        self.age[live] += 1
        self.wait[self.wait > 0] -= 1
        metabolism = np.minimum(self.energy, rules.metabolism)
        self.energy -= metabolism
        qi += metabolism
        starved = live & (self.energy == 0)
        dying = starved if rules.lifespan is None else starved | (live & (self.age >= rules.lifespan))
        if self.soil is not None:
            # Roots need a small mineral ration even when ambient qi is plentiful.
            due = live & ((self.age + self.ids) % 32 == 0)
            fed = due & (self.soil > 0)
            self.missed_upkeep[due & ~fed] += 1
            self.missed_upkeep[fed] = 0
            self.soil[fed] -= 1
            dying = dying | (live & ((self.missed_upkeep >= 4) | (self.drought >= self.DROUGHT_DEATH)))
        events = [
            {"type": "death", "id": int(self.ids[y, x]),
             "cause": ("qi_drought" if self.soil is not None and self.drought[y, x] >= self.DROUGHT_DEATH
                       else "starvation" if starved[y, x] else "poor_soil"
                       if self.soil is not None and self.missed_upkeep[y, x] >= 4 else "old_age")}
            for y, x in self._ordered_cells(dying)
        ]
        self._remove(qi, dying)
        self.grow(qi)
        if rules.birth_threshold is not None:
            ready = (self.ids != 0) & (self.wait == 0) & (self.energy >= rules.birth_threshold)
            if self.blueprints is not None:
                ready &= self.energy > birth_energy
            if self.soil is not None:
                ready &= (self.age >= 40) & (self.drought < self.WILT)
                ready &= self.rest_until <= self.soil_turn
                if self.food is not None:
                    ready &= self.food >= 3
            if getattr(self, "weather", None) and (self.weather.soil_temperature < 3 or self.weather.season == "winter"):
                ready.fill(False)
            height, width = qi.shape
            for y, x in self._ordered_cells(ready):
                neighbors = ((y - 1, x), (y, x - 1), (y, x + 1), (y + 1, x))
                if self.soil is not None:
                    candidates = []
                    for row, col in neighbors:
                        if not (0 <= row < height and 0 <= col < width):
                            continue
                        if ((self.blocked is not None and self.blocked[row,col]) or self.ids[row, col] or terrain[row, col] == 1 or self.soil[row, col] < 5
                                or qi[row, col] < rules.qi_birth_threshold):
                            continue
                        canopy = self.ids[max(0,row-1):row+2, max(0,col-1):col+2]
                        if np.count_nonzero(canopy) < 5:
                            candidates.append((row, col))
                    neighbors = sorted(candidates, key=lambda p: (self.soil[p], qi[p]), reverse=True)
                    if not neighbors:
                        continue
                    self.soil[neighbors[0]] -= 5
                    self.wood[neighbors[0]] = 5
                    if self.food is not None:
                        self.food[y, x] -= 3
                for row, col in neighbors:
                    if 0 <= row < height and 0 <= col < width and terrain[row, col] != 1 and not self.ids[row, col] and (self.blocked is None or not self.blocked[row,col]):
                        self.energy[y, x] -= birth_energy
                        self.wait[y, x] = rules.cooldown
                        tree_id = self._spawn(row, col)
                        events.append({"type": "birth", "id": tree_id, "kind": "tree",
                                       "parent_id": int(self.ids[y, x])})
                        break
        if self.soil is None and rules.qi_birth_per_million and not (getattr(self,"weather",None) and (self.weather.season == "winter" or self.weather.soil_temperature < 3)):
            rich = (terrain != 1) & (self.ids == 0) & (qi > rules.qi_birth_threshold)
            if self.blocked is not None:
                rich &= ~self.blocked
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
            if getattr(self, "weather", None):
                records[-1]["tree_variant"] = int(self.ids[y,x]) % 5
                if int(self.ids[y,x]) % 5 != 3:
                    records[-1]["leaf_fraction"] = round(self.weather.leaf_fraction / (1 + int(self.bud_debt[y,x]) / 4),3)
                    records[-1].update(buds=int(self.buds[y,x]), bud_debt=int(self.bud_debt[y,x]))
            if self.food is not None:
                records[-1]["food"] = int(self.food[y, x])
            if self.soil is not None and self.rest_until[y, x] > self.soil_turn:
                records[-1]["state"] = "browsed"
                records[-1]["browse_recovery_ticks"] = int(self.rest_until[y, x] - self.soil_turn)
            if self.soil is not None and self.drought[y, x] >= self.WILT:
                records[-1]["state"] = "withered" if self.drought[y, x] >= self.WITHER else "wilting"
            if hasattr(self, "scorch_until") and self.scorch_until[y, x] > self.soil_turn:
                records[-1]["state"] = "scorched"
                records[-1].pop("browse_recovery_ticks", None)
        return records
