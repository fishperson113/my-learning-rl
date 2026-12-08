"""Mortal awakening, cultivation, and personal conflict."""

from dataclasses import dataclass
from collections import Counter, defaultdict
from functools import lru_cache

from .skirmish import Skirmish
from .combat import CombatStats, contact_event, preview_strike, in_melee_range, record_qi_strike, resolve_combat
from .cultivation import CultivationRules, Realm
from .herbivores import next_food_step
from .entity_table import EntityTable
from .navigation import ground_passage, nearby_paths, walk
from .utility import Choice
from .settlement_life import SettlementLife, faction, field_food
from .civilization_goap import supply_order, ground_supply, ground_site


STORM_INTAKE = 9
WARD_INTAKE = 4


PRACTICE_REQUIRED = (12, 24)
TERRAIN_PRACTICE = {0: 1, 2: 2, 3: 3}


def breakthrough_charge(available, cell_count, next_realm):
    return available * int(next_realm) // (4 * cell_count)


@lru_cache(maxsize=16384)
def _gather_tiles(shape, pos, reach):
    # ACS ranges 1..3 are the centre and up to two cardinal-distance rings.
    y, x = pos
    radius = reach - 1
    return tuple(((row, col), reach - abs(row-y) - abs(col-x))
                 for row in range(max(0, y-radius), min(shape[0], y+radius+1))
                 for col in range(max(0, x-radius), min(shape[1], x+radius+1))
                 if abs(row-y) + abs(col-x) <= radius)


def _gather_qi(qi, pos, reach, limit, phase, sources=None):
    if limit <= 0:
        return 0
    if reach == 1:
        amount = min(limit, int(qi[pos]))
        qi[pos] -= amount
        if sources is not None and amount:
            sources[pos] = amount
        return amount
    tiles = _gather_tiles(qi.shape, pos, reach)
    offset = phase % len(tiles)
    donors = [(cell, weight) for cell, weight in tiles[offset:] + tiles[:offset] if qi[cell] > 0]
    remaining = limit
    while remaining and donors:
        rounds = max(1, remaining // sum(weight for _, weight in donors))
        for cell, weight in donors:
            taken = min(int(qi[cell]), rounds * weight, remaining)
            qi[cell] -= taken
            if sources is not None and taken:
                sources[cell] = sources.get(cell, 0) + taken
            remaining -= taken
            if not remaining:
                break
        donors = [(cell, weight) for cell, weight in donors if qi[cell] > 0]
    return limit - remaining


@dataclass(frozen=True)
class CultivatorConfig:
    initial_mortals: tuple[tuple[int, int, int], ...] = ()
    awaken_per_million: int = 0
    thresholds: tuple[int, int] = (40, 100)
    resistance: tuple[int, int, int] = (1, 2, 3)
    uptake: tuple[int, int, int] = (10, 18, 25)
    max_hp: tuple[int, int, int] = (20, 40, 70)
    attack: tuple[int, int, int] = (4, 8, 14)
    defense: tuple[int, int, int] = (1, 3, 6)
    lifespan: tuple[int, int, int] = (250, 450, 700)
    metabolism: int = 1
    strike: int = 40
    burst_radius: int = 1
    mana_cost: int = 4
    mana_bonus: int = 3
    absorption_percent: int = 50
    mortal_ecology: bool = False
    villages_enabled: bool = True
    sects_enabled: bool = True
    mortal_lifespan: int = 120
    mortal_forage: int = 2
    mortal_birth_threshold: int = 24
    mortal_birth_energy: int = 8
    mortal_cooldown: int = 12
    village_minimum: int = 3
    sect_uptake: int = 4
    sect_capacity: int = 80
    mortal_food_only: bool = False
    mortal_birth_satiety: int | None = None
    cultivator_mana_only: bool = False
    cultivator_mana_grace_ticks: int = 20
    mortal_passive_mana: bool = False
    mortal_mana_grace_ticks: int = 20
    village_food_growth: int = 0
    mortal_initial_satiety: int | None = None
    civilization_enabled: bool = False
    goap_enabled: bool = False
    gather_range: int = 1
    breakthrough_trials: bool = False
    stabilization_ticks: int = 4
    trial_percent: int = 30
    demonic_trial_percent: int = 60

    settlement_resources: bool = False
    initial_yao: tuple[tuple[int, int, int], ...] = ()
    village_siting: bool = False
    village_housing: bool = False
    village_roads: bool = False

    def __post_init__(self):
        CultivationRules(self.thresholds, self.resistance)
        if not (type(self.trial_percent) is int and type(self.demonic_trial_percent) is int
                and 0 <= self.trial_percent <= self.demonic_trial_percent <= 100):
            raise ValueError("Expected trial percentages in ascending order within 0..100")
        for name in ("uptake", "max_hp", "attack", "defense", "lifespan",
                     "thresholds", "resistance"):
            values = tuple(getattr(self, name))
            length = 2 if name == "thresholds" else len(Realm)
            if len(values) != length or any(type(v) is not int or not 0 < v < 2**63 for v in values):
                raise ValueError(f"Invalid realm values for {name}")
            if name != "resistance" and any(a >= b for a, b in zip(values, values[1:])):
                raise ValueError(f"{name} must increase with realm")
            object.__setattr__(self, name, values)
        object.__setattr__(self, "initial_yao", tuple(tuple(entry) for entry in self.initial_yao))
        object.__setattr__(self, "initial_mortals", tuple(tuple(entry) for entry in self.initial_mortals))
        for name, minimum, maximum in (
            ("awaken_per_million", 0, 1_000_000), ("strike", 1, 2**63 - 1),
            ("stabilization_ticks", 1, 2**31 - 1), ("gather_range", 1, 3), ("burst_radius", 0, 2**63 - 1), ("mana_cost", 1, 2**63 - 1),
            ("mana_bonus", 0, 2**63 - 1), ("absorption_percent", 0, 100),
            ("metabolism", 1, 2**63 - 1),
            ("mortal_lifespan", 1, 2**63 - 1), ("mortal_forage", 1, 2**63 - 1),
            ("mortal_birth_threshold", 1, 2**63 - 1), ("mortal_birth_energy", 2, 2**63 - 1),
            ("mortal_cooldown", 1, 2**63 - 1), ("village_minimum", 2, 2**63 - 1),
            ("sect_uptake", 1, 2**63 - 1), ("sect_capacity", 1, 2**63 - 1),
            ("cultivator_mana_grace_ticks", 1, 2**63 - 1),
            ("mortal_mana_grace_ticks", 1, 2**63 - 1),
            ("village_food_growth", 0, (2**63 - 1) // 8),
        ):
            value = getattr(self, name)
            if type(value) is not int or not minimum <= value <= maximum:
                raise ValueError(f"Invalid {name}")
        if any(type(flag) is not bool for flag in (self.mortal_ecology, self.villages_enabled,
                                                  self.sects_enabled, self.civilization_enabled, self.settlement_resources,
                                                  self.village_siting, self.village_housing, self.village_roads, self.goap_enabled, self.mortal_food_only,
                                                  self.breakthrough_trials)) or self.mortal_birth_energy % 2 or (
            self.mortal_birth_energy // 2 >= self.mortal_birth_threshold
        ):
            raise ValueError("Invalid mortal ecology or birth energy")
        if self.mortal_birth_satiety is not None and (
            type(self.mortal_birth_satiety) is not int
            or not self.mortal_food_only
            or not self.mortal_birth_energy // 2 < self.mortal_birth_satiety <= self.mortal_birth_threshold
        ):
            raise ValueError("Mortal birth satiety must exceed the birth cost and fit the food reserve")
        if type(self.cultivator_mana_only) is not bool:
            raise ValueError("Cultivator mana-only mode must be a boolean")
        if type(self.mortal_passive_mana) is not bool or (self.mortal_passive_mana and not self.mortal_food_only):
            raise ValueError("Passive mortal mana requires separate mortal satiety")
        if self.village_food_growth and not (self.mortal_food_only and self.villages_enabled):
            raise ValueError("Village food requires villages and separate mortal satiety")
        if self.mortal_initial_satiety is not None and (
            type(self.mortal_initial_satiety) is not int
            or not self.mortal_food_only
            or not 0 <= self.mortal_initial_satiety <= self.mortal_birth_threshold + self.metabolism
        ):
            raise ValueError("Initial mortal satiety is outside the food reserve")


@dataclass
class Person:
    x: int
    y: int
    energy: int
    realm: Realm | None = None
    combat: CombatStats | None = None
    state: str = "idle"
    age: int = 0
    wait: int = 0
    resilient_cultivator: bool = False
    satiety: int = 0


class Cultivators:
    relief = None
    resources = None  # Older saved worlds predate settlement inventories.
    trace_gathering = False
    sample_field = None

    def _gather_for_person(self, qi, person, key, limit):
        sources = {} if self.trace_gathering or self.sample_field else None
        person.energy += _gather_qi(qi, (person.y, person.x), self.config.gather_range,
                                    limit, person.age + key, sources)
        if self.sample_field and sources:
            for cell, amount in sources.items():
                self.sample_field(cell, amount, "body", key, person, int(qi[cell])+amount)
        if self.trace_gathering and sources:
            return [{"type": "qi_gather", "id": key, "x": person.x, "y": person.y,
                     "emptied": [[x,y] for y,x in sources if qi[y,x] == 0],
                     "sources": [[x, y, amount] for (y, x), amount in sources.items()]}]
        return []

    remains = None
    civ = None
    melee_range = 0
    blueprints = None

    def __init__(self, qi, terrain, config, allocate_id):
        self.config = config
        self.rules = CultivationRules(config.thresholds, config.resistance)
        self.people = EntityTable()
        self.allocate_id = allocate_id
        self.settling_until = {}
        self.storms = set()
        self.active_trials = {}
        self.resources = None
        self.villages = {}
        self.village_food = {}
        self.granary_claims = {}
        self.sects = {}
        self.yao = set()
        self.skirmish = Skirmish()
        self.domains = {}
        self.civ = SettlementLife() if config.civilization_enabled else None
        height, width = qi.shape
        for x, y, energy in config.initial_mortals:
            if not (all(type(v) is int for v in (x, y, energy)) and 0 <= x < width
                    and 0 <= y < height and terrain[y, x] != 1 and 0 < energy <= int(qi[y, x])):
                raise ValueError("Invalid initial mortal")
            qi[y, x] -= energy
            person = self._mortal(x, y, energy)
            if config.mortal_initial_satiety is not None:
                person.satiety = config.mortal_initial_satiety
            self.people[allocate_id()] = person
        if config.village_food_growth and not config.settlement_resources:
            residents = Counter((person.y, person.x) for person in self.people.values())
            for pos, count in sorted(residents.items()):
                if count >= config.village_minimum:
                    self.villages[pos] = allocate_id()
                    self.village_food[pos] = 0

        for x, y, energy in config.initial_yao:
            if not (all(type(v) is int for v in (x, y, energy)) and 0 <= x < width and
                    0 <= y < height and terrain[y,x] != 1 and 0 < energy <= int(qi[y,x])):
                raise ValueError("Invalid initial yao")
            qi[y,x] -= energy
            key = allocate_id()
            person = self._mortal(x, y, energy)
            self._promote(person, Realm.QI_REFINING)
            self.people[key] = person
            self.yao.add(key)

    def update_domains(self, terrain):
        events = []
        for key in sorted(self.yao):
            beast = self.people[key]
            if key in self.domains:
                x, y, site = self.domains[key]
                if (abs(beast.x-x) + abs(beast.y-y) <= 5 and
                        self._domain_site(terrain[y,x]) == site and
                        (y,x) not in self.villages and (y,x) not in self.sects):
                    continue
                del self.domains[key]
                events.append(dict(type="yao_domain_lost", id=key, x=x, y=y))
                continue
            x, y = beast.x, beast.y
            site = self._domain_site(terrain[y,x])
            if (site and (y,x) not in self.villages and (y,x) not in self.sects
                    and all(abs(x-a)+abs(y-b) > 5 for a,b,_ in self.domains.values())):
                self.domains[key] = (x,y,site)
                events.append(dict(type="yao_domain_found", id=key, x=x, y=y, site=site))
        return events

    @staticmethod
    def _domain_site(tile):
        if tile in (2, 3):
            return "mountain_cave"
        return "plains_hold" if tile == 0 else None

    def _mortal(self, x, y, energy):
        stats = CombatStats.from_profile("mortal", 10, 2, 1,
                                         resilient=self.blueprints is not None and self.blueprints.resilient("mortal"))
        return Person(x, y, energy, combat=stats,
                      satiety=min(energy, self._mortal_satiety_limit),
                      resilient_cultivator=(self.blueprints is not None and self.blueprints.resilient("cultivator")))

    @property
    def _mortal_satiety_limit(self):
        # Upkeep is charged before the birth decision.
        return self.config.mortal_birth_threshold + self.config.metabolism

    @property
    def birth_energy(self):
        if self.blueprints is None:
            return self.config.mortal_birth_energy
        return self.blueprints.birth_energy("mortal", self.config.mortal_birth_energy)

    def create(self, y, x):
        key = self.allocate_id()
        self.people[key] = self._mortal(x, y, self.birth_energy)
        return key

    def _promote(self, person, realm):
        config = self.config
        missing_hp = 0 if person.realm is None else person.combat.max_hp - person.combat.hp
        person.combat = CombatStats.from_profile("cultivator", config.max_hp[realm], config.attack[realm],
                                                 config.defense[realm], resilient=person.resilient_cultivator,
                                                 missing_hp=missing_hp)
        person.realm = realm

    def _burst(self, qi, person, amount):
        radius = self.config.burst_radius
        height, width = qi.shape
        region = qi[max(0, person.y - radius):min(height, person.y + radius + 1),
                    max(0, person.x - radius):min(width, person.x + radius + 1)]
        share, extra = divmod(amount, region.size)
        region += share
        for index in range(extra):
            region[index // region.shape[1], index % region.shape[1]] += 1
        return {"type": "energy_burst", "x": person.x, "y": person.y,
                "radius": radius, "amount": amount}

    def _death(self, qi, key, cause, amount):
        person = self.people[key]
        events = [{"type": "death", "id": key, "cause": cause}]
        if self.remains is not None:
            source = "mortal" if person.realm is None else "cultivator"
            self.remains.deposit(source, person.y, person.x, amount, person.combat.max_hp)
        elif person.realm is None:
            qi[person.y, person.x] += amount
        else:
            events.append(self._burst(qi, person, amount))
        if self.civ:
            self.civ.forget(key)
        self.skirmish.contacts.pop(key, None)
        self.settling_until.pop(key, None)
        cloud = self.active_trials.pop(key, None)
        if cloud and cloud["remaining"]:
            events.append(self._burst(qi, person, cloud["remaining"]))
        self.storms.discard(key)
        self.yao.discard(key)
        if key in self.domains:
            x,y,_ = self.domains.pop(key)
            events.append(dict(type="yao_domain_lost", id=key, x=x, y=y))
        if self.resources:
            self.resources.drop(key,(person.y,person.x))
        self.people.remove(key)
        return events

    def flood(self, qi, terrain):
        events = []
        for key, person in list(self.people.items()):
            if terrain[person.y, person.x] == 1 and not (person.realm is None and
                    getattr(self,"weather",None) and self.weather.ice[person.y,person.x]):
                events.extend(self._death(qi, key, "landslide", person.energy))
        return events

    def _settlements(self, qi, terrain, *, collect, trees=None):
        if self.resources:
            if not collect:
                return self.resources.advance(terrain,qi)
            for pos,(key,stored) in self.sects.items():
                if key not in self.civ.repair_at and any((p.y,p.x)==pos and p.realm is not None for p in self.people.values()):
                    added = min(int(qi[pos]),self.config.sect_uptake,self.config.sect_capacity-stored)
                    qi[pos] -= added
                    self.sects[pos] = key,stored+added
            return []
        mortals = defaultdict(list)
        cultivators = defaultdict(list)
        for key, person in self.people.items():
            if key in self.yao:
                continue
            (mortals if person.realm is None else cultivators)[person.y, person.x].append((key, person))
        events = []
        for pos, key in list(self.villages.items()):
            occupied = pos in mortals
            if self.civ:
                self.civ.maintain(key, pos, occupied, "village", events)
                occupied = self.civ.occupied(key, occupied) and terrain[pos] != 1
            if not occupied:
                if self.civ:
                    self.civ.forget(key)
                    self.civ.alarm_until.pop(pos, None)
                del self.villages[pos]
                self.village_food.pop(pos, None)
                events.append({"type": "village_abandon", "id": key, "x": pos[1], "y": pos[0]})
        if self.civ:
            self.civ.update_camps(mortals, self.villages, self.config.village_minimum)
        for pos, occupants in sorted(mortals.items()):
            if (self.config.villages_enabled and terrain[pos] != 1 and len(occupants) >= self.config.village_minimum
                    and pos not in self.villages and (not self.civ or self.civ.may_found(pos, self.villages))):
                key = self.villages[pos] = self.allocate_id()
                events.append({"type": "village_found", "id": key, "x": pos[1], "y": pos[0]})
            if not collect and self.config.village_food_growth and pos in self.villages:
                growth = self.config.village_food_growth
                if self.civ:
                    if self.villages[pos] in self.civ.repair_at:
                        continue
                    # Hungry residents tend their commons daily until they have a food reserve.
                    if self.civ.time % 3 and all(self.civ.has_surplus(self, resident) for _, resident in occupants):
                        continue
                stored = self.village_food.get(pos, 0)
                room = min(growth, 8 * growth - stored)
                soil = getattr(trees, "soil", None)
                harvest = field_food(pos, terrain, qi, soil, room, harvest=True, weather=getattr(self,"weather",None))
                self.village_food[pos] = stored + harvest
                if soil is not None and harvest:
                    events.append(dict(type="farm_harvest", id=self.villages[pos], x=pos[1], y=pos[0],
                                       amount=harvest))
        if not collect:
            self.granary_claims.clear()
            if getattr(trees, "soil", None) is not None:
                for pos, residents in mortals.items():
                    stock = self.village_food.get(pos, 0)
                    if not stock or stock >= len(residents) * self.config.mortal_forage:
                        continue
                    # Claim scarce grain by hunger before ID-ordered turns; unclaimed grain stays in the store.
                    for key, resident in sorted(residents, key=lambda entry: (entry[1].satiety, entry[0])):
                        share = min(stock, self.config.mortal_forage, self._mortal_satiety_limit - resident.satiety)
                        self.granary_claims[key] = share
                        stock -= share
        for pos, (key, energy) in list(self.sects.items()):
            occupied = pos in cultivators
            if self.civ:
                occupied = any(faction(i) == self.civ.owners.get(key) for i, _ in cultivators.get(pos, []))
                self.civ.maintain(key, pos, occupied, "sect", events)
                occupied = self.civ.occupied(key, occupied) and terrain[pos] != 1
            if not occupied:
                if self.civ:
                    self.civ.forget(key)
                del self.sects[pos]
                qi[pos] += energy
                events.append({"type": "sect_abandon", "id": key, "x": pos[1], "y": pos[0]})
        if not collect or not self.config.sects_enabled:
            return events
        height, width = qi.shape
        for pos, occupants in sorted(cultivators.items()):
            y, x = pos
            founder = next((key for key, p in occupants if p.realm >= Realm.FOUNDATION), None)
            near_vein = any(0 <= r < height and 0 <= c < width and terrain[r, c] in (2, 3)
                            for r, c in (pos, (y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)))
            if self.civ and founder is not None:
                # A travelling founder keeps their existing local sect.
                if any(self.civ.owners.get(other_key) == faction(founder) and
                       abs(point[0]-y) + abs(point[1]-x) <= 5
                       for point, (other_key, _) in self.sects.items()):
                    founder = None
            if founder is not None and pos not in self.sects and near_vein:
                key = self.allocate_id()
                self.sects[pos] = (key, 0)
                if self.civ:
                    self.civ.owners[key] = faction(founder)
                events.append({"type": "sect_found", "id": key, "founder_id": founder, "x": x, "y": y})
            if pos in self.sects:
                key, energy = self.sects[pos]
                if self.civ and key in self.civ.repair_at:
                    continue
                amount = min(int(qi[pos]), self.config.sect_uptake, self.config.sect_capacity - energy)
                qi[pos] -= amount
                self.sects[pos] = (key, energy + amount)
        return events

    def _birth_partner(self, key, person):
        pos = person.y, person.x
        threshold = max(self.config.mortal_birth_threshold, self.birth_energy // 2 + 1)
        if (self.resources and self._family_ration(pos) and person.wait == 0
                and person.age >= 12 and person.satiety >= 4):
            # One parent collects the ration at the granary; the other can work the adjoining plot.
            return next((other for other_key,other in self.people.items() if other_key != key and other.realm is None
                         and abs(other.y-pos[0])+abs(other.x-pos[1]) <= 2 and other.age >= 12
                         and other.wait == 0 and other.satiety >= 4), None)
        if self.resources and self.config.mortal_food_only:
            # A field household can provision a child from both adults' own meals.
            share = (self.config.mortal_birth_energy + 1) // 2
            reserve = share + 4 * self.config.metabolism
            if person.age >= 12 and not person.wait and person.satiety >= reserve:
                return next((mate for mate_id, mate in self.people.items()
                             if mate_id != key and mate.realm is None and mate.age >= 12
                             and not mate.wait and mate.satiety >= reserve
                             and abs(mate.y - pos[0]) + abs(mate.x - pos[1]) <= 1), None)
            return None
        if pos in self.villages and self._can_provision_birth(person, threshold) and person.wait == 0:
            return next((other for other_id, other in self.people.items() if other_id != key
                         and other.realm is None and (other.y, other.x) == pos
                         and other.age > 0 and other.wait == 0 and self._can_provision_birth(other, threshold)), None)
        return None

    def village_food_target(self, region):
        growth = self.config.village_food_growth
        if not growth:
            return None
        x, y, w, h = region
        eligible = ((pos, stock) for pos, stock in self.village_food.items()
                    if y <= pos[0] < y + h and x <= pos[1] < x + w and stock <= growth)
        return min(eligible, key=lambda item: (item[1], item[0]), default=(None, 0))[0]

    def _family_ration(self, pos):
        # A staffed founding camp already has a physical granary. A household
        # can use it before the hall opens, under the same cost and reserve.
        site = self.resources.sites.get(pos)
        return (site is not None and site.kind == "village" and site.id not in self.civ.repair_at
                and self.village_food.get(pos, 0) >= self.config.mortal_birth_energy + 6)

    def _can_provision_birth(self, person, threshold):
        if self.config.mortal_food_only:
            satiety_threshold = self.config.mortal_birth_satiety or self.config.mortal_birth_threshold // 2
            return person.satiety >= max(satiety_threshold, self.config.mortal_birth_energy // 2 + 1)
        return person.energy >= threshold

    def _birth(self, key, person, partner):
        birth_energy = self.birth_energy
        food_only = self.config.mortal_food_only
        newborn_food = self.config.mortal_birth_energy
        pos = person.y, person.x
        communal = self.resources and self._family_ration(pos)
        food_qi = 0
        if communal:
            food_qi = self.resources.withdraw_food_qi(pos, newborn_food)
            self.village_food[pos] -= newborn_food
        for parent_index, parent in enumerate((person, partner)):
            if food_only and not communal:
                parent.satiety -= (newborn_food + (parent_index if self.resources else 0)) // 2
            elif not food_only:
                parent.energy -= birth_energy // 2
            parent.wait = self.config.mortal_cooldown
        new_id = self.allocate_id()
        newborn = self._mortal(person.x, person.y, food_qi if food_only else birth_energy)
        if food_only:
            newborn.satiety = newborn_food
        self.people[new_id] = newborn
        return [{"type": "birth", "kind": "mortal", "id": new_id, "parent_id": key}]

    def _mortal_turn(self, qi, terrain, trees, key, person, herbivores, predators):
        config = self.config
        pos = person.y, person.x
        threats = () if predators is None else predators.population.items()
        threat = next((animal_id for animal_id, animal in threats if in_melee_range(person, animal, self.melee_range)
                       and animal.state != "fight"), None)
        if threat is not None:
            return self.fight_animal(qi, key, person, threat, predators)
        partner = self._birth_partner(key, person)
        if partner is not None:
            return self._birth(key, person, partner)
        if trees is not None and trees.energy[pos]:
            amount, event = trees.eat(pos, config.mortal_forage)
            person.energy += amount
            person.state = "work"
            return [event] if event else []
        prey = () if herbivores is None else herbivores.population.items()
        target = next((animal_id for animal_id, animal in prey if in_melee_range(person, animal, self.melee_range)
                       and person.combat.hp > animal.combat.hp), None)
        if target is not None and person.energy < config.mortal_birth_threshold:
            return self.fight_animal(qi, key, person, target, herbivores)
        amount = min(int(qi[pos]), config.mortal_forage)
        if amount and person.energy < config.mortal_birth_threshold:
            qi[pos] -= amount
            person.energy += amount
            person.state = "work"
        elif not amount and trees is not None:
            destination = next_food_step(terrain, trees.energy, pos, self.relief)
            if destination != pos:
                target = destination
                if self.resources and self.resources.roads and self.resources.roads.travel_enabled:
                    target = next(cell for cell, _, _ in walk(terrain, pos, None, self.relief) if trees.energy[cell])
                return self._walk_mortal(key, person, Choice("move", 0, destination, destination=target), terrain, terrain, {})
        return []

    @staticmethod
    def _damage(attacker, defender, config):
        return preview_strike(attacker.combat, defender.combat, attacker.energy,
                              config.mana_cost, config.mana_bonus).power

    def _risks(self, person, positions, predators, rivals=()):
        threats = [(enemy, self.config) for _, enemy in rivals]
        if predators is not None:
            threats.extend((enemy, predators.rules) for enemy in predators.population.values()
                           if abs(person.y - enemy.y) + abs(person.x - enemy.x) <= 5 + self.melee_range)
        hp = person.combat.hp
        risks = [(enemy.y, enemy.x, min(1.0, self._damage(enemy, person, rules) / hp))
                 for enemy, rules in threats]
        return {
            (y, x): max((severity / (1 + 1.8 * max(0, abs(y - ey) + abs(x - ex) - self.melee_range))
                         for ey, ex, severity in risks), default=0.0)
            for y, x in positions
        }

    @staticmethod
    def _escape_choices(paths, risks, pos):
        return [Choice("flee", 2.2 * (risks[pos] - risks[spot]) - 0.1, step=spot)
                for spot, (distance, _) in paths.items()
                if distance == 1 and risks[spot] < risks[pos]]

    def _combat_choices(self, person, enemy_id, enemy, action, drive, boldness, danger, *, hunt_for_food=False):
        config = self.config
        food_only = config.mortal_food_only and person.realm is None
        counter = preview_strike(enemy.combat, person.combat, enemy.energy, config.mana_cost, config.mana_bonus)
        incoming = counter.power
        hp = person.combat.hp
        if incoming >= hp:
            return []
        choices = []
        for boost in (False, True):
            strike = preview_strike(person.combat, enemy.combat, person.energy,
                                    config.mana_cost, config.mana_bonus, boost=boost)
            outgoing, spend = strike.hp_loss(enemy.combat.hp), strike.spent
            if boost and not spend:
                continue
            kill = outgoing >= enemy.combat.hp
            loot = (enemy.energy - counter.spent) * config.absorption_percent // 100 if kill else 0
            if not food_only and person.energy - spend + loot <= config.metabolism:
                continue
            gain = min(1.0, loot / (2 * config.metabolism + spend))
            if hunt_for_food:
                gain = min(1.0, enemy.combat.max_hp / (2 * config.mortal_forage)) if kill else 0.0
            harm = outgoing / enemy.combat.hp
            score = (0.1 + (0.48 + 0.26 * drive) * harm + (0.48 + drive / 3) * kill
                     + 0.4 * gain - (1.0 + 0.5 * (1 - boldness)) * incoming / hp
                     - (0.5 * spend / person.energy if spend else 0.0) - 0.8 * danger * (not kill))
            choices.append(Choice(action, score, target_id=enemy_id, use_mana=bool(spend)))
        return choices

    @staticmethod
    def _move(person, choice):
        person.y, person.x = choice.step
        person.state = "flee" if choice.action == "flee" else "move"

    def _walk_mortal(self, key, person, choice, terrain, passage, risks):
        roads = self.resources.roads if self.resources else None
        if roads and roads.travel_enabled:
            target = choice.destination or choice.step
            if choice.action == "flee":
                escape = [choice.step]
                nearby = nearby_paths(passage, choice.step, 1, self.relief)
                safer = [p for p in nearby if p in risks and risks[p] < risks[choice.step]]
                if safer:
                    escape.append(min(safer, key=risks.get))
                walked = roads.follow(key, person, escape)
            else:
                walked = roads.travel(key, person, target, passage, self.relief, risks)
            if walked:
                person.state = "flee" if choice.action == "flee" else "move"
                for cell in walked[:-1]:
                    roads.enter(cell, terrain)
                return [dict(type="road_walk", id=key, purpose=choice.action, cells=[[x,y] for y,x in walked])]
        self._move(person, choice)
        return []

    def _utility_mortal_turn(self, qi, terrain, trees, key, person, herbivores, predators, utility):
        config = self.config
        pos = person.y, person.x
        travel_grid = ground_passage(terrain, utility.weather)
        paths = nearby_paths(travel_grid, pos, relief=self.relief)
        raiders = [(i, p) for i,p in self.people.items() if p.realm is not None and faction(i) == "demonic"
                   and (p.y,p.x) in paths] if self.civ else ()
        risks = self._risks(person, paths, predators, raiders)
        choices = [Choice("idle", 0.0), *self._escape_choices(paths, risks, pos)]
        if self.civ:
            choices.extend(self.civ.home_choices(self, person, paths, terrain, qi, getattr(trees, "soil", None), risks))
        partner = self._birth_partner(key, person)
        if partner is not None:
            priority = 2.05 if self.resources else 1.45
            choices.append(Choice("birth", priority - 1.7 * risks[pos]))
        elif self.resources and person.age >= 12 and not person.wait and person.satiety >= 4:
            neighbors = []
            personal_reserve = (config.mortal_birth_energy + 1) // 2 + 4 * config.metabolism
            for mate_id, mate in self.people.items():
                spot = mate.y, mate.x
                if (mate_id == key or mate.realm is not None or mate.age < 12 or mate.wait
                        or mate.satiety < 4 or spot not in paths):
                    continue
                neighbors.append(spot)
                # One adult makes the trip so the pair does not swap places each turn.
                distance, step = paths[spot]
                if (config.mortal_food_only and mate_id < key and 1 < distance <= 4
                        and mate.satiety >= personal_reserve
                        and person.satiety - distance >= personal_reserve):
                    choices.append(Choice("meet_family", 1.82 - .06 * distance - 1.7 * risks[step], step, destination=spot))
            if neighbors:
                for home in self.village_food:
                    if home not in paths or not self._family_ration(home):
                        continue
                    distance, step = paths[home]
                    if any(abs(y-home[0])+abs(x-home[1]) <= 5 for y,x in neighbors):
                        choices.append(Choice("meet_family",1.85-.07*distance-1.7*risks[step],
                                              step if distance else None, destination=home))
        reserve = max(config.mortal_birth_threshold, self.birth_energy // 2 + 1, 3 * config.metabolism)
        food_reserve = person.satiety if config.mortal_food_only else person.energy
        hunger = max(0.0, 1 - food_reserve / reserve)
        forage = min(config.mortal_forage, max(0, reserve + config.metabolism - food_reserve))
        travel_budget = max(0, food_reserve - 1) // config.metabolism
        if config.mortal_food_only:
            # A starving mortal can walk while it can survive the HP cost before eating.
            travel_budget += person.combat.hp - 1
        harvest_food = config.mortal_food_only
        local_ration = min(self.village_food.get(pos, 0), self.granary_claims.get(key, forage))
        if forage:
            plants = None
            if trees is not None:
                plants = trees.food if harvest_food else trees.energy
            if self.config.village_food_growth:
                for spot, (distance, step) in paths.items():
                    available = self.village_food.get(spot, 0) if distance else local_ration
                    if available and distance <= travel_budget:
                        quality = min(1.0, available / forage)
                        if distance:
                            score = (0.51 + 0.73 * hunger) * quality - 0.15 - 0.07 * (distance - 1)
                            choices.append(Choice("seek_food", score - 1.3 * max(risks[spot], risks[step]), step=step, destination=spot))
                        else:
                            score = (0.55 + 0.7 * hunger) * quality - 1.3 * risks[pos]
                            choices.append(Choice("eat_village_food", score))
            resources = [(plants, "forage_tree")]
            if self.remains is not None:
                resources.append((self.remains.meat, "scavenge"))
            if not config.mortal_food_only:
                resources.insert(0, (qi, "forage"))
            for resource, action in resources:
                if resource is None:
                    continue
                for spot, (distance, step) in paths.items():
                    available = int(resource[spot])
                    if not available:
                        continue
                    if not distance:
                        score = (0.4 + 0.7 * hunger) * min(forage, available) / forage
                        choices.append(Choice(action, score - 1.3 * risks[pos]))
                    elif distance <= travel_budget:
                        quality = min(1.0, available / (3 * config.mortal_forage))
                        travel = 0.15 + 0.07 * (distance - 1)
                        score = (0.51 + 0.73 * hunger) * quality - travel
                        choices.append(Choice("seek_food", score - 1.3 * max(risks[spot], risks[step]), step=step, destination=spot))
        traits = utility.traits(key)
        targets = {}
        field_ecology = config.mortal_food_only and getattr(trees, "soil", None) is not None
        for group in (predators, herbivores):
            if group is None or (group is herbivores and not hunger):
                continue
            edible_game = field_ecology and group is herbivores
            for enemy_id, enemy in group.population.items():
                if enemy.state == "fight":
                    continue
                if in_melee_range(person, enemy, self.melee_range):
                    choices.extend(self._combat_choices(person, enemy_id, enemy, "hunt", hunger,
                                                        traits.boldness, risks[pos], hunt_for_food=edible_game))
                    targets[enemy_id] = group
                elif edible_game and hunger >= .5:
                    spot = enemy.y, enemy.x
                    if spot not in paths:
                        continue
                    distance, first = paths[spot]
                    if distance > min(3, travel_budget) or self._damage(person, enemy, config) < enemy.combat.hp:
                        continue
                    risk = self._damage(enemy, person, config) / person.combat.hp
                    if risk <= .5:
                        score = .38 + .43 * hunger - .08 * distance - .35 * risk
                        choices.append(Choice("pursue_game", score - max(risks[spot], risks[first]), first, enemy_id, destination=spot))
        order = None
        if self.civ and not self.resources and self.config.goap_enabled:
            self.civ.plans.pop(key, None)
            order = supply_order(self, person, key, paths, trees, risks)
            if order:
                choices.append(order[0])
        elif self.civ and not self.resources:
            choices.extend(self.civ.work_choices(self, person, key, paths, trees, risks))
        if self.resources and person.satiety <= 4 * config.metabolism:
            # Compare time to the first bite when a worker is already missing meals.
            # A long haul must not outrank eating food within reach.
            fields = [
                site for home, site in self.resources.sites.items()
                if site.kind == "village" and abs(home[0] - pos[0]) + abs(home[1] - pos[1]) <= 10
            ]
            for spot, (distance, step) in paths.items():
                if distance > travel_budget:
                    continue
                at_store = self.village_food.get(spot, 0) if distance else local_ration
                if at_store:
                    meal = "eat_village_food"
                elif trees.food[spot]:
                    meal = "forage_tree"
                elif self.remains and self.remains.meat[spot]:
                    meal = "scavenge"
                elif any(self.resources.can_tend(spot, site) for site in fields) and field_food(spot,terrain,qi,trees.soil,1,weather=utility.weather):
                    meal = "eat_field"
                else:
                    continue
                score = 2.15 - .17 * distance - 1.6 * max(risks[spot], risks[step or pos])
                choices.append(Choice("seek_food" if distance else meal, score, step if distance else None, destination=spot))
        job = self.resources.order(key, person, paths, risks) if self.resources else None
        if job:
            choices.append(job[0])
        if utility.weather:
            choices.extend(utility.refuge(paths, self.villages.__contains__,
                                          min(1., person.satiety / max(1, 6*config.metabolism)), risks))
        choice = utility.choose(key, travel_grid, pos, choices, "mortal")
        if choice.action == "shelter" and choice.step is None:
            person.state = "shelter"
            return []
        if choice.action == "resource_job":
            if choice.step is None:
                return self.resources.perform(key, person, job[1], qi)
        if choice.action == "supply_village":
            choice = ground_supply(self, key, pos, order, paths, trees)
        if choice.step is not None:
            return self._walk_mortal(key, person, choice, terrain, travel_grid, risks)
        elif choice.action in ("harvest_food", "deposit_food"):
            return self.civ.job(self, person, key, choice.action, trees)
        elif choice.action == "birth":
            return self._birth(key, person, partner)
        elif choice.action == "hunt":
            return self.fight_animal(qi, key, person, choice.target_id, targets[choice.target_id],
                                     person_boost=choice.use_mana)
        elif choice.action == "scavenge":
            amount, energy = self.remains.take("meat", *pos, forage)
            person.satiety = min(self._mortal_satiety_limit, person.satiety + amount)
            person.energy += energy
            person.state = "scavenge"
        elif choice.action == "eat_field":
            amount = field_food(pos,terrain,qi,trees.soil,forage,harvest=True,weather=utility.weather)
            person.satiety += amount
            person.state = "work"
            self.resources.food_in += amount
            self.resources.food_out += amount
            return [dict(type="eat_field",id=key,x=person.x,y=person.y,amount=amount)]
        elif choice.action == "eat_village_food":
            amount = min(local_ration, forage)
            if self.resources:
                person.energy += self.resources.withdraw_food_qi(pos, amount)
            self.village_food[pos] -= amount
            person.satiety = min(self._mortal_satiety_limit, person.satiety + amount)
            person.state = "work"
            if amount:
                return [dict(type="granary_meal", id=key, x=person.x, y=person.y, amount=amount)]
        elif choice.action == "forage_tree":
            if harvest_food:
                amount, event = trees.harvest(pos, forage), None
            else:
                amount, event = trees.eat(pos, forage)
                person.energy += amount
            if config.mortal_food_only:
                person.satiety = min(self._mortal_satiety_limit, person.satiety + amount)
            person.state = "work"
            return [event] if event else []
        elif choice.action == "forage":
            amount = min(int(qi[pos]), forage)
            qi[pos] -= amount
            person.energy += amount
            person.state = "work"
        return []

    def _utility_cultivator_turn(self, qi, terrain, key, person, struck, acted, predators, utility, rng=None):
        config = self.config
        pos = person.y, person.x
        realm = person.realm
        traits = utility.traits(key)
        paths = nearby_paths(terrain, pos, relief=self.relief)
        rivals = [(other_id, other) for other_id, other in self.people.items()
                  if other_id != key and other_id != struck and other_id not in acted
                  and other.realm is not None and in_melee_range(person, other, self.melee_range)
                  and (faction(key) != faction(other_id) if self.civ else terrain[other.y, other.x] in (2, 3))]
        risks = self._risks(person, paths, predators, rivals)
        choices = [Choice("idle", 0.0), *self._escape_choices(paths, risks, pos)]
        progress = utility.progress.get(key, 0)
        final_realm = realm == Realm.GOLDEN_CORE
        required = 0 if final_realm else PRACTICE_REQUIRED[realm]
        next_realm = self.rules.breakthrough(realm, person.energy)
        if progress >= required and next_realm != realm:
            choices.append(Choice("breakthrough", 2.4 + 0.2 * traits.ambition - 1.8 * risks[pos]))

        threshold = config.thresholds[-1 if final_realm else realm]
        upkeep = config.metabolism
        reserve = max(3 * upkeep, threshold + (0 if final_realm else upkeep))
        shortfall = max(0, reserve - person.energy)
        upkeep_urgency = max(0.0, 1 - person.energy / (3 * upkeep))
        practicing = progress < required
        intake, progress_gain = 0, 0
        for spot, (distance, step) in paths.items():
            rank = TERRAIN_PRACTICE[int(terrain[spot])]
            site, stored = self.sects.get(spot, (None, 0))
            if site is not None and self.civ and (site in self.civ.repair_at or self.civ.owners[site] != faction(key)):
                stored = 0
            available = int(qi[spot]) + stored
            if config.gather_range > 1 and available < max(reserve, config.uptake[realm], (rank+1)*upkeep):
                available = stored + sum(int(qi[cell]) for cell, _ in _gather_tiles(qi.shape, spot, config.gather_range))
            limit = min(config.uptake[realm], max(upkeep, config.uptake[realm] * rank // 3))
            collect = min(available, limit, shortfall)
            practice = max(0, min(rank, available // upkeep - 1, required - progress))
            immediate = (0.45 + upkeep_urgency) * collect / config.uptake[realm]
            site = 0.2 * min(1.0, available / reserve) if shortfall > upkeep or practicing else 0.0
            home_bonus = .25 if key in self.domains and self.domains[key][:2] == (spot[1],spot[0]) else 0.
            score = home_bonus + immediate + site + (0.70 + 0.15 * traits.ambition) * practice / 3
            if distance:
                if config.cultivator_mana_only or person.energy > upkeep * distance:
                    choices.append(Choice("seek_qi", score - 0.14 * distance
                                          - 1.25 * max(risks[step], risks[spot]), step=step))
            elif collect or practice:
                choices.append(Choice("cultivate", score - 1.25 * risks[pos]))
                intake, progress_gain = collect, practice

        for other_id, other in rivals:
            if self.civ or terrain[pos] in (2, 3):
                choices.extend(self._combat_choices(person, other_id, other, "fight", traits.ambition,
                                                    traits.boldness, risks[pos]))
        civic_paths = paths
        if key in self.domains:
            x,y,_ = self.domains[key]
            home = (y,x)
            if home in paths and paths[home][0] >= 2:
                choices.append(Choice("seek_qi", .55 + .12*paths[home][0],
                                      step=paths[home][1]))
        if self.civ and key not in self.yao:
            if realm >= Realm.FOUNDATION and self.config.sects_enabled:
                civic_paths = nearby_paths(terrain, pos, max_distance=10, relief=self.relief)
            choices.extend(self.civ.objectives(self, key, person, paths, acted, civic_paths))
            if civic_paths is not paths and not (self.resources and any(
                    site.kind == "sect" and site.owner == faction(key) and q in civic_paths
                    for q,site in self.resources.sites.items())):
                choices.extend(self.civ.strategic_choices(self, key, person, civic_paths, terrain))
        if predators is not None:
            for enemy_id, enemy in predators.population.items():
                if in_melee_range(person, enemy, self.melee_range) and enemy.state != "fight":
                    choices.extend(self._combat_choices(person, enemy_id, enemy, "hunt", traits.ambition,
                                                        traits.boldness, risks[pos]))

        job = self.resources.order(key, person, paths, risks) if self.resources else None
        if job:
            choices.append(job[0])
        choice = utility.choose(key, terrain, pos, choices, "cultivator")
        if choice.action == "resource_job":
            if choice.step is None:
                return self.resources.perform(key, person, job[1], qi)
            self._move(person, choice)
            return []
        if self.civ and self.config.goap_enabled:
            self.civ.plans.pop(key, None)
            choice = ground_site(self, key, choice, pos, civic_paths, acted, terrain.shape[1])
        if choice.step is not None:
            self._move(person, choice)
        elif choice.action in ("village_burn", "village_defend", "sect_raid", "demonic_drain", "recover"):
            return self.civ.act(self, qi, key, person, choice, utility)
        elif choice.action == "found_sect":
            person.state = "work"  # The end-of-turn settlement pass confirms the claim.
        elif choice.action == "breakthrough":
            utility.progress.pop(key, None)
            return self._attempt_breakthrough(key, person, next_realm, rng)
        elif choice.action == "fight":
            acted.add(choice.target_id)
            return self._duel(qi, key, person, choice.target_id, self.people[choice.target_id],
                              first_boost=choice.use_mana)
        elif choice.action == "hunt":
            return self.fight_animal(qi, key, person, choice.target_id, predators, person_boost=choice.use_mana)
        elif choice.action == "cultivate":
            if pos in self.sects:
                sect_id, stored = self.sects[pos]
                accessible = not self.civ or (sect_id not in self.civ.repair_at and
                                               self.civ.owners[sect_id] == faction(key))
                withdrawn = min(stored, intake) if accessible else 0
                self.sects[pos] = (sect_id, stored - withdrawn)
                intake -= withdrawn
                person.energy += withdrawn
            person.state = "cultivate"
            if progress_gain:
                utility.progress[key] = progress + progress_gain
            return self._gather_for_person(qi, person, key, intake)
        return []

    def _attempt_breakthrough(self, key, person, next_realm, rng):
        realm = person.realm
        self._promote(person, next_realm)
        if self.config.breakthrough_trials:
            self.settling_until[key] = person.age + self.config.stabilization_ticks
            person.state = "stabilize"
            chance = (self.config.demonic_trial_percent if self.civ and faction(key) == "demonic"
                      else self.config.trial_percent)
            if chance == 100 or (chance and rng.integers(100) < chance):
                self.storms.add(key)
        return [{"type": "breakthrough", "id": key, "x": person.x, "y": person.y,
                 "from": realm.name.lower(), "to": next_realm.name.lower()}]

    def _resolve_breakthrough_trial(self, qi, key, person):
        next_realm = person.realm
        events = []
        pos = person.y, person.x
        tiles = _gather_tiles(qi.shape, pos, self.config.gather_range)
        available = sum(int(qi[cell]) for cell, _ in tiles)
        # First ascent draws a quarter of local mean density, second draws half.
        charge = breakthrough_charge(available, len(tiles), next_realm)
        if not charge:
            return events
        # The intended charge determines formation time, never an instant withdrawal.
        self.active_trials[key] = dict(total=0, remaining=0, waves=0, sent=0, next_bolt=person.age,
                                       reserve=person.energy, forming=charge,
                                       form_until=person.age+(charge-1)//STORM_INTAKE)
        return self._weather_trial(qi, key, person)

    def _weather_trial(self, qi, key, person):
        cloud = self.active_trials[key]
        pos = person.y, person.x
        person.state = "ward"
        breathing = person.age < cloud["next_bolt"]
        reach = self.config.gather_range
        # The cloud extends one cell beyond the body's gathering radius.
        tiles = _gather_tiles(qi.shape, pos, reach+1)
        offset = (person.age + key) % len(tiles)
        body_gain = cloud_gain = 0
        cloud_limit = min(STORM_INTAKE, cloud.get("forming", STORM_INTAKE))
        sources = []
        for cell, weight in tiles[offset:] + tiles[:offset]:
            distance = reach + 1 - weight
            inner = max(0, reach-distance)
            outer = 1 + distance
            want_body = min(inner, WARD_INTAKE - body_gain)
            want_cloud = min(outer, cloud_limit - cloud_gain)
            demand = want_body + want_cloud
            if not demand:
                continue
            ambient = int(qi[cell])
            stock = min(ambient, demand)
            if not stock:
                continue
            share, remainder = divmod(stock * want_body, demand)
            share += int((person.age + key + cell[0] + cell[1]) % demand < remainder)
            cloud_take = stock - share
            qi[cell] -= stock
            if self.sample_field:
                self.sample_field(cell, share, "body", key, person, ambient, cloud_take)
            body_gain += share
            cloud_gain += cloud_take
            if self.trace_gathering:
                sources.append([cell[1], cell[0], share, stock-share])
        person.energy += body_gain
        cloud["remaining"] += cloud_gain
        cloud["drawn"] = cloud.get("drawn", 0) + cloud_gain
        exchange = dict(type="trial_draw", id=key, x=person.x, y=person.y,
                        body_gain=body_gain, cloud_gain=cloud_gain)
        if sources:
            exchange["sources"] = sources
        if "forming" in cloud:
            cloud["forming"] -= cloud_gain
            cloud["total"] += cloud_gain
            cloud["drawn"] -= cloud_gain  # Opening charge is reported separately.
            if cloud["forming"] and person.age < cloud["form_until"]:
                return [exchange]
            del cloud["forming"]
            if not cloud["remaining"]:
                del self.active_trials[key]
                person.state = "idle"
                return [exchange]
            cloud["waves"] = min(3, cloud["remaining"])
        if breathing:
            # With a comfortable reserve, push back against the cloud between bolts.
            resistance = self.config.resistance[person.realm - 1]
            spare = person.energy - (cloud["remaining"] + resistance - 1) // resistance
            counter = min(3, spare // 2, cloud["remaining"] - (cloud["waves"] - cloud["sent"]))
            if counter > 0:
                person.energy -= counter
                cloud["remaining"] -= counter
                return [exchange, dict(type="trial_counter", id=key, x=person.x, y=person.y, amount=counter),
                        self._burst(qi, person, 2 * counter)]
            return [exchange, dict(type="trial_breath", id=key, x=person.x, y=person.y, amount=body_gain)]
        left = cloud["waves"] - cloud["sent"]
        bolt = cloud["remaining"] if left == 1 else max(1, cloud["remaining"] // (left+1))
        cloud["remaining"] -= bolt
        cloud["sent"] += 1
        cloud["next_bolt"] = person.age + 2
        resistance = self.config.resistance[person.realm - 1]
        cost = (bolt + resistance - 1) // resistance
        blocked = person.energy >= cost
        spent = cost if blocked else 0
        person.energy -= spent
        final = left == 1
        # A successful final seal retains the last bolt. Other bolts dissipate.
        retained = bolt if final and blocked else 0
        person.energy += retained
        events = [exchange, dict(type="trial_bolt", id=key, x=person.x, y=person.y,
                       wave=cloud["sent"], waves=cloud["waves"], bolt=bolt, blocked=blocked,
                       shield_spent=spent, retained=retained, remaining=cloud["remaining"])]
        released = spent + bolt - retained
        if released:
            events.append(self._burst(qi, person, released))
        if blocked and not final:
            return events
        events.append(dict(type="breakthrough_trial", id=key, x=person.x, y=person.y,
                           strike=cloud["total"], reserve=cloud["reserve"], survived=blocked,
                           realm=person.realm.name.lower(), target_realm=person.realm.name.lower(),
                           waves_faced=cloud["sent"], cloud_drawn=cloud["drawn"]))
        if blocked:
            del self.active_trials[key]
            person.state = "idle"
        else:
            events.extend(self._death(qi, key, "breakthrough_trial", person.energy))
        return events

    def tribulation_target(self, region, entity_id=None):
        x, y, w, h = region
        return next(((key, p) for key, p in self.people.items() if p.realm is not None
                     and (entity_id is None or key == entity_id)
                     and x <= p.x < x + w and y <= p.y < y + h), None)

    def tribulation(self, qi, region, entity_id=None):
        x, y, w, h = region
        target = self.tribulation_target(region,entity_id)
        local = qi[y:y+h, x:x+w]
        strike = self.config.strike
        if target is None or int(local.sum()) < strike:
            raise ValueError("Tribulation requires a cultivator and enough regional qi")
        key, person = target
        remaining = strike
        for row in local:
            for column in range(row.size):
                amount = min(remaining, int(row[column]))
                row[column] -= amount
                remaining -= amount
                if remaining == 0:
                    break
            if remaining == 0:
                break
        events = [
            {"type": "tribulation_strike", "charge": strike, "target_id": key, "x": person.x, "y": person.y},
            {"type": "tribulation_result", "target_id": key, "survived": False},
        ]
        if self.remains is None:
            events.extend(self._death(qi, key, "tribulation", person.energy + strike))
        else:
            events.append(self._burst(qi, person, strike))
            events.extend(self._death(qi, key, "tribulation", person.energy))
        return key, events

    def _duel(self, qi, key, person, other_key, other, *, first_boost=True):
        config = self.config
        outcome = resolve_combat(
            person.combat, other.combat, first_qi=person.energy, second_qi=other.energy,
            mana_cost=config.mana_cost, mana_bonus=config.mana_bonus,
            absorption_percent=config.absorption_percent, first_boost=first_boost,
        )
        events = [contact_event(key, person, other_key, other, outcome.damage.damage_to_second,
                                outcome.damage.damage_to_first)]
        for actor_id, actor, enemy_id, enemy, spent, after, release in (
            (key, person, other_key, other, outcome.first_spent, outcome.first_qi, outcome.first_release),
            (other_key, other, key, person, outcome.second_spent, outcome.second_qi, outcome.second_release),
        ):
            record_qi_strike(events[0], actor_id, actor, spent)
            actor.state = "fight"
            actor.energy = after
            qi[actor.y, actor.x] += spent
            if not actor.combat.alive:
                if enemy.combat.alive:
                    events.append({"type": "kill", "killer_id": enemy_id, "target_id": actor_id,
                                   "absorbed": outcome.absorbed})
                events.extend(self._death(qi, actor_id, "combat", release - spent))
        return events

    def fight_animal(self, qi, key, person, animal_id, group, *, attacking_animal=False,
                     animal_boost=True, person_boost=True):
        animal = group.population[animal_id]
        config = group.rules if attacking_animal else self.config
        outcome = resolve_combat(
            person.combat, animal.combat, first_qi=person.energy, second_qi=animal.energy,
            mana_cost=config.mana_cost, mana_bonus=config.mana_bonus,
            absorption_percent=config.absorption_percent, first_boost=person_boost, second_boost=animal_boost,
        )
        to_person, to_animal = outcome.damage
        if attacking_animal:
            events = [contact_event(animal_id, animal, key, person, to_person, to_animal)]
        else:
            events = [contact_event(key, person, animal_id, animal, to_animal, to_person)]
        record_qi_strike(events[0], key, person, outcome.first_spent)
        record_qi_strike(events[0], animal_id, animal, outcome.second_spent)
        person.state = "work" if person.realm is None else "fight"
        animal.state = "fight" if group.kind == "predator" else "flee"
        person.energy, animal.energy = outcome.first_qi, outcome.second_qi
        qi[person.y, person.x] += outcome.first_spent
        qi[animal.y, animal.x] += outcome.second_spent
        animal.energy += outcome.second_release - outcome.second_spent
        if not person.combat.alive:
            if animal.combat.alive:
                events.append({"type": "kill", "killer_id": animal_id, "target_id": key,
                               "absorbed": outcome.absorbed})
            events.extend(self._death(qi, key, "combat", outcome.first_release - outcome.first_spent))
        if not animal.combat.alive:
            if person.combat.alive:
                if group.remains is None and self.config.mortal_food_only and person.realm is None:
                    person.satiety = min(self._mortal_satiety_limit,
                                         person.satiety + self.config.mortal_forage)
                events.append({"type": "kill", "killer_id": key, "target_id": animal_id,
                               "absorbed": outcome.absorbed})
            events.append(group._death(animal_id, qi, "hunted" if group.kind == "herbivore" else "combat"))
        return events

    def tick(self, qi, terrain, rng, struck=None, trees=None, herbivores=None, predators=None, *, utility=None):
        events = []
        if self.civ:
            self.civ.begin()
            self.civ.plans.clear()
        for key, person in list(self.people.items()):
            if (person.realm is None and not self.config.mortal_ecology) or key == struck:
                continue
            person.age += 1
            person.wait = max(0, person.wait - 1)
            if person.realm is None and self.config.mortal_food_only:
                provisions = person.satiety
                upkeep = self.config.metabolism
                ration = 0
                pos = person.y, person.x
                if self.resources and provisions < 5 * upkeep:
                    # Fill a short travel reserve only while physically at a stocked depot.
                    packed = min(self.village_food.get(pos, 0), min(self._mortal_satiety_limit, 11 * upkeep) - provisions)
                    if packed > 0:
                        person.energy += self.resources.withdraw_food_qi(pos, packed)
                        self.village_food[pos] -= packed
                        provisions += packed
                        events.append(dict(type="take_rations", id=key, x=person.x, y=person.y, amount=packed))
                if self.resources and provisions < 4 * upkeep:
                    load = self.resources.cargo.get(key)
                    if load and load[0] == "food":
                        item,count,energy,home = load
                        steps_home = abs(home[0]-person.y) + abs(home[1]-person.x)
                        needed = min(self._mortal_satiety_limit,(steps_home+3)*upkeep)
                        ration = min(count,max(upkeep,needed-provisions))
                        share = energy*ration//count
                        person.energy += share
                        provisions += ration
                        self.resources.food_out += ration
                        if ration == count:
                            del self.resources.cargo[key]
                        else:
                            self.resources.cargo[key] = (item,count-ration,energy-share,home)
                        events.append(dict(type="eat_cargo",id=key,x=person.x,y=person.y,amount=ration))
                if self.civ and provisions <= upkeep and self.civ.cargo.get(key, 0):
                    ration = min(self.civ.cargo[key], max(1, upkeep - provisions))
                    self.civ.cargo[key] -= ration
                    provisions += ration
                    events.append(dict(type="eat_cargo", id=key, x=person.x, y=person.y, amount=ration))
                person.satiety = max(0, provisions - upkeep)
                missed_meal = provisions < upkeep
                if missed_meal:
                    person.combat.hp -= 1
                starved = not person.combat.alive
            else:
                spent = min(person.energy, self.config.metabolism)
                person.energy -= spent
                qi[person.y, person.x] += spent
                starved = not person.energy and not (
                    person.realm is not None and self.config.cultivator_mana_only
                )
            lifespan = self.config.mortal_lifespan if person.realm is None else self.config.lifespan[person.realm]
            if starved or person.age >= lifespan:
                cause = "starvation" if starved else "old_age"
                events.extend(self._death(qi, key, cause, person.energy))
        if self.config.mortal_ecology:
            events.extend(self._settlements(qi, terrain, collect=False, trees=trees))
        incoming = self.skirmish.shots
        fired = []
        acted = set()
        for key, person in list(self.people.items()):
            if key in acted or key == struck or key not in self.people:
                continue
            person.state = "idle"
            if key in self.active_trials:
                events.extend(self._weather_trial(qi, key, person))
                acted.add(key)
                continue
            if key in self.settling_until:
                person.state = "stabilize"
                if person.age >= self.settling_until[key]:
                    del self.settling_until[key]
                    person.state = "idle"
                    if key in self.storms:
                        self.storms.remove(key)
                        events.extend(self._resolve_breakthrough_trial(qi, key, person))
                acted.add(key)
                continue
            if utility is not None and self.civ:
                if person.realm is None:
                    pos = person.y, person.x
                    alarm = self.skirmish.flee(ground_passage(terrain, utility.weather), key, person,
                                               sheltered=pos in self.villages or pos in self.sects,
                                               roads=self.resources.roads if self.resources else None)
                    if alarm:
                        events.append(alarm)
                        if alarm.get("cells"):
                            for x,y in alarm["cells"]:
                                self.resources.roads.enter((y,x), terrain)
                            events.append(dict(type="road_walk", id=key, purpose="flee", cells=alarm["cells"]))
                        if self.resources and key in self.resources.cargo and (
                            alarm["from_x"], alarm["from_y"]
                        ) != (alarm["x"], alarm["y"]):
                            origin = alarm["from_y"], alarm["from_x"]
                            drop = self.resources.drop_load(key, origin)
                            if "threat_id" in alarm:
                                drop["threat_id"] = alarm["threat_id"]
                            events.append(drop)
                        acted.add(key)
                        continue
                else:
                    volley = self.skirmish.turn(self, terrain, key, person, incoming, fired)
                    if volley is not None:
                        events.extend(volley)
                        acted.add(key)
                        continue
            if person.realm is None:
                local = (person.y, person.x)
                seed_qi = 0
                if self.config.mortal_food_only and not self.config.cultivator_mana_only:
                    seed_qi = max(0, 2 * self.config.metabolism - person.energy)
                # Households finish caring for a newborn before beginning cultivation.
                ready = not self.resources or (
                    person.age >= 12 and person.satiety >= 4 * self.config.metabolism and not person.wait
                )
                if (ready and terrain[local] != 1 and self.config.awaken_per_million and int(qi[local]) >= seed_qi
                        and rng.integers(1_000_000) < self.config.awaken_per_million):
                    qi[local] -= seed_qi
                    person.energy += seed_qi
                    self._promote(person, Realm.QI_REFINING)
                    events.append({"type": "awaken", "id": key})
                elif self.config.mortal_ecology:
                    if utility is None:
                        events.extend(self._mortal_turn(qi, terrain, trees, key, person, herbivores, predators))
                    else:
                        events.extend(self._utility_mortal_turn(qi, terrain, trees, key, person, herbivores,
                                                                predators, utility))
                if self.resources and self.resources.roads and (person.y,person.x) != local:
                    self.resources.roads.enter((person.y,person.x), terrain)
                continue
            if utility is not None:
                events.extend(self._utility_cultivator_turn(qi, terrain, key, person, struck, acted, predators, utility, rng))
                acted.add(key)
                continue
            next_realm = self.rules.breakthrough(person.realm, person.energy)
            rival = next(((other_id, other) for other_id, other in self.people.items()
                          if other_id != key and other_id != struck and other_id not in acted
                          and other.realm is not None and in_melee_range(person, other, self.melee_range)
                          and terrain[person.y, person.x] in (2, 3)), None)
            utilities = {"breakthrough": 3 if next_realm != person.realm else 0,
                         "fight": 2 if rival else 0, "cultivate": 1}
            animals = () if predators is None else predators.population.items()
            threat = next((animal_id for animal_id, animal in animals
                           if in_melee_range(person, animal, self.melee_range)), None)
            utilities["hunt"] = 2 if threat is not None else 0
            action = max(utilities, key=utilities.get)
            if action == "breakthrough":
                events.extend(self._attempt_breakthrough(key, person, next_realm, rng))
            elif action == "fight":
                other_id, other = rival
                acted.add(other_id)
                events.extend(self._duel(qi, key, person, other_id, other))
            elif action == "hunt":
                events.extend(self.fight_animal(qi, key, person, threat, predators))
            else:
                pos = person.y, person.x
                limit = self.config.uptake[person.realm]
                if pos in self.sects:
                    sect_id, stored = self.sects[pos]
                    withdrawn = min(stored, limit)
                    self.sects[pos] = (sect_id, stored - withdrawn)
                    person.energy += withdrawn
                    limit -= withdrawn
                events.extend(self._gather_for_person(qi, person, key, limit))
                person.state = "cultivate"
            acted.add(key)
        events.extend(self.skirmish.land(self, terrain, qi, incoming, fired))
        self.skirmish.shots = fired
        if self.config.mortal_ecology:
            events.extend(self._settlements(qi, terrain, collect=True))
        if self.config.cultivator_mana_only or self.config.mortal_food_only:
            for key, person in list(self.people.items()):
                if person.realm is None:
                    if not self.config.mortal_food_only:
                        continue
                    local = (person.y, person.x)
                    capacity = self.config.mortal_birth_threshold + self.config.mortal_birth_energy
                    excess = max(0, person.energy - capacity)
                    person.energy -= excess
                    qi[local] += excess
                    if self.config.mortal_passive_mana and not person.energy and qi[local]:
                        qi[local] -= 1
                        person.energy = 1
                    grace_ticks = self.config.mortal_mana_grace_ticks
                elif self.config.cultivator_mana_only:
                    grace_ticks = self.config.cultivator_mana_grace_ticks
                else:
                    continue
                person.mana_empty_ticks = 0 if person.energy else person.mana_empty_ticks + 1
                if person.mana_empty_ticks >= grace_ticks:
                    events.extend(self._death(qi, key, "mana_depletion", 0))
        return events

    def entities(self):
        records = []
        for key, person in self.people.items():
            record = {"id": key, "kind": "mortal", "x": person.x, "y": person.y,
                      "energy": person.energy, "state": person.state,
                      "hp": person.combat.hp, "max_hp": person.combat.max_hp,
                      "attack": person.combat.attack, "defense": person.combat.defense}
            if person.realm is not None:
                record.update(kind="cultivator", realm=person.realm.name.lower(), tribe="heaven")
                if key in self.active_trials:
                    cloud = self.active_trials[key]
                    record.update(cloud_qi=cloud["remaining"], cloud_total=cloud["total"],
                                  trial_wave=cloud["sent"], trial_waves=cloud["waves"])
                if key in self.settling_until:
                    record["stabilization_left"] = self.settling_until[key] - person.age
                    record["stabilization_total"] = self.config.stabilization_ticks
                    record["storm_gathering"] = key in self.storms
                if self.config.cultivator_mana_only:
                    record["mana_empty_ticks"] = person.mana_empty_ticks
            elif self.config.mortal_food_only:
                record["satiety"] = person.satiety
                record["mana_empty_ticks"] = person.mana_empty_ticks
            if self.civ:
                record["faction"] = faction(key) if person.realm is not None else "commoner"
                if key in self.civ.plans:
                    record["plan_goal"], record["plan_step"], record["plan_target"] = self.civ.plans[key]
                if person.realm is None:
                    record["cargo"] = self.civ.cargo.get(key, 0)
            if self.resources and key in self.resources.cargo:
                item, amount, _, home = self.resources.cargo[key]
                record.update(cargo_item=item,cargo=amount,destination=[home[1],home[0]])
            if key in self.yao:
                record["tribe"] = "yao"
                if key in self.domains:
                    x,y,site = self.domains[key]
                    record["domain"] = dict(x=x,y=y,site=site)
            records.append(record)
        for (y, x), key in self.villages.items():
            record = {"id": key, "kind": "village", "x": x, "y": y, "energy": 0, "state": "idle"}
            if self.config.village_food_growth:
                record["food"] = self.village_food.get((y, x), 0)
            if self.civ and key in self.civ.repair_at:
                record["state"] = "damaged"
            records.append(record)
        records.extend({"id": key, "kind": "sect", "x": x, "y": y, "energy": energy, "state": "idle"}
                       | ({"faction": self.civ.owners[key],
                           "state": "damaged" if key in self.civ.repair_at else "idle"} if self.civ else {})
                       for (y, x), (key, energy) in self.sects.items())
        if self.resources:
            for rec in records:
                if rec["kind"] in ("village","sect"):
                    pos = rec["y"],rec["x"]
                    site = self.resources.sites[pos]
                    rec.update(wood=site.stock["wood"],stone=site.stock["stone"],food=self.village_food[pos],
                               field=[site.field[1],site.field[0]],decoration=site.decoration)
            records.extend(self.resources.project_records())
            self.resources.describe_stores(records)
        return records
