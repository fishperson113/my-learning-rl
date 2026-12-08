"""Optional valley settlement work, faction objectives and temporary damage."""
from .cultivation import Realm
from .utility import Choice


def faction(key):
    return "righteous" if key % 2 == 0 else "demonic"


def field_food(pos, terrain, qi, soil, limit, *, harvest=False, weather=None):
    """An occupied village shares the nine surrounding plots with tree roots and other farms."""
    if weather and hasattr(weather, "crops"):
        return weather.crops.food(pos, limit, harvest)
    if weather:
        if weather.temperature <= 0 or weather.soil_temperature <= 2 or weather.snowpack >= 5:
            return 0
        if weather.temperature >= 34 or weather.wet[pos] < 2:
            limit = (limit + 1) // 2
    if soil is None:
        return min(limit, int(qi[pos]) // 8)
    amount = 0
    y, x = pos
    for row in range(max(0, y - 1), min(soil.shape[0], y + 2)):
        for col in range(max(0, x - 1), min(soil.shape[1], x + 2)):
            if terrain[row, col] == 1:
                continue
            crop = min(int(soil[row, col]), limit - amount)
            if harvest:
                soil[row, col] -= crop
            amount += crop
            if amount == limit:
                return amount
    return amount


class SettlementLife:
    def __init__(self):
        self.time = 0
        self.owners = {}
        self.last_occupied = {}
        self.camps = {}
        self.repair_at = {}
        self.alarm_until = {}
        self.guards = {}
        self.ready_at = {}
        self.cargo = {}
        self.routes = {}
        self.plans = {}

    def begin(self):
        self.time += 1

    def update_camps(self, mortals, villages, minimum):
        candidates = {pos for pos, group in mortals.items() if len(group) >= minimum and pos not in villages}
        self.camps = {pos: self.camps.get(pos, self.time) for pos in candidates}

    def may_found(self, pos, villages):
        return (self.time - self.camps.get(pos, self.time) >= 2 and
                all(abs(pos[0]-y) + abs(pos[1]-x) >= 4 for y,x in villages))

    def occupied(self, key, present):
        if present:
            self.last_occupied[key] = self.time
        return self.time - self.last_occupied.setdefault(key, self.time) <= 24

    def maintain(self, key, pos, occupants, kind, events):
        if self.repair_at.get(key, self.time + 1) <= self.time and occupants:
            del self.repair_at[key]
            events.append(dict(type=kind + "_rebuild", id=key, x=pos[1], y=pos[0]))

    def forget(self, key):
        for mapping in (self.owners, self.last_occupied, self.repair_at, self.guards,
                        self.ready_at, self.cargo, self.routes, self.plans):
            mapping.pop(key, None)

    def work_choices(self, world, person, key, paths, trees, risks):
        """Surplus from one harvest travels with its carrier to an actual store."""
        if trees is None or trees.food is None or not world.config.village_food_growth or not self.has_surplus(world, person):
            return
        carrying = self.cargo.get(key, 0)
        villages = [pos for pos in world.villages if pos in paths
                    and world.villages[pos] not in self.repair_at
                    and world.village_food.get(pos, 0) < 8 * world.config.village_food_growth]
        if not villages:
            return
        home = min(villages, key=lambda pos: (paths[pos][0], pos))
        if carrying:
            distance, step = paths[home]
            yield Choice("deposit_food", 1.15 - 0.04 * distance - risks[home],
                         step if distance else None, world.villages[home])
            return
        for pos, (distance, step) in paths.items():
            if trees.food[pos] and abs(home[0]-pos[0]) + abs(home[1]-pos[1]) <= 4:
                yield Choice("harvest_food", .90 - .07 * distance - risks[pos],
                             step if distance else None)

    @staticmethod
    def has_surplus(world, person):
        reserve = world.config.mortal_birth_satiety or world.config.mortal_birth_threshold // 2
        return person.satiety >= reserve

    def home_choices(self, world, person, paths, terrain, qi, soil, risks):
        if not world.config.mortal_food_only or not world.config.village_food_growth:
            return
        stocked = self.has_surplus(world, person)
        seeks_partner = stocked and person.age > 0 and person.wait == 0
        if stocked and not seeks_partner:
            return
        partners = {(other.y, other.x) for other in world.people.values() if other.realm is None
                    and other.age > 0 and other.wait == 0 and self.has_surplus(world, other)} if seeks_partner else set()
        for pos, village in world.villages.items():
            if pos not in paths or village in self.repair_at:
                continue
            distance, step = paths[pos]
            if not distance:
                continue
            if seeks_partner:
                if pos not in partners:
                    continue
                score = 1.18
            else:
                # The first resident can restart the field even when its store is empty.
                if (world.village_food.get(pos, 0) or
                        not field_food(pos, terrain, qi, soil, 1, weather=getattr(world,"weather",None))):
                    continue
                score = .66
            yield Choice("return_home", score - .08 * distance - 1.4 * max(risks[pos], risks[step]),
                         step, village, destination=pos)

    def job(self, world, person, key, action, trees):
        pos = person.y, person.x
        if action == "harvest_food":
            amount = trees.harvest(pos, world.config.mortal_forage)
            self.cargo[key] = amount
        else:
            stored = world.village_food.get(pos, 0)
            amount = min(self.cargo[key], 8 * world.config.village_food_growth - stored)
            world.village_food[pos] = stored + amount
            self.cargo[key] -= amount
        person.state = "work"
        return [dict(type=action, id=key, x=pos[1], y=pos[0], amount=amount)] if amount else []

    def strategic_choices(self, world, key, person, paths, terrain):
        if not world.config.sects_enabled or person.realm < Realm.FOUNDATION or person.energy < 3:
            return
        side = faction(key)
        if person.combat.hp < person.combat.max_hp // 2 or self.ready_at.get(key,0) > self.time:
            return
        if any(pos in paths and self.owners.get(site) == side for pos,(site,_) in world.sects.items()):
            return
        if world.resources:
            workplace = world.resources.workplace.get(key)
            project = world.resources.sites.get(workplace)
            if project and project.kind == "sect" and not project.built and project.owner == side:
                return
        if world.resources and not any(terrain[cell] in (2, 3) for cell in paths):
            # A qualified founder without a known ridge can survey beyond the village.
            # Hold a heading across several moves, using only the local path search.
            heading = (key + self.time // 20) % 4
            dy, dx = ((0, 1), (1, 0), (0, -1), (-1, 0))[heading]
            front = max(
                paths,
                key=lambda q: (
                    dy * (q[0] - person.y) + dx * (q[1] - person.x),
                    -paths[q][0],
                ),
            )
            if front != (person.y, person.x):
                yield Choice("survey_ridge",1.54,paths[front][1])
        # A founder can deliberately travel to a suitable ridge in the surrounding district.
        for pos, (distance, step) in paths.items():
            if terrain[pos] not in (2,3) or pos in world.sects:
                continue
            if any(abs(y-pos[0])+abs(x-pos[1]) <= 2 for y,x in world.sects):
                continue
            # Site claims use negative cell IDs, disjoint from allocated entity IDs.
            site_id = -1 - (pos[0] * terrain.shape[1] + pos[1])
            yield Choice("found_sect", 1.47 - .045 * distance, step if distance else None, site_id)

    def objectives(self, world, key, person, paths, acted, district=None):
        side = faction(key)
        healthy = person.combat.hp >= person.combat.max_hp // 2
        if not healthy and person.energy > 1:
            refuges = [(pos, site) for pos, (site, _) in world.sects.items()
                       if self.owners.get(site) == side]
            if side == "righteous":
                refuges.extend(world.villages.items())
            for pos, site in refuges:
                if pos in paths and site not in self.repair_at:
                    distance, step = paths[pos]
                    yield Choice("recover", 1.8 - .10 * distance, step if distance else None, site)
        if not healthy or person.energy < 3 or self.ready_at.get(key, 0) > self.time:
            return
        guarded = set()
        for pos, village in world.villages.items():
            guard = self.guards.get(village)
            if guard is not None:
                guard_id, until = guard
                if guard_id in world.people and until > self.time:
                    keeper = world.people[guard_id]
                    if (keeper.y, keeper.x) == pos:
                        guarded.add(pos)
            if pos not in paths:
                continue
            distance, step = paths[pos]
            if side == "demonic" and village not in self.repair_at and pos not in guarded:
                yield Choice("village_burn", 1.05 - .07 * distance, step if distance else None, village)
            if side == "righteous" and self.alarm_until.get(pos, 0) > self.time:
                yield Choice("village_defend", 1.72 - .09 * distance, step if distance else None, village)
        # Established cultivators hear about hostile compounds outside their immediate sight.
        sect_paths = paths if district is None else district
        has_base = any(self.owners.get(sect) == side and point in paths
                       for point, (sect, _) in world.sects.items())
        for point, (sect, _) in world.sects.items():
            if point in sect_paths and self.owners.get(sect) != side and sect not in self.repair_at:
                distance, step = sect_paths[point]
                bonus = .40 if has_base and point in paths else 0
                yield Choice("sect_raid", 1.84 + bonus - .10 * distance, step if distance else None, sect)
        for target, other in world.people.items():
            pos = other.y, other.x
            if target == key or pos not in paths:
                continue
            distance, step = paths[pos]
            if side == "demonic" and other.realm is None and other.energy > 0:
                if any(abs(pos[0]-y) + abs(pos[1]-x) <= 1 for y, x in guarded):
                    continue
                # A stocked mortal is a tempting resource but the transfer is finite.
                score = 1.16 + .20 * min(1, other.energy / 10) - .08 * distance
                yield Choice("demonic_drain", score, step if distance > 1 else None, target)
            elif other.realm is not None and faction(target) != side and target not in acted:
                yield Choice("fight", 1.50 - .09 * distance, step if distance > 1 else None, target)

    def act(self, world, qi, key, person, choice, utility):
        pos = person.y, person.x
        action = choice.action
        event = dict(type=action, attacker_id=key, target_id=choice.target_id,
                     source_x=person.x, source_y=person.y, x=person.x, y=person.y,
                     faction=faction(key))
        self.ready_at[key] = self.time + 6
        if action == "recover":
            person.energy -= 1
            qi[pos] += 1
            previous_hp = person.combat.hp
            person.combat.hp = min(person.combat.hp + 2, person.combat.max_hp)
            person.state = "recover"
            return [dict(type="recover", id=key, target_id=choice.target_id, x=person.x,
                         y=person.y, hp_gained=person.combat.hp - previous_hp)]
        if action == "demonic_drain":
            victim = world.people[choice.target_id]
            event.update(x=victim.x, y=victim.y)
            amount = min(victim.energy, 4)
            victim.energy -= amount
            person.energy += amount
            utility.progress[key] = utility.progress.get(key, 0) + amount
            event["amount"] = amount
            person.state = "drain"
            victim.combat.hp = max(0, victim.combat.hp - 2)
            events = [event]
            if not victim.combat.alive:
                events.extend(world._death(qi, choice.target_id, "demonic_drain", victim.energy))
            pos = event["y"], event["x"]
        elif action == "village_defend":
            person.state = "guard"
            self.alarm_until.pop(pos, None)
            self.guards[choice.target_id] = (key, self.time + 8)
            return [event]
        else:
            # A raid costs the attacker mana and disables the site until people repair it.
            person.energy -= 2
            qi[pos] += 2
            self.repair_at[choice.target_id] = self.time + 14
            if action == "village_burn":
                lost = (world.village_food.get(pos, 0) + 1) // 2
                if world.resources:
                    qi[pos] += world.resources.withdraw_food_qi(pos,lost)
                world.village_food[pos] = world.village_food.get(pos, 0) - lost
                event["lost_food"] = lost
            else:
                sect, stock = world.sects[pos]
                amount = min(stock, 8)
                world.sects[pos] = sect, stock - amount
                person.energy += amount
                event["amount"] = amount
            person.state = "raid"
            events = [event]
        if world.villages:
            nearby = min(world.villages, key=lambda cell: abs(pos[0]-cell[0]) + abs(pos[1]-cell[1]))
            if abs(nearby[0]-pos[0]) + abs(nearby[1]-pos[1]) <= 5:
                self.alarm_until[nearby] = self.time + 10
        return events
