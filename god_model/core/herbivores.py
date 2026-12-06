"""Dry-land food search for herbivores."""

from collections import defaultdict, deque
from dataclasses import dataclass, field

import random

import numpy as np

from .animal_tactics import escape_step
from .combat import CombatStats
from .entity_table import EntityTable
from .utility import Choice, nearby_paths


def next_food_step(terrain, tree_energy, start, relief=None):
    """Return the first step toward the nearest reachable tree, in (row, column)."""
    rows, columns = terrain.shape
    if terrain[start] == 1 or tree_energy[start] > 0 or not tree_energy.any():
        return start

    queue = deque([(start, start)])
    seen = {start}
    while queue:
        (row, column), first_step = queue.popleft()
        for cell in ((row - 1, column), (row, column - 1), (row, column + 1), (row + 1, column)):
            y, x = cell
            if not (0 <= y < rows and 0 <= x < columns) or cell in seen or terrain[cell] == 1:
                continue
            if relief and relief.blocked((row, column), cell):
                continue
            seen.add(cell)
            step = cell if (row, column) == start else first_step
            if tree_energy[cell] > 0:
                return step
            queue.append((cell, step))
    return start


def _escape_step(terrain, start, threats, relief=None):
    y, x = start
    distances = [abs(y - row) + abs(x - col) for row, col in threats]
    nearest = min(distances, default=2)
    if nearest > 1:
        return start
    height, width = terrain.shape
    best, best_distance = start, nearest
    for row, col in ((y - 1, x), (y, x - 1), (y, x + 1), (y + 1, x)):
        if 0 <= row < height and 0 <= col < width and terrain[row, col] != 1:
            if relief and relief.blocked(start, (row, col)):
                continue
            distance = min(abs(row - r) + abs(col - c) for r, c in threats)
            if distance > best_distance:
                best, best_distance = (row, col), distance
    return best


@dataclass(frozen=True)
class HerbivoreRules:
    initial: tuple[tuple[int, int, int], ...]
    bite: int = 3
    metabolism: int = 1
    lifespan: int = 100
    adulthood: int = 5
    birth_threshold: int = 16
    birth_energy: int = 4
    cooldown: int = 10
    max_hp: int = 10
    attack: int = 2
    defense: int = 1
    qi_birth_threshold: int = 150
    qi_birth_dwell: int = 10
    qi_birth_per_million: int = 0

    explore_when_alone: bool = field(default=False, kw_only=True)
    herding: bool = field(default=False, kw_only=True)
    goap_enabled: bool = field(default=False, kw_only=True)
    food_limited: bool = field(default=False, kw_only=True)

    def __post_init__(self):
        if type(self.explore_when_alone) is not bool:
            raise ValueError("explore_when_alone must be a boolean")
        if type(self.food_limited) is not bool:
            raise ValueError("food_limited must be a boolean")
        if type(self.goap_enabled) is not bool:
            raise ValueError("goap_enabled must be a boolean")
        if type(self.herding) is not bool:
            raise ValueError("herding must be a boolean")
        placements = tuple(tuple(entry) for entry in self.initial)
        if any(len(entry) != 3 or any(type(value) is not int for value in entry)
               for entry in placements):
            raise ValueError("Herbivore placement must be (x, y, energy)")
        object.__setattr__(self, "initial", placements)
        for name in ("bite", "metabolism", "lifespan", "adulthood",
                     "birth_threshold", "birth_energy", "cooldown", "max_hp"):
            value = getattr(self, name)
            if type(value) is not int or not 0 < value < 2**63:
                raise ValueError(f"Invalid herbivore rule: {name}")
        if self.birth_energy % 2 or self.birth_threshold <= self.birth_energy // 2:
            raise ValueError("Birth energy must split evenly and leave both parents alive")
        CombatStats(self.max_hp, self.max_hp, self.attack, self.defense)
        if any(type(value) is not int for value in (
            self.qi_birth_threshold, self.qi_birth_dwell, self.qi_birth_per_million
        )) or not (0 <= self.qi_birth_threshold < 2**63
                   and 1 <= self.qi_birth_dwell < 2**63
                   and 0 <= self.qi_birth_per_million <= 1_000_000):
            raise ValueError("Invalid spontaneous birth parameters")


@dataclass
class Herbivore:
    x: int
    y: int
    energy: int
    combat: CombatStats
    age: int = 0
    wait: int = 0
    state: str = "idle"


class Herbivores:
    relief = None
    trace_browsing = False
    remains = None
    scavenged_food = "forage"
    food_search_radius = 5
    digestion_interval = 1
    mana_grace_ticks = 20
    kind = "herbivore"
    feed_state = "eat"
    blueprints = None

    def __init__(self, qi, terrain, rules, allocate_id):
        self.rules = rules
        self.allocate_id = allocate_id
        self.population = EntityTable()
        self.tissue = {}
        self.last_herd_positions = {}
        self.rich_ticks = np.zeros_like(qi) if rules.qi_birth_per_million else None
        height, width = terrain.shape
        for x, y, amount in sorted(rules.initial, key=lambda entry: (entry[1], entry[0])):
            if not (0 <= x < width and 0 <= y < height and 0 < amount <= int(qi[y, x])):
                raise ValueError("Invalid initial herbivore position or energy")
            if terrain[y, x] == 1:
                raise ValueError("Herbivores must start on dry terrain")
            qi[y, x] -= amount
            self.population[allocate_id()] = self._new_animal(x, y, amount)

    def _new_animal(self, x, y, energy):
        rules = self.rules
        stats = CombatStats.from_profile(self.kind, rules.max_hp, rules.attack, rules.defense,
                                         resilient=self.blueprints is not None and self.blueprints.resilient(self.kind))
        return Herbivore(x, y, energy, stats)

    def establish_founders(self, trees):
        for key, animal in self.population.items():
            animal.age = self.rules.adulthood
            if self.scavenged_food == "forage" and trees.food is not None:
                amount = trees.harvest((animal.y, animal.x), animal.combat.max_hp)
                animal.satiety = amount // 3
                self.tissue[key] = amount - animal.satiety

    @property
    def birth_energy(self):
        if self.blueprints is None:
            return self.rules.birth_energy
        return self.blueprints.birth_energy(self.kind, self.rules.birth_energy)

    def create(self, y, x):
        key = self.allocate_id()
        self.population[key] = self._new_animal(x, y, self.birth_energy)
        return key

    def _death(self, entity_id, qi, cause):
        animal = self.population[entity_id]
        food = (animal.satiety + self.tissue.pop(entity_id, 0)
                if self.rules.food_limited else animal.combat.max_hp)
        if self.remains is None:
            qi[animal.y, animal.x] += animal.energy
        else:
            self.remains.deposit(self.kind, animal.y, animal.x, animal.energy, food)
        self.population.remove(entity_id)
        return {"type": "death", "id": entity_id, "cause": cause}

    def flood(self, qi, terrain):
        flooded = [key for key, animal in self.population.items() if terrain[animal.y, animal.x] == 1
                   and not (self.weather and self.weather.ice[animal.y,animal.x])]
        return [self._death(key, qi, "landslide") for key in flooded]

    weather = None
    canopy_ids = None
    trees = None

    def _ready(self, animal):
        return (animal.age >= self.rules.adulthood and animal.wait == 0
                and animal.energy >= self.rules.birth_threshold
                and (not self.rules.food_limited or animal.satiety >= self.breeding_food)
                and (self.blueprints is None or animal.energy > self.birth_energy // 2))

    def _food_grid(self, qi, food):
        if self.rules.food_limited:
            return food.deer_forage() if food.food is not None else np.zeros_like(qi)
        return food.energy

    @property
    def breeding_food(self):
        return 2 * self.rules.bite

    def _meal(self, key, animal, amount):
        # Only ingested biomass can become tissue. The rest is available for upkeep.
        growth = min(amount // 3, animal.combat.max_hp - self.tissue.get(key, 0))
        if growth:
            self.tissue[key] = self.tissue.get(key, 0) + growth
        animal.satiety += amount - growth
        if amount >= 2 and animal.combat.hp < animal.combat.max_hp:
            animal.satiety -= 1
            animal.combat.hp += 1

    def _feed(self, qi, key, animal, food, food_grid):
        if self.rules.food_limited:
            pos = animal.y, animal.x
            leaves = food.browse(pos, self.rules.bite)
            buds = food.browse_buds(pos, self.rules.bite - leaves)
            amount = leaves + buds
            self._meal(key, animal, amount)
            if amount and qi[pos] and animal.energy < self.rules.birth_threshold + self.birth_energy:
                qi[pos] -= 1
                animal.energy += 1
            animal.state = self.feed_state
            if buds:
                return [dict(type="bud_bite", id=key, tree_id=int(food.ids[pos]), x=animal.x, y=animal.y,
                             amount=buds, leaves=leaves)]
            if self.trace_browsing and amount:
                return [{"type": "leaf_bite", "id": key, "x": animal.x, "y": animal.y,
                         "amount": amount}]
            return []
        amount, event = food.eat((animal.y, animal.x), self.rules.bite)
        animal.energy += amount
        animal.state = self.feed_state
        return [event] if event is not None else []

    def upkeep(self, qi):
        events = []
        rules = self.rules
        for key, animal in list(self.population.items()):
            animal.age += 1
            animal.wait = max(0, animal.wait - 1)
            animal.state = "idle"
            # A meat meal supports a wolf across several movement or combat turns.
            ration = 0 if rules.food_limited and animal.age % self.digestion_interval else rules.metabolism
            cold_cost = 0
            if (rules.food_limited and self.kind == "herbivore" and self.weather
                    and self.weather.temperature < 0 and not (self.trees.winter_shelter((animal.y,animal.x)) if self.trees else self.canopy_ids[animal.y,animal.x])):
                interval = 3 if animal.age < rules.adulthood or self.weather.snowpack >= 6 else 6
                cold_cost = int((animal.age + key) % interval == 0)
            ration += cold_cost
            digested = min(animal.satiety, ration)
            animal.satiety -= digested
            spent = 0 if rules.food_limited else min(animal.energy, ration - digested)
            if rules.food_limited and digested < ration:
                animal.combat.hp = max(0, animal.combat.hp - min(1 + cold_cost, ration - digested))
            animal.energy -= spent
            qi[animal.y, animal.x] += spent
            starved = not animal.combat.alive if rules.food_limited else not animal.energy and not animal.satiety
            if starved or animal.age >= rules.lifespan:
                events.append(self._death(key, qi, "starvation" if starved else "old_age"))
        return events

    def _breed(self, key, partner_id, birth_energy):
        for parent_id in (key, partner_id):
            parent = self.population[parent_id]
            parent.energy -= birth_energy // 2
            if self.rules.food_limited:
                parent.satiety -= self.rules.bite
            parent.wait = self.rules.cooldown
        first_id = min(key, partner_id)
        first = self.population[first_id]
        new_id = self.allocate_id()
        self.population[new_id] = self._new_animal(first.x, first.y, birth_energy)
        if self.rules.food_limited:
            self.population[new_id].satiety = self.rules.bite
        return {"type": "birth", "id": new_id, "kind": self.kind, "parent_id": first_id}

    def _legacy_turns(self, qi, terrain, food, threats, existing, acted, birth_energy):
        events = []
        food_grid = self._food_grid(qi, food) if existing else None
        for key in existing:
            animal = self.population[key]
            pos = animal.y, animal.x
            ready = self._ready(animal)
            partner_id = next((other_id for other_id, other in self.population.items()
                               if other_id not in acted and self._ready(other)
                               and abs(other.x - animal.x) + abs(other.y - animal.y) == 1), None) if ready else None
            destination = next_food_step(terrain, food_grid, pos, self.relief)
            escape = _escape_step(terrain, pos, threats, self.relief)
            utilities = {
                "flee": 4 if escape != pos else 0,
                "eat": int(food_grid[pos] > 0) * (1 if ready else 3),
                "breed": 2 if partner_id is not None else 0,
                "move": int(destination != pos),
                "idle": 0,
            }
            action = max(utilities, key=utilities.get) if any(utilities.values()) else "idle"
            if action == "flee":
                animal.y, animal.x = escape
                animal.state = "flee"
            elif action == "eat":
                events.extend(self._feed(qi, key, animal, food, food_grid))
            elif action == "move":
                animal.y, animal.x = destination
                animal.state = "move"
            elif action == "breed":
                events.append(self._breed(key, partner_id, birth_energy))
        return events

    def _utility_food(self, food):
        if self.rules.food_limited:
            return food.deer_forage()
        return food.energy

    def _utility_food_choices(self, paths, animal, food_view, hunger, traits, key=None):
        # Autumn forage can fill one additional meal of reserve, taken from the plant.
        storing = self.weather is not None and self.weather.season == "autumn" and self.rules.food_limited
        if food_view is None or (self.rules.food_limited and animal.satiety >= (4 + int(storing)) * self.rules.bite):
            return
        for cell, (distance, step) in paths.items():
            available = int(food_view[cell])
            travel = animal.satiety + animal.combat.hp if self.rules.food_limited else animal.energy
            if not available or (distance and travel <= distance * self.rules.metabolism):
                continue
            bite = self.rules.bite
            visible = min(available, 3 * bite)
            abundance = visible / (visible + bite)
            score = 0.19 + 0.36 * hunger + 0.38 * abundance - 0.07 * distance + .10 * storing
            yield Choice("eat" if distance == 0 else "move", score, step=step if distance else None)

    def _utility_feed(self, qi, key, animal, food, choice):
        return self._feed(qi, key, animal, food, food.energy)

    def _flee_choices(self, paths, threats, boldness):
        origin = next(iter(paths))  # Breadth-first navigation starts at the animal.
        nearby = [cell for cell, (distance, _) in paths.items() if distance <= 2 and cell in threats
                  and (not self.relief or self.relief.raycast(origin, cell, cliffs_only=True) is None)]
        if not nearby:
            return
        distance = min(paths[cell][0] for cell in nearby)
        # Each retreat should increase the distance to the closest threat.
        for (y, x), (step_distance, _) in paths.items():
            if step_distance != 1:
                continue
            after = min(abs(y - row) + abs(x - col) for row, col in nearby)
            if after > distance:
                danger = (0.95, 0.90, 0.48)[distance]
                yield Choice("flee", danger + 0.10 * (1 - boldness), step=(y, x))

    def _herd_choices(self, by_position, terrain):
        """Share a local steering suggestion per occupied cell, using last turn's motion."""
        headings = defaultdict(lambda: [0, 0])
        positions = {}
        for cell, occupants in by_position.items():
            for key in occupants:
                y, x = self.last_herd_positions.get(key, cell)
                headings[cell][0] += cell[0] - y
                headings[cell][1] += cell[1] - x
                positions[key] = cell
        self.last_herd_positions = positions
        choices = {}
        height, width = terrain.shape
        for (y, x), occupants in by_position.items():
            pull_y = pull_x = nearby = 0
            for dy in range(-2, 3):
                for dx in range(abs(dy)-2, 3-abs(dy)):
                    cell = y+dy, x+dx
                    group = by_position.get(cell)
                    if group:
                        count = len(group)
                        nearby += count
                        pull_y += dy*count + headings[cell][0]
                        pull_x += dx*count + headings[cell][1]
            if nearby < 2:
                continue
            best = None
            for dy, dx in ((-1,0), (0,-1), (0,1), (1,0)):
                dest = y+dy, x+dx
                if not (0 <= dest[0] < height and 0 <= dest[1] < width) or terrain[dest] == 1:
                    continue
                if self.relief and self.relief.blocked((y,x), dest):
                    continue
                # Spread out from overloaded cells; otherwise move with or toward the local herd.
                room = len(occupants)-1-len(by_position.get(dest, ()))
                steer = (dy*pull_y + dx*pull_x)/nearby + max(-2, min(2, room))
                if steer > 0:
                    score = 0.17 + 0.07 * min(steer, 3)
                    if best is None or score > best.score:
                        best = Choice("herd", score, step=dest)
            if best is not None:
                choices[y,x] = best
        return choices

    def _utility_turns(self, qi, terrain, food, threats, existing, birth_energy, utility):
        self.footfalls = set()
        if not existing:
            return []
        food_view = self._utility_food(food)
        threats = set(threats)
        by_position = defaultdict(set)
        for key in existing:
            animal = self.population[key]
            by_position[animal.y, animal.x].add(key)

        previous_cells = self.last_herd_positions
        steering = self._herd_choices(by_position, terrain) if self.rules.herding else {}
        contacts = []
        pack_slots = {}
        reserve = max(self.rules.birth_threshold, 4 * self.rules.metabolism)
        events = []
        for key in existing:
            animal = self.population[key]
            pos = animal.y, animal.x
            first_steps = None
            if self.kind == "herbivore" and self.rules.herding:
                y, x = pos
                neighbors = [(y-1,x),(y,x-1),(y,x+1),(y+1,x)]
                if any(by_position.get(q) for q in neighbors):
                    prior = previous_cells.get(key, pos)
                    first_steps = sorted(neighbors, key=lambda q: (len(by_position.get(q, ())), q == prior))
            paths = nearby_paths(terrain, pos, self.food_search_radius if self.rules.food_limited else 5,
                                 self.relief, first_steps)
            traits = utility.traits(key)
            hunger = max(0.0, 1 - (animal.energy + animal.satiety) / reserve)
            if self.rules.food_limited:
                hunger = max(0.0, 1 - animal.satiety / (4 * self.rules.bite))
            choices = [Choice("idle", 0.13)]
            herd_step = steering.get(pos)
            if herd_step and hunger < 0.6 and len(by_position.get(herd_step.step, ())) < len(by_position[pos]):
                # Earlier movers reserve space. Animals sharing a cell can split
                # instead of sending the whole stack into the same empty neighbor.
                choices.append(herd_step)
            if threats:
                choices.extend(self._flee_choices(paths, threats, traits.boldness))
            choices.extend(self._utility_food_choices(paths, animal, food_view, hunger, traits, key))
            meal_capacity = self.rules.bite * (4 if self.rules.food_limited else 1)
            if self.remains is not None and animal.satiety < meal_capacity:
                for cell, (distance, step) in paths.items():
                    available = self.remains.available(self.scavenged_food, *cell)
                    travel = animal.satiety + (animal.combat.hp if self.rules.food_limited else animal.energy)
                    if available and travel > distance * self.rules.metabolism:
                        quality = min(available, self.rules.bite) / self.rules.bite
                        score = 0.33 + 0.42 * hunger + 0.16 * quality - 0.07 * distance
                        choices.append(Choice("scavenge", score, step=step if distance else None))
            if self._ready(animal):
                partner = min((other_id for cell, (distance, _) in paths.items()
                               if distance == 1 or (self.rules.food_limited and distance == 0)
                               for other_id in by_position.get(cell, ())
                               if other_id != key and self._ready(self.population[other_id])), default=None)
                if partner is not None:
                    score = 0.72 if self.rules.food_limited else 0.48
                    choices.append(Choice("breed", score + 0.16 * traits.ambition, target_id=partner))
                elif self.rules.food_limited:
                    for cell, (distance, step) in paths.items():
                        if any(self._ready(self.population[i]) for i in by_position.get(cell, ()) if i != key):
                            choices.append(Choice("seek_mate", 0.84 - 0.025 * distance, step=step))

            if (self.rules.explore_when_alone and self.kind == "herbivore" and len(choices) == 1
                    and (animal.age + key) % 4 and animal.satiety < 4 * self.rules.bite
                    and not any(by_position.get(cell, set()) - {key}
                                for cell, (distance, _) in paths.items() if distance <= 2)):
                # Keep a bearing for a short stretch. Only adjacent, reachable land is known.
                neighbors = sorted(cell for cell, (distance, _) in paths.items() if distance == 1)
                if neighbors:
                    bearing = random.Random(f"{utility.seed}:{key}:{(animal.age + key) // 5}")
                    dest = bearing.choice(neighbors)
                    prior = previous_cells.get(key, pos)
                    if dest == prior and pos != prior:
                        dy, dx = pos[0]-prior[0], pos[1]-prior[1]
                        dest = max(neighbors, key=lambda q: (dy*(q[0]-pos[0])+dx*(q[1]-pos[1]),
                                                             -len(by_position.get(q, ()))))
                    choices.append(Choice("explore", 0.20, step=dest))

            if utility.weather and self.kind == "herbivore":
                choices.extend(utility.refuge(paths, food.winter_shelter, 1-hunger))
            choice = utility.choose(key, terrain, pos, choices, self.kind)
            if choice.action == "shelter":
                animal.state = "shelter"
            if choice.step is not None:
                step = choice.step
                sequence = None
                if self.rules.goap_enabled and choice.action == "flee" and self.kind == "herbivore":
                    # Keep an individual heading preference for a short burst of flight.
                    variation = f"{utility.seed}:{key}:{animal.age // 3}"
                    step, sequence = escape_step(choices, by_position, pos, variation=variation)
                elif self.rules.goap_enabled and choice.action == "hunt" and choice.target_id in food[0].population:
                    prey = food[0].population[choice.target_id]
                    step, sequence = self._pack_step(choice, prey, paths, pack_slots, animal.energy, terrain)
                if (self.rules.food_limited and choice.action == "hunt" and animal.age % 2 == 0
                        and animal.energy and choice.target_id in food[0].population):
                    prey = food[0].population[choice.target_id]
                    step = self._pursue(qi, terrain, animal, prey, step)
                if sequence and utility.debug_entity_id == key:
                    utility.trace["tactical_plan"] = {"steps": list(sequence), "step": [step[1], step[0]]}
                if choice.action == "flee" and step != pos:
                    self.footfalls.add(pos)
                if choice.sound_cell is not None:
                    point = choice.sound_cell
                    events.append({"type": choice.action, "id": key, "x": step[1], "y": step[0],
                                   "sound_x": point[1], "sound_y": point[0]})
                animal.y, animal.x = step
                animal.state = choice.action if choice.action in ("flee", "explore") else "move"
                by_position[pos].remove(key)
                by_position[step].add(key)
                if choice.action == "hunt" and self.rules.contact_strike:
                    contacts.append((key, choice))
            elif choice.action == "scavenge":
                amount, energy = self.remains.take(self.scavenged_food, *pos, self.rules.bite)
                if self.rules.food_limited:
                    self._meal(key, animal, amount)
                else:
                    animal.satiety += amount
                animal.energy += energy
                animal.state = "scavenge"
            elif choice.action in ("eat", "hunt"):
                events.extend(self._utility_feed(qi, key, animal, food, choice))
                if key not in self.population:
                    by_position[pos].remove(key)
            elif choice.action == "breed":
                events.append(self._breed(key, choice.target_id, birth_energy))
        for key, choice in contacts:
            prey = food[0].population
            if key in self.population and choice.target_id in prey:
                hunter, target = self.population[key], prey[choice.target_id]
                if abs(hunter.y-target.y) + abs(hunter.x-target.x) <= self.melee_range:
                    events.extend(self._utility_feed(qi, key, hunter, food, choice))
        return events

    def tick(self, qi, terrain, food, rng, threats=(), *, prepared=False, acted=(), utility=None):
        events = [] if prepared else self.upkeep(qi)
        rules = self.rules
        birth_energy = self.birth_energy
        existing = tuple(key for key in self.population if key not in acted)
        if utility is None:
            events.extend(self._legacy_turns(qi, terrain, food, threats, existing, acted, birth_energy))
        else:
            events.extend(self._utility_turns(qi, self.weather.passage(terrain) if self.weather else terrain, food, threats, existing, birth_energy, utility))
        if self.rich_ticks is not None:
            rich = (terrain != 1) & (qi > rules.qi_birth_threshold)
            for animal in self.population.values():
                rich[animal.y, animal.x] = False
            self.rich_ticks[~rich] = 0
            self.rich_ticks[rich & (self.rich_ticks < rules.qi_birth_dwell)] += 1
            eligible = (self.rich_ticks >= rules.qi_birth_dwell) & (qi >= birth_energy)
            for y, x in np.argwhere(eligible):
                if rng.integers(1_000_000) < rules.qi_birth_per_million:
                    x, y = int(x), int(y)
                    qi[y, x] -= birth_energy
                    key = self.allocate_id()
                    self.population[key] = self._new_animal(x, y, birth_energy)
                    self.rich_ticks[y, x] = 0
                    events.append({"type": "qi_born", "id": key, "kind": self.kind, "x": x, "y": y})
        return events

    def settle_mana(self, qi):
        """Account for all meals and combat before judging a day without qi."""
        events = []
        capacity = self.rules.birth_threshold + self.birth_energy
        for key, animal in list(self.population.items()):
            excess = max(0, animal.energy - capacity)
            animal.energy -= excess
            qi[animal.y, animal.x] += excess
            animal.mana_empty_ticks = 0 if animal.energy else animal.mana_empty_ticks + 1
            if animal.mana_empty_ticks >= self.mana_grace_ticks:
                events.append(self._death(key, qi, "mana_depletion"))
        return events

    def entities(self):
        return [{"id": key, "kind": self.kind, "x": animal.x, "y": animal.y,
                 "energy": animal.energy, "state": animal.state,
                 "hp": animal.combat.hp, "max_hp": animal.combat.max_hp,
                 "attack": animal.combat.attack, "defense": animal.combat.defense,
                 **({"satiety": animal.satiety, "mana_empty_ticks": animal.mana_empty_ticks}
                    if self.rules.food_limited else {})}
                for key, animal in self.population.items()]
