"""Mortal awakening, cultivation, and personal conflict."""

from dataclasses import dataclass
from collections import defaultdict

from .combat import CombatStats, attack_damage, in_melee_range, resolve_combat
from .blueprints import resilient_stats
from .cultivation import CultivationRules, Realm
from .herbivores import next_food_step
from .entity_table import EntityTable
from .utility import Choice, nearby_paths


PRACTICE_REQUIRED = (12, 24)
TERRAIN_PRACTICE = {0: 1, 2: 2, 3: 3}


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

    def __post_init__(self):
        CultivationRules(self.thresholds, self.resistance)
        for name in ("uptake", "max_hp", "attack", "defense", "lifespan",
                     "thresholds", "resistance"):
            values = tuple(getattr(self, name))
            length = 2 if name == "thresholds" else len(Realm)
            if len(values) != length or any(type(v) is not int or not 0 < v < 2**63 for v in values):
                raise ValueError(f"Invalid realm values for {name}")
            if name != "resistance" and any(a >= b for a, b in zip(values, values[1:])):
                raise ValueError(f"{name} must increase with realm")
            object.__setattr__(self, name, values)
        object.__setattr__(self, "initial_mortals", tuple(tuple(entry) for entry in self.initial_mortals))
        for name, minimum, maximum in (
            ("awaken_per_million", 0, 1_000_000), ("strike", 1, 2**63 - 1),
            ("burst_radius", 0, 2**63 - 1), ("mana_cost", 1, 2**63 - 1),
            ("mana_bonus", 0, 2**63 - 1), ("absorption_percent", 0, 100),
            ("metabolism", 1, 2**63 - 1),
            ("mortal_lifespan", 1, 2**63 - 1), ("mortal_forage", 1, 2**63 - 1),
            ("mortal_birth_threshold", 1, 2**63 - 1), ("mortal_birth_energy", 2, 2**63 - 1),
            ("mortal_cooldown", 1, 2**63 - 1), ("village_minimum", 2, 2**63 - 1),
            ("sect_uptake", 1, 2**63 - 1), ("sect_capacity", 1, 2**63 - 1),
        ):
            value = getattr(self, name)
            if type(value) is not int or not minimum <= value <= maximum:
                raise ValueError(f"Invalid {name}")
        if any(type(flag) is not bool for flag in (self.mortal_ecology, self.villages_enabled,
                                                  self.sects_enabled)) or self.mortal_birth_energy % 2 or (
            self.mortal_birth_energy // 2 >= self.mortal_birth_threshold
        ):
            raise ValueError("Invalid mortal ecology or birth energy")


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


class Cultivators:
    melee_range = 0
    blueprints = None

    def __init__(self, qi, terrain, config, allocate_id):
        self.config = config
        self.rules = CultivationRules(config.thresholds, config.resistance)
        self.people = EntityTable()
        self.allocate_id = allocate_id
        self.villages = {}
        self.sects = {}
        height, width = qi.shape
        for x, y, energy in config.initial_mortals:
            if not (all(type(v) is int for v in (x, y, energy)) and 0 <= x < width
                    and 0 <= y < height and terrain[y, x] != 1 and 0 < energy <= int(qi[y, x])):
                raise ValueError("Invalid initial mortal")
            qi[y, x] -= energy
            self.people[allocate_id()] = self._mortal(x, y, energy)

    def _mortal(self, x, y, energy):
        hp, attack, defense = 10, 2, 1
        if self.blueprints is not None and self.blueprints.resilient("mortal"):
            hp, attack, defense = resilient_stats("mortal", hp, attack, defense)
        return Person(x, y, energy, combat=CombatStats(hp, hp, attack, defense),
                      resilient_cultivator=(self.blueprints is not None and self.blueprints.resilient("cultivator")))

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
        maximum, attack, defense = config.max_hp[realm], config.attack[realm], config.defense[realm]
        if person.resilient_cultivator:
            maximum, attack, defense = resilient_stats("cultivator", maximum, attack, defense)
        hp = maximum if person.realm is None else person.combat.hp + maximum - person.combat.max_hp
        person.realm = realm
        person.combat = CombatStats(hp, maximum, attack, defense)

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
        if person.realm is None:
            qi[person.y, person.x] += amount
        else:
            events.append(self._burst(qi, person, amount))
        self.people.remove(key)
        return events

    def flood(self, qi, terrain):
        events = []
        for key, person in list(self.people.items()):
            if terrain[person.y, person.x] == 1:
                events.extend(self._death(qi, key, "landslide", person.energy))
        return events

    def _settlements(self, qi, terrain, *, collect):
        mortals = defaultdict(list)
        cultivators = defaultdict(list)
        for key, person in self.people.items():
            (mortals if person.realm is None else cultivators)[person.y, person.x].append((key, person))
        events = []
        for pos, key in list(self.villages.items()):
            if pos not in mortals:
                del self.villages[pos]
                events.append({"type": "village_abandon", "id": key, "x": pos[1], "y": pos[0]})
        for pos, occupants in sorted(mortals.items()):
            if self.config.villages_enabled and len(occupants) >= self.config.village_minimum and pos not in self.villages:
                key = self.villages[pos] = self.allocate_id()
                events.append({"type": "village_found", "id": key, "x": pos[1], "y": pos[0]})
        for pos, (key, energy) in list(self.sects.items()):
            if pos not in cultivators:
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
            if founder is not None and pos not in self.sects and near_vein:
                key = self.allocate_id()
                self.sects[pos] = (key, 0)
                events.append({"type": "sect_found", "id": key, "founder_id": founder, "x": x, "y": y})
            if pos in self.sects:
                key, energy = self.sects[pos]
                amount = min(int(qi[pos]), self.config.sect_uptake, self.config.sect_capacity - energy)
                qi[pos] -= amount
                self.sects[pos] = (key, energy + amount)
        return events

    def _birth_partner(self, key, person):
        pos = person.y, person.x
        threshold = max(self.config.mortal_birth_threshold, self.birth_energy // 2 + 1)
        if pos in self.villages and person.energy >= threshold and person.wait == 0:
            return next((other for other_id, other in self.people.items() if other_id != key
                         and other.realm is None and (other.y, other.x) == pos
                         and other.age > 0 and other.wait == 0 and other.energy >= threshold), None)
        return None

    def _birth(self, key, person, partner):
        birth_energy = self.birth_energy
        for parent in (person, partner):
            parent.energy -= birth_energy // 2
            parent.wait = self.config.mortal_cooldown
        new_id = self.allocate_id()
        self.people[new_id] = self._mortal(person.x, person.y, birth_energy)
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
            destination = next_food_step(terrain, trees.energy, pos)
            if destination != pos:
                person.y, person.x = destination
                person.state = "move"
        return []

    @staticmethod
    def _damage(attacker, defender, config):
        bonus = config.mana_bonus if attacker.energy >= config.mana_cost else 0
        return attack_damage(attacker.combat.attack, defender.combat.defense, bonus)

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

    def _combat_choices(self, person, enemy_id, enemy, action, drive, boldness, danger):
        config = self.config
        incoming = self._damage(enemy, person, config)
        hp = person.combat.hp
        if incoming >= hp:
            return []
        choices = []
        for spend in (0, config.mana_cost):
            if spend and (not config.mana_bonus or person.energy < spend):
                continue
            outgoing = attack_damage(person.combat.attack, enemy.combat.defense, config.mana_bonus if spend else 0)
            kill = outgoing >= enemy.combat.hp
            enemy_spend = config.mana_cost if (enemy.combat.attack and config.mana_bonus and
                                                enemy.energy >= config.mana_cost) else 0
            loot = (enemy.energy - enemy_spend) * config.absorption_percent // 100 if kill else 0
            if person.energy - spend + loot <= config.metabolism:
                continue
            gain = min(1.0, loot / (2 * config.metabolism + spend))
            harm = min(1.0, outgoing / enemy.combat.hp)
            score = (0.1 + (0.48 + 0.26 * drive) * harm + (0.48 + drive / 3) * kill
                     + 0.4 * gain - (1.0 + 0.5 * (1 - boldness)) * incoming / hp
                     - 0.5 * spend / person.energy - 0.8 * danger * (not kill))
            choices.append(Choice(action, score, target_id=enemy_id, use_mana=bool(spend)))
        return choices

    @staticmethod
    def _move(person, choice):
        person.y, person.x = choice.step
        person.state = "flee" if choice.action == "flee" else "move"

    def _utility_mortal_turn(self, qi, terrain, trees, key, person, herbivores, predators, utility):
        config = self.config
        pos = person.y, person.x
        paths = nearby_paths(terrain, pos)
        risks = self._risks(person, paths, predators)
        choices = [Choice("idle", 0.0), *self._escape_choices(paths, risks, pos)]
        partner = self._birth_partner(key, person)
        if partner is not None:
            choices.append(Choice("birth", 1.45 - 1.7 * risks[pos]))
        reserve = max(config.mortal_birth_threshold, self.birth_energy // 2 + 1, 3 * config.metabolism)
        hunger = max(0.0, 1 - person.energy / reserve)
        forage = min(config.mortal_forage, max(0, reserve + config.metabolism - person.energy))
        if forage:
            for resource, action in ((qi, "forage"), (None if trees is None else trees.energy, "forage_tree")):
                if resource is None:
                    continue
                for spot, (distance, step) in paths.items():
                    available = int(resource[spot])
                    if not available:
                        continue
                    if not distance:
                        score = (0.4 + 0.7 * hunger) * min(forage, available) / forage
                        choices.append(Choice(action, score - 1.3 * risks[pos]))
                    elif person.energy > config.metabolism * distance:
                        quality = min(1.0, available / (3 * config.mortal_forage))
                        travel = 0.15 + 0.07 * (distance - 1)
                        score = (0.51 + 0.73 * hunger) * quality - travel
                        choices.append(Choice("seek_food", score - 1.3 * max(risks[spot], risks[step]), step=step))
        traits = utility.traits(key)
        targets = {}
        for group in (predators, herbivores):
            if group is None or (group is herbivores and not hunger):
                continue
            for enemy_id, enemy in group.population.items():
                if in_melee_range(person, enemy, self.melee_range) and enemy.state != "fight":
                    choices.extend(self._combat_choices(person, enemy_id, enemy, "hunt", hunger,
                                                        traits.boldness, risks[pos]))
                    targets[enemy_id] = group
        choice = utility.choose(key, terrain, pos, choices)
        if choice.step is not None:
            self._move(person, choice)
        elif choice.action == "birth":
            return self._birth(key, person, partner)
        elif choice.action == "hunt":
            return self.fight_animal(qi, key, person, choice.target_id, targets[choice.target_id],
                                     person_boost=choice.use_mana)
        elif choice.action == "forage_tree":
            amount, event = trees.eat(pos, forage)
            person.energy += amount
            person.state = "work"
            return [event] if event else []
        elif choice.action == "forage":
            amount = min(int(qi[pos]), forage)
            qi[pos] -= amount
            person.energy += amount
            person.state = "work"
        return []

    def _utility_cultivator_turn(self, qi, terrain, key, person, struck, acted, predators, utility):
        config = self.config
        pos = person.y, person.x
        realm = person.realm
        traits = utility.traits(key)
        paths = nearby_paths(terrain, pos)
        rivals = [(other_id, other) for other_id, other in self.people.items()
                  if other_id != key and other_id != struck and other_id not in acted
                  and other.realm is not None and in_melee_range(person, other, self.melee_range)
                  and terrain[other.y, other.x] in (2, 3)]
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
            available = int(qi[spot]) + self.sects.get(spot, (None, 0))[1]
            limit = min(config.uptake[realm], max(upkeep, config.uptake[realm] * rank // 3))
            collect = min(available, limit, shortfall)
            practice = max(0, min(rank, available // upkeep - 1, required - progress))
            immediate = (0.45 + upkeep_urgency) * collect / config.uptake[realm]
            site = 0.2 * min(1.0, available / reserve) if shortfall > upkeep or practicing else 0.0
            score = immediate + site + (0.70 + 0.15 * traits.ambition) * practice / 3
            if distance:
                if person.energy > upkeep * distance:
                    choices.append(Choice("seek_qi", score - 0.14 * distance
                                          - 1.25 * max(risks[step], risks[spot]), step=step))
            elif collect or practice:
                choices.append(Choice("cultivate", score - 1.25 * risks[pos]))
                intake, progress_gain = collect, practice

        for other_id, other in rivals:
            if terrain[pos] in (2, 3):
                choices.extend(self._combat_choices(person, other_id, other, "fight", traits.ambition,
                                                    traits.boldness, risks[pos]))
        if predators is not None:
            for enemy_id, enemy in predators.population.items():
                if in_melee_range(person, enemy, self.melee_range) and enemy.state != "fight":
                    choices.extend(self._combat_choices(person, enemy_id, enemy, "hunt", traits.ambition,
                                                        traits.boldness, risks[pos]))

        choice = utility.choose(key, terrain, pos, choices)
        if choice.step is not None:
            self._move(person, choice)
        elif choice.action == "breakthrough":
            self._promote(person, next_realm)
            utility.progress.pop(key, None)
            return [{"type": "breakthrough", "id": key, "from": realm.name.lower(),
                     "to": next_realm.name.lower()}]
        elif choice.action == "fight":
            acted.add(choice.target_id)
            return self._duel(qi, key, person, choice.target_id, self.people[choice.target_id],
                              first_boost=choice.use_mana)
        elif choice.action == "hunt":
            return self.fight_animal(qi, key, person, choice.target_id, predators, person_boost=choice.use_mana)
        elif choice.action == "cultivate":
            if pos in self.sects:
                sect_id, stored = self.sects[pos]
                withdrawn = min(stored, intake)
                self.sects[pos] = (sect_id, stored - withdrawn)
                intake -= withdrawn
                person.energy += withdrawn
            qi[pos] -= intake
            person.energy += intake
            person.state = "cultivate"
            if progress_gain:
                utility.progress[key] = progress + progress_gain
        return []

    def tribulation(self, qi, region):
        x, y, w, h = region
        target = next(((key, p) for key, p in self.people.items() if p.realm is not None
                       and x <= p.x < x + w and y <= p.y < y + h), None)
        local = qi[y:y+h, x:x+w]
        strike = self.config.strike
        if target is None or int(local.sum()) < strike:
            raise ValueError("Tribulation requires a cultivator and enough regional qi")
        key, person = target
        outcome = self.rules.tribulation(person.realm, person.energy, strike)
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
            {"type": "tribulation_strike", "target_id": key, "x": person.x, "y": person.y},
            {"type": "tribulation_result", "target_id": key, "survived": outcome.survived},
        ]
        if outcome.survived:
            person.energy = outcome.retained_energy
        else:
            events.extend(self._death(qi, key, "tribulation", outcome.burst_energy))
        return key, events

    def _duel(self, qi, key, person, other_key, other, *, first_boost=True):
        config = self.config
        outcome = resolve_combat(
            person.combat, other.combat, first_qi=person.energy, second_qi=other.energy,
            mana_cost=config.mana_cost, mana_bonus=config.mana_bonus,
            absorption_percent=config.absorption_percent, first_boost=first_boost,
        )
        events = [{"type": "attack", "attacker_id": key, "target_id": other_key}]
        for actor_id, actor, enemy_id, enemy, spent, after, release in (
            (key, person, other_key, other, outcome.first_spent, outcome.first_qi, outcome.first_release),
            (other_key, other, key, person, outcome.second_spent, outcome.second_qi, outcome.second_release),
        ):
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
        attacker, target = (animal_id, key) if attacking_animal else (key, animal_id)
        events = [{"type": "attack", "attacker_id": attacker, "target_id": target}]
        person.state = "work" if person.realm is None else "fight"
        animal.state = "fight" if group.kind == "predator" else "flee"
        person.energy, animal.energy = outcome.first_qi, outcome.second_qi
        qi[person.y, person.x] += outcome.first_spent
        qi[animal.y, animal.x] += outcome.second_release
        if not person.combat.alive:
            if animal.combat.alive:
                events.append({"type": "kill", "killer_id": animal_id, "target_id": key,
                               "absorbed": outcome.absorbed})
            events.extend(self._death(qi, key, "combat", outcome.first_release - outcome.first_spent))
        if not animal.combat.alive:
            if person.combat.alive:
                events.append({"type": "kill", "killer_id": key, "target_id": animal_id,
                               "absorbed": outcome.absorbed})
            events.append(group._death(animal_id, qi, "hunted" if group.kind == "herbivore" else "combat"))
        return events

    def tick(self, qi, terrain, rng, struck=None, trees=None, herbivores=None, predators=None, *, utility=None):
        events = []
        for key, person in list(self.people.items()):
            if (person.realm is None and not self.config.mortal_ecology) or key == struck:
                continue
            person.age += 1
            spent = min(person.energy, self.config.metabolism)
            person.energy -= spent
            qi[person.y, person.x] += spent
            person.wait = max(0, person.wait - 1)
            lifespan = self.config.mortal_lifespan if person.realm is None else self.config.lifespan[person.realm]
            if not person.energy or person.age >= lifespan:
                cause = "old_age" if person.energy else "starvation"
                events.extend(self._death(qi, key, cause, person.energy))
        if self.config.mortal_ecology:
            events.extend(self._settlements(qi, terrain, collect=False))
        acted = set()
        for key, person in list(self.people.items()):
            if key in acted or key == struck or key not in self.people:
                continue
            person.state = "idle"
            if person.realm is None:
                if self.config.awaken_per_million and rng.integers(1_000_000) < self.config.awaken_per_million:
                    self._promote(person, Realm.QI_REFINING)
                    events.append({"type": "awaken", "id": key})
                elif self.config.mortal_ecology:
                    if utility is None:
                        events.extend(self._mortal_turn(qi, terrain, trees, key, person, herbivores, predators))
                    else:
                        events.extend(self._utility_mortal_turn(qi, terrain, trees, key, person, herbivores,
                                                                predators, utility))
                continue
            if utility is not None:
                events.extend(self._utility_cultivator_turn(qi, terrain, key, person, struck, acted, predators, utility))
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
                previous = person.realm
                self._promote(person, next_realm)
                events.append({"type": "breakthrough", "id": key, "from": previous.name.lower(),
                               "to": next_realm.name.lower()})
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
                amount = min(limit, int(qi[pos]))
                qi[person.y, person.x] -= amount
                person.energy += amount
                person.state = "cultivate"
            acted.add(key)
        if self.config.mortal_ecology:
            events.extend(self._settlements(qi, terrain, collect=True))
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
            records.append(record)
        records.extend({"id": key, "kind": "village", "x": x, "y": y, "energy": 0, "state": "idle"}
                       for (y, x), key in self.villages.items())
        records.extend({"id": key, "kind": "sect", "x": x, "y": y, "energy": energy, "state": "idle"}
                       for (y, x), (key, energy) in self.sects.items())
        return records
