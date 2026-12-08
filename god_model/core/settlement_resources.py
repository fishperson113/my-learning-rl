"""Local hauling, finite construction stock and occupied ground for the valley."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field

import numpy as np

from .cultivation import Realm
from .settlement_life import faction, field_food
from .navigation import ground_passage, nearby_paths
from .roads import Roads
from .utility import Choice


COST = {"village": (6, 2), "sect": (10, 8)}


@dataclass
class Site:
    id: int
    kind: str
    field: tuple
    owner: str
    last_seen: int
    stock: Counter = field(default_factory=Counter)
    built: bool = False
    due: int = 0
    food_qi: int = 0
    decoration: str = ""
    houses: list = field(default_factory=list)
    house_plot: tuple | None = None


class SettlementResources:
    relief = None
    roads = None
    def __init__(self, world, trees, terrain, seed):
        self.terrain = terrain
        self.world = world
        self.roads = Roads() if world.config.village_roads else None
        self.trees = trees
        self.sites = {}
        self.cargo = {}
        self.workplace = {}
        self.timber_seen = {}
        self.piles = defaultdict(Counter)
        self.pile_qi = Counter()
        self.time = 0
        self.blocked = np.zeros(terrain.shape, dtype=bool)
        trees.blocked = self.blocked
        rng = np.random.default_rng(seed)
        roll = rng.random(terrain.shape)
        self.stone = np.where(
            ((terrain == 2) & (roll < 0.28)) | ((terrain == 0) & (roll < 0.025)), 12, 0
        )
        self.initial_stone = int(self.stone.sum())
        self.deposit_cells = np.argwhere(self.stone > 0)
        self.extracted = Counter()
        self.spent = Counter()
        self.food_in = 0
        self.food_out = 0

    @property
    def energy(self):
        return (
            sum(load[2] for load in self.cargo.values())
            + sum(self.pile_qi.values())
            + sum(s.food_qi for s in self.sites.values())
        )

    def withdraw_food_qi(self, pos, amount):
        site = self.sites.get(pos)
        if site is None or not amount:
            return 0
        self.food_out += amount
        share = site.food_qi * amount // self.world.village_food[pos]
        site.food_qi -= share
        return share

    def drop(self, key, pos):
        self.workplace.pop(key, None)
        getattr(self, "timber_seen", {}).pop(key, None)
        self.drop_load(key, pos)

    def drop_load(self, key, pos):
        if self.roads:
            self.roads.shipments.pop(key, None)
            self.roads.credit.pop(key, None)
        if key in self.cargo:
            item, amount, energy, _ = self.cargo.pop(key)
            self.piles[pos][item] += amount
            self.pile_qi[pos] += energy
            return dict(type="cargo_dropped", id=key, x=pos[1], y=pos[0],
                        item=item, amount=amount, energy=energy)

    def _village_plot(self, origin):
        """One local Voronoi/Lloyd step, when residents actually form a camp."""
        terrain = self.terrain
        if terrain[origin] == 1:
            return None
        paths = nearby_paths(terrain, origin, 10, self.relief)
        neighbors = [p for p, site in self.sites.items() if site.kind == "village" and p in paths]
        if any(paths[p][0] < 7 for p in neighbors):
            return None
        rivals = [nearby_paths(terrain, p, 10, self.relief) for p in neighbors]
        territory = []
        for p, (distance, _) in paths.items():
            if distance <= 5 and terrain[p] == 0 and all(
                p not in routes or distance < routes[p][0] for routes in rivals
            ):
                territory.append(p)
        if not territory:
            return None
        # Hauling timber and stone costs steps. Pull the local service centre
        # towards visible supplies while ordinary usable land still has weight.
        weights = [1 + 3 * int(self.stone[p] > 0) + 2 * int(self.trees.wood[p] > 0) for p in territory]
        total = sum(weights)
        cy = sum(p[0] * weight for p, weight in zip(territory, weights)) / total
        cx = sum(p[1] * weight for p, weight in zip(territory, weights)) / total
        lots = []
        for y, x in territory:
            pos = y, x
            if paths[pos][0] > 2 or self.blocked[pos] or self.trees.ids[pos]:
                continue
            if any(pos in routes and routes[pos][0] < 7 for routes in rivals):
                continue
            for field in ((y+1,x),(y,x+1),(y-1,x),(y,x-1)):
                if field not in territory or self.trees.ids[field] or self.blocked[field]:
                    continue
                if self.relief and self.relief.blocked(pos, field):
                    continue
                fertility = int(self.trees.soil[field]) if self.trees.soil is not None else 0
                field_distance = (field[0]-cy)**2 + (field[1]-cx)**2
                lots.append(((y-cy)**2+(x-cx)**2, -fertility, field_distance, paths[pos][0], pos, field))
        if lots:
            return min(lots)[-2:]
        return None

    def claim(self, pos, kind, terrain, owner, events, *, field=None):
        if (
            pos in self.sites
            or self.blocked[pos]
            or self.trees.ids[pos]
            or terrain[pos] == 1
        ):
            return
        y, x = pos
        fields = (field,) if field is not None else ((y + 1, x), (y, x + 1), (y - 1, x), (y, x - 1))
        for r, c in fields:
            if (
                0 <= r < terrain.shape[0]
                and 0 <= c < terrain.shape[1]
                and terrain[r, c] != 1
                and (kind == "sect" or terrain[r, c] == 0)
                and not self.blocked[r, c]
                and not self.trees.ids[r, c]
            ):
                key = self.world.allocate_id()
                self.sites[pos] = Site(key, kind, (r, c), owner, self.time)
                self.blocked[pos] = self.blocked[r, c] = True
                self.world.village_food[pos] = 0
                events.append(
                    dict(type="construction_claim", id=key, kind=kind, x=x, y=y)
                )
                return

    def advance(self, terrain, qi):
        self.time += 1
        if self.roads:
            self.roads.maintain(self.time, terrain, self.blocked)
        w = self.world
        events = []
        for pos, site in list(self.sites.items()):
            nearby = any(
                abs(p.y - pos[0]) + abs(p.x - pos[1]) <= 5
                for k, p in w.people.items()
                if k not in w.yao
                and (
                    site.kind == "village"
                    or (p.realm is not None and faction(k) == site.owner)
                )
            )
            # An assigned worker carrying material is still servicing this site.
            if not nearby and site.kind == "sect":
                nearby = any(
                    dest == pos and worker in w.people
                    for worker, (_, _, _, dest) in self.cargo.items()
                )
            if nearby:
                site.last_seen = self.time
            damaged = site.id in w.civ.repair_at
            if damaged and site.built:
                site.due = min(site.due, self.time)
            abandoned = (
                self.time - site.last_seen > 35
                or terrain[pos] == 1
                or terrain[site.field] == 1
            )
            if abandoned or (site.built and self.time - site.due > 80):
                for lot in site.houses:
                    self.blocked[lot] = False
                w.villages.pop(pos, None)
                _, stored = w.sects.pop(pos, (0, 0))
                qi[pos] += stored
                w.civ.forget(site.id)
                if site.built:
                    for item, cost in zip(("wood", "stone"), COST[site.kind]):
                        salvage = cost // 2
                        self.piles[pos][item] += salvage
                        self.spent[item] -= salvage
                self.piles[pos].update(site.stock)
                self.piles[pos]["food"] += w.village_food.pop(pos, 0)
                self.pile_qi[pos] += site.food_qi
                self.blocked[pos] = self.blocked[site.field] = False
                del self.sites[pos]
                events.append(
                    dict(type=site.kind + "_abandon", id=site.id, x=pos[1], y=pos[0])
                )
                continue
            if site.built and self.time >= site.due:
                w.civ.repair_at.setdefault(site.id, self.time)
            if site.built and site.kind == "village" and w.config.village_housing:
                for lot in site.houses.copy():
                    if terrain[lot] == 1:
                        site.houses.remove(lot)
                        self.blocked[lot] = False
                if self.time % 4 == 0:
                    workers = [p for k, p in w.people.items() if p.realm is None
                               and self.workplace.get(k) == pos and k not in w.yao]
                    site.house_plot = None
                    if len(workers) > 1 + 2 * len(site.houses):
                        paths = nearby_paths(terrain, pos, 5, self.relief)
                        lots = [q for q, (steps, _) in paths.items() if steps >= 2
                                and self._free_lot(q) and all(abs(q[0]-y)+abs(q[1]-x) >= 2 for y,x in site.houses)]
                        if lots:
                            site.house_plot = min(lots, key=lambda q: (paths[q][0],
                                sum(abs(p.x-q[1])+abs(p.y-q[0]) for p in workers), q))
        residents = defaultdict(list)
        for key, p in w.people.items():
            if key not in w.yao:
                residents[p.y, p.x].append((key, p))
        for pos, group in sorted(residents.items()):
            if pos in self.sites:
                continue
            if (
                w.config.villages_enabled
                and sum(p.realm is None for _, p in group) >= w.config.village_minimum
            ):
                if w.config.village_siting:
                    plot = self._village_plot(pos)
                    if plot:
                        home, field = plot
                        self.claim(home, "village", terrain, "", events, field=field)
                elif all(
                    s.kind != "village" or abs(pos[0] - q[0]) + abs(pos[1] - q[1]) >= 7
                    for q, s in self.sites.items()
                ):
                    self.claim(pos, "village", terrain, "", events)
            elif w.config.sects_enabled and any(
                p.realm is not None and p.realm >= Realm.FOUNDATION for _, p in group
            ):
                leader = next(
                    k
                    for k, p in group
                    if p.realm is not None and p.realm >= Realm.FOUNDATION
                )
                y, x = pos
                if any(
                    terrain[r, c] in (2, 3)
                    for r, c in ((y, x), (y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1))
                    if 0 <= r < terrain.shape[0] and 0 <= c < terrain.shape[1]
                ):
                    if all(
                        s.kind != "sect" or abs(y - q[0]) + abs(x - q[1]) > 5
                        for q, s in self.sites.items()
                    ):
                        known = self.workplace.get(leader)
                        if known in self.sites:
                            project = self.sites[known]
                            if (
                                project.kind == "sect"
                                and not project.built
                                and project.owner == faction(leader)
                            ):
                                continue
                        self.claim(pos, "sect", terrain, faction(leader), events)
        return events

    def _free_lot(self, pos):
        return self.terrain[pos] == 0 and not (self.blocked[pos] or self.trees.ids[pos] or self.stone[pos])

    def can_tend(self, pos, site):
        if pos == site.field:
            return True
        return (
            site.kind == "village"
            and self.terrain[pos] == 0
            and not self.blocked[pos]
            and not self.trees.ids[pos]
            and abs(pos[0] - site.field[0]) + abs(pos[1] - site.field[1]) <= 3
            and self.trees.soil[pos] > 0
        )

    def order(self, key, p, paths, risks):
        sky = getattr(self.world,"weather",None)
        travel = ground_passage(self.terrain, sky if p.realm is None else None)
        if key in self.world.yao:
            return None
        pos = p.y, p.x
        load = self.cargo.get(key)
        if p.realm is not None:
            # Learn a timber location by visiting it or passing within ordinary sight.
            seen = getattr(self, "timber_seen", None)
            if seen is None:
                seen = self.timber_seen = {}
            if seen.get(key) in paths:
                del seen[key]
            for cell in paths:
                if (
                    self.trees.ids[cell]
                    and self.trees.wood[cell]
                    and self.trees.age[cell] >= 3
                ):
                    seen[key] = cell
                    break
        homes = [
            q
            for q, s in self.sites.items()
            if q in paths
            and (s.kind == "village" or p.realm is None or s.owner == faction(key))
        ]
        remembered = load[3] if load else self.workplace.get(key)
        if remembered not in self.sites:
            remembered = None
        # Published jobs are local; the worker can navigate back to a known depot.
        if remembered is not None and remembered not in paths:
            route = nearby_paths(
                travel, pos, 24 if self.sites[remembered].kind == "sect" else 10, self.relief
            ).get(remembered)
            if route:
                paths = {**paths, remembered: route}
                homes.append(remembered)
        if not homes:
            return None
        home = min(
            homes,
            key=lambda q: (
                q != remembered,
                self.sites[q].kind != "sect"
                if p.realm is not None
                else self.sites[q].kind != "village",
                paths[q][0],
                q,
            ),
        )
        if p.realm is not None and self.sites[home].kind == "village":
            sects = [
                q
                for q in homes
                if self.sites[q].kind == "sect" and self.sites[q].owner == faction(key)
            ]
            if sects and not load:
                home = min(sects, key=lambda q: paths[q][0])
        self.workplace[key] = home
        site = self.sites[home]

        def order(action, target, priority):
            distance, step = paths[target]
            score = (
                priority
                - 0.045 * distance
                - 1.5 * max(risks.get(target, 0), risks.get(step, 0))
            )
            return Choice("resource_job", score, step if distance else None, destination=target), (
                action,
                target,
                home,
            )

        if (
            p.realm is None
            and p.satiety < (self.world.config.mortal_birth_satiety or 12)
            and paths[home][0] <= 2
            and self.world.village_food[home] >= 3
        ):
            return None
        if (
            p.realm is None
            and paths[home][0] > 0
            and p.satiety <= paths[home][0] + 2
            and (load is None or load[0] != "food")
            and self.world.village_food[home]
        ):
            return order("restock", home, 1.78)
        if load:
            if self.roads and key in self.roads.shipments:
                lot = self.roads.shipments[key]
                if lot in paths and self._free_lot(lot):
                    return order("pave", lot, 1.75)
                self.roads.shipments.pop(key)
            return order("deliver", home, 1.68)
        hungry = p.realm is None and p.satiety <= 4
        wood, stone = (1, 1) if site.built else COST[site.kind]
        building = not site.built or self.time >= site.due
        housing = not building and site.house_plot is not None and self._free_lot(site.house_plot)
        if housing:
            wood, stone = 3, 1
            if not hungry and site.stock["wood"] >= wood and site.stock["stone"] >= stone:
                if site.house_plot in paths:
                    return order("build_house", site.house_plot, 1.76)
                if pos != home:
                    return order("scout", home, 1.48)
                route = nearby_paths(travel, home, 5, self.relief).get(site.house_plot)
                if route:
                    return Choice("resource_job", 1.48, route[1], destination=site.house_plot), ("build_house", site.house_plot, home)
        if p.realm is not None and p.energy <= 3 * self.world.config.metabolism:
            return None
        if (
            site.built
            and not building
            and not site.decoration
            and not hungry
            and site.stock["wood"] >= 2
            and site.stock["stone"] >= 2
            and (site.kind == "sect" or self.world.village_food[home] >= 12)
        ):
            return order("decorate", home, 0.99)
        if (
            building
            and site.stock["wood"] >= wood
            and site.stock["stone"] >= stone
            and not hungry
        ):
            return order("build", home, 1.8)
        outstanding = Counter()
        for name, n, _, dest in self.cargo.values():
            if dest == home:
                outstanding[name] += n
        road_stock = False
        if self.roads and p.realm is None and site.built and site.kind == "village" and not (building or housing or hungry):
            lots = [q for q in paths if self.roads.wear[q] >= 10 and self._free_lot(q)
                    and abs(home[0]-q[0])+abs(home[1]-q[1]) <= 5 and q not in self.roads.shipments.values()]
            if lots:
                lot = max(lots, key=lambda q: (self.roads.wear[q], -paths[q][0]))
                if site.stock["stone"] >= 1:
                    choice, _ = order("load_paver", home, 1.52)
                    return choice, ("load_paver", lot, home)
                road_stock = True
        choices = []
        for q in paths:
            piles = self.piles.get(q, {})
            if paths[q][0] > 5:
                continue
            if (building or housing or road_stock) and not hungry:
                for item, need in (("wood", wood), ("stone", stone)):
                    if road_stock and item != "stone":
                        continue
                    if site.stock[item] + outstanding[item] >= need:
                        continue
                    donor = self.sites.get(q)
                    if donor and donor is not site and self.spare(donor, site, item):
                        choices.append(order("transfer_" + item, q, 1.64))
                    if (
                        piles.get(item)
                        or (
                            item == "wood"
                            and self.trees.ids[q]
                            and self.trees.wood[q]
                            and self.trees.age[q] >= 3
                        )
                        or (item == "stone" and self.stone[q])
                    ):
                        choices.append(order(item, q, 1.60))
            if (
                site.kind == "village"
                and self.world.village_food[home] + outstanding["food"]
                < 5 * self.world.config.village_food_growth
            ):
                if (
                    piles.get("food")
                    or self.trees.food[q]
                    or (
                        self.can_tend(q, site)
                        and field_food(q, self.terrain, None, self.trees.soil, 1, weather=getattr(self.trees,"weather",None))
                    )
                    or (self.world.remains and self.world.remains.meat[q])
                ):
                    priority = (
                        1.65
                        if self.world.village_food[home] < 6
                        and (key % 3 == 0 or hungry)
                        else 0.86
                    )
                    if q == site.field and self.trees.soil[q]:
                        priority += 0.12
                    if (
                        p.realm is None
                        and p.satiety < 12
                        and self.world.village_food[home]
                    ):
                        continue
                    choices.append(order("food", q, priority))
        if (
            (building or housing)
            and not hungry
            and not any(
                job[1][0] in ("wood", "stone", "transfer_wood", "transfer_stone")
                for job in choices
            )
        ):
            # Search a different part of the district in each short outing.
            expedition = site.kind == "sect"
            if expedition and site.stock["wood"] + outstanding["wood"] < wood:
                timber = getattr(self, "timber_seen", {}).get(key)
                if timber is not None and timber not in paths:
                    route = nearby_paths(travel, pos, 24, self.relief).get(timber)
                    if (
                        route
                        and abs(timber[0] - home[0]) + abs(timber[1] - home[1]) <= 20
                    ):
                        choices.append(
                            (
                                Choice(
                                    "resource_job",
                                    1.50 - risks.get(route[1], 0),
                                    route[1],
                                ),
                                ("scout", timber, home),
                            )
                        )
            radius = 14 if expedition else 4
            bearing = (key + self.time // (22 if expedition else 6)) % 8
            dx, dy = (
                (1, 0),
                (1, 1),
                (0, 1),
                (-1, 1),
                (-1, 0),
                (-1, -1),
                (0, -1),
                (1, -1),
            )[bearing]
            target = min(
                (
                    q
                    for q in paths
                    if abs(q[0] - home[0]) + abs(q[1] - home[1])
                    <= (20 if expedition else 7)
                ),
                key=lambda q: (
                    abs(q[0] - home[0] - radius * dy)
                    + abs(q[1] - home[1] - radius * dx)
                ),
                default=pos,
            )
            if target != pos:
                choices.append(order("scout", target, 1.42 if expedition else 1.0))
        best = max(choices, key=lambda pair: pair[0].score, default=None)
        if not best or best[1][0] not in ("wood", "stone"):
            return best
        # First choose the needed commodity. Among its known sources compare
        # complete journeys, including the loaded leg to the depot.
        sources = [pair for pair in choices if pair[1][0] == best[1][0]]
        if len(sources) == 1:
            return best
        radius = paths[home][0] + max(paths[target][0] for _, (_, target, _) in sources)
        routes = nearby_paths(travel, home, radius, self.relief)
        target = best[1][1]
        direct = abs(target[0] - home[0]) + abs(target[1] - home[1])
        if routes[target][0] == direct:
            return best
        return max(sources, key=lambda pair: pair[0].score - .045 * routes[pair[1][1]][0])

    @staticmethod
    def spare(donor, recipient, item):
        index = 0 if item == "wood" else 1
        reserve = 1 if donor.built else COST[donor.kind][index]
        if not donor.built and not recipient.built and recipient.id < donor.id:
            reserve = 0
        return max(0, donor.stock[item] - reserve)

    def perform(self, key, p, job, qi):
        action, pos, home = job
        site = self.sites[home]
        p.state = "work"
        event = dict(
            id=key,
            site_id=site.id,
            x=p.x,
            y=p.y,
            home_x=home[1],
            home_y=home[0],
            worker="mortal" if p.realm is None else "cultivator",
        )
        if action == "load_paver":
            if site.stock["stone"] and self._free_lot(pos) and pos not in self.roads.shipments.values():
                site.stock["stone"] -= 1
                self.cargo[key] = "stone", 1, 0, home
                self.roads.shipments[key] = pos
                return [dict(event, type="road_stone_loaded", target=[pos[1],pos[0]])]
            return []
        if action == "pave":
            if self.roads.shipments.get(key) == pos and self._free_lot(pos):
                del self.cargo[key], self.roads.shipments[key]
                self.roads.credit.pop(key, None)
                self.roads.paved.add(pos)
                self.roads.wear.pop(pos,None)
                self.blocked[pos] = True
                self.spent["stone"] += 1
                return [dict(event, type="road_paved", stone=1)]
            return []
        if action == "build_house":
            if (site.house_plot != pos or not self._free_lot(pos)
                    or site.stock["wood"] < 3 or site.stock["stone"] < 1):
                return []
            site.stock.subtract(wood=3, stone=1)
            self.spent.update(wood=3, stone=1)
            self.blocked[pos] = True
            site.houses.append(pos)
            site.house_plot = None
            return [dict(event, type="house_built", wood=3, stone=1)]
        if action == "decorate":
            site.stock.subtract(wood=1, stone=1)
            self.spent.update(wood=1, stone=1)
            site.decoration = (
                ("well", "fence")[site.id % 2] if site.kind == "village" else "lantern"
            )
            return [
                dict(event, type="settlement_decoration", decoration=site.decoration)
            ]
        if action == "build":
            wood, stone = (1, 1) if site.built else COST[site.kind]
            site.stock.subtract(wood=wood, stone=stone)
            self.spent.update(wood=wood, stone=stone)
            verb = "_rebuild" if site.built else "_found"
            site.built = True
            site.due = self.time + 60
            self.world.civ.repair_at.pop(site.id, None)
            if site.kind == "village":
                self.world.villages[home] = site.id
            else:
                self.world.sects.setdefault(home, (site.id, 0))
                self.world.civ.owners[site.id] = site.owner
            return [
                dict(
                    event,
                    type=site.kind + verb,
                    id=site.id,
                    builder_id=key,
                    wood=wood,
                    stone=stone,
                )
            ]
        if action == "deliver":
            if self.roads:
                self.roads.credit.pop(key,None)
            item, load, energy, _ = self.cargo[key]
            stock = self.world.village_food if item == "food" else site.stock
            index = home if item == "food" else item
            limit = 8 * self.world.config.village_food_growth if item == "food" else 32
            amount = min(load, max(0, limit - stock.get(index, 0)))
            stock[index] = stock.get(index, 0) + amount
            share = energy * amount // load
            site.food_qi += share
            del self.cargo[key]
            if amount < load:
                self.piles[pos][item] += load - amount
                self.pile_qi[pos] += energy - share
            return [dict(event, type="resource_delivery", item=item, amount=amount)]
        if action.startswith("transfer_"):
            item = action.removeprefix("transfer_")
            donor = self.sites[pos]
            amount = min(3, self.spare(donor, site, item))
            donor.stock[item] -= amount
            self.cargo[key] = item, amount, 0, home
            return [
                dict(
                    event,
                    type="warehouse_transfer",
                    source_id=donor.id,
                    item=item,
                    amount=amount,
                )
            ]
        energy = 0
        pile = self.piles.get(pos)
        from_pile = bool(pile and pile[action])
        if from_pile:
            event["from_pile"] = True
            amount = min(3, pile[action])
            if action == "food":
                energy = self.pile_qi[pos] * amount // pile[action]
                self.pile_qi[pos] -= energy
            pile[action] -= amount
        elif action == "wood":
            event["tree_id"] = int(self.trees.ids[pos])
            amount = min(3, int(self.trees.wood[pos]))
            remainder = int(self.trees.wood[pos]) - amount
            if remainder:
                self.piles[pos]["wood"] += remainder
            self.trees.wood[pos] = 0
            mask = np.zeros_like(self.blocked)
            mask[pos] = True
            self.trees._remove(qi, mask)
            self.extracted[action] += amount + remainder
        elif action == "stone":
            amount = min(3, int(self.stone[pos]))
            self.stone[pos] -= amount
            event.update(from_mine=True, remaining=int(self.stone[pos]))
            self.extracted[action] += amount
        elif self.trees.food[pos]:
            amount = self.trees.harvest(pos, 12)
        elif self.world.remains and self.world.remains.meat[pos]:
            amount, energy = self.world.remains.take("meat", *pos, 12)
        else:
            amount = field_food(
                pos, self.terrain, qi, self.trees.soil, 12, harvest=True, weather=getattr(self.trees,"weather",None)
            )
        if action == "food" and not from_pile:
            self.food_in += amount
        if amount:
            self.cargo[key] = (action, amount, energy, home)
        return [dict(event, type="resource_harvest", item=action, amount=amount)]

    def available_harvest(self, site):
        """Largest single soil harvest on a legal plot around this village."""
        fy, fx = site.field
        best = 0
        for y in range(max(0, fy - 3), min(self.terrain.shape[0], fy + 4)):
            for x in range(max(0, fx - 3), min(self.terrain.shape[1], fx + 4)):
                if self.can_tend((y, x), site):
                    best = max(
                        best,
                        field_food((y, x), self.terrain, None, self.trees.soil, 12, weather=getattr(self.trees,"weather",None)),
                    )
                    if best == 12:
                        return best
        return best

    def describe_stores(self, records):
        shipments = defaultdict(Counter)
        for item, amount, _, home in self.cargo.values():
            shipments[home][item] += amount
        for record in records:
            if record["kind"] not in COST:
                continue
            home = record["y"], record["x"]
            site = self.sites[home]
            record["incoming"] = dict(shipments.get(home, {}))
            if site.houses:
                record["houses"] = [[x, y] for y, x in site.houses]
            if site.kind == "village":
                crops = getattr(getattr(self.trees, "weather", None), "crops", None)
                if crops is not None:
                    plot = crops.plots.get(site.field)
                    record["crop_stage"] = plot.stage if plot else 0
                    record["harvest_available"] = crops.food(site.field, 12, False)
                else:
                    record["harvest_available"] = self.available_harvest(site)
            if not site.built:
                record["missing"] = {
                    item: cost - site.stock[item]
                    for item, cost in zip(("wood", "stone"), COST[site.kind])
                    if site.stock[item] < cost
                }

    def project_records(self):
        for (y, x), s in self.sites.items():
            if not s.built:
                yield dict(
                    id=s.id,
                    kind=s.kind,
                    x=x,
                    y=y,
                    energy=0,
                    state="construction",
                    field=[s.field[1], s.field[0]],
                    food=self.world.village_food[y, x],
                    wood=s.stock["wood"],
                    stone=s.stock["stone"],
                )
