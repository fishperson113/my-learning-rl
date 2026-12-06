"""Predators use the animal lifecycle and the shared combat resolver."""

from collections import defaultdict, deque
from dataclasses import dataclass

import numpy as np

from .animal_tactics import HUNT
from .goap import plan
from .combat import contact_event, preview_strike, in_melee_range, record_qi_strike, resolve_combat
from .herbivores import HerbivoreRules, Herbivores
from .utility import Choice, nearby_paths


@dataclass(frozen=True)
class PredatorRules(HerbivoreRules):
    max_hp: int = 20
    attack: int = 6
    defense: int = 1
    mana_cost: int = 2
    mana_bonus: int = 2
    absorption_percent: int = 50

    contact_strike: bool = False

    def __post_init__(self):
        if type(self.contact_strike) is not bool:
            raise ValueError("contact_strike must be a boolean")
        super().__post_init__()
        if any(type(value) is not int for value in (self.mana_cost, self.mana_bonus, self.absorption_percent)):
            raise ValueError("Predator combat parameters must be integers")
        if self.mana_cost <= 0 or self.mana_bonus < 0 or not 0 <= self.absorption_percent <= 100:
            raise ValueError("Invalid predator combat parameters")


class Predators(Herbivores):
    scavenged_food = "meat"
    food_search_radius = 12
    digestion_interval = 3
    kind = "predator"
    feed_state = "hunt"
    melee_range = 0
    isolation_ticks = 12

    def __init__(self, qi, terrain, rules, allocate_id):
        super().__init__(qi, terrain, rules, allocate_id)
        self.terrain = terrain
        self.isolated_since = {}
        self.mate_calls = {}

    def _update_mate_calls(self):
        """Only receptive adults separated for a sustained period advertise."""
        prior = self.isolated_since
        self.isolated_since = {}
        self.mate_calls = {}
        for key, wolf in self.population.items():
            if wolf.age < self.rules.adulthood:
                continue
            pos = wolf.y, wolf.x
            close = [cell for cell in self.adult_positions
                     if abs(cell[0] - pos[0]) + abs(cell[1] - pos[1]) <= self.food_search_radius]
            if len(close) > 1:
                routes = nearby_paths(self.weather.passage(self.terrain) if self.weather else self.terrain, pos, self.food_search_radius, self.relief)
                if sum(cell in routes for cell in close) > 1:
                    continue
            since = self.isolated_since[key] = prior.get(key, wolf.age)
            if wolf.age - since >= self.isolation_ticks and self._ready(wolf):
                self.mate_calls[key] = pos

    def _follow_howl(self, key, pos):
        if key not in self.mate_calls or len(self.mate_calls) < 2:
            return
        radius = 2 * self.food_search_radius
        heard = [cell for caller, cell in self.mate_calls.items() if caller != key
                 and abs(pos[0] - cell[0]) + abs(pos[1] - cell[1]) <= radius]
        if heard:
            routes = nearby_paths(self.weather.passage(self.terrain) if self.weather else self.terrain, pos, radius, self.relief)
            source = min((cell for cell in heard if cell in routes),
                         key=lambda cell: (routes[cell], cell), default=None)
            if source is not None:
                yield Choice("follow_howl", 0.38, step=routes[source][1], sound_cell=source)

    @property
    def breeding_food(self):
        # A birth abstracts the whole reproductive cycle; a well-fed pair can
        # still raise a pup outside the spring peak.
        extra = 0
        if self.weather and self.rules.food_limited:
            extra = {"spring": 0, "summer": 1, "autumn": 2, "winter": 2}[self.weather.season]
        return self.rules.bite + self.rules.metabolism + extra

    def _ready(self, animal):
        if not super()._ready(animal):
            return False
        if not self.rules.food_limited or animal.satiety >= 2 * self.rules.bite:
            return True
        # A pair can provision a pup on its own patch. Around several adults,
        # each parent needs a full meal in reserve after providing its share.
        row, col = animal.y, animal.x
        adults = sum(abs(y - row) + abs(x - col) <= 4
                     for y, x in getattr(self, "adult_positions", ()))
        if adults < 4:
            return True
        return self.remains is not None and self.remains.available("meat", row, col) >= self.rules.bite

    def _meal(self, key, animal, amount):
        super()._meal(key, animal, amount)
        if amount and self.rules.food_limited:
            if not hasattr(self, "feeding_sites"):
                self.feeding_sites = {}
            self.feeding_sites[key] = animal.y, animal.x

    def _pursue(self, qi, terrain, animal, prey, first):
        # A short burst closes on a fleeing grazer; stop once it is within reach.
        target = prey.y, prey.x
        if abs(first[0] - target[0]) + abs(first[1] - target[1]) <= self.melee_range:
            return first
        trail = nearby_paths(terrain, first, self.food_search_radius, self.relief).get(target)
        if trail is None:
            return first
        if self.relief and self.relief.raycast((animal.y, animal.x), trail[1]) is not None:
            return first
        animal.energy -= 1
        qi[animal.y, animal.x] += 1
        return trail[1]

    def _mark_prey(self, grid, prey, delta):
        y, x = prey.y, prey.x
        grid[y, x] += delta
        if self.melee_range:
            height, width = grid.shape
            for row, col in ((y-1, x), (y+1, x), (y, x-1), (y, x+1)):
                if 0 <= row < height and 0 <= col < width:
                    grid[row, col] += delta

    def _food_grid(self, qi, food):
        herbivores, people = food
        grid = np.zeros_like(qi)
        for prey in herbivores.population.values():
            self._mark_prey(grid, prey, 1)
        if people is not None and people.config.mortal_ecology:
            for person in people.people.values():
                if person.realm is None:
                    self._mark_prey(grid, person, 1)
        return grid

    def _target(self, animal, herbivores):
        return next(((key, prey) for key, prey in herbivores.population.items()
                     if in_melee_range(animal, prey, self.melee_range)), None)

    def strike_before_flee(self, qi, herbivores):
        events, acted = [], set()
        for key, animal in list(self.population.items()):
            target = self._target(animal, herbivores)
            if target is not None:
                events.extend(self._fight_herbivore(qi, key, animal, herbivores, *target))
                acted.add(key)
        return events, acted

    def _feed(self, qi, key, animal, food, food_grid):
        herbivores, people = food
        target = self._target(animal, herbivores)
        if target is None:
            target_id, person = next((person_id, person) for person_id, person in people.people.items()
                                     if person.realm is None and in_melee_range(animal, person, self.melee_range))
            events = people.fight_animal(qi, target_id, person, key, self, attacking_animal=True)
            if target_id not in people.people:
                self._mark_prey(food_grid, person, -1)
            return events
        target_id, prey = target
        events = self._fight_herbivore(qi, key, animal, herbivores, target_id, prey)
        if target_id not in herbivores.population:
            self._mark_prey(food_grid, prey, -1)
        return events

    def _utility_food(self, food):
        herbivores, people = food
        self.adult_positions = [(wolf.y, wolf.x) for wolf in self.population.values()
                                if wolf.age >= self.rules.adulthood] if self.rules.food_limited else ()
        if self.rules.food_limited:
            self._update_mate_calls()
        self.heard = {key: cue for key, cue in getattr(self, "heard", {}).items() if key in self.population}
        self.search_trails = {key: trail for key, trail in getattr(self, "search_trails", {}).items()
                              if key in self.population}
        self.feeding_sites = {key: cell for key, cell in getattr(self, "feeding_sites", {}).items()
                              if key in self.population}
        by_position = defaultdict(list)
        for key, prey in herbivores.population.items():
            by_position[prey.y, prey.x].append(key)
        if people is not None:
            for key, person in people.people.items():
                if person.realm is not None or people.config.mortal_ecology:
                    by_position[person.y, person.x].append(key)
        return by_position, herbivores, people

    def _search_ground(self, key, pos, paths):
        """Try reachable ground the hungry hunter has not recently searched."""
        trail = self.search_trails.setdefault(key, deque(maxlen=24))
        if not trail or trail[-1] != pos:
            trail.append(pos)
        neighbors = [cell for cell, (distance, _) in paths.items() if distance == 1]
        if not neighbors:
            return
        # Split identical paths between pack members, preserving a heading on ties.
        offset = key % len(neighbors)
        neighbors = neighbors[offset:] + neighbors[:offset]
        last_visit = {cell: i for i, cell in enumerate(trail)}
        previous = trail[-2] if len(trail) >= 2 else pos
        ahead = 2 * pos[0] - previous[0], 2 * pos[1] - previous[1]
        step = min(neighbors, key=lambda cell: (last_visit.get(cell, -1), cell != ahead))
        yield Choice("search_ground", 0.14, step=step)

    def _utility_food_choices(self, paths, animal, food_view, hunger, traits, key=None):
        by_position, herbivores, people = food_view
        pos = animal.y, animal.x
        yield from self._follow_howl(key, pos)
        if self.rules.food_limited and key is not None and animal.satiety <= self.rules.bite // 3:
            yield from self._search_ground(key, pos, paths)
        elif self.rules.food_limited and key in self.feeding_sites:
            home_y, home_x = self.feeding_sites[key]
            if abs(home_y - pos[0]) + abs(home_x - pos[1]) > 2:
                closest = min(paths, key=lambda p: abs(p[0] - home_y) + abs(p[1] - home_x))
                if closest != pos:
                    yield Choice("return_home", 0.19, step=paths[closest][1])
        if key is not None and (self.relief or self.rules.goap_enabled):
            # A footfall records the take-off cell, not the prey's destination.
            sounds = (q for q in getattr(herbivores, "footfalls", ()) if q in paths
                      and abs(q[0]-pos[0])+abs(q[1]-pos[1]) <= 3)
            nearest = min(sounds, key=lambda q: (paths[q][0], q), default=None)
            if nearest is not None:
                self.heard[key] = nearest, animal.age + 3
            cue = self.heard.get(key)
            if cue:
                point, expiry = cue
                if animal.age >= expiry or point == pos or point not in paths:
                    del self.heard[key]
                else:
                    yield Choice("investigate_sound", .30, step=paths[point][1], sound_cell=point)
        if not by_position:
            return
        approaches = {}
        # A melee approach may inspect the same prey from five neighbours.
        sight = {}
        # Index the first reachable attack position for each prey, including melee reach.
        for (y, x), (distance, step) in paths.items():
            targets = ((y, x),)
            if self.melee_range:
                targets += ((y - 1, x), (y, x - 1), (y, x + 1), (y + 1, x))
            for cell in targets:
                occupants = by_position.get(cell)
                if not occupants:
                    continue
                if self.relief:
                    if cell not in sight:
                        sight[cell] = self.relief.raycast(pos, cell, cliffs_only=True) is None
                    if not sight[cell]:
                        continue
                for key in occupants:
                    if key not in approaches or distance < approaches[key][0]:
                        approaches[key] = distance, step

        own = animal.combat
        threats = set()
        for key, (distance, step) in approaches.items():
            if key in herbivores.population:
                prey = herbivores.population[key]
            elif people is not None and key in people.people:
                prey = people.people[key]
                if distance <= 2:
                    # On their own turn, people attack with their own mana rules.
                    config = people.config
                    damage = preview_strike(prey.combat, own, prey.energy, config.mana_cost, config.mana_bonus).power
                    if damage >= own.hp * (0.40 + 0.25 * traits.boldness):
                        threats.add((prey.y, prey.x))
                if self.rules.food_limited and distance > 1:
                    # People provide no edible meat. Defend at contact, keep hunting grazers.
                    continue
            else:
                continue
            if own.attack and (not self.rules.food_limited or animal.satiety <= self.rules.bite // 3):
                yield from self._hunt_choices(animal, prey, key, distance, step, hunger, traits.boldness)
        if threats:
            yield from self._flee_choices(paths, threats, traits.boldness)

    def _hunt_choices(self, animal, prey, target_id, distance, step, hunger, boldness):
        rules = self.rules
        upkeep = 0 if rules.food_limited else rules.metabolism
        available_qi = animal.energy - distance * upkeep
        if distance and available_qi <= 0 and not rules.food_limited:
            return
        own, enemy = animal.combat, prey.combat
        basic = preview_strike(own, enemy, available_qi, rules.mana_cost, rules.mana_bonus, boost=False).power
        burst = preview_strike(own, enemy, available_qi, rules.mana_cost, rules.mana_bonus)
        boosted = burst.power
        retaliation = preview_strike(enemy, own, prey.energy, rules.mana_cost, rules.mana_bonus, boost=False).power
        counter = preview_strike(enemy, own, prey.energy, rules.mana_cost, rules.mana_bonus)
        boosted_retaliation = counter.power
        enemy_boosts = prey.energy // counter.spent if counter.spent else 0

        for use_mana in (False, True):
            paid = 0
            if use_mana:
                if boosted == basic or not burst.spent:
                    continue
                # A burst can reduce the number of exchanges. Future bursts require upkeep too.
                affordable = (available_qi + upkeep) // (rules.mana_cost + upkeep)
                paid = min(affordable, (enemy.hp + boosted - 1) // boosted)
            unpaid_hp = max(0, enemy.hp - paid * boosted)
            strikes = paid + (unpaid_hp + basic - 1) // basic
            enemy_paid = min(strikes, enemy_boosts)
            damage = strikes * retaliation + enemy_paid * (boosted_retaliation - retaliation)
            spent = paid * rules.mana_cost + (strikes - 1) * upkeep
            # An unboosted final strike still needs at least one Qi after upkeep.
            minimum_qi = spent + int(paid < strikes and not rules.food_limited)
            if damage >= own.hp or available_qi < minimum_qi:
                continue

            loot = (prey.energy - enemy_paid * rules.mana_cost) * rules.absorption_percent // 100
            reward = loot / (loot + rules.birth_threshold)
            if rules.food_limited:
                reward = max(reward, min(1.0, prey.satiety / rules.bite))
            risk = damage / own.hp
            cost = spent / max(1, available_qi)
            travel_cost = 0.035 if rules.food_limited else 0.07
            score = (0.34 + 0.26 * hunger + 0.42 * reward + 0.07 * boldness
                     - 0.08 * (strikes - 1) - travel_cost * distance
                     - (0.15 + 0.55 * (1 - boldness)) * risk - 0.30 * cost)
            if rules.food_limited:
                score -= 0.18  # Prefer finishing a carcass over another costly pursuit.
            yield Choice("hunt", score, step=step if distance else None,
                         target_id=target_id, use_mana=use_mana)

    def _pack_step(self, choice, prey, paths, reservations, energy, terrain):
        """Reserve a side of the prey for this turn; re-evaluate if the prey moves."""
        slots = reservations.setdefault(choice.target_id, set())
        target = prey.y, prey.x
        contacts = [cell for cell in paths if abs(cell[0]-target[0]) + abs(cell[1]-target[1]) <= self.melee_range]
        direct = min((cell for cell in contacts if paths[cell][1] == choice.step),
                     key=lambda cell: paths[cell][0])
        distance = paths[direct][0]
        flank = None
        if slots and direct in slots and distance > 1 and energy > (distance+1)*self.rules.metabolism:
            for first, (length, _) in paths.items():
                if length != 1 or first == choice.step:
                    continue
                # The shortest-path tree stores one tie-break for each cell. Check
                # alternate first steps locally to find an equally short way around.
                alternate = nearby_paths(terrain, first, max_distance=distance-1, relief=self.relief)
                for cell in contacts:
                    if cell != target and cell not in slots and cell in alternate:
                        flank = first, cell
                        break
                if flank:
                    break
        facts = frozenset(("trail", "open_flank") if flank else ("trail",))
        sequence = plan(facts, frozenset(["hit"]), HUNT)
        step, slot = flank if sequence[0] == "take_flank" else (choice.step, direct)
        slots.add(slot)
        return step, sequence

    def _utility_feed(self, qi, key, animal, food, choice):
        herbivores, people = food
        target_id = choice.target_id
        if target_id in herbivores.population:
            return self._fight_herbivore(qi, key, animal, herbivores, target_id,
                                         herbivores.population[target_id], boost=choice.use_mana)
        return people.fight_animal(qi, target_id, people.people[target_id], key, self,
                                  attacking_animal=True, animal_boost=choice.use_mana)

    def _fight_herbivore(self, qi, key, animal, herbivores, target_id, prey, *, boost=True):
        rules = self.rules
        result = resolve_combat(
            animal.combat, prey.combat, first_qi=animal.energy, second_qi=prey.energy,
            mana_cost=rules.mana_cost, mana_bonus=rules.mana_bonus,
            absorption_percent=rules.absorption_percent, first_boost=boost,
        )
        animal.state = "fight"
        animal.energy, prey.energy = result.first_qi, result.second_qi
        qi[animal.y, animal.x] += result.first_spent
        qi[prey.y, prey.x] += result.second_spent
        animal.energy += result.first_release - result.first_spent
        prey.energy += result.second_release - result.second_spent
        events = [contact_event(key, animal, target_id, prey, result.damage.damage_to_second,
                                result.damage.damage_to_first)]
        record_qi_strike(events[0], key, animal, result.first_spent)
        record_qi_strike(events[0], target_id, prey, result.second_spent)
        if not prey.combat.alive:
            if animal.combat.alive:
                events.append({"type": "kill", "killer_id": key, "target_id": target_id,
                               "absorbed": result.absorbed})
            events.append(herbivores._death(target_id, qi, "hunted"))
            if self.rules.food_limited and animal.combat.alive and herbivores.remains is not None:
                amount, energy = herbivores.remains.take("meat", prey.y, prey.x, rules.bite)
                self._meal(key, animal, amount)
                animal.energy += energy
        if not animal.combat.alive:
            if prey.combat.alive:
                events.append({"type": "kill", "killer_id": target_id, "target_id": key,
                               "absorbed": result.absorbed})
            events.append(self._death(key, qi, "combat"))
        return events
